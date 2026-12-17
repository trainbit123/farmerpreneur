from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import CropDoctorConsultation, DoctorBlog, FarmerInfoRequest, Notification, PestDiseaseRecord, PesticideReference
from app.services.community_fpo_service import translate_community_message
from app.services.providers_gateway import generate_ai_response_with_fallback, save_uploaded_photo


def identify_crop_disease(
    db: Session,
    image_hint: str | None,
    crop: str,
    symptoms: str,
) -> dict[str, Any]:
    """
    Identify probable crop disease/pest from symptoms & optional image hint.
    Follows strict safety policy: never invents pesticide dosages and escalates uncertain cases.
    """
    crop_norm = crop.strip().lower()
    query_text = f"{symptoms} {image_hint or ''}".lower()
    tokens = {t.strip(".,!?;:") for t in query_text.split() if len(t) > 2}

    candidates = db.query(PestDiseaseRecord).filter(
        PestDiseaseRecord.crop_slug.ilike(f"%{crop_norm}%")
    ).all()
    if not candidates:
        candidates = db.query(PestDiseaseRecord).all()

    best_match: PestDiseaseRecord | None = None
    best_score = 0
    for rec in candidates:
        haystack = " ".join(rec.visual_symptoms + [rec.name, rec.causes]).lower()
        overlap = sum(1 for tok in tokens if tok in haystack)
        if crop_norm in rec.crop_slug.lower():
            overlap += 2
        if overlap > best_score:
            best_score = overlap
            best_match = rec

    uncertain = best_match is None or best_score <= 2
    if not best_match:
        return {
            "crop": crop,
            "diagnosis_confidence": "low",
            "possible_issue": "Uncertain — visual symptoms could indicate nutrient deficiency, viral stress, or early pest damage.",
            "visual_symptoms": [symptoms],
            "possible_causes": ["Requires close-up leaf/stem inspection by a local agronomist."],
            "prevention_measures": ["Isolate heavily affected plants if viral symptoms appear", "Check soil moisture and root health"],
            "immediate_safe_actions": ["Do NOT apply unverified chemical sprays", "Capture clear daylight photos of top & underside of leaf"],
            "ipm_recommendations": ["Monitor with yellow sticky traps / pheromone traps"],
            "expert_escalation_recommended": True,
            "expert_contact_guidance": "Connect with an Agricultural Expert in FARPRENEUR or your nearest Krishi Vigyan Kendra (KVK).",
            "source_reference": "ICAR IPM Safety Protocol",
        }

    ipm = suggest_pest_management(db, crop=best_match.crop_slug, pest=best_match.name, location="India")
    return {
        "crop": best_match.crop_slug,
        "possible_issue": best_match.name,
        "record_type": best_match.record_type,
        "diagnosis_confidence": "moderate" if not uncertain else "low",
        "visual_symptoms": best_match.visual_symptoms,
        "possible_causes": best_match.causes,
        "prevention_measures": best_match.prevention_measures,
        "immediate_safe_actions": best_match.immediate_safe_actions,
        "ipm_recommendations": best_match.ipm_recommendations,
        "registered_pesticide_references": ipm["approved_registered_options"],
        "restricted_warnings": ipm["restricted_or_banned_alerts"],
        "expert_escalation_recommended": bool(best_match.expert_escalation_required or uncertain),
        "expert_contact_guidance": "Consult your district KVK / Agricultural Extension Officer before chemical intervention.",
        "source_reference": best_match.source_reference,
        "verification_date": str(best_match.verification_date),
    }


