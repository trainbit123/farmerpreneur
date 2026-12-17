from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import FarmerProfile
from app.services.community_fpo_service import match_farmer_community, translate_community_message
from app.services.crop_doctor_service import identify_crop_disease
from app.services.crop_service import recommend_crop
from app.services.farm_business_service import calculate_farmer_profit
from app.services.market_rag_service import get_market_prices, rag_index
from app.services.schemes_export_service import get_government_schemes
from app.services.weather_service import get_weather_forecast


def handle_voice_query(
    db: Session,
    *,
    query: str,
    language: str = "en",
    state: str | None = None,
    district: str | None = None,
    farmer_profile: FarmerProfile | None = None,
) -> dict[str, Any]:
    """
    Voice-first agricultural assistant routing natural farmer questions to grounded services + RAG.
    Covers cultivation advice, mandi prices, weather, leaf yellowing/disease, nearby groups,
    sugarcane standing crop contracts, government schemes, and profit calculation.
    """
    q = query.strip().lower()
    st = state or (farmer_profile.state if farmer_profile else "Andhra Pradesh")
    dist = district or (farmer_profile.district if farmer_profile else "Guntur")

    intent = "rag_general"
    structured_data: dict[str, Any] = {}
    answer_en = ""
    sources: list[str] = []

    if any(k in q for k in ("price", "mandi", "rate", "bhav", "ధర", "भाव")):
        intent = "market_price"
        crop_guess = "paddy"
        for c in ("paddy", "rice", "wheat", "tomato", "cotton", "sugarcane", "ragi", "tur"):
            if c in q:
                crop_guess = c
                break
        res = get_market_prices(db, crop=crop_guess, district=dist)
        structured_data = res
        if res["found"]:
            top = res["records"][0]
            answer_en = (
                f"Latest synchronized {top['commodity']} modal price at {top['market']} ({top['date']}) is "
                f"₹{top['modal_price_per_quintal']}/quintal (₹{top['modal_price_per_kg']}/kg). "
                f"Range: ₹{top['min_price_per_quintal']}–₹{top['max_price_per_quintal']}. Source: {top['source']}."
            )
            sources.append(f"{top['source']} ({top['date']})")
        else:
            answer_en = res["warning"]

    elif any(k in q for k in ("weather", "rain", "tomorrow", "forecast", "मौसम", "వర్షం")):
        intent = "weather_forecast"
        w = get_weather_forecast(db, location=dist)
        structured_data = w
        cur = w.get("current_summary") or {}
        advisories = [a["message"] for a in cur.get("farmer_advisories", [])]
        answer_en = (
            f"Weather for {w['location']} ({w['freshness_label']}): "
            f"Max {cur.get('temp_max_c')}°C, rain probability {cur.get('rain_probability_pct')}%. "
            + " ".join(advisories)
        )
        sources.append(w["source"])

    elif any(k in q for k in ("yellow", "leaf", "leaves", "pest", "disease", "spot", "insect", "పురుగు", "पीले")):
        intent = "crop_doctor"
        crop_guess = "paddy"
        for c in ("paddy", "sugarcane", "cotton", "tomato"):
            if c in q:
                crop_guess = c
                break
        diag = identify_crop_disease(db, image_hint=None, crop=crop_guess, symptoms=query)
        structured_data = diag
        actions = "; ".join(diag.get("immediate_safe_actions", [])[:2])
        answer_en = (
            f"Possible issue for {diag['crop']}: {diag['possible_issue']} (confidence: {diag['diagnosis_confidence']}). "
            f"Safe actions: {actions}. "
            + ("Consult a KVK / Agricultural Expert before chemical sprays." if diag.get("expert_escalation_recommended") else "")
        )
        sources.append(diag.get("source_reference", "ICAR IPM"))

    elif any(k in q for k in ("sugarcane", "standing", "mill", "contract", "गन्ना", "చెరకు")):
        intent = "standing_crop_sugarcane"
        answer_en = (
            "Do NOT harvest standing sugarcane without a confirmed buyer or sugar mill cutting order. "
            "Use FARPRENEUR's Standing Crop Marketplace to list your acreage, expected harvest date, and compare "
            "sugar mill/contractor bids by NET realization after harvesting, transport, and weighing deductions."
        )
        sources.append("FARPRENEUR Standing Crop Procurement Workflow & ICAR-IISR Guidelines")

    elif any(k in q for k in ("group", "community", "fpo", "nearby", "समूह", "సంఘం")):
        intent = "farmer_community"
        matches = match_farmer_community(db, village=None, district=dist, state=st)
        structured_data = {"communities": matches[:3]}
        names = ", ".join(f"{m['name']} ({m['legal_status_label']})" for m in matches[:3])
        answer_en = f"Nearby farmer groups/FPOs in {st}: {names or 'No groups registered in this district yet—you can create one in the Community tab.'}"
        sources.append("FARPRENEUR Community Directory")

    elif any(k in q for k in ("scheme", "pm-kisan", "subsidy", "loan", "insurance", "योजना", "పథకం")):
        intent = "government_schemes"
        cat = farmer_profile.farmer_category if farmer_profile else "small"
        status = farmer_profile.cultivation_status if farmer_profile else "owner"
        sc = get_government_schemes(db, state=st, farmer_category=cat, cultivation_status=status)
        structured_data = sc
        top_names = ", ".join(item["scheme_name"] for item in sc["schemes"][:4])
        answer_en = f"Relevant schemes for {st} ({cat} farmer): {top_names}. Check eligibility conditions and official portals before applying."
        sources.append("Ministry of Agriculture & State Portal Reference")

    elif any(k in q for k in ("profit", "earn", "expense", "income", "लाभ", "లాభం")):
        intent = "farm_profit"
        if farmer_profile:
            prof = calculate_farmer_profit(db, farmer_profile.id)
            structured_data = prof
            answer_en = (
                f"Your recorded farm revenue is ₹{prof['total_revenue_inr']}, total expenses ₹{prof['total_expenses_inr']}, "
                f"and net {prof['profit_status']} is ₹{prof['net_profit_inr']}. Outstanding payments: ₹{prof['outstanding_payments_inr']}."
            )
            sources.append("Farmer Business Ledger")
        else:
            answer_en = "Please sign in as a farmer and record your crop expenses in My Farm to track net profit."

    elif any(k in q for k in ("cultivate", "grow", "sow", "what should i", "खेती", "పంట")):
        intent = "crop_recommendation"
        rec = recommend_crop(db, soil_type="alluvial", location=st, season="kharif", irrigation="canal")
        structured_data = rec
        picks = ", ".join(f"{r['common_name']} (score {r['fit_score']})" for r in rec["recommendations"][:3])
        answer_en = f"Recommended crops for {st} (alluvial soil, kharif): {picks}. Check Soil Health Card and local KVK before sowing."
        sources.append("ICAR / KVK Crop Suitability Guide")

    else:
        rag_res = rag_index.retrieve(db, query, state=st, language=language)
        structured_data = rag_res
        if rag_res["grounded"]:
            top_doc = rag_res["results"][0]
            answer_en = f"{top_doc['title']}: {top_doc['content']}"
            sources.append(f"{top_doc['source_institution']} ({top_doc['verification_date']})")
        else:
            answer_en = (
                "I do not have a verified official document matching this exact question. "
                "Please escalate to an Agricultural Expert or your nearest Krishi Vigyan Kendra (KVK)."
            )
            sources.append("FARPRENEUR Safety Escalation Policy")

    localized_text = answer_en
    if language != "en":
        tr = translate_community_message(db, answer_en, "en", language)
        localized_text = tr["translated_text"]

    return {
        "intent": intent,
        "language": language,
        "response_text": answer_en,
        "localized_response_text": localized_text,
        "tts_ready_text": localized_text,
        "sources": sources,
        "structured_data": structured_data,
    }
