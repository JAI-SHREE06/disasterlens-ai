from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import ClaimAtom, Cluster, Report, TimelineEvent
from app.schemas import ClusterDetailOut, ClusterSummaryOut, TimelineEventOut
from app.services.echo_collapse import count_independent_sources
from app.services.timeline import expire_stale_claims

router = APIRouter(tags=["clusters"])


def _to_summary(cluster: Cluster) -> ClusterSummaryOut:
    total, independent, echo_copies = count_independent_sources(cluster)
    return ClusterSummaryOut(
        id=cluster.id,
        title=cluster.title,
        dna_fingerprint=cluster.dna_fingerprint,
        event_type=cluster.event_type,
        status=cluster.status,
        action_signal=cluster.action_signal,
        credibility_score=cluster.credibility_score,
        score_breakdown_json=cluster.score_breakdown_json or {},
        explanation=cluster.explanation,
        what_would_change=cluster.what_would_change,
        primary_lat=cluster.primary_lat,
        primary_lon=cluster.primary_lon,
        data_origin=cluster.data_origin,
        total_reports=total,
        independent_sources=independent,
        echo_copies=echo_copies,
        updated_at=cluster.updated_at,
    )


@router.get("/clusters", response_model=list[ClusterSummaryOut])
def list_clusters(
    status: str | None = Query(default=None),
    action_signal: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    data_origin: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    expire_stale_claims(db)
    q = db.query(Cluster).options(selectinload(Cluster.reports))
    if status:
        q = q.filter(Cluster.status == status)
    if action_signal:
        q = q.filter(Cluster.action_signal == action_signal)
    if event_type:
        q = q.filter(Cluster.event_type == event_type)
    if data_origin:
        q = q.filter(Cluster.data_origin == data_origin)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(Cluster.title.ilike(like) | Cluster.dna_fingerprint.ilike(like))
    clusters = q.order_by(Cluster.updated_at.desc(), Cluster.id.desc()).all()
    return [_to_summary(c) for c in clusters]


@router.get("/clusters/{cluster_id}", response_model=ClusterDetailOut)
def get_cluster(cluster_id: int, db: Session = Depends(get_db)):
    expire_stale_claims(db)
    cluster = (
        db.query(Cluster)
        .options(
            selectinload(Cluster.reports).selectinload(Report.media_items),
            selectinload(Cluster.claim_atoms),
            selectinload(Cluster.evidence_checks),
            selectinload(Cluster.timeline_events),
            selectinload(Cluster.volunteer_reviews),
        )
        .filter(Cluster.id == cluster_id)
        .first()
    )
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    summary = _to_summary(cluster)
    media_items = [m for r in cluster.reports for m in (r.media_items or [])]
    return ClusterDetailOut(
        **summary.model_dump(),
        reports=sorted(cluster.reports, key=lambda r: r.created_at, reverse=True),
        claim_atoms=cluster.claim_atoms,
        evidence_checks=cluster.evidence_checks,
        timeline_events=sorted(cluster.timeline_events, key=lambda t: t.created_at, reverse=True),
        media_items=media_items,
        volunteer_reviews=sorted(cluster.volunteer_reviews, key=lambda v: v.created_at, reverse=True),
    )


@router.get("/claims/{claim_id}/timeline", response_model=list[TimelineEventOut])
def get_claim_timeline(claim_id: int, db: Session = Depends(get_db)):
    atom = db.query(ClaimAtom).filter(ClaimAtom.id == claim_id).first()
    if not atom:
        raise HTTPException(status_code=404, detail="Claim atom not found")
    return (
        db.query(TimelineEvent)
        .filter(TimelineEvent.claim_atom_id == claim_id)
        .order_by(TimelineEvent.created_at.asc())
        .all()
    )