def suggest_pest_management(
    db: Session,
    crop: str,
    pest: str,
    location: str,
) -> dict[str, Any]:
    """Return IPM-first management and CIBRC-verified pesticide reference labels (never invents dosages)."""
    crop_norm = crop.strip().lower()
    pest_norm = pest.strip().lower()

    all_refs = db.query(PesticideReference).all()
    approved_options = []
    restricted_alerts = []

    for ref in all_refs:
        crop_match = crop_norm in ref.approved_crop.lower() or "all" in ref.approved_crop.lower()
        pest_match = any(w in ref.target_pest_or_disease.lower() for w in pest_norm.split() if len(w) > 2)
        if ref.regulatory_status in {"banned", "restricted"}:
            restricted_alerts.append(
                {
                    "product_name": ref.product_name,
                    "active_ingredient": ref.active_ingredient,
                    "regulatory_status": ref.regulatory_status,
                    "warning": ref.registered_use,
                    "reference_source": ref.reference_source,
                }
            )
        elif crop_match or pest_match:
            approved_options.append(
                {
                    "product_name": ref.product_name,
                    "active_ingredient": ref.active_ingredient,
                    "approved_crop": ref.approved_crop,
                    "target_pest_or_disease": ref.target_pest_or_disease,
                    "registered_use": ref.registered_use,
                    "application_instructions": ref.label_application_instructions,
                    "toxicity_class": ref.toxicity_class,
                    "safety_precautions": ref.safety_precautions,
                    "protective_equipment": ref.protective_equipment,
                    "pre_harvest_interval_days": ref.pre_harvest_interval_days,
                    "re_entry_interval_hours": ref.re_entry_interval_hours,
                    "storage_disposal_instructions": ref.storage_disposal_instructions,
                    "pollinator_warning": ref.pollinator_warning,
                    "regulatory_status": ref.regulatory_status,
                    "reference_source": ref.reference_source,
                    "last_verified_date": str(ref.last_verified_date),
                }
            )

    return {
        "crop": crop,
        "pest": pest,
        "location": location,
        "ipm_priority": [
            "1. Cultural & mechanical control (field sanitation, trap crops, pheromone traps)",
            "2. Biological control (Trichoderma, Trichogramma, Pseudomonas, Neem Azadirachtin)",
            "3. Chemical option ONLY when Economic Threshold Level (ETL) is crossed, using CIBRC-approved label.",
        ],
        "approved_registered_options": approved_options,
        "restricted_or_banned_alerts": restricted_alerts,
        "dosage_disclaimer": "FARPRENEUR never invents chemical dosages. Always follow the exact CIBRC-approved label on the sealed product container and wear full PPE.",
    }


