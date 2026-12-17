import json
from datetime import date, timedelta
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.orm import (
    AgriculturalKnowledge,
    Buyer,
    BuyerVerification,
    CommunityMember,
    CommunityMessage,
    Crop,
    CropDoctorConsultation,
    DoctorBlog,
    Expense,
    Farm,
    FarmerCommunity,
    FarmerInfoRequest,
    FarmerProfile,
    FarmField,
    GovernmentScheme,
    MarketPrice,
    PestDiseaseRecord,
    PesticideReference,
    ProcurementBid,
    ProductListing,
    StandingCropListing,
    User,
    WeatherRecord,
)
from app.services.market_rag_service import rag_index


def seed_database(db: Session) -> None:
    """Populate initial knowledge base and clearly-labeled sample demo accounts idempotently."""
    if db.query(Crop).count() == 0:
        _load_knowledge_packs(db)

    if db.query(User).count() == 0 and settings.enable_demo_seed:
        _seed_demo_ecosystem(db)

    db.commit()
    rag_index.build_index(db)


def _load_knowledge_packs(db: Session) -> None:
    kb_dir = Path(settings.knowledge_base_dir)

    # 1. Crops & RAG agricultural knowledge
    crops_path = kb_dir / "crops_catalog.json"
    if crops_path.exists():
        crops_data = json.loads(crops_path.read_text(encoding="utf-8"))
        verified_dt = date.fromisoformat(crops_data.get("last_verified", "2026-10-01"))
        for c in crops_data.get("crops", []):
            crop = Crop(
                slug=c["slug"],
                common_name=c["common_name"],
                category=c["category"],
                local_names=c.get("local_names", {}),
                suitable_soils=c.get("suitable_soils", []),
                seasons=c.get("seasons", []),
                requires_standing_crop_contract=c.get("requires_standing_crop_contract", False),
                cultivation_guide=c,
                region_specific_attributes={"states_major": c.get("states_major", [])},
            )
            db.add(crop)

            db.add(
                AgriculturalKnowledge(
                    category="crop_science",
                    title=f"{c['common_name']} Cultivation & Post-Harvest Guide",
                    content=(
                        f"Soils: {', '.join(c.get('suitable_soils', []))}. "
                        f"Varieties: {', '.join(c.get('seed_varieties', []))}. "
                        f"Sowing: {c.get('sowing_methods', '')} "
                        f"Harvest: {c.get('harvesting_techniques', '')} "
                        f"Storage: {c.get('post_harvest_storage', '')}"
                    ),
                    source_institution=crops_data.get("source", "ICAR / KVK Reference"),
                    state_applicability="ALL",
                    language_code="en",
                    verification_date=verified_dt,
                    is_official=True,
                )
            )

    # 2. Pests & Registered Pesticides
    pests_path = kb_dir / "pests_and_pesticides.json"
    if pests_path.exists():
        p_data = json.loads(pests_path.read_text(encoding="utf-8"))
        for d in p_data.get("diseases_and_pests", []):
            db.add(
                PestDiseaseRecord(
                    crop_slug=d["crop_slug"],
                    name=d["name"],
                    record_type=d["record_type"],
                    visual_symptoms=d.get("visual_symptoms", []),
                    causes=d["causes"],
                    prevention_measures=d.get("prevention_measures", []),
                    immediate_safe_actions=d.get("immediate_safe_actions", []),
                    ipm_recommendations=d.get("ipm_recommendations", []),
                    expert_escalation_required=d.get("expert_escalation_required", False),
                    source_reference=d.get("source_reference", "ICAR IPM"),
                    verification_date=date.fromisoformat(d.get("verification_date", "2026-10-01")),
                )
            )
        for p in p_data.get("pesticide_reference", []):
            db.add(
                PesticideReference(
                    product_name=p["product_name"],
                    active_ingredient=p["active_ingredient"],
                    approved_crop=p["approved_crop"],
                    target_pest_or_disease=p["target_pest_or_disease"],
                    registered_use=p["registered_use"],
                    label_application_instructions=p["label_application_instructions"],
                    toxicity_class=p["toxicity_class"],
                    safety_precautions=p["safety_precautions"],
                    protective_equipment=p["protective_equipment"],
                    pre_harvest_interval_days=p.get("pre_harvest_interval_days"),
                    re_entry_interval_hours=p.get("re_entry_interval_hours"),
                    storage_disposal_instructions=p["storage_disposal_instructions"],
                    pollinator_warning=p.get("pollinator_warning"),
                    regulatory_status=p["regulatory_status"],
                    reference_source=p["reference_source"],
                    last_verified_date=date.fromisoformat(p.get("last_verified_date", "2026-10-01")),
                )
            )

    # 3. Government Schemes
    schemes_path = kb_dir / "government_schemes.json"
    if schemes_path.exists():
        s_data = json.loads(schemes_path.read_text(encoding="utf-8"))
        for s in s_data.get("schemes", []):
            db.add(
                GovernmentScheme(
                    scheme_code=s["scheme_code"],
                    scheme_name=s["scheme_name"],
                    responsible_department=s["responsible_department"],
                    state_applicability=s.get("state_applicability", "ALL"),
                    eligible_categories=s.get("eligible_categories", []),
                    eligibility_rules=s.get("eligibility_rules", {}),
                    benefits_summary=s["benefits_summary"],
                    required_documents=s.get("required_documents", []),
                    application_procedure=s["application_procedure"],
                    official_application_link=s["official_application_link"],
                    important_dates=s.get("important_dates"),
                    last_verified_date=date.fromisoformat(s.get("last_verified_date", "2026-10-01")),
                )
            )
            db.add(
                AgriculturalKnowledge(
                    category="government_schemes",
                    title=s["scheme_name"],
                    content=f"{s['benefits_summary']} Procedure: {s['application_procedure']}",
                    source_institution=s["responsible_department"],
                    source_url=s["official_application_link"],
                    state_applicability=s.get("state_applicability", "ALL"),
                    language_code="en",
                    verification_date=date.fromisoformat(s.get("last_verified_date", "2026-10-01")),
                    is_official=True,
                )
            )

    # 4. Sample Market Prices
    mp_path = kb_dir / "market_reference_prices.json"
    if mp_path.exists():
        mp_data = json.loads(mp_path.read_text(encoding="utf-8"))
        for m in mp_data.get("market_prices", []):
            db.add(
                MarketPrice(
                    commodity=m["commodity"],
                    variety=m.get("variety"),
                    state=m["state"],
                    district=m["district"],
                    market_name=m["market_name"],
                    price_date=date.fromisoformat(m["price_date"]),
                    min_price_per_quintal=m["min_price_per_quintal"],
                    max_price_per_quintal=m["max_price_per_quintal"],
                    modal_price_per_quintal=m["modal_price_per_quintal"],
                    retail_reference_per_kg=m.get("retail_reference_per_kg"),
                    source_name=m["source_name"],
                    is_sample_data=m.get("is_sample_data", True),
                )
            )

    # 5. Export & FPO Guides in RAG
    exp_path = kb_dir / "export_fpo_guides.json"
    if exp_path.exists():
        exp_data = json.loads(exp_path.read_text(encoding="utf-8"))
        for step in exp_data.get("export_readiness_checklist", []):
            db.add(
                AgriculturalKnowledge(
                    category="export_guidance",
                    title=f"{step['institution']}: {step['requirement']}",
                    content=step["details"],
                    source_institution=step["institution"],
                    state_applicability="ALL",
                    language_code="en",
                    verification_date=date(2026, 10, 1),
                    is_official=True,
                )
            )

    # 6. Cached/Baseline Weather Records
    today = date.today()
    weather_samples = [
        ("Andhra Pradesh", "Guntur", today, 22.0, 31.0, 74.0, 65.0, 18.0, 14.0, None),
        ("Andhra Pradesh", "Guntur", today + timedelta(days=1), 21.5, 29.5, 82.0, 75.0, 24.0, 20.0, "Rain & Wind Advisory"),
        ("Maharashtra", "Kolhapur", today, 19.0, 30.0, 58.0, 15.0, 0.0, 10.0, None),
        ("Telangana", "Nizamabad", today, 20.0, 32.5, 52.0, 10.0, 0.0, 12.0, None),
    ]
    for st, dist, dt, tmin, tmax, hum, rprob, rmm, wind, alert in weather_samples:
        db.add(
            WeatherRecord(
                state=st,
                district=dist,
                forecast_date=dt,
                temperature_min_c=tmin,
                temperature_max_c=tmax,
                humidity_pct=hum,
                rain_probability_pct=rprob,
                rainfall_mm=rmm,
                wind_speed_kmph=wind,
                extreme_alert=alert,
                source_name="IMD Sample Reference Cache",
                is_cached_data=True,
            )
        )


