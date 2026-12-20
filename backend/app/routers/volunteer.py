from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import ClaimAtom, Cluster, VolunteerReview
from app.schemas import ClusterSummaryOut, VolunteerReviewCreate, VolunteerReviewOut
from app.services.echo_collapse import count_independent_sources
from app.services.timeline import log_timeline_event

router = APIRouter(prefix="/volunteer", tags=["volunteer"])


@router.get("/queue", response_model=list[ClusterSummaryOut])
def get_volunteer_queue(db: Session = Depends(get_db)):
    """Route low-confidence, conflicting, or unverified echo clusters to the volunteer queue."""
    clusters = db.query(Cluster).options(selectinload(Cluster.reports)).all()
    queued = [
        c
        for c in clusters
        if c.status in {"Conflicting", "Unverified"}
        and (c.credibility_score is None or c.credibility_score < 0.65)
    ]
    queued.sort(key=lambda c: (0 if c.status == "Conflicting" else 1, c.credibility_score or 0.0))

    results = []
    for c in queued:
        total, independent, echo_copies = count_independent_sources(c)
        results.append(
            ClusterSummaryOut(
                id=c.id,
                title=c.title,
                dna_fingerprint=c.dna_fingerprint,
                event_type=c.event_type,
                status=c.status,
                action_signal=c.action_signal,
                credibility_score=c.credibility_score,
                score_breakdown_json=c.score_breakdown_json or {},
                explanation=c.explanation,
                what_would_change=c.what_would_change,
                primary_lat=c.primary_lat,
                primary_lon=c.primary_lon,
                data_origin=c.data_origin,
                total_reports=total,
                independent_sources=independent,
                echo_copies=echo_copies,
                updated_at=c.updated_at,
            )
        )
    return results


@router.post("/reviews", response_model=VolunteerReviewOut, status_code=201)
def create_volunteer_review(payload: VolunteerReviewCreate, db: Session = Depends(get_db)):
    cluster = db.query(Cluster).filter(Cluster.id == payload.cluster_id).first()
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")

    if payload.claim_atom_id:
        atom = db.query(ClaimAtom).filter(ClaimAtom.id == payload.claim_atom_id).first()
        if atom:
            atom.status = payload.verdict

    prev_status = cluster.status
    review = VolunteerReview(
        cluster_id=cluster.id,
        claim_atom_id=payload.claim_atom_id,
        reviewer_name=payload.reviewer_name,
        verdict=payload.verdict,
        notes=payload.notes,
    )
    db.add(review)

    cluster.status = payload.verdict
    if payload.verdict == "Corroborated":
        cluster.action_signal = "Act Now"
    elif payload.verdict == "Conflicting":
        cluster.action_signal = "Don't Forward"
    else:
        cluster.action_signal = "Verify First"

    log_timeline_event(
        db,
        cluster_id=cluster.id,
        claim_atom_id=payload.claim_atom_id,
        event_type="volunteer_review",
        description=f"Volunteer review by {payload.reviewer_name}: {payload.verdict}. {payload.notes or ''}".strip(),
        previous_status=prev_status,
        new_status=payload.verdict,
    )
    db.commit()
    db.refresh(review)
    return review