def submit_crop_doctor_consultation(
    db: Session,
    *,
    farmer_user_id: str | None,
    farmer_name: str,
    state: str,
    district: str,
    crop_slug: str,
    symptoms: str,
    language: str = "en",
    consultation_channel: str = "govt_doctor",
    photo_base64: str | None = None,
    photo_filename: str | None = None,
) -> dict[str, Any]:
    """
    Farmer consults either AI Crop Doctor, Government Agriculture Doctor, or both.
    Saves uploaded crop photo and routes Govt Doctor tickets with full crop/district context.
    """
    from app.services.providers_gateway import (
        analyze_crop_image_multimodal,
        decode_photo_base64,
        fetch_live_agri_references,
    )

    clean_symptoms = (symptoms or "").strip()
    if not photo_base64 and len(clean_symptoms) < 2:
        err_msg = "Please upload a crop/plant photo or describe plant symptoms (minimum 2 characters)."
        return {
            "rejected": True,
            "is_relevant_agriculture": False,
            "error_message": err_msg,
            "localized_error_message": err_msg,
            "detected_object": "Empty submission",
            "vision_provider": "Input Guard",
        }

    photo_bytes, mime_type = decode_photo_base64(photo_base64)
    vision = analyze_crop_image_multimodal(
        photo_bytes=photo_bytes,
        filename=photo_filename,
        mime_type=mime_type,
        crop_slug=crop_slug,
        symptoms=clean_symptoms,
    )

    if not vision.get("is_agriculture_related"):
        rejection_msg = (
            "The content you have given to me is very wrong. This is irrelevant — "
            "AI Crop Doctor only accepts agriculture-related crop, plant, leaf, tree, or farming photos and questions."
        )
        localized_err = rejection_msg
        if language != "en":
            localized_err = translate_community_message(db, rejection_msg, "en", language)["translated_text"]
        return {
            "rejected": True,
            "is_relevant_agriculture": False,
            "error_message": rejection_msg,
            "localized_error_message": localized_err,
            "detected_object": vision.get("detected_object", "Non-agricultural content"),
            "vision_provider": vision.get("vision_provider", "Relevance Guard"),
            "visual_metrics": vision.get("metrics"),
        }

    photo_url = save_uploaded_photo(photo_base64, photo_filename)

    cond_to_symptoms = {
        "necrotic_blight_damage": "brown spots necrotic lesions leaf blight damage",
        "chlorosis_yellowing": "yellowing leaves chlorosis mosaic nutrient stress",
        "powdery_mildew_patches": "white powdery mildew patches fungus",
        "healthy_or_mild_stress": "green foliage inspection",
    }
    effective_symptoms = clean_symptoms or (
        f"{vision.get('probable_issue', '')} {' '.join(vision.get('visual_symptoms', []))}".strip()
        or cond_to_symptoms.get(vision.get("visual_condition", ""), "leaf symptom inspection")
    )
    resolved_crop = (vision.get("detected_crop") or crop_slug or "general").strip()
    if resolved_crop.lower() in {"unknown", "none", ""}:
        resolved_crop = crop_slug

    diag = identify_crop_disease(
        db,
        image_hint=photo_filename or vision.get("detected_object") or "uploaded plant photo",
        crop=resolved_crop,
        symptoms=effective_symptoms,
    )

    # Apply dynamic multimodal findings over static baseline
    if vision.get("probable_issue"):
        diag["possible_issue"] = vision["probable_issue"]
        if vision.get("visual_symptoms"):
            diag["visual_symptoms"] = vision["visual_symptoms"]
        if vision.get("immediate_safe_actions"):
            diag["immediate_safe_actions"] = vision["immediate_safe_actions"]
    elif vision.get("visual_condition") == "healthy_or_mild_stress" and not clean_symptoms:
        m = vision.get("metrics") or {}
        diag["possible_issue"] = f"Mostly Healthy {resolved_crop.title()} Foliage (No Major Disease Seen)"
        diag["visual_symptoms"] = [
            f"Visual green canopy coverage: {m.get('healthy_green_pct', 0)}% healthy green, {m.get('brown_necrosis_pct', 0)}% brown spots.",
            "No severe blight or spreading lesions detected in the uploaded image pixels.",
        ]
        diag["immediate_safe_actions"] = [
            "No chemical pesticide spray is needed right now.",
            "Continue routine monitoring every 3-4 days and balanced irrigation.",
        ]
    elif vision.get("metrics"):
        m = vision["metrics"]
        diag["visual_symptoms"] = [
            f"Measured image foliage signals: Green {m.get('healthy_green_pct', 0)}%, Yellow/Chlorosis {m.get('yellow_chlorosis_pct', 0)}%, Brown/Necrotic spots {m.get('brown_necrosis_pct', 0)}%.",
            *diag.get("visual_symptoms", []),
        ]

    live_refs = fetch_live_agri_references(diag.get("possible_issue", effective_symptoms), crop=resolved_crop)
    diag["live_references"] = live_refs
    diag["vision_analysis"] = vision
    diag["rejected"] = False
    diag["is_relevant_agriculture"] = True

    ai_text, ai_provider = generate_ai_response_with_fallback(
        f"Crop: {resolved_crop}. Detected visual subject: {vision.get('detected_object')}. "
        f"Symptoms: {effective_symptoms}. Location: {district}, {state}. "
        f"Matched ICAR reference: {diag.get('possible_issue')}. Give brief, safe IPM & CIBRC-compliant guidance.",
        system_instruction="Never invent pesticide dosages. Advise IPM first and confirm with KVK/Agriculture Doctor.",
    )
    if ai_text:
        diag["ai_narrative"] = ai_text
    diag["ai_provider"] = f"{vision.get('vision_provider', 'Vision')} + {ai_provider}"

    if language != "en":
        summary_msg = f"{diag.get('possible_issue')}: {'; '.join(diag.get('immediate_safe_actions', [])[:2])}"
        diag["localized_summary"] = translate_community_message(db, summary_msg, "en", language)["translated_text"]

    route_govt = consultation_channel in {"govt_doctor", "both"}
    consultation = CropDoctorConsultation(
        farmer_user_id=farmer_user_id,
        farmer_name=farmer_name,
        state=state,
        district=district,
        crop_slug=resolved_crop,
        symptoms=effective_symptoms,
        language=language,
        photo_url=photo_url,
        ai_diagnosis=diag,
        consultation_channel=consultation_channel,
        routed_to_state_govt=route_govt,
        routed_to_central_govt=route_govt,
        status="routed_to_govt_doctors" if route_govt else "ai_answered",
    )
    db.add(consultation)
    if farmer_user_id and route_govt:
        db.add(
            Notification(
                user_id=farmer_user_id,
                category="crop_doctor",
                title=f"Issue raised to Government Agriculture Doctor ({resolved_crop})",
                body="Your crop photo & symptoms have been sent to the Government Agriculture Doctor for solution, fertilizer & seed advice.",
            )
        )
    db.commit()
    db.refresh(consultation)
    out = serialize_consultation(consultation)
    out["rejected"] = False
    out["is_relevant_agriculture"] = True
    return out


