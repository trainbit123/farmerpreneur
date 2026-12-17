import base64
from tests.conftest import login_token


def test_backend_22_language_i18n_bundle(client):
    for code in ("en", "te", "hi", "ta", "kn", "mr"):
        res = client.get(f"/api/v1/sync/i18n/bundle?lang={code}")
        assert res.status_code == 200
        data = res.json()
        assert data["language"] == code
        assert len(data["all_22_languages"]) == 22
        assert "nav_weather" in data["strings"]
        assert "seeds_dept_title" in data["strings"]


def test_farmer_registration_with_aadhaar_masked_and_email(client):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lakshmi Narayana",
            "aadhaar_number": "1234 5678 9012",
            "phone": "9988776655",
            "email": "lakshmi@farm.in",
            "password": "Password@123",
            "preferred_language": "te",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "role": "individual_farmer",
        },
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    assert res.json()["preferred_language"] == "te"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["user"]["email"] == "lakshmi@farm.in"
    assert me["farmer_profile"]["aadhaar_masked"] == "XXXX-XXXX-9012"
    assert "1234 5678" not in str(me)


def test_unified_search_and_static_seeds_department(client):
    depts = client.get("/api/v1/intelligence/static-departments").json()
    assert depts["is_offline_ready"] is True
    assert depts["departments"][0]["id"] == "seeds"
    assert len(depts["departments"][0]["seed_types"]) >= 4

    search_seeds = client.get("/api/v1/intelligence/search?q=seeds").json()
    assert search_seeds["total_hits"] >= 1

    # Regional language search (Telugu for Paddy: వరి)
    search_te = client.get("/api/v1/intelligence/search?q=వరి&lang=te").json()
    assert search_te["total_hits"] >= 1


def test_crop_doctor_photo_chatbot_and_govt_doctor_response(client):
    farmer_token = login_token(client, "9876543210")
    doctor_token = login_token(client, "9876543216")

    fake_img = base64.b64encode(b"FAKE_JPEG_LEAF_PHOTO_BYTES").decode("ascii")
    consult = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "Diamond brown spots and yellowing leaves",
            "language": "te",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "photo_base64": f"data:image/jpeg;base64,{fake_img}",
            "photo_filename": "leaf.jpg",
        },
    )
    assert consult.status_code == 200
    cdata = consult.json()
    assert cdata["routed_to_state_govt"] is True
    assert cdata["routed_to_central_govt"] is True
    assert cdata["photo_url"].startswith("/uploads/")

    # State Govt Doctor responds
    resp_state = client.post(
        f"/api/v1/intelligence/crop-doctor/consultations/{cdata['id']}/respond",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "doctor_tier": "state_govt",
            "diagnosis_and_advice": "Apply Azadirachtin 1500 ppm first; drain standing water.",
            "prescribed_pesticides": ["Azadirachtin 1500 ppm"],
        },
    )
    assert resp_state.status_code == 200
    assert "Azadirachtin" in resp_state.json()["state_doctor_response"]

    # Central Govt Doctor responds
    resp_central = client.post(
        f"/api/v1/intelligence/crop-doctor/consultations/{cdata['id']}/respond",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "doctor_tier": "central_govt",
            "diagnosis_and_advice": "ICAR-IIRR confirmed: avoid excess Urea top-dressing.",
            "prescribed_pesticides": ["Tricyclazole 75% WP (CIBRC Label Verified)"],
        },
    )
    assert resp_central.status_code == 200
    assert "ICAR-IIRR" in resp_central.json()["central_doctor_response"]


def test_communities_focus_providers_distance_and_razorpay(client):
    weather_groups = client.get("/api/v1/community/match?community_focus=weather_zone").json()
    assert len(weather_groups) >= 1
    assert weather_groups[0]["community_focus"] == "weather_zone"

    providers = client.get("/api/v1/intelligence/providers/status").json()
    assert providers["weather"]["provider"] == "Open-Meteo"
    assert providers["payments"]["provider"] == "Razorpay"

    dist = client.get("/api/v1/intelligence/distance?origin=Guntur&destination=Hyderabad").json()
    assert dist["estimated_road_km"] > 200

    consumer_token = login_token(client, "9876543215")
    rzp = client.post(
        "/api/v1/marketplace/payments/razorpay-order",
        headers={"Authorization": f"Bearer {consumer_token}"},
        json={"amount_inr": 670.0},
    )
    assert rzp.status_code == 200
    assert rzp.json()["currency"] == "INR"


