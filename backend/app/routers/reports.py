from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import ClaimAtom, Cluster, EvidenceCheck, MediaItem, Report, Source
from app.schemas import MediaItemOut, ReportCreate, ReportOut
from app.services.claim_atoms import detect_language, extract_claim_atoms
from app.services.disaster_dna import embed_text, make_dna_fingerprint, persist_faiss_vector
from app.services.echo_collapse import find_matching_cluster
from app.services.geotruth import geocode_place
from app.services.media_dejavu import compare_with_archive, compute_phash, compute_sha256, extract_ocr_text
from app.services.pipeline import recompute_cluster
from app.services.timeline import log_timeline_event

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ReportOut])
def list_reports(
    cluster_id: int | None = Query(default=None),
    language: str | None = Query(default=None),
    data_origin: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(Report)
    if cluster_id is not None:
        q = q.filter(Report.cluster_id == cluster_id)
    if language:
        q = q.filter(Report.language == language)
    if data_origin:
        q = q.filter(Report.data_origin == data_origin)
    return q.order_by(Report.created_at.desc()).limit(limit).all()


@router.post("", response_model=ReportOut, status_code=201)
def create_report(payload: ReportCreate, db: Session = Depends(get_db)):
    """Ingest report through Claim Atoms, Disaster DNA, Echo Collapse, GeoTruth, Credibility, and Action Signal."""
    lang = detect_language(payload.text, payload.language)
    atoms_data = extract_claim_atoms(payload.text, payload.claimed_location)
    primary_atom = atoms_data[0]
    vector = embed_text(payload.text)
    dna = make_dna_fingerprint(payload.text, vector=vector, place_hint=primary_atom.get("place"))
    now = datetime.now(timezone.utc)

    source = db.query(Source).filter(Source.domain == payload.source_domain).first()
    if source is None:
        source = Source(
            name=payload.source_domain,
            domain=payload.source_domain,
            source_type="citizen",
            reliability_score=0.5,
            notes="Auto-created source entry.",
        )
        db.add(source)
        db.flush()

    match = find_matching_cluster(db, payload.text, threshold=payload.echo_threshold)
    is_echo_copy = False

    if match.cluster is not None:
        cluster = match.cluster
        is_echo_copy = match.is_echo_copy
        # Also mark echo copy if exact same domain/account already posted to this cluster
        same_origin = any(
            r.source_domain.lower() == payload.source_domain.lower()
            and r.account_handle.lower() == payload.account_handle.lower()
            for r in cluster.reports
        )
        if same_origin:
            is_echo_copy = True
    else:
        lat, lon = payload.lat, payload.lon
        if (lat is None or lon is None) and primary_atom.get("place"):
            geo = geocode_place(db, primary_atom["place"])
            if geo:
                lat, lon = geo["lat"], geo["lon"]

        cluster = Cluster(
            title=payload.text[:110] + ("..." if len(payload.text) > 110 else ""),
            dna_fingerprint=dna,
            event_type=primary_atom["event_type"],
            status="Unverified",
            action_signal="Verify First",
            credibility_score=None,
            score_breakdown_json={"note": "Not enough evidence yet."},
            explanation="Not enough evidence yet.",
            what_would_change="A second independent source or supporting physical-world evidence would allow corroboration.",
            primary_lat=lat,
            primary_lon=lon,
            data_origin=payload.data_origin,
            created_at=now,
            updated_at=now,
        )
        db.add(cluster)
        db.flush()

    report = Report(
        cluster_id=cluster.id,
        source_id=source.id,
        text=payload.text,
        language=lang,
        dna_fingerprint=dna,
        source_domain=payload.source_domain,
        account_handle=payload.account_handle,
        claimed_location=primary_atom.get("place") or payload.claimed_location,
        lat=payload.lat,
        lon=payload.lon,
        witness_stamped=payload.witness_stamped,
        witness_timestamp=payload.witness_timestamp or (now if payload.witness_stamped else None),
        media_sha256=payload.media_sha256,
        is_echo_copy=is_echo_copy,
        data_origin=payload.data_origin,
        created_at=now,
    )
    db.add(report)
    db.flush()

    if persist_faiss_vector(vector, report.id):
        report.embedding_index = report.id

    first_atom_id = None
    for adata in atoms_data:
        atom = ClaimAtom(
            report_id=report.id,
            cluster_id=cluster.id,
            event_type=adata["event_type"],
            place=adata["place"],
            time_ref=adata["time_ref"],
            severity=adata["severity"],
            need=adata["need"],
            status="Unverified",
            evidence_summary="Extracted via EN/TA/HI rule-based claim atom parser.",
            is_stale=False,
            expires_at=adata["expires_at"],
            created_at=now,
        )
        db.add(atom)
        db.flush()
        if first_atom_id is None:
            first_atom_id = atom.id

    if match.cluster is not None:
        log_timeline_event(
            db,
            cluster_id=cluster.id,
            claim_atom_id=first_atom_id,
            event_type="echo_collapsed" if is_echo_copy else "report_merged",
            description=(
                f"Report #{report.id} from {payload.source_domain} merged into cluster "
                f"(cosine similarity {match.similarity}, echo_copy={is_echo_copy})."
            ),
        )
    else:
        log_timeline_event(
            db,
            cluster_id=cluster.id,
            claim_atom_id=first_atom_id,
            event_type="report_submitted",
            description=f"New cluster created from {payload.source_domain} ({payload.account_handle}) with DNA {dna}.",
            previous_status=None,
            new_status="Unverified",
        )

    db.commit()
    recompute_cluster(db, cluster.id, run_geotruth=True)
    db.refresh(report)
    return report


@router.post("/{report_id}/media", response_model=MediaItemOut, status_code=201)
async def upload_report_media(
    report_id: int,
    file: UploadFile = File(...),
    witness_stamped: bool = Form(default=False),
    gps_lat: float | None = Form(default=None),
    gps_lon: float | None = Form(default=None),
    client_sha256: str | None = Form(default=None),
    captured_at: str | None = Form(default=None),
    db: Session = Depends(get_db),
):
    """Upload photo/video, compute SHA-256 + pHash + Media Déjà Vu + EasyOCR (en/ta/hi), and stamp witness metadata."""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    sha256_hex = compute_sha256(raw)
    uploads_dir = Path(settings.uploads_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"report_{report_id}_{sha256_hex[:10]}_{Path(file.filename or 'media.bin').name}"
    dest_path = uploads_dir / safe_name
    dest_path.write_bytes(raw)

    media_type = "video" if (file.content_type or "").startswith("video/") else "image"
    phash_hex = compute_phash(raw) if media_type == "image" else None
    dejavu = compare_with_archive(phash_hex) if media_type == "image" else {
        "dejavu_status": "No match found",
        "dejavu_match_id": None,
        "dejavu_similarity": None,
        "summary": "Perceptual image archive check applies to image uploads.",
    }
    ocr_text = extract_ocr_text(str(dest_path)) if media_type == "image" else None

    parsed_captured = None
    if captured_at:
        try:
            parsed_captured = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
        except Exception:
            parsed_captured = datetime.now(timezone.utc)

    stamped = witness_stamped or (gps_lat is not None and gps_lon is not None)
    if client_sha256 and client_sha256.lower() != sha256_hex.lower():
        raise HTTPException(status_code=400, detail="Client SHA-256 hash does not match uploaded bytes")

    item = MediaItem(
        report_id=report.id,
        file_path=str(dest_path),
        media_type=media_type,
        sha256_hash=sha256_hex,
        phash=phash_hex,
        ocr_text=ocr_text,
        dejavu_match_id=dejavu["dejavu_match_id"],
        dejavu_similarity=dejavu["dejavu_similarity"],
        dejavu_status=dejavu["dejavu_status"],
        witness_stamped=stamped,
        gps_lat=gps_lat,
        gps_lon=gps_lon,
        captured_at=parsed_captured or (datetime.now(timezone.utc) if stamped else None),
    )
    db.add(item)

    report.media_sha256 = sha256_hex
    if stamped:
        report.witness_stamped = True
        report.witness_timestamp = item.captured_at
        if report.lat is None and gps_lat is not None:
            report.lat = gps_lat
        if report.lon is None and gps_lon is not None:
            report.lon = gps_lon

    if report.cluster_id:
        if dejavu["dejavu_status"] == "Possible reuse":
            db.add(
                EvidenceCheck(
                    cluster_id=report.cluster_id,
                    check_type="media_dejavu",
                    result="Flagged",
                    summary=dejavu["summary"],
                    details_json={
                        "archive_id": dejavu["dejavu_match_id"],
                        "similarity": dejavu["dejavu_similarity"],
                        "sha256": sha256_hex,
                    },
                    data_origin="live",
                )
            )
        log_timeline_event(
            db,
            cluster_id=report.cluster_id,
            event_type="media_uploaded",
            description=(
                f"Media attached to report #{report.id} (SHA-256: {sha256_hex[:12]}..., "
                f"stamped={stamped}, déjà vu={dejavu['dejavu_status']})."
            ),
        )

    db.commit()
    if report.cluster_id:
        recompute_cluster(db, report.cluster_id, run_geotruth=False)
    db.refresh(item)
    return item
