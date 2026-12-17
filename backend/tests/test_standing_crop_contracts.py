from tests.conftest import login_token


def test_standing_crop_net_realization_comparison_and_protection(client):
    # Check seeded standing sugarcane listing (3 acres, 135 tonnes)
    listings = client.get("/api/v1/marketplace/standing-crops?crop=sugarcane").json()
    assert len(listings) == 1
    listing = listings[0]
    assert listing["yield_is_estimate_only"] is True

    # Compare bids:
    # Buyer A (Sahyadri Sugar Mill): ₹3,450/t, Buyer harvests & transports (₹0 farmer cost), 1.5% deduction -> Higher NET!
    # Buyer B (Deccan Contractors): ₹3,650/t, Farmer pays ₹67,500 harvest + ₹47,250 transport, 5% deduction -> Lower NET!
    comp = client.get(f"/api/v1/marketplace/standing-crops/{listing['id']}/compare-contracts")
    assert comp.status_code == 200
    data = comp.json()
    assert len(data["comparisons"]) == 2
    best = data["comparisons"][0]
    second = data["comparisons"][1]

    assert best["offered_price_per_tonne"] == 3450.0
    assert second["offered_price_per_tonne"] == 3650.0
    assert best["estimated_net_farmer_realization"] > second["estimated_net_farmer_realization"]
    assert data["recommended_best_net_bid_id"] == best["bid_id"]
    assert best["buyer_verification_status"] == "verified"
    assert len(second["contract_risks"]) >= 3

    # Farmer Suresh must confirm consultation before accepting contract
    suresh_token = login_token(client, "9876543211")
    blocked = client.post(
        f"/api/v1/marketplace/standing-crops/{listing['id']}/accept-contract",
        headers={"Authorization": f"Bearer {suresh_token}"},
        json={"bid_id": best["bid_id"], "farmer_consulted_confirmed": False},
    )
    assert blocked.status_code == 400

    accepted = client.post(
        f"/api/v1/marketplace/standing-crops/{listing['id']}/accept-contract",
        headers={"Authorization": f"Bearer {suresh_token}"},
        json={"bid_id": best["bid_id"], "farmer_consulted_confirmed": True},
    )
    assert accepted.status_code == 200
    contract_id = accepted.json()["contract_id"]
    assert accepted.json()["status"] == "active"

    # Test dispute mechanism
    disputed = client.post(
        f"/api/v1/marketplace/contracts/{contract_id}/dispute",
        headers={"Authorization": f"Bearer {suresh_token}"},
        json={"action": "dispute", "reason": "Weighbridge slip weight mismatch on Lot 2"},
    )
    assert disputed.status_code == 200
    assert disputed.json()["contract_status"] == "disputed"