def test_telugu_prompt_portals_invite_bot_consumer_feed_and_admin_monitor(client):
    farmer_token = login_token(client, "9876543210")
    suresh_token = login_token(client, "9876543211")
    doctor_token = login_token(client, "9876543216")
    admin_token = login_token(client, "9000000001")

    # 1. Farmer creates community & shares invite link; second farmer joins by code; in-chat helper bot responds
    created = client.post(
        "/api/v1/community/groups",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "name": "Guntur Paddy Experience Circle",
            "entity_type": "informal_group",
            "community_focus": "farm_and_field",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "primary_crops": ["paddy"],
        },
    )
    assert created.status_code == 201
    invite_code = created.json()["invite_code"]
    gid = created.json()["id"]
    assert invite_code.startswith("FP-")

    joined = client.post(
        f"/api/v1/community/join-by-code/{invite_code}",
        headers={"Authorization": f"Bearer {suresh_token}"},
    )
    assert joined.status_code == 200
    assert joined.json()["community_id"] == gid

    bot = client.post(
        f"/api/v1/community/groups/{gid}/ask-bot",
        headers={"Authorization": f"Bearer {suresh_token}"},
        params={"question": "What is the latest paddy price?", "language": "te"},
    )
    assert bot.status_code == 201
    assert "Community Helper Bot" in bot.json()["bot_reply"]

    # 2. Govt Doctor sends solution + pesticides + fertilizers + upcoming weather-based seeds
    cases = client.get("/api/v1/intelligence/crop-doctor/consultations").json()
    cid = cases[0]["id"]
    solved = client.post(
        f"/api/v1/intelligence/crop-doctor/consultations/{cid}/respond",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "doctor_tier": "state_govt",
            "diagnosis_and_advice": "Drain excess water and apply foliar Potash.",
            "prescribed_pesticides": ["Azadirachtin 1500 ppm"],
            "recommended_fertilizers": ["MOP 20 kg/acre"],
            "weather_based_seeds": ["MTU-1010 short duration for upcoming monsoon break"],
        },
    )
    assert solved.status_code == 200
    assert "MOP 20 kg/acre" in solved.json()["recommended_fertilizers"]
    assert "MTU-1010" in solved.json()["weather_based_seeds"][0]

    # 3. Consumer feed exposes seller_name, today's price & previous mandi price
    feed = client.get("/api/v1/marketplace/consumer-feed").json()
    assert len(feed) >= 2
    assert "seller_name" in feed[0]
    assert "todays_price_per_kg" in feed[0]
    assert "previous_mandi_price_per_kg" in feed[0]

    # 4. Platform Administrator live monitor sees farmers, orders, doctor cases & communities
    mon = client.get("/api/v1/admin/live-monitor", headers={"Authorization": f"Bearer {admin_token}"})
    assert mon.status_code == 200
    mdata = mon.json()
    assert len(mdata["farmers"]) >= 2
    assert len(mdata["doctor_cases"]) >= 1
    assert len(mdata["communities"]) >= 4


