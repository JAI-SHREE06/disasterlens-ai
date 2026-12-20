from dataclasses import dataclass

from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.models import Cluster
from app.services.disaster_dna import cosine_similarity, embed_text


@dataclass
class EchoMatch:
    cluster: Cluster | None
    similarity: float
    is_echo_copy: bool


def find_matching_cluster(
    db: Session,
    text: str,
    threshold: float | None = None,
) -> EchoMatch:
    """Compare text embedding against existing clusters using cosine similarity."""
    thresh = settings.echo_threshold if threshold is None else threshold
    query_vec = embed_text(text)

    clusters = db.query(Cluster).options(selectinload(Cluster.reports)).all()
    best_cluster: Cluster | None = None
    best_sim = -1.0

    for cluster in clusters:
        # Compare against cluster title + up to 3 representative non-echo reports
        candidates = [cluster.title]
        for r in cluster.reports[:4]:
            if r.text not in candidates:
                candidates.append(r.text)
        for cand in candidates:
            sim = cosine_similarity(query_vec, embed_text(cand))
            if sim > best_sim:
                best_sim = sim
                best_cluster = cluster

    if best_cluster is not None and best_sim >= thresh:
        return EchoMatch(cluster=best_cluster, similarity=round(best_sim, 3), is_echo_copy=best_sim >= 0.9)
    return EchoMatch(cluster=None, similarity=round(max(0.0, best_sim), 3), is_echo_copy=False)


def count_independent_sources(cluster: Cluster) -> tuple[int, int, int]:
    """Return (total_reports, independent_sources, echo_copies).

    Independent confirmations count DISTINCT source domains across non-echo reports only.
    Copied/forwarded messages never inflate independent confirmation counts.
    """
    total = len(cluster.reports)
    echo_copies = sum(1 for r in cluster.reports if r.is_echo_copy)
    unique_domains = {
        r.source_domain.strip().lower()
        for r in cluster.reports
        if not r.is_echo_copy and r.source_domain
    }
    independent = len(unique_domains)
    if total > 0 and independent == 0:
        # Every message in the cluster is an echo copy -> treat as 1 single origin
        independent = 1
    return total, independent, echo_copies
