import math
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import GeocodeCache

_nom_lock = threading.Lock()
_last_nom_call = 0.0

KNOWN_COORDS: dict[str, tuple[float, float]] = {
    "velachery": (12.9784, 80.2209),
    "chembarambakkam": (13.0108, 80.0604),
    "madipakkam": (12.9647, 80.1961),
    "t. nagar": (13.0418, 80.2341),
    "adyar": (13.0067, 80.2565),
    "tambaram": (12.9249, 80.1275),
    "anna nagar": (13.0850, 80.2101),
    "porur": (13.0382, 80.1565),
    "marina beach": (13.0500, 80.2824),
    "guindy": (13.0067, 80.2206),
    "sholinganallur": (12.9010, 80.2279),
    "mylapore": (13.0339, 80.2699),
    "avadi": (13.1143, 80.1098),
    "saidapet": (13.0213, 80.2231),
    "egmore": (13.0784, 80.2611),
    "chennai": (13.0827, 80.2707),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def geocode_place(db: Session, place: str | None) -> dict[str, Any] | None:
    """Geocode via DB-cached Nominatim respecting >= 1 req/s, with local Chennai gazetteer fallback."""
    if not place:
        return None
    key = place.strip().lower()

    cached = db.query(GeocodeCache).filter(GeocodeCache.query_key == key).first()
    if cached:
        return {"display_name": cached.display_name, "lat": cached.lat, "lon": cached.lon, "source": "nominatim_cache"}

    # Quick local gazetteer lookup for known Chennai demo areas
    for name, (lat, lon) in KNOWN_COORDS.items():
        if name in key:
            return {"display_name": f"{name.title()}, Chennai, India", "lat": lat, "lon": lon, "source": "gazetteer"}

    if not settings.enable_external_apis:
        return None

    global _last_nom_call
    with _nom_lock:
        elapsed = time.monotonic() - _last_nom_call
        wait = settings.nominatim_min_interval_sec - elapsed
        if wait > 0:
            time.sleep(wait)
        _last_nom_call = time.monotonic()
        try:
            with httpx.Client(timeout=6.0) as client:
                res = client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": place, "format": "json", "limit": 1},
                    headers={"User-Agent": settings.nominatim_user_agent},
                )
                res.raise_for_status()
                items = res.json()
                if not items:
                    return None
                top = items[0]
                lat, lon = float(top["lat"]), float(top["lon"])
                display = str(top.get("display_name", place))
                db.add(GeocodeCache(query_key=key, display_name=display, lat=lat, lon=lon))
                db.commit()
                return {"display_name": display, "lat": lat, "lon": lon, "source": "nominatim_live"}
        except Exception:
            return None


def check_rainfall_72h(lat: float, lon: float, event_type: str = "waterlogging") -> dict[str, Any]:
    """Compare flood/rain claim against last 72h precipitation from Open-Meteo (free, no key)."""
    if not settings.enable_external_apis:
        return {
            "check_type": "geotruth_rain",
            "result": "No data",
            "summary": "External API checks disabled in this environment.",
            "details_json": {"lat": lat, "lon": lon},
            "data_origin": "live",
        }
    try:
        with httpx.Client(timeout=8.0) as client:
            res = client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "hourly": "precipitation",
                    "past_days": 3,
                    "forecast_days": 1,
                    "timezone": "UTC",
                },
            )
            res.raise_for_status()
            data = res.json()
        return evaluate_rainfall_response(data, lat, lon, event_type)
    except Exception as exc:
        return {
            "check_type": "geotruth_rain",
            "result": "No data",
            "summary": f"Open-Meteo unavailable ({type(exc).__name__}); no fabricated values used.",
            "details_json": {"lat": lat, "lon": lon, "error": str(exc)},
            "data_origin": "live",
        }


