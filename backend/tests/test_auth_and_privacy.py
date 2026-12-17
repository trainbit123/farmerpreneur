from tests.conftest import login_token


def test_public_browsing_requires_no_aadhaar_or_login(client):
    crops = client.get("/api/v1/intelligence/crops")
    assert crops.status_code == 200
    assert len(crops.json()) >= 10

    schemes = client.get("/api/v1/business/schemes?state=Andhra%20Pradesh&farmer_category=small")
    assert schemes.status_code == 200
    assert len(schemes.json()["schemes"]) >= 5


def test_farmer_financial_privacy_blocks_other_farmer(client):
    # Ramesh (9876543210) vs Suresh (9876543211)
    ramesh_token = login_token(client, "9876543210")
    suresh_token = login_token(client, "9876543211")

    me_ramesh = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ramesh_token}"}).json()
    ramesh_fp_id = me_ramesh["farmer_profile"]["id"]

    # Ramesh can read his own profit & expenses
    own_profit = client.get(
        f"/api/v1/business/profit/{ramesh_fp_id}",
        headers={"Authorization": f"Bearer {ramesh_token}"},
    )
    assert own_profit.status_code == 200

    # Suresh MUST be forbidden from reading Ramesh's profit or expenses
    suresh_spy_profit = client.get(
        f"/api/v1/business/profit/{ramesh_fp_id}",
        headers={"Authorization": f"Bearer {suresh_token}"},
    )
    assert suresh_spy_profit.status_code == 403

    suresh_spy_exp = client.get(
        f"/api/v1/business/expenses/{ramesh_fp_id}",
        headers={"Authorization": f"Bearer {suresh_token}"},
    )
    assert suresh_spy_exp.status_code == 403


def test_admin_endpoints_reject_non_admin_roles(client):
    farmer_token = login_token(client, "9876543210")
    admin_token = login_token(client, "9000000001")

    res_denied = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {farmer_token}"})
    assert res_denied.status_code == 403

    res_ok = client.get("/api/v1/admin/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert res_ok.status_code == 200
    assert res_ok.json()["counts"]["farmers"] >= 2