def doctor_respond_consultation(
    db: Session,
    *,
    consultation_id: str,
    doctor_user_id: str,
    doctor_tier: str,
    diagnosis_and_advice: str,
    prescribed_pesticides: list[str],
    recommended_fertilizers: list[str] | None = None,
    weather_based_seeds: list[str] | None = None,
) -> dict[str, Any]:
    c = db.query(CropDoctorConsultation).filter(CropDoctorConsultation.id == consultation_id).first()
    if not c:
        raise ValueError("Consultation ticket not found.")

    if doctor_tier == "state_govt":
        c.state_doctor_response = diagnosis_and_advice
    else:
        c.central_doctor_response = diagnosis_and_advice

    c.prescribed_pesticides = list(dict.fromkeys((c.prescribed_pesticides or []) + prescribed_pesticides))
    if recommended_fertilizers:
        c.recommended_fertilizers = list(dict.fromkeys((c.recommended_fertilizers or []) + recommended_fertilizers))
    if weather_based_seeds:
        c.weather_based_seeds = list(dict.fromkeys((c.weather_based_seeds or []) + weather_based_seeds))
    c.responded_by_doctor_id = doctor_user_id
    c.status = "doctor_responded"

    if c.farmer_user_id:
        tier_label = "State Govt Agriculture Doctor" if doctor_tier == "state_govt" else "Central Govt Agriculture Doctor"
        db.add(
            Notification(
                user_id=c.farmer_user_id,
                category="crop_doctor_reply",
                title=f"{tier_label} solved your {c.crop_slug} issue",
                body=diagnosis_and_advice[:180],
            )
        )
    db.commit()
    db.refresh(c)
    return serialize_consultation(c)


def serialize_consultation(c: CropDoctorConsultation) -> dict[str, Any]:
    return {
        "id": c.id,
        "farmer_user_id": c.farmer_user_id,
        "farmer_name": c.farmer_name,
        "state": c.state,
        "district": c.district,
        "crop_slug": c.crop_slug,
        "symptoms": c.symptoms,
        "language": c.language,
        "consultation_channel": c.consultation_channel,
        "photo_url": c.photo_url,
        "ai_diagnosis": c.ai_diagnosis,
        "routed_to_state_govt": c.routed_to_state_govt,
        "routed_to_central_govt": c.routed_to_central_govt,
        "state_doctor_response": c.state_doctor_response,
        "central_doctor_response": c.central_doctor_response,
        "prescribed_pesticides": c.prescribed_pesticides,
        "recommended_fertilizers": c.recommended_fertilizers,
        "weather_based_seeds": c.weather_based_seeds,
        "status": c.status,
        "created_at": c.created_at.isoformat(),
    }


