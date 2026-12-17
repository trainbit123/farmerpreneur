from app.services.crop_doctor_service import identify_crop_disease, suggest_pest_management
from app.services.crop_service import get_crop_information, recommend_crop
from app.services.schemes_export_service import get_government_schemes
from app.services.weather_service import get_cached_weather, get_weather_forecast


def test_crop_information_and_recommendation(db_session):
    paddy = get_crop_information(db_session, crop="paddy", state="Andhra Pradesh", district="Guntur")
    assert paddy is not None
    assert paddy["slug"] == "paddy"
    assert paddy["requires_standing_crop_contract"] is False

    sugarcane = get_crop_information(db_session, crop="sugarcane", state="Maharashtra")
    assert sugarcane is not None
    assert sugarcane["requires_standing_crop_contract"] is True

    rec = recommend_crop(db_session, soil_type="red_loam", location="Karnataka", season="kharif", irrigation="rainfed")
    assert len(rec["recommendations"]) > 0
    slugs = [r["slug"] for r in rec["recommendations"]]
    assert "millets_ragi_bajra" in slugs or "tur_pulses" in slugs


def test_crop_doctor_safety_and_pesticide_rules(db_session):
    diag = identify_crop_disease(
        db_session,
        image_hint="yellowing leaves near stem base",
        crop="paddy",
        symptoms="yellowing leaves and hopper burn patches",
    )
    assert diag["expert_escalation_recommended"] is True
    assert len(diag["immediate_safe_actions"]) > 0

    ipm = suggest_pest_management(db_session, crop="paddy", pest="rice blast", location="Guntur")
    assert "never invents chemical dosages" in ipm["dosage_disclaimer"].lower()
    assert len(ipm["restricted_or_banned_alerts"]) >= 1
    for opt in ipm["approved_registered_options"]:
        assert opt["regulatory_status"] == "approved"
        assert "protective_equipment" in opt
        assert "pre_harvest_interval_days" in opt


def test_weather_advisories_and_cached_labeling(db_session):
    forecast = get_weather_forecast(db_session, location="Guntur")
    assert forecast["is_cached_data"] is True
    assert "Cached" in forecast["freshness_label"]
    advisories = forecast["current_summary"]["farmer_advisories"]
    assert any("spraying" in a["message"].lower() for a in advisories)

    cached = get_cached_weather(db_session, location="Guntur")
    assert cached["is_live"] is False
    assert "OFFLINE CACHED FORECAST" in cached["freshness_label"]


def test_government_scheme_eligibility_evaluation(db_session):
    tenant_check = get_government_schemes(
        db_session,
        state="Andhra Pradesh",
        farmer_category="small",
        cultivation_status="tenant",
    )
    pm_kisan = next(s for s in tenant_check["schemes"] if s["scheme_code"] == "PM_KISAN")
    assert pm_kisan["eligibility_status"] == "verification_required_non_owner"

    rythu = next(s for s in tenant_check["schemes"] if s["scheme_code"] == "AP_ANNADATA_RYTHU")
    assert rythu["eligibility_status"] == "conditionally_eligible"
