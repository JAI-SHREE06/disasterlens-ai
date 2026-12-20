from dataclasses import dataclass
from typing import Any

from app.models import Cluster, EvidenceCheck, Source


@dataclass
class CredibilityResult:
    score: float | None
    breakdown: dict[str, Any]
    explanation: str


def compute_credibility(
    cluster: Cluster,
    sources_by_domain: dict[str, Source],
    evidence_checks: list[EvidenceCheck],
    independent_sources: int,
    has_conflict: bool,
    has_recycled_media: bool,
) -> CredibilityResult:
    """Weighted blend: source reliability (0.3), supporting evidence (0.4), consistency (0.3).

    Returns 'Not enough evidence' when inputs are insufficient. Never emits fake/real labels.
    """
    non_echo = [r for r in cluster.reports if not r.is_echo_copy]
    if not non_echo and not evidence_checks:
        return CredibilityResult(
            score=None,
            breakdown={"source_reliability": None, "supporting_evidence": None, "consistency": None},
            explanation="Not enough evidence yet to evaluate this cluster.",
        )

    # 1) Source reliability (0.3)
    rel_scores = []
    for r in non_echo:
        src = sources_by_domain.get(r.source_domain.lower())
        rel_scores.append(src.reliability_score if src else 0.45)
    source_rel = sum(rel_scores) / len(rel_scores) if rel_scores else 0.35

    # 2) Supporting evidence (0.4)
    support = 0.25 if independent_sources == 1 else 0.50 if independent_sources >= 2 else 0.15
    if any(r.witness_stamped for r in non_echo):
        support += 0.15  # Witness Mode stamped media bonus

    has_official = any(
        (sources_by_domain.get(r.source_domain.lower()) and sources_by_domain[r.source_domain.lower()].source_type == "official")
        for r in non_echo
    )
    if has_official:
        support += 0.15

    for ev in evidence_checks:
        if ev.result == "Supported":
            support += 0.20
        elif ev.result == "Not supported":
            support -= 0.20
        elif ev.result == "Flagged":
            support -= 0.25
    support = max(0.0, min(1.0, support))

    # 3) Consistency (0.3)
    consistency = 0.72 if independent_sources >= 2 else 0.52
    if has_conflict:
        consistency = 0.20
    if has_recycled_media:
        consistency = min(consistency, 0.30)

    blended = round((0.3 * source_rel) + (0.4 * support) + (0.3 * consistency), 3)
    breakdown = {
        "source_reliability": round(source_rel, 3),
        "supporting_evidence": round(support, 3),
        "consistency": round(consistency, 3),
        "weights": {"source_reliability": 0.3, "supporting_evidence": 0.4, "consistency": 0.3},
    }

    if independent_sources <= 1 and not any(ev.result in {"Supported", "Not supported", "Flagged"} for ev in evidence_checks):
        explanation = (
            "Not enough evidence yet. Only one distinct source is present and no independent physical-world "
            "or official check confirms this claim."
        )
        return CredibilityResult(score=None, breakdown=breakdown, explanation=explanation)

    parts = [f"{independent_sources} distinct source(s)"]
    if has_official:
        parts.append("official-style source present")
    if any(r.witness_stamped for r in non_echo):
        parts.append("witness-stamped media included")
    if has_recycled_media:
        parts.append("likely recycled media flagged")
    if has_conflict:
        parts.append("conflicting claims detected")

    explanation = f"Evidence profile ({', '.join(parts)}). Weighted score blends source reliability (0.3), supporting evidence (0.4), and consistency (0.3)."
    return CredibilityResult(score=blended, breakdown=breakdown, explanation=explanation)