def create_doctor_blog(
    db: Session,
    *,
    author_user_id: str,
    author_name: str,
    title: str,
    category: str,
    crop_slug: str,
    summary: str,
    content: str,
    state_applicability: str = "ALL",
) -> dict[str, Any]:
    blog = DoctorBlog(
        author_user_id=author_user_id,
        author_name=author_name,
        title=title,
        category=category,
        crop_slug=crop_slug,
        summary=summary,
        content=content,
        state_applicability=state_applicability,
    )
    db.add(blog)
    db.commit()
    db.refresh(blog)
    return {
        "id": blog.id,
        "author_name": blog.author_name,
        "title": blog.title,
        "category": blog.category,
        "crop_slug": blog.crop_slug,
        "summary": blog.summary,
        "content": blog.content,
        "state_applicability": blog.state_applicability,
        "created_at": blog.created_at.isoformat(),
    }


def list_doctor_blogs(db: Session, q: str | None = None) -> list[dict[str, Any]]:
    query = db.query(DoctorBlog)
    rows = query.order_by(DoctorBlog.created_at.desc()).all()
    if q:
        ql = q.strip().lower()
        rows = [r for r in rows if ql in f"{r.title} {r.summary} {r.content} {r.crop_slug} {r.category}".lower()]
    return [
        {
            "id": b.id,
            "author_name": b.author_name,
            "title": b.title,
            "category": b.category,
            "crop_slug": b.crop_slug,
            "summary": b.summary,
            "content": b.content,
            "state_applicability": b.state_applicability,
            "created_at": b.created_at.isoformat(),
        }
        for b in rows
    ]


def create_farmer_info_request(
    db: Session,
    *,
    farmer_user_id: str,
    farmer_name: str,
    state: str,
    district: str,
    crop_slug: str,
    question_topic: str,
) -> dict[str, Any]:
    req = FarmerInfoRequest(
        farmer_user_id=farmer_user_id,
        farmer_name=farmer_name,
        state=state,
        district=district,
        crop_slug=crop_slug,
        question_topic=question_topic,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return _serialize_info_req(req)


def reply_farmer_info_request(
    db: Session,
    *,
    request_id: str,
    doctor_name: str,
    reply_text: str,
) -> dict[str, Any]:
    req = db.query(FarmerInfoRequest).filter(FarmerInfoRequest.id == request_id).first()
    if not req:
        raise ValueError("Farmer information request not found.")
    req.doctor_reply = reply_text
    req.replied_by_doctor_name = doctor_name
    req.status = "answered"
    db.add(
        Notification(
            user_id=req.farmer_user_id,
            category="doctor_blog_reply",
            title=f"Doctor sent crop growing info ({req.crop_slug})",
            body=reply_text[:180],
        )
    )
    db.commit()
    db.refresh(req)
    return _serialize_info_req(req)


def list_farmer_info_requests(db: Session, farmer_user_id: str | None = None) -> list[dict[str, Any]]:
    q = db.query(FarmerInfoRequest)
    if farmer_user_id:
        q = q.filter(FarmerInfoRequest.farmer_user_id == farmer_user_id)
    return [_serialize_info_req(r) for r in q.order_by(FarmerInfoRequest.created_at.desc()).all()]


def _serialize_info_req(r: FarmerInfoRequest) -> dict[str, Any]:
    return {
        "id": r.id,
        "farmer_user_id": r.farmer_user_id,
        "farmer_name": r.farmer_name,
        "state": r.state,
        "district": r.district,
        "crop_slug": r.crop_slug,
        "question_topic": r.question_topic,
        "doctor_reply": r.doctor_reply,
        "replied_by_doctor_name": r.replied_by_doctor_name,
        "status": r.status,
        "created_at": r.created_at.isoformat(),
    }
