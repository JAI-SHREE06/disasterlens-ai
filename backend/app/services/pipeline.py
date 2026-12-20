from sqlalchemy.orm import Session, selectinload

from app.models import ClaimAtom, Cluster, EvidenceCheck, MediaItem, Report, Source
from app.services.action_signal import decide_action_signal
from app.services.claim_atoms import detect_road_conflict
from app.services.credibility import compute_credibility
from app.services.echo_collapse import count_independent_sources
from app.services.geotruth import check_earthquake_72h, check_place_consistency, check_rainfall_72h, geocode_place
from app.services.timeline import log_timeline_event


def recompute_cluster(db: Session, cluster_id: int, run_geotruth: bool = False) -> Cluster:
    """Re-evaluate GeoTruth (optional), Credibility Engine, Action Signal, and TruthTimeline for a cluster."""
    cluster = (
        db.query(Cluster)
        .options(
            selectinload(Cluster.reports).selectinload(Report.media_items),
            selectinload(Cluster.claim_atoms),
            selectinload(Cluster.evidence_checks),
        )
        .filter(Cluster.id == cluster_id)
        .first()
    )
    if cluster is None:
        raise ValueError(f"Cluster {cluster_id} not found")

    sources_by_domain = {s.domain.lower(): s for s in db.query(Source).all()}
    total, independent, _echo = count_independent_sources(cluster)
    non_echo = [r for r in cluster.reports if not r.is_echo_copy]

    if run_geotruth:
        lat, lon = cluster.primary_lat, cluster.primary_lon
        if (lat is None or lon is None) and non_echo:
            geo = geocode_place(db, non_echo[0].claimed_location)
            if geo:
                lat, lon = geo["lat"], geo["lon"]
                cluster.primary_lat, cluster.primary_lon = lat, lon

        if lat is not None and lon is not None:
            if cluster.event_type in {"flood", "waterlogging", "heavy_rain"}:
                rain_check = check_rainfall_72h(lat, lon, cluster.event_type)
                db.add(EvidenceCheck(cluster_id=cluster.id, **rain_check))
                log_timeline_event(
                    db,
                    cluster.id,
                    "geotruth_checked",
                    f"GeoTruth Open-Meteo check: {rain_check['result']} — {rain_check['summary']}",
                )
            elif cluster.event_type == "earthquake":
                quake_check = check_earthquake_72h(lat, lon)
                db.add(EvidenceCheck(cluster_id=cluster.id, **quake_check))
                log_timeline_event(
                    db,
                    cluster.id,
                    "geotruth_checked",
                    f"GeoTruth USGS check: {quake_check['result']} — {quake_check['summary']}",
                )

        # Check Witness GPS vs claimed geocoded place if available
        if lat is not None and lon is not None:
            for r in non_echo:
                if r.witness_stamped and r.lat is not None and r.lon is not None:
                    place_chk = check_place_consistency(lat, lon, r.lat, r.lon)
                    if place_chk and place_chk["result"] == "Flagged":
                        db.add(EvidenceCheck(cluster_id=cluster.id, **place_chk))
                        break
        db.flush()

    evidence_checks = db.query(EvidenceCheck).filter(EvidenceCheck.cluster_id == cluster.id).all()
    has_conflict = detect_road_conflict([r.text for r in non_echo]) or any(
        ev.check_type == "geotruth_place" and ev.result == "Flagged" for ev in evidence_checks
    )
    has_recycled_media = any(
        ev.check_type == "media_dejavu" and ev.result == "Flagged" for ev in evidence_checks
    ) or any(
        m.dejavu_status == "Possible reuse"
        for r in cluster.reports
        for m in (r.media_items or [])
    )
    has_official_source = any(
        (sources_by_domain.get(r.source_domain.lower()) and sources_by_domain[r.source_domain.lower()].source_type == "official")
        for r in non_echo
    )
    is_outdated = bool(cluster.claim_atoms) and all(a.is_stale for a in cluster.claim_atoms)

    cred = compute_credibility(
        cluster=cluster,
        sources_by_domain=sources_by_domain,
        evidence_checks=evidence_checks,
        independent_sources=independent,
        has_conflict=has_conflict,
        has_recycled_media=has_recycled_media,
    )
    signal = decide_action_signal(
        total_reports=total,
        independent_sources=independent,
        evidence_checks=evidence_checks,
        has_official_source=has_official_source,
        has_conflict=has_conflict,
        has_recycled_media=has_recycled_media,
        is_outdated=is_outdated,
    )

    prev_status = cluster.status
    cluster.status = signal.status
    cluster.action_signal = signal.action_signal
    cluster.credibility_score = cred.score
    cluster.score_breakdown_json = cred.breakdown
    cluster.explanation = cred.explanation
    cluster.what_would_change = signal.what_would_change

    # Update active claim atom statuses to stay aligned (while preserving stale/outdated ones)
    for atom in cluster.claim_atoms:
        if not atom.is_stale:
            atom.status = signal.status
            atom.evidence_summary = cred.explanation[:220]

    if prev_status != cluster.status:
        log_timeline_event(
            db,
            cluster.id,
            "status_updated",
            f"Cluster status changed from {prev_status} to {cluster.status} (Action Signal: {cluster.action_signal}).",
            previous_status=prev_status,
            new_status=cluster.status,
        )

    db.commit()
    db.refresh(cluster)
    return cluster
