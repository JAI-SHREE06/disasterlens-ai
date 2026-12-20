from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Cluster, Report
from app.schemas import DashboardStatsOut
from app.seed import load_seed_data

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(db: Session = Depends(get_db)):
    clusters = db.query(Cluster).all()
    reports = db.query(Report).all()

    by_status = Counter(c.status for c in clusters)
    by_signal = Counter(c.action_signal for c in clusters)
    by_origin = Counter(c.data_origin for c in clusters)
    echo_copies = sum(1 for r in reports if r.is_echo_copy)
    queue_count = sum(
        1
        for c in clusters
        if c.status in {"Conflicting", "Unverified"}
        and (c.credibility_score is None or c.credibility_score < 0.65)
    )

    return DashboardStatsOut(
        total_clusters=len(clusters),
        total_reports=len(reports),
        echo_copies_collapsed=echo_copies,
        by_status={
            "Corroborated": by_status.get("Corroborated", 0),
            "Unverified": by_status.get("Unverified", 0),
            "Conflicting": by_status.get("Conflicting", 0),
            "Outdated": by_status.get("Outdated", 0),
        },
        by_action_signal={
            "Act Now": by_signal.get("Act Now", 0),
            "Verify First": by_signal.get("Verify First", 0),
            "Don't Forward": by_signal.get("Don't Forward", 0),
        },
        by_data_origin={
            "live": by_origin.get("live", 0),
            "demo": by_origin.get("demo", 0),
        },
        volunteer_queue_count=queue_count,
    )


@router.post("/demo/reset")
def reset_demo_data(db: Session = Depends(get_db)):
    """Reset demo clusters and re-seed the Chennai flood scenario cleanly."""
    demo_clusters = db.query(Cluster).filter(Cluster.data_origin == "demo").all()
    for c in demo_clusters:
        db.delete(c)
    db.commit()
    summary = load_seed_data(db)
    return {"status": "reset", "data_origin": "demo", **summary}


@router.get("/demo/scenario")
def get_demo_scenario_feed():
    """Return ordered replay steps for the frontend 'Run Demo Scenario' live feed button."""
    return {
        "scenario": "Chennai Monsoon Flood Scenario",
        "data_origin": "demo",
        "steps": [
            {
                "label": "Official-style rain alert (Adyar)",
                "payload": {
                    "text": "Demo Alert: Heavy rainfall expected across Velachery and Adyar over the next 12 hours.",
                    "source_domain": "demo-imd-chennai.example",
                    "account_handle": "@demo_imd_chennai",
                    "claimed_location": "Adyar, Chennai",
                    "lat": 13.0067,
                    "lon": 80.2565,
                    "data_origin": "demo",
                },
            },
            {
                "label": "Echo rumor (EN)",
                "payload": {
                    "text": "URGENT! Chembarambakkam dam gate just collapsed, massive flood entering Chennai in 30 minutes. Forward to all!",
                    "source_domain": "demo-social-forward.example",
                    "account_handle": "@demo_replay_en",
                    "claimed_location": "Chembarambakkam, Chennai",
                    "lat": 13.0108,
                    "lon": 80.0604,
                    "data_origin": "demo",
                },
            },
            {
                "label": "Echo rumor paraphrase (Tamil)",
                "payload": {
                    "text": "அவசரம்! செம்பரம்பாக்கம் அணை மதகு உடைந்துவிட்டது, சென்னைக்குள் வெள்ளம் வருகிறது. அனைவருக்கும் பகிரவும்!",
                    "source_domain": "demo-social-forward.example",
                    "account_handle": "@demo_replay_ta",
                    "claimed_location": "Chembarambakkam, Chennai",
                    "lat": 13.0108,
                    "lon": 80.0604,
                    "data_origin": "demo",
                },
            },
            {
                "label": "Echo rumor paraphrase (Hindi)",
                "payload": {
                    "text": "तुरंत सावधान! चेंबारामबक्कम बांध का गेट टूट गया है, चेन्नई में भयंकर बाढ़ आ रही है। सबको फॉरवर्ड करें!",
                    "source_domain": "demo-social-forward.example",
                    "account_handle": "@demo_replay_hi",
                    "claimed_location": "Chembarambakkam, Chennai",
                    "lat": 13.0108,
                    "lon": 80.0604,
                    "data_origin": "demo",
                },
            },
            {
                "label": "Witness-stamped field confirmation (Velachery)",
                "payload": {
                    "text": "Heavy waterlogging reported near Velachery Vijayanagar Junction, knee-deep standing water near bus stand.",
                    "source_domain": "demo-volunteer.example",
                    "account_handle": "@demo_replay_witness",
                    "claimed_location": "Velachery, Chennai",
                    "lat": 12.9784,
                    "lon": 80.2209,
                    "witness_stamped": True,
                    "data_origin": "demo",
                },
            },
        ],
    }
