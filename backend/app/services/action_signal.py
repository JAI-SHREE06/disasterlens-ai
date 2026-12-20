from dataclasses import dataclass

from app.models import EvidenceCheck


@dataclass
class SignalDecision:
    status: str  # Corroborated | Unverified | Conflicting | Outdated
    action_signal: str  # Act Now | Verify First | Don't Forward
    what_would_change: str


def decide_action_signal(
    total_reports: int,
    independent_sources: int,
    evidence_checks: list[EvidenceCheck],
    has_official_source: bool,
    has_conflict: bool,
    has_recycled_media: bool,
    is_outdated: bool,
) -> SignalDecision:
    """Rules-based Action Signal. Copy-only clusters NEVER reach Act Now."""
    physical_supported = any(
        ev.check_type in {"geotruth_rain", "geotruth_quake", "official_alert"} and ev.result == "Supported"
        for ev in evidence_checks
    )
    physical_not_supported = any(
        ev.check_type in {"geotruth_rain", "geotruth_quake"} and ev.result == "Not supported"
        for ev in evidence_checks
    )

    if is_outdated:
        return SignalDecision(
            status="Outdated",
            action_signal="Verify First",
            what_would_change="A fresh report within the event freshness window or an updated official advisory would reactivate this claim.",
        )

    if has_recycled_media:
        return SignalDecision(
            status="Conflicting",
            action_signal="Don't Forward",
            what_would_change="A newly captured, witness-stamped photo or video from today with matching GPS coordinates would clarify the current situation.",
        )

    if has_conflict or physical_not_supported:
        return SignalDecision(
            status="Conflicting",
            action_signal="Don't Forward",
            what_would_change="An official advisory or timestamped witness observation resolving the contradiction would update this verdict.",
        )

    # Echo cluster: many copies, <= 1 independent source, no supporting physical/official evidence
    if total_reports >= 3 and independent_sources <= 1 and not (physical_supported or has_official_source):
        return SignalDecision(
            status="Unverified",
            action_signal="Don't Forward",
            what_would_change="At least two independent source domains plus supporting physical data (Open-Meteo/USGS) or an official alert would move this toward Act Now.",
        )

    # Act Now strictly requires 2+ independent sources AND physical data or official alert support
    if independent_sources >= 2 and (physical_supported or has_official_source):
        return SignalDecision(
            status="Corroborated",
            action_signal="Act Now",
            what_would_change="If supporting official alerts are rescinded, physical data reverses, or conflicting witness reports emerge, this verdict would step down to Verify First or Don't Forward.",
        )

    return SignalDecision(
        status="Unverified",
        action_signal="Verify First",
        what_would_change="A second distinct source domain combined with supporting GeoTruth data or an official alert would promote this to Act Now.",
    )
