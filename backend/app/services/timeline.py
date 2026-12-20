from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import ClaimAtom, Cluster, TimelineEvent


def log_timeline_event(
    db: Session,
    cluster_id: int,
    event_type: str,
    description: str,
    claim_atom_id: int | None = None,
    previous_status: str | None = None,
    new_status: str | None = None,
) -> TimelineEvent:
    ev = TimelineEvent(
        cluster_id=cluster_id,
        claim_atom_id=claim_atom_id,
        event_type=event_type,
        description=description,
        previous_status=previous_status,
        new_status=new_status,
        created_at=datetime.now(timezone.utc),
    )
    db.add(ev)
    return ev


def expire_stale_claims(db: Session) -> int:
    """Mark overdue claim atoms as Outdated and record TruthTimeline transitions."""
    now = datetime.now(timezone.utc)
    atoms = (
        db.query(ClaimAtom)
        .filter(ClaimAtom.is_stale == False, ClaimAtom.expires_at != None)  # noqa: E711, E712
        .all()
    )
    expired = 0
    touched_clusters: set[int] = set()

    for atom in atoms:
        exp = atom.expires_at
        if exp is None:
            continue
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < now:
            prev = atom.status
            atom.is_stale = True
            atom.status = "Outdated"
            expired += 1
            if atom.cluster_id:
                touched_clusters.add(atom.cluster_id)
                log_timeline_event(
                    db,
                    cluster_id=atom.cluster_id,
                    claim_atom_id=atom.id,
                    event_type="claim_expired",
                    description=f"Claim atom ({atom.event_type}) passed its expiry window and became Outdated.",
                    previous_status=prev,
                    new_status="Outdated",
                )

    for cid in touched_clusters:
        cluster = db.query(Cluster).filter(Cluster.id == cid).first()
        if cluster and cluster.claim_atoms and all(a.is_stale for a in cluster.claim_atoms):
            cluster.status = "Outdated"
            cluster.action_signal = "Verify First"

    if expired:
        db.commit()
    return expired