def evaluate_rainfall_response(data: dict[str, Any], lat: float, lon: float, event_type: str) -> dict[str, Any]:
    hourly = data.get("hourly", {})
    precip = [float(v) for v in hourly.get("precipitation", []) if v is not None]
    last_72 = precip[-72:] if len(precip) >= 72 else precip
    total_mm = round(sum(last_72), 2)
    peak_mm = round(max(last_72), 2) if last_72 else 0.0

    support_threshold = 50.0 if event_type == "flood" else 15.0
    if not last_72:
        result = "No data"
        summary = "Open-Meteo returned no hourly precipitation series for this location."
    elif total_mm >= support_threshold:
        result = "Supported"
        summary = (
            f"Open-Meteo 72h rainfall total is {total_mm} mm (peak {peak_mm} mm/hr), "
            f"meeting the {support_threshold} mm threshold for '{event_type}'."
        )
    elif total_mm < 2.0:
        result = "Not supported"
        summary = (
            f"Open-Meteo 72h rainfall total is {total_mm} mm (peak {peak_mm} mm/hr), "
            "below 2.0 mm — does not physically support severe rain/flood claims."
        )
    else:
        result = "No data"
        summary = (
            f"Open-Meteo 72h rainfall total is {total_mm} mm (peak {peak_mm} mm/hr) — "
            f"moderate rain recorded, below the {support_threshold} mm support threshold."
        )

    return {
        "check_type": "geotruth_rain",
        "result": result,
        "summary": summary,
        "details_json": {
            "source": "Open-Meteo",
            "lat": lat,
            "lon": lon,
            "total_mm_72h": total_mm,
            "peak_mm_hr": peak_mm,
            "threshold_mm": support_threshold,
            "hours_sampled": len(last_72),
        },
        "data_origin": "live",
    }


def check_earthquake_72h(lat: float, lon: float, radius_km: float = 250.0) -> dict[str, Any]:
    """Compare earthquake claim against USGS GeoJSON feed (free, no key)."""
    if not settings.enable_external_apis:
        return {
            "check_type": "geotruth_quake",
            "result": "No data",
            "summary": "External API checks disabled in this environment.",
            "details_json": {"lat": lat, "lon": lon},
            "data_origin": "live",
        }
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=72)
    try:
        with httpx.Client(timeout=8.0) as client:
            res = client.get(
                "https://earthquake.usgs.gov/fdsnws/event/1/query",
                params={
                    "format": "geojson",
                    "starttime": start.strftime("%Y-%m-%dT%H:%M:%S"),
                    "endtime": end.strftime("%Y-%m-%dT%H:%M:%S"),
                    "latitude": lat,
                    "longitude": lon,
                    "maxradiuskm": radius_km,
                },
            )
            res.raise_for_status()
            data = res.json()
        return evaluate_usgs_response(data, lat, lon, radius_km)
    except Exception as exc:
        return {
            "check_type": "geotruth_quake",
            "result": "No data",
            "summary": f"USGS feed unavailable ({type(exc).__name__}); no fabricated values used.",
            "details_json": {"lat": lat, "lon": lon, "error": str(exc)},
            "data_origin": "live",
        }


def evaluate_usgs_response(data: dict[str, Any], lat: float, lon: float, radius_km: float) -> dict[str, Any]:
    features = data.get("features", [])
    if features:
        max_mag = max((f.get("properties", {}).get("mag") or 0.0) for f in features)
        return {
            "check_type": "geotruth_quake",
            "result": "Supported",
            "summary": f"USGS reports {len(features)} seismic event(s) within {radius_km} km in last 72h (max M{max_mag}).",
            "details_json": {"source": "USGS", "events_count": len(features), "max_magnitude": max_mag, "radius_km": radius_km},
            "data_origin": "live",
        }
    return {
        "check_type": "geotruth_quake",
        "result": "Not supported",
        "summary": f"USGS reports 0 seismic events within {radius_km} km in the last 72 hours.",
        "details_json": {"source": "USGS", "events_count": 0, "radius_km": radius_km},
        "data_origin": "live",
    }


def check_place_consistency(
    claimed_lat: float | None,
    claimed_lon: float | None,
    gps_lat: float | None,
    gps_lon: float | None,
    max_km: float = 15.0,
) -> dict[str, Any] | None:
    if None in (claimed_lat, claimed_lon, gps_lat, gps_lon):
        return None
    dist = round(haversine_km(claimed_lat, claimed_lon, gps_lat, gps_lon), 2)  # type: ignore[arg-type]
    if dist > max_km:
        return {
            "check_type": "geotruth_place",
            "result": "Flagged",
            "summary": f"Witness GPS is {dist} km away from the claimed location (threshold {max_km} km).",
            "details_json": {"distance_km": dist, "threshold_km": max_km},
            "data_origin": "live",
        }
    return {
        "check_type": "geotruth_place",
        "result": "Supported",
        "summary": f"Witness GPS matches claimed location within {dist} km.",
        "details_json": {"distance_km": dist, "threshold_km": max_km},
        "data_origin": "live",
    }
