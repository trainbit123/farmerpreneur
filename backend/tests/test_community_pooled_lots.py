from tests.conftest import login_token


def test_fpo_vs_informal_group_separation_and_pooled_lot_math(client):
    farmer_token = login_token(client, "9876543210")

    # Registered FPO without registration_number MUST fail
    bad_fpo = client.post(
        "/api/v1/community/groups",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "name": "Fake FPO",
            "entity_type": "registered_fpo",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "primary_crops": ["paddy"],
        },
    )
    assert bad_fpo.status_code == 400

    # Informal group succeeds and clearly reports is_legally_registered_fpo = False
    good_group = client.post(
        "/api/v1/community/groups",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "name": "Tenali Pulses Collective",
            "entity_type": "informal_group",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "village": "Tenali",
            "primary_crops": ["tur_pulses"],
        },
    )
    assert good_group.status_code == 201
    group_id = good_group.json()["id"]
    assert good_group.json()["is_legally_registered_fpo"] is False

    # 5 farmers each contribute 2 quintals (200 kg) = 10 quintals (1000 kg)
    contributions = [
        {"farmer_user_id": f"u{i}", "farmer_name": f"Farmer {i}", "quantity_kg": 200.0}
        for i in range(1, 6)
    ]
    lot_res = client.post(
        "/api/v1/community/pooled-lots",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "community_id": group_id,
            "crop_slug": "tur_pulses",
            "quality_grade": "A",
            "target_price_per_kg": 100.0,
            "shared_transport_cost": 3000.0,
            "logistics_expenses": 2000.0,
            "contributions": contributions,
        },
    )
    assert lot_res.status_code == 201
    bd = lot_res.json()["distribution_breakdown"]
    assert bd["total_quantity_kg"] == 1000.0
    assert bd["total_quantity_quintals"] == 10.0
    assert bd["gross_revenue_inr"] == 100000.0
    assert bd["total_expenses_inr"] == 5000.0
    assert bd["net_distributable_inr"] == 95000.0
    assert len(bd["member_payouts"]) == 5
    for p in bd["member_payouts"]:
        assert p["share_percentage"] == 20.0
        assert p["net_payout_inr"] == 19000.0


def test_community_translation_and_websocket(client):
    farmer_token = login_token(client, "9876543210")
    groups = client.get("/api/v1/community/match?state=Andhra%20Pradesh&district=Guntur").json()
    gid = groups[0]["id"]

    tr = client.post(
        "/api/v1/community/translate",
        params={"message": "paddy price tomorrow", "source_language": "en", "target_language": "te"},
    )
    assert tr.status_code == 200
    assert "వరి" in tr.json()["translated_text"]

    with client.websocket_connect(f"/api/v1/community/ws/{gid}") as ws:
        post_res = client.post(
            f"/api/v1/community/groups/{gid}/messages",
            headers={"Authorization": f"Bearer {farmer_token}"},
            json={
                "content": "paddy harvest transport tomorrow",
                "original_language": "en",
                "target_language": "te",
            },
        )
        assert post_res.status_code == 201
        ws_msg = ws.receive_json()
        assert ws_msg["content"] == "paddy harvest transport tomorrow"
        assert "te" in ws_msg["translations_cache"]
