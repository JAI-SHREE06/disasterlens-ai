import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import ClaimAtom, Cluster, EvidenceCheck, Report, Source, TimelineEvent


def _expiry_hours(event_type: str) -> int:
    mapping = {
        "road_closed": 6,
        "waterlogging": 12,
        "power_outage": 12,
        "flood": 24,
        "heavy_rain": 24,
        "cyclone": 24,
        "earthquake": 48,
        "shelter": 24,
        "transit_update": 6,
    }
    return mapping.get(event_type, 24)


def load_seed_data(db: Session) -> dict[str, int]:
    """Idempotently seed demo sources and the Chennai flood scenario."""
    data_dir = Path(settings.data_dir)
    sources_path = data_dir / "sources.json"
    seed_path = data_dir / "seed_reports.json"

    sources_created = 0
    if sources_path.exists():
        sources_data = json.loads(sources_path.read_text(encoding="utf-8"))
        for item in sources_data:
            existing = db.query(Source).filter(Source.domain == item["domain"]).first()
            if not existing:
                db.add(
                    Source(
                        name=item["name"],
                        domain=item["domain"],
                        source_type=item["source_type"],
                        reliability_score=item["reliability_score"],
                        notes=item.get("notes"),
                    )
                )
                sources_created += 1
        db.commit()

    if db.query(Cluster).first() is not None:
        return {"sources_created": sources_created, "clusters_created": 0, "reports_created": 0}

    if not seed_path.exists():
        return {"sources_created": sources_created, "clusters_created": 0, "reports_created": 0}

    payload = json.loads(seed_path.read_text(encoding="utf-8"))
    source_map = {s.domain: s for s in db.query(Source).all()}
    now = datetime.now(timezone.utc)

    clusters_created = 0
    reports_created = 0

    for cdata in payload.get("clusters", []):
        cluster = Cluster(
            cluster_key=cdata.get("key"),
            title=cdata["title"],
            dna_fingerprint=cdata["dna_fingerprint"],
            event_type=cdata.get("event_type", "other"),
            status=cdata["status"],
            action_signal=cdata["action_signal"],
            credibility_score=cdata.get("credibility_score"),
            score_breakdown_json=cdata.get("score_breakdown", {}),
            explanation=cdata.get("explanation", ""),
            what_would_change=cdata.get("what_would_change", ""),
            primary_lat=cdata.get("primary_lat"),
            primary_lon=cdata.get("primary_lon"),
            data_origin=payload.get("data_origin", "demo"),
            created_at=now - timedelta(hours=3),
            updated_at=now,
        )
        db.add(cluster)
        db.flush()
        clusters_created += 1

        for ev in cdata.get("evidence", []):
            db.add(
                EvidenceCheck(
                    cluster_id=cluster.id,
                    check_type=ev["check_type"],
                    result=ev["result"],
                    summary=ev["summary"],
                    details_json=ev.get("details", {}),
                    data_origin=ev.get("details", {}).get("data_origin", "demo"),
                    checked_at=now - timedelta(minutes=25),
                )
            )

        reports_to_insert = list(cdata.get("reports", []))
        echo_tpl = cdata.get("echo_template")
        if echo_tpl:
            all_variants = (
                [("en", t) for t in echo_tpl.get("variants_en", [])]
                + [("ta", t) for t in echo_tpl.get("variants_ta", [])]
                + [("hi", t) for t in echo_tpl.get("variants_hi", [])]
            )
            total_copies = echo_tpl.get("total_copies", 40)
            for idx in range(total_copies):
                lang, text = all_variants[idx % len(all_variants)]
                reports_to_insert.append(
                    {
                        "source_domain": "demo-social-forward.example",
                        "account_handle": f"@forward_group_{idx + 1:02d}",
                        "language": lang,
                        "text": text,
                        "claimed_location": echo_tpl.get("claimed_location"),
                        "lat": echo_tpl.get("lat"),
                        "lon": echo_tpl.get("lon"),
                        "hours_ago": round(0.2 + (idx * 0.04), 2),
                        "witness_stamped": False,
                        "is_echo_copy": idx > 0,
                    }
                )

        first_atom_id = None
        for rdata in reports_to_insert:
            domain = rdata.get("source_domain", "demo-citizen.example")
            src = source_map.get(domain)
            created_at = now - timedelta(hours=rdata.get("hours_ago", 1.0))
            report = Report(
                cluster_id=cluster.id,
                source_id=src.id if src else None,
                text=rdata["text"],
                language=rdata.get("language", "en"),
                dna_fingerprint=cluster.dna_fingerprint,
                source_domain=domain,
                account_handle=rdata.get("account_handle", "@demo_user"),
                claimed_location=rdata.get("claimed_location"),
                lat=rdata.get("lat"),
                lon=rdata.get("lon"),
                witness_stamped=rdata.get("witness_stamped", False),
                witness_timestamp=created_at if rdata.get("witness_stamped") else None,
                is_echo_copy=rdata.get("is_echo_copy", False),
                data_origin="demo",
                created_at=created_at,
            )
            db.add(report)
            db.flush()
            reports_created += 1

            # Create one representative claim atom per non-echo report so M1 Cluster Detail is populated.
            if not report.is_echo_copy:
                exp_hours = _expiry_hours(cluster.event_type)
                expires_at = created_at + timedelta(hours=exp_hours)
                is_stale = expires_at < now
                atom = ClaimAtom(
                    report_id=report.id,
                    cluster_id=cluster.id,
                    event_type=cluster.event_type,
                    place=report.claimed_location,
                    time_ref=f"{rdata.get('hours_ago', 1.0):.1f}h ago",
                    severity="high" if cluster.event_type in {"flood", "heavy_rain"} else "medium",
                    need=None,
                    status="Outdated" if is_stale else cluster.status,
                    evidence_summary=cluster.explanation[:160],
                    is_stale=is_stale,
                    expires_at=expires_at,
                    created_at=created_at,
                )
                db.add(atom)
                db.flush()
                if first_atom_id is None:
                    first_atom_id = atom.id

        db.add(
            TimelineEvent(
                claim_atom_id=first_atom_id,
                cluster_id=cluster.id,
                event_type="cluster_seeded",
                description=(
                    f"Demo cluster seeded ({len(reports_to_insert)} reports). "
                    f"Initial signal: {cluster.action_signal}."
                ),
                previous_status=None,
                new_status=cluster.status,
                created_at=now - timedelta(minutes=20),
            )
        )

    db.commit()
    return {
        "sources_created": sources_created,
        "clusters_created": clusters_created,
        "reports_created": reports_created,
    }