def _seed_demo_ecosystem(db: Session) -> None:
    pwd = hash_password("Farpreneur@123")

    admin = User(phone="9000000001", email="admin@farpreneur.in", full_name="Platform Admin (Demo)", password_hash=pwd, role="platform_admin", is_verified=True)
    farmer_u = User(phone="9876543210", email="ramesh.reddy@farpreneur.in", full_name="Ramesh Reddy (Demo Farmer)", password_hash=pwd, role="individual_farmer", preferred_language="te", is_verified=True)
    cane_farmer_u = User(phone="9876543211", email="suresh.patil@farpreneur.in", full_name="Suresh Patil (Demo Sugarcane Farmer)", password_hash=pwd, role="farmer_group_admin", preferred_language="mr", is_verified=True)
    fpo_admin_u = User(phone="9876543212", email="kavitha.fpo@farpreneur.in", full_name="Kavitha Devi (Demo FPO Director)", password_hash=pwd, role="fpo_admin", preferred_language="te", is_verified=True)
    mill_u = User(phone="9876543213", email="mill@sahyadricoop.in", full_name="Sahyadri Cooperative Sugar Mill (Demo)", password_hash=pwd, role="sugar_mill_buyer", preferred_language="mr", is_verified=True)
    contractor_u = User(phone="9876543214", email="deccan@canetraders.in", full_name="Deccan Cane Traders (Demo)", password_hash=pwd, role="agricultural_processor", preferred_language="mr", is_verified=False)
    consumer_u = User(phone="9876543215", email="ananya@consumer.in", full_name="Ananya Sharma (Demo Consumer)", password_hash=pwd, role="consumer", preferred_language="hi", is_verified=True)
    expert_u = User(phone="9876543216", email="dr.venkat@kvk.gov.in", full_name="Dr. Venkat Rao (State/Central Govt Agri Doctor)", password_hash=pwd, role="agricultural_expert", preferred_language="te", is_verified=True)

    db.add_all([admin, farmer_u, cane_farmer_u, fpo_admin_u, mill_u, contractor_u, consumer_u, expert_u])
    db.flush()

    fp_ramesh = FarmerProfile(
        user_id=farmer_u.id,
        state="Andhra Pradesh",
        district="Guntur",
        mandal_taluk="Tenali",
        village="Angalakuduru",
        farmer_category="small",
        cultivation_status="owner",
        farm_equipment=["Sprayer", "Power Weeder"],
    )
    fp_suresh = FarmerProfile(
        user_id=cane_farmer_u.id,
        state="Maharashtra",
        district="Kolhapur",
        mandal_taluk="Karvir",
        village="Shiroli",
        farmer_category="medium",
        cultivation_status="owner",
        farm_equipment=["Drip Unit", "Tractor"],
    )
    db.add_all([fp_ramesh, fp_suresh])
    db.flush()

    farm1 = Farm(farmer_id=fp_ramesh.id, farm_name="Krishna Canal Farm", total_area_acres=3.5, primary_soil_type="alluvial", irrigation_facilities=["canal", "borewell"])
    db.add(farm1)
    db.flush()
    field1 = FarmField(farm_id=farm1.id, field_name="East Plot", area_acres=2.0, soil_type="alluvial", irrigation_source="canal")
    db.add(field1)

    db.add(Expense(farmer_id=fp_ramesh.id, category="seed", amount_inr=3200.0, description="BPT-5204 certified seed", expense_date=date.today() - timedelta(days=45)))
    db.add(Expense(farmer_id=fp_ramesh.id, category="fertilizer", amount_inr=4800.0, description="Basal NPK + Zinc", expense_date=date.today() - timedelta(days=30)))

    # Buyers
    mill_b = Buyer(user_id=mill_u.id, buyer_type="sugar_mill", business_name="Sahyadri Cooperative Sugar Mill", state="Maharashtra", district="Kolhapur", gst_or_license_ref="MH-MILL-2026-01")
    contr_b = Buyer(user_id=contractor_u.id, buyer_type="verified_contractor", business_name="Deccan Cane Contractors", state="Maharashtra", district="Kolhapur")
    cons_b = Buyer(user_id=consumer_u.id, buyer_type="individual_consumer", business_name="Ananya Household", state="Telangana", district="Hyderabad")
    db.add_all([mill_b, contr_b, cons_b])
    db.flush()

    db.add(BuyerVerification(buyer_id=mill_b.id, verification_status="verified", verified_by_admin_id=admin.id, verification_notes="Verified Sugar Commissionerate license"))
    db.add(BuyerVerification(buyer_id=contr_b.id, verification_status="pending", verification_notes="Awaiting document review"))

    # Sample Harvest Listings (Paddy & Tomato D2C so consumers see multiple farmers selling)
    db.add_all(
        [
            ProductListing(
                farmer_id=fp_ramesh.id,
                crop_name="paddy",
                quantity_kg=1200.0,
                available_quantity_kg=1200.0,
                quality_grade="A",
                asking_price_per_kg=33.5,
                ai_suggested_price_per_kg=33.43,
                price_benchmark_metadata={
                    "transparency_breakdown": {
                        "traditional_mandi_estimated_net_per_kg": 24.1,
                        "farmer_extra_realization_per_kg": 9.33,
                        "consumer_savings_vs_retail_per_kg": 15.32,
                    }
                },
                state="Andhra Pradesh",
                district="Guntur",
                village="Angalakuduru",
                harvest_availability_date=date.today(),
                status="active",
            ),
            ProductListing(
                farmer_id=fp_suresh.id,
                crop_name="tomato",
                quantity_kg=600.0,
                available_quantity_kg=600.0,
                quality_grade="A+",
                asking_price_per_kg=29.0,
                ai_suggested_price_per_kg=28.5,
                price_benchmark_metadata={
                    "transparency_breakdown": {
                        "traditional_mandi_estimated_net_per_kg": 21.16,
                        "farmer_extra_realization_per_kg": 7.84,
                        "consumer_savings_vs_retail_per_kg": 9.0,
                    }
                },
                state="Maharashtra",
                district="Kolhapur",
                village="Shiroli",
                harvest_availability_date=date.today(),
                status="active",
            ),
        ]
    )

    # Sample Standing Sugarcane Listing + 2 Competing Bids (Demonstrating Net Realization vs Headline Price)
    standing = StandingCropListing(
        farmer_id=fp_suresh.id,
        crop_name="sugarcane",
        crop_variety="Co-86032",
        state="Maharashtra",
        district="Kolhapur",
        village="Shiroli",
        cultivated_acreage=3.0,
        planting_date=date.today() - timedelta(days=300),
        growth_stage="ripening",
        expected_harvest_date=date.today() + timedelta(days=25),
        estimated_yield_tonnes=135.0,
        yield_is_estimate_only=True,
        irrigation_info="Drip fertigation",
        crop_condition="Healthy high-sucrose standing cane",
        expected_price_per_tonne=3500.0,
        harvesting_requirements="Requires gang harvesting + mill transport",
        status="under_negotiation",
    )
    db.add(standing)
    db.flush()

    # Buyer A: Lower headline price ₹3,450/t, BUT Buyer handles harvesting AND transport
    db.add(
        ProcurementBid(
            standing_listing_id=standing.id,
            buyer_id=mill_b.id,
            offered_price_per_tonne=3450.0,
            harvesting_responsibility="buyer",
            estimated_harvesting_cost_farmer=0.0,
            transportation_responsibility="buyer",
            estimated_transport_cost_farmer=0.0,
            weighing_conditions="Digital mill-gate weighbridge with farmer slip SMS",
            quality_deduction_terms="Standard 1.5% binding material deduction",
            estimated_quality_deduction_pct=1.5,
            payment_terms="Direct bank RTGS within 14 days of cane weighment (FRP compliant)",
            payment_timeline_days=14,
            cancellation_conditions="15-day prior written notice with mutually agreed cutting reschedule",
            status="submitted",
        )
    )
    # Buyer B: Higher headline price ₹3,650/t, BUT farmer pays harvesting & transport!
    db.add(
        ProcurementBid(
            standing_listing_id=standing.id,
            buyer_id=contr_b.id,
            offered_price_per_tonne=3650.0,
            harvesting_responsibility="farmer",
            estimated_harvesting_cost_farmer=67500.0,
            transportation_responsibility="farmer",
            estimated_transport_cost_farmer=47250.0,
            weighing_conditions="Private yard weighbridge",
            quality_deduction_terms="Up to 5% trash & moisture deduction",
            estimated_quality_deduction_pct=5.0,
            payment_terms="30 days post-delivery",
            payment_timeline_days=30,
            cancellation_conditions="Buyer may defer cutting by 20 days without penalty",
            status="submitted",
        )
    )

    # Communities grouped around farms/fields, weather zones, government schemes, and FPOs
    # Note: starter directory templates are public (is_private=False), while all farmer-created groups default to is_private=True (invite-only)
    g1 = FarmerCommunity(
        name="Angalakuduru Paddy Farms & Canal Field Group",
        entity_type="informal_group",
        community_focus="farm_and_field",
        invite_code="FP-ANG-1001",
        is_private=False,
        registration_number=None,
        is_legally_registered_fpo=False,
        state="Andhra Pradesh",
        district="Guntur",
        mandal_taluk="Tenali",
        village="Angalakuduru",
        primary_crops=["paddy", "tur_pulses"],
        admin_user_id=farmer_u.id,
    )
    g_weather = FarmerCommunity(
        name="Coastal AP Monsoon & Cyclone Weather Alert Circle",
        entity_type="informal_group",
        community_focus="weather_zone",
        invite_code="FP-WEA-2002",
        is_private=False,
        registration_number=None,
        is_legally_registered_fpo=False,
        state="Andhra Pradesh",
        district="Guntur",
        mandal_taluk="Tenali",
        village="Angalakuduru",
        primary_crops=["paddy", "cotton", "tomato"],
        admin_user_id=farmer_u.id,
    )
    g_schemes = FarmerCommunity(
        name="PM-KISAN, Rythu Bharosa & KCC Help Community",
        entity_type="informal_group",
        community_focus="government_schemes",
        invite_code="FP-SCH-3003",
        is_private=False,
        registration_number=None,
        is_legally_registered_fpo=False,
        state="Andhra Pradesh",
        district="Guntur",
        mandal_taluk="Tenali",
        village="Tenali",
        primary_crops=["paddy", "millets_ragi_bajra"],
        admin_user_id=farmer_u.id,
    )
    fpo1 = FarmerCommunity(
        name="Nizamabad Haritha Farmers Producer Company Ltd.",
        entity_type="registered_fpo",
        community_focus="crop_fpo",
        invite_code="FP-NZB-4004",
        is_private=False,
        registration_number="U01100TG2024PTC182901",
        is_legally_registered_fpo=True,
        state="Telangana",
        district="Nizamabad",
        mandal_taluk="Bodhan",
        village="Saloora",
        primary_crops=["tur_pulses", "turmeric", "maize"],
        admin_user_id=fpo_admin_u.id,
    )
    db.add_all([g1, g_weather, g_schemes, fpo1])
    db.flush()
    db.add(CommunityMember(community_id=g1.id, user_id=farmer_u.id, member_role="admin", is_verified=True))
    db.add(CommunityMember(community_id=g_weather.id, user_id=farmer_u.id, member_role="admin", is_verified=True))
    db.add(CommunityMember(community_id=g_schemes.id, user_id=farmer_u.id, member_role="admin", is_verified=True))
    db.add(CommunityMember(community_id=fpo1.id, user_id=fpo_admin_u.id, member_role="admin", is_verified=True))

    db.add_all(
        [
            CommunityMessage(
                community_id=g1.id,
                sender_user_id=farmer_u.id,
                message_type="text",
                original_language="en",
                content="Last Kharif I grew BPT-5204 paddy with Zinc Sulphate 25 kg/ha + Trichoderma seed treatment — got 26 quintals/acre without blast.",
            ),
            CommunityMessage(
                community_id=g1.id,
                sender_user_id=cane_farmer_u.id,
                message_type="text",
                original_language="en",
                content="We avoided spraying during rain and used Neem Azadirachtin 1500 ppm first for sucking pests. Worked very well!",
            ),
        ]
    )

    # Sample Crop Doctor Consultation (AI + Govt Doctor Solution with Fertilizers & Weather-based Seeds)
    db.add(
        CropDoctorConsultation(
            farmer_user_id=farmer_u.id,
            farmer_name=farmer_u.full_name,
            state="Andhra Pradesh",
            district="Guntur",
            crop_slug="paddy",
            symptoms="Diamond-shaped brown spots on paddy leaves with yellowing margins",
            language="te",
            consultation_channel="both",
            photo_url="/static/images/disease_leaf_blast.jpg",
            ai_diagnosis={
                "possible_issue": "Rice Blast (Magnaporthe oryzae)",
                "ai_provider": "Crop AI Assistant",
                "immediate_safe_actions": [
                    "Avoid excess Urea top-dressing",
                    "Do not spray during rain or high wind",
                ],
            },
            routed_to_state_govt=True,
            routed_to_central_govt=True,
            state_doctor_response="AP State Agriculture Dept (Tenali AO): Confirmed Rice Blast. Apply Tricyclazole 75% WP strictly per bottle label after rain stops. Wear gloves and mask.",
            central_doctor_response="ICAR-IIRR Central Advisory: Drain stagnant water briefly and maintain balanced Potash nutrition.",
            prescribed_pesticides=["Tricyclazole 75% WP (Label Verified, PHI 30 days)", "Azadirachtin 1500 ppm (Neem IPM)"],
            recommended_fertilizers=["Stop Urea top-dressing immediately", "Apply Muriate of Potash (MOP) + Zinc Sulphate 25 kg/ha based on Soil Health Card"],
            weather_based_seeds=["Next rainy/humid cycle: sow blast-tolerant MTU-1010 or PR-126 certified seeds treated with Pseudomonas fluorescens"],
            responded_by_doctor_id=expert_u.id,
            status="doctor_responded",
        )
    )

    # Seed Doctor Blogs & Farmer Info Request
    db.add_all(
        [
            DoctorBlog(
                author_user_id=expert_u.id,
                author_name=expert_u.full_name,
                title="How to Prevent Paddy Leaf Blast & Choose Monsoon Seeds",
                category="disease_alert",
                crop_slug="paddy",
                summary="Step-by-step seed priming with Trichoderma, split Urea management, and safe spray timing.",
                content=(
                    "1. Always treat seeds with Pseudomonas fluorescens 10 g/kg before nursery sowing.\n"
                    "2. Never apply heavy Urea before cloudy or rainy days—excess nitrogen weakens leaf walls.\n"
                    "3. Keep 30 cm alleyways every 2 meters to allow airflow and prevent Brown Plant Hopper buildup."
                ),
                state_applicability="Andhra Pradesh",
            ),
            DoctorBlog(
                author_user_id=expert_u.id,
                author_name=expert_u.full_name,
                title="Increasing Pulse & Groundnut Yield Without Heavy Chemicals",
                category="crop_growth",
                crop_slug="tur_pulses",
                summary="Rhizobium biofertilizer, Sulphur nutrition, and pheromone trap placement for pod borer.",
                content=(
                    "1. Coat pulse seeds with Rhizobium + PSB to double natural nitrogen fixation.\n"
                    "2. Install 5 pheromone traps and 10 bird perches per acre at flowering.\n"
                    "3. One protective irrigation at pod filling increases yield up to 35%."
                ),
                state_applicability="ALL",
            ),
        ]
    )
    db.add(
        FarmerInfoRequest(
            farmer_user_id=farmer_u.id,
            farmer_name=farmer_u.full_name,
            state="Andhra Pradesh",
            district="Guntur",
            crop_slug="paddy",
            question_topic="Which zinc & potash schedule gives stronger paddy tillers after heavy rain?",
            doctor_reply="Apply Zinc Sulphate 25 kg/ha as basal or 0.5% foliar spray + split MOP potash at panicle initiation.",
            replied_by_doctor_name=expert_u.full_name,
            status="answered",
        )
    )
