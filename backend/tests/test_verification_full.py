from app.services.claim_atoms import detect_language, detect_road_conflict, extract_claim_atoms
from app.services.echo_collapse import find_matching_cluster
from app.services.geotruth import check_place_consistency, evaluate_rainfall_response, evaluate_usgs_response
from app.services.media_dejavu import compare_with_archive, compute_sha256
from app.services.action_signal import decide_action_signal
from app.models import EvidenceCheck


def test_multilingual_claim_atoms():
    en = extract_claim_atoms("Heavy waterlogging near Velachery Vijayanagar junction, need drinking water urgently.")
    assert any(a["event_type"] == "waterlogging" for a in en)
    assert "Velachery" in (en[0]["place"] or "")
    assert "water" in (en[0]["need"] or "")

    ta = extract_claim_atoms("அவசரம்! செம்பரம்பாக்கம் அணை மதகு உடைந்துவிட்டது, சென்னைக்குள் வெள்ளம் வருகிறது.")
    assert detect_language("அவசரம்! செம்பரம்பாக்கம்") == "ta"
    assert any(a["event_type"] == "flood" for a in ta)
    assert "Chembarambakkam" in (ta[0]["place"] or "")

    hi = extract_claim_atoms("तुरंत सावधान! चेंबारामबक्कम बांध का गेट टूट गया है, चेन्नई में भयंकर बाढ़ आ रही है।")
    assert detect_language("चेंबारामबक्कम बांध") == "hi"
    assert any(a["event_type"] == "flood" for a in hi)


def test_road_conflict_detection():
    assert detect_road_conflict([
        "Velachery Main Road is completely closed and flooded.",
        "Velachery Main Road is open to two-way traffic now.",
    ]) is True
    assert detect_road_conflict([
        "Waterlogging reported near Guindy.",
        "Pumps deployed near Guindy entrance.",
    ]) is False


def test_near_duplicates_en_ta_hi_land_in_same_cluster(client):
    r_en = client.post(
        "/reports",
        json={
            "text": "URGENT! Chembarambakkam dam gate just collapsed, massive flood entering Chennai right now!",
            "source_domain": "social-echo-test.example",
            "account_handle": "@echo_1",
            "claimed_location": "Chembarambakkam, Chennai",
        },
    )
    assert r_en.status_code == 201
    cid_en = r_en.json()["cluster_id"]

    r_ta = client.post(
        "/reports",
        json={
            "text": "அவசரம்! செம்பரம்பாக்கம் அணை மதகு உடைந்துவிட்டது, சென்னைக்குள் வெள்ளம் வருகிறது. அனைவருக்கும் பகிரவும்!",
            "source_domain": "social-echo-test.example",
            "account_handle": "@echo_2",
        },
    )
    assert r_ta.status_code == 201
    assert r_ta.json()["cluster_id"] == cid_en

    r_hi = client.post(
        "/reports",
        json={
            "text": "तुरंत सावधान! चेंबारामबक्कम बांध का गेट टूट गया है, चेन्नई में भयंकर बाढ़ आ रही है। सबको फॉरवर्ड करें!",
            "source_domain": "social-echo-test.example",
            "account_handle": "@echo_3",
        },
    )
    assert r_hi.status_code == 201
    assert r_hi.json()["cluster_id"] == cid_en


def test_copy_only_cluster_never_reaches_act_now():
    decision = decide_action_signal(
        total_reports=40,
        independent_sources=1,
        evidence_checks=[],
        has_official_source=False,
        has_conflict=False,
        has_recycled_media=False,
        is_outdated=False,
    )
    assert decision.action_signal == "Don't Forward"
    assert decision.action_signal != "Act Now"
    assert len(decision.what_would_change) > 10


def test_geotruth_evaluators_and_place_consistency():
    rain_supported = evaluate_rainfall_response(
        {"hourly": {"precipitation": [1.5] * 72}}, 12.9784, 80.2209, "flood"
    )
    assert rain_supported["result"] == "Supported"
    assert rain_supported["details_json"]["total_mm_72h"] == 108.0

    rain_dry = evaluate_rainfall_response(
        {"hourly": {"precipitation": [0.0] * 72}}, 12.9784, 80.2209, "flood"
    )
    assert rain_dry["result"] == "Not supported"

    quake_hit = evaluate_usgs_response(
        {"features": [{"properties": {"mag": 4.2}}]}, 13.08, 80.27, 250
    )
    assert quake_hit["result"] == "Supported"

    quake_none = evaluate_usgs_response({"features": []}, 13.08, 80.27, 250)
    assert quake_none["result"] == "Not supported"

    mismatch = check_place_consistency(12.9784, 80.2209, 13.35, 80.2209, max_km=15.0)
    assert mismatch is not None and mismatch["result"] == "Flagged"


def test_media_dejavu_archive_matching():
    # Exact match against seeded ARC-2023-MICHAUNG-03 hash
    hit = compare_with_archive("8f87c3e1e0f0f8f8")
    assert hit["dejavu_status"] == "Possible reuse"
    assert hit["dejavu_match_id"] == "ARC-2023-MICHAUNG-03"
    assert hit["dejavu_similarity"] == 1.0

    miss = compare_with_archive("0000000000000000")
    assert miss["dejavu_status"] == "No match found"
    assert len(compute_sha256(b"disasterlens-witness")) == 64


def test_volunteer_queue_and_review(client):
    q = client.get("/volunteer/queue")
    assert q.status_code == 200
    items = q.json()
    assert len(items) >= 1
    cid = items[0]["id"]

    rev = client.post(
        "/volunteer/reviews",
        json={
            "cluster_id": cid,
            "reviewer_name": "Priya (Demo Volunteer)",
            "verdict": "Conflicting",
            "notes": "Verified local ground report contradicts viral post.",
        },
    )
    assert rev.status_code == 201
    detail = client.get(f"/clusters/{cid}").json()
    assert detail["status"] == "Conflicting"
    assert detail["action_signal"] == "Don't Forward"
    assert any(e["event_type"] == "volunteer_review" for e in detail["timeline_events"])


def test_share_cards_en_ta_hi(client):
    cid = client.get("/clusters").json()[0]["id"]
    for lang in ("en", "ta", "hi"):
        res = client.get(f"/cards/{cid}?lang={lang}")
        assert res.status_code == 200
        assert res.headers["content-type"] == "image/png"
        assert res.content.startswith(b"\x89PNG")


def test_demo_scenario_endpoint(client):
    res = client.get("/demo/scenario")
    assert res.status_code == 200
    body = res.json()
    assert body["data_origin"] == "demo"
    assert len(body["steps"]) >= 4
