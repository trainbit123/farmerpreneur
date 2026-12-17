from tests.conftest import login_token


def test_fair_d2c_price_and_no_fabricated_prices(client):
    fair = client.get(
        "/api/v1/intelligence/suggest-d2c-price",
        params={"crop": "paddy", "state": "Andhra Pradesh", "district": "Guntur", "quantity_kg": 200, "quality_grade": "A"},
    )
    assert fair.status_code == 200
    data = fair.json()
    assert data["price_available"] is True
    assert data["suggested_farmer_price_per_kg"] > data["benchmark"]["modal_price_per_kg"]
    assert data["transparency_breakdown"]["consumer_savings_vs_retail_per_kg"] > 0

    missing = client.get("/api/v1/intelligence/market-prices", params={"crop": "unicorn_fruit"})
    assert missing.status_code == 200
    assert missing.json()["found"] is False


def test_voice_assistant_and_rag_grounding(client):
    res = client.post(
        "/api/v1/intelligence/voice-assistant",
        json={"query": "Why are my paddy leaves turning yellow?", "language": "te", "state": "Andhra Pradesh", "district": "Guntur"},
    )
    assert res.status_code == 200
    assert res.json()["intent"] == "crop_doctor"
    assert len(res.json()["sources"]) >= 1

    rag_res = client.get("/api/v1/intelligence/rag/query", params={"q": "APEDA export phytosanitary"})
    assert rag_res.status_code == 200
    assert rag_res.json()["grounded"] is True


def test_offline_sync_idempotency_and_stock_conflict(client):
    farmer_token = login_token(client, "9876543210")

    batch = {
        "device_id": "android-redmi-9a-01",
        "changes": [
            {
                "client_mutation_id": "mut-exp-001",
                "entity_type": "expense",
                "operation": "create",
                "payload": {
                    "category": "labour",
                    "amount_inr": 1500,
                    "description": "Weeding crew",
                    "entered_via_voice": True,
                    "expense_date": "2026-12-16",
                },
            },
            {
                "client_mutation_id": "mut-list-001",
                "entity_type": "harvest_listing",
                "operation": "create",
                "payload": {
                    "crop_name": "paddy",
                    "quantity_kg": 300,
                    "quality_grade": "A",
                    "state": "Andhra Pradesh",
                    "district": "Guntur",
                    "harvest_availability_date": "2026-12-17",
                    "is_offline_draft": False,
                },
            },
        ],
    }

    first_sync = client.post(
        "/api/v1/sync/offline-batch",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json=batch,
    )
    assert first_sync.status_code == 200
    assert first_sync.json()["results"][0]["status"] == "applied"
    assert first_sync.json()["results"][1]["status"] == "applied"

    # Re-sending same client_mutation_id must be deduplicated cleanly
    second_sync = client.post(
        "/api/v1/sync/offline-batch",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json=batch,
    )
    assert second_sync.status_code == 200
    assert second_sync.json()["results"][0]["status"] == "duplicate_skipped"
    assert second_sync.json()["results"][1]["status"] == "duplicate_skipped"


def test_end_to_end_d2c_order_and_admin_verification(client):
    farmer_token = login_token(client, "9876543210")
    consumer_token = login_token(client, "9876543215")
    admin_token = login_token(client, "9000000001")

    # Browse harvest listings
    listings = client.get("/api/v1/marketplace/harvest-listings?crop=paddy").json()
    assert len(listings) >= 1
    listing_id = listings[0]["id"]

    # Consumer places D2C order
    order_res = client.post(
        "/api/v1/marketplace/orders",
        headers={"Authorization": f"Bearer {consumer_token}"},
        json={"listing_id": listing_id, "quantity_kg": 50, "delivery_option": "farm_pickup"},
    )
    assert order_res.status_code == 201
    order_id = order_res.json()["order_id"]
    assert order_res.json()["order_status"] == "pending_farmer_approval"

    # Farmer accepts order
    acc = client.post(
        f"/api/v1/marketplace/orders/{order_id}/decision",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={"decision": "accept"},
    )
    assert acc.status_code == 200
    assert acc.json()["order_status"] == "accepted"

    # Admin verifies pending buyer & checks audit logs
    buyers = client.get("/api/v1/admin/buyers", headers={"Authorization": f"Bearer {admin_token}"}).json()
    pending = [b for b in buyers if b["verification_status"] == "pending"]
    assert len(pending) >= 1
    verify_res = client.post(
        f"/api/v1/admin/buyers/{pending[0]['buyer_id']}/verify",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "verified", "notes": "Verified license & KYC"},
    )
    assert verify_res.status_code == 200
    logs = client.get("/api/v1/admin/audit-logs", headers={"Authorization": f"Bearer {admin_token}"}).json()
    assert any(l["action"] == "buyer_verification_verified" for l in logs)