def test_private_community_invite_only_doctor_blogs_farmer_buy_and_22lang_mic(client):
    ramesh_token = login_token(client, "9876543210")
    suresh_token = login_token(client, "9876543211")
    doctor_token = login_token(client, "9876543216")

    # 1. Private community visibility: Ramesh creates private group -> Suresh CANNOT see or read it until invited
    priv = client.post(
        "/api/v1/community/groups",
        headers={"Authorization": f"Bearer {ramesh_token}"},
        json={
            "name": "Ramesh Secret Canal Group",
            "entity_type": "informal_group",
            "community_focus": "farm_and_field",
            "is_private": True,
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "primary_crops": ["paddy"],
        },
    )
    assert priv.status_code == 201
    gid = priv.json()["id"]
    invite_code = priv.json()["invite_code"]

    suresh_mine_before = client.get("/api/v1/community/my-communities", headers={"Authorization": f"Bearer {suresh_token}"}).json()
    assert all(c["id"] != gid for c in suresh_mine_before)

    suresh_match_before = client.get(
        "/api/v1/community/match?state=Andhra%20Pradesh",
        headers={"Authorization": f"Bearer {suresh_token}"},
    ).json()
    assert all(c["id"] != gid for c in suresh_match_before)

    suresh_read_blocked = client.get(
        f"/api/v1/community/groups/{gid}/messages",
        headers={"Authorization": f"Bearer {suresh_token}"},
    )
    assert suresh_read_blocked.status_code == 403

    # Once Suresh joins with invite_code, he can see & access the group
    joined = client.post(
        f"/api/v1/community/join-by-code/{invite_code}",
        headers={"Authorization": f"Bearer {suresh_token}"},
    )
    assert joined.status_code == 200
    suresh_mine_after = client.get("/api/v1/community/my-communities", headers={"Authorization": f"Bearer {suresh_token}"}).json()
    assert any(c["id"] == gid for c in suresh_mine_after)

    # 2. Doctor Blog + Farmer Request for Additional Info
    blog_res = client.post(
        "/api/v1/intelligence/doctor-blogs",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={
            "title": "Drip Nutrient Timing for Sugarcane",
            "category": "fertilizer_guide",
            "crop_slug": "sugarcane",
            "summary": "Split potash and phosphorus boost brix.",
            "content": "Apply 100% basal phosphorus and split nitrogen/potash across 90 days.",
        },
    )
    assert blog_res.status_code == 201
    blogs = client.get("/api/v1/intelligence/doctor-blogs?q=Sugarcane").json()
    assert any(b["title"] == "Drip Nutrient Timing for Sugarcane" for b in blogs)

    req = client.post(
        "/api/v1/intelligence/info-requests",
        headers={"Authorization": f"Bearer {ramesh_token}"},
        json={"crop_slug": "paddy", "question_topic": "How to treat zinc deficiency after rain?"},
    )
    assert req.status_code == 201
    req_id = req.json()["id"]
    replied = client.post(
        f"/api/v1/intelligence/info-requests/{req_id}/reply",
        headers={"Authorization": f"Bearer {doctor_token}"},
        json={"reply_text": "Spray 0.5% Zinc Sulphate solution on clear sunny morning."},
    )
    assert replied.status_code == 200
    assert replied.json()["status"] == "answered"

    # 3. Farmer can buy produce from another farmer (and cannot buy own listing)
    feed = client.get("/api/v1/marketplace/consumer-feed").json()
    ramesh_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ramesh_token}"}).json()
    ramesh_fp_id = ramesh_me["farmer_profile"]["id"]
    own_listing = next(l for l in feed if l["farmer_id"] == ramesh_fp_id)
    other_listing = next(l for l in feed if l["farmer_id"] != ramesh_fp_id)

    own_buy = client.post(
        "/api/v1/marketplace/orders",
        headers={"Authorization": f"Bearer {ramesh_token}"},
        json={"listing_id": own_listing["id"], "quantity_kg": 10},
    )
    assert own_buy.status_code == 400

    other_buy = client.post(
        "/api/v1/marketplace/orders",
        headers={"Authorization": f"Bearer {ramesh_token}"},
        json={"listing_id": other_listing["id"], "quantity_kg": 10},
    )
    assert other_buy.status_code == 201

    # 4. State-filtered districts & 22-language voice search analyzer
    sd = client.get("/api/v1/intelligence/state-districts?state=Andhra%20Pradesh").json()
    assert "Guntur" in sd["districts"]
    assert "Kolhapur" not in sd["districts"]

    va = client.post(
        "/api/v1/intelligence/voice-analyze",
        json={"spoken_text": "విత్తనాలు మరియు వరి", "language": "te", "context": "search"},
    )
    assert va.status_code == 200
    assert "seeds" in va.json()["normalized_query"]
    assert "paddy" in va.json()["normalized_query"]
    assert va.json()["search_results"]["total_hits"] >= 1


def test_full_portal_batch_translation_endpoint(client):
    res_hi = client.post(
        "/api/v1/sync/i18n/translate-batch",
        json={
            "target_language": "hi",
            "texts": [
                "Farmer Portal",
                "Weather Sector",
                "Seeds Department",
                "Sell Produce",
                "Buy from Farmers",
            ],
        },
    )
    assert res_hi.status_code == 200
    tr = res_hi.json()["translations"]
    assert tr["Farmer Portal"] == "किसान पोर्टल"
    assert tr["Seeds Department"] == "बीज विभाग"
    assert tr["Buy from Farmers"] == "किसानों से खरीदें"

    # Verify all 21 non-English Scheduled Indian Languages load native translations from i18n_packs
    for code in ("te", "ta", "kn", "ml", "mr", "bn", "gu", "pa", "or", "as", "ur", "sa", "ks", "kok", "mni", "ne", "brx", "doi", "sat", "mai"):
        b = client.get(f"/api/v1/sync/i18n/bundle?lang={code}").json()
        assert b["phrases"].get("Farmer", "Farmer") != "Farmer"
        assert b["phrases"].get("Weather", "Weather") != "Weather"


