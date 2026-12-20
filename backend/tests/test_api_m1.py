def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["app"] == "DisasterLens AI"


def test_seeded_clusters_and_echo_count(client):
    res = client.get("/clusters")
    assert res.status_code == 200
    clusters = res.json()
    assert len(clusters) >= 12
    # Check the dam-collapse echo rumor collapses ~40 copies and never reaches Act Now
    dam = next(c for c in clusters if "Chembarambakkam" in c["title"])
    assert dam["total_reports"] == 40
    assert dam["echo_copies"] == 39
    assert dam["action_signal"] == "Don't Forward"
    assert dam["data_origin"] == "demo"


def test_dashboard_stats(client):
    res = client.get("/dashboard/stats")
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_clusters"] >= 12
    assert stats["total_reports"] >= 50
    assert stats["echo_copies_collapsed"] >= 39
    assert set(stats["by_status"].keys()) == {
        "Corroborated",
        "Unverified",
        "Conflicting",
        "Outdated",
    }
    assert set(stats["by_action_signal"].keys()) == {
        "Act Now",
        "Verify First",
        "Don't Forward",
    }


def test_cluster_detail_and_timeline(client):
    clusters = client.get("/clusters").json()
    cid = clusters[0]["id"]
    detail_res = client.get(f"/clusters/{cid}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert "reports" in detail
    assert "claim_atoms" in detail
    assert "evidence_checks" in detail
    assert "timeline_events" in detail
    assert len(detail["claim_atoms"]) >= 1

    atom_id = detail["claim_atoms"][0]["id"]
    tl_res = client.get(f"/claims/{atom_id}/timeline")
    assert tl_res.status_code == 200


def test_create_live_report(client):
    payload = {
        "text": "Standing water near Tidel Park signal in Adyar, traffic moving slowly.",
        "source_domain": "live-citizen.example",
        "account_handle": "@test_witness",
        "claimed_location": "Tidel Park, Chennai",
        "lat": 12.9896,
        "lon": 80.2485,
        "witness_stamped": True,
    }
    res = client.post("/reports", json=payload)
    assert res.status_code == 201
    report = res.json()
    assert report["data_origin"] == "live"
    assert report["language"] == "en"
    assert report["witness_stamped"] is True
    assert report["cluster_id"] is not None