def _png_b64(img) -> str:
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def test_ai_crop_doctor_dynamic_vision_and_irrelevant_rejection(client):
    from PIL import Image, ImageDraw
    import random

    farmer_token = login_token(client, "9876543210")

    # 1. Code / JavaScript screenshot -> MUST be rejected with exact warning
    code_img = Image.new("RGB", (180, 140), (30, 30, 30))
    draw = ImageDraw.Draw(code_img)
    for y in range(12, 125, 10):
        draw.rectangle([14, y, 60 + (y % 40), y + 2], fill=(210, 210, 210))
        draw.rectangle([72, y, 135, y + 2], fill=(120, 190, 240))
    code_res = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "",
            "consultation_channel": "ai_doctor",
            "photo_base64": _png_b64(code_img),
            "photo_filename": "upload_1.png",
        },
    )
    assert code_res.status_code == 200
    assert code_res.json()["rejected"] is True
    assert "The content you have given to me is very wrong" in code_res.json()["error_message"]

    # 2. Non-plant plush/teddy bear style studio image -> MUST be rejected
    toy_img = Image.new("RGB", (180, 140), (250, 248, 245))
    draw_toy = ImageDraw.Draw(toy_img)
    draw_toy.ellipse([50, 35, 130, 115], fill=(180, 125, 85))
    draw_toy.ellipse([42, 24, 70, 52], fill=(165, 110, 72))
    draw_toy.ellipse([110, 24, 138, 52], fill=(165, 110, 72))
    toy_res = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "",
            "consultation_channel": "ai_doctor",
            "photo_base64": _png_b64(toy_img),
            "photo_filename": "teddy_sample.png",
        },
    )
    assert toy_res.status_code == 200
    assert toy_res.json()["rejected"] is True
    assert "The content you have given to me is very wrong" in toy_res.json()["error_message"]

    # Also check teddy pixels WITHOUT teddy filename hint -> pixel classifier still rejects
    toy_res_unnamed = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "",
            "consultation_channel": "ai_doctor",
            "photo_base64": _png_b64(toy_img),
            "photo_filename": "img_999.png",
        },
    )
    assert toy_res_unnamed.status_code == 200
    assert toy_res_unnamed.json()["rejected"] is True

    # 3. Irrelevant text query without photo -> rejected
    bad_text = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "write javascript react component code",
            "consultation_channel": "ai_doctor",
        },
    )
    assert bad_text.status_code == 200
    assert bad_text.json()["rejected"] is True

    # 4. Healthy green leaf -> accepted dynamically as Healthy (not hardcoded Rice Blast)
    rng = random.Random(42)
    healthy_img = Image.new("RGB", (180, 140), (45, 130, 48))
    px_h = healthy_img.load()
    for y in range(140):
        for x in range(180):
            px_h[x, y] = (38 + rng.randint(0, 22), 115 + rng.randint(0, 35), 40 + rng.randint(0, 18))
    healthy_res = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "paddy",
            "symptoms": "",
            "consultation_channel": "ai_doctor",
            "photo_base64": _png_b64(healthy_img),
            "photo_filename": "field_photo.png",
        },
    )
    assert healthy_res.status_code == 200
    hdata = healthy_res.json()
    assert hdata["rejected"] is False
    assert "Healthy" in hdata["ai_diagnosis"]["possible_issue"]

    # 5. Damaged leaf with brown necrotic spots + yellow halo -> accepted & diagnosed dynamically
    dmg_img = healthy_img.copy()
    draw_dmg = ImageDraw.Draw(dmg_img)
    draw_dmg.ellipse([25, 25, 85, 85], fill=(210, 185, 45))
    draw_dmg.ellipse([38, 38, 74, 74], fill=(108, 58, 22))
    draw_dmg.ellipse([95, 55, 155, 115], fill=(215, 190, 48))
    draw_dmg.ellipse([108, 68, 145, 105], fill=(112, 62, 24))
    dmg_res = client.post(
        "/api/v1/intelligence/crop-doctor/consult",
        headers={"Authorization": f"Bearer {farmer_token}"},
        json={
            "crop_slug": "tomato",
            "symptoms": "",
            "consultation_channel": "ai_doctor",
            "photo_base64": _png_b64(dmg_img),
            "photo_filename": "crop_photo.png",
        },
    )
    assert dmg_res.status_code == 200
    ddata = dmg_res.json()
    assert ddata["rejected"] is False
    assert ddata["ai_diagnosis"]["vision_analysis"]["metrics"]["brown_necrosis_pct"] > 5.0
    assert any("Measured image foliage signals" in s for s in ddata["ai_diagnosis"]["visual_symptoms"])
