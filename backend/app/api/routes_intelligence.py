from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user, require_roles
from app.core.database import get_db
from app.models.orm import Crop, CropDoctorConsultation, FarmerProfile, User
from app.schemas.api_schemas import (
    CropDoctorConsultRequest,
    CropDoctorRequest,
    DoctorBlogCreateRequest,
    DoctorInfoReplyRequest,
    DoctorRespondRequest,
    FarmerInfoRequestCreate,
    VoiceAnalyzeRequest,
    VoiceQueryRequest,
)
from app.services.crop_doctor_service import (
    create_doctor_blog,
    create_farmer_info_request,
    doctor_respond_consultation,
    identify_crop_disease,
    list_doctor_blogs,
    list_farmer_info_requests,
    reply_farmer_info_request,
    serialize_consultation,
    submit_crop_doctor_consultation,
    suggest_pest_management,
)
from app.services.crop_service import get_crop_information, recommend_crop
from app.services.market_rag_service import get_market_prices, rag_index, suggest_fair_d2c_price
from app.services.providers_gateway import calculate_distance_km, get_provider_status, get_state_districts
from app.services.search_service import normalize_multilingual_query, unified_search
from app.services.static_departments_service import get_static_departments
from app.services.voice_assistant_service import handle_voice_query
from app.services.weather_service import get_cached_weather, get_weather_forecast


router = APIRouter(prefix="/api/v1/intelligence", tags=["Agricultural Intelligence & RAG"])


@router.get("/crops")
def list_crops(db: Session = Depends(get_db)):
    """Publicly accessible crop directory (no Aadhaar/KYC required to browse)."""
    crops = db.query(Crop).all()
    return [
        {
            "slug": c.slug,
            "common_name": c.common_name,
            "category": c.category,
            "local_names": c.local_names,
            "seasons": c.seasons,
            "requires_standing_crop_contract": c.requires_standing_crop_contract,
        }
        for c in crops
    ]


@router.get("/crops/{crop}")
def api_get_crop_information(
    crop: str,
    state: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
):
    info = get_crop_information(db, crop=crop, state=state, district=district)
    if not info:
        raise HTTPException(status_code=404, detail="Crop guide not found.")
    return info


@router.get("/recommend-crop")
def api_recommend_crop(
    soil_type: str,
    location: str,
    season: str,
    irrigation: str,
    db: Session = Depends(get_db),
):
    return recommend_crop(db, soil_type=soil_type, location=location, season=season, irrigation=irrigation)


@router.post("/crop-doctor/diagnose")
def api_crop_doctor(payload: CropDoctorRequest, db: Session = Depends(get_db)):
    return identify_crop_disease(db, image_hint=payload.image_hint, crop=payload.crop_slug, symptoms=payload.symptoms)


@router.get("/crop-doctor/pesticide-ipm")
def api_pest_management(crop: str, pest: str, location: str = "India", db: Session = Depends(get_db)):
    return suggest_pest_management(db, crop=crop, pest=pest, location=location)


@router.get("/weather/forecast")
def api_weather_forecast(location: str, language: str = "en", db: Session = Depends(get_db)):
    return get_weather_forecast(db, location=location, language=language)


@router.get("/weather/cached")
def api_weather_cached(location: str, language: str = "en", db: Session = Depends(get_db)):
    return get_cached_weather(db, location=location, language=language)


@router.post("/crop-doctor/consult")
def api_crop_doctor_consult(
    payload: CropDoctorConsultRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return submit_crop_doctor_consultation(
        db,
        farmer_user_id=user.id if user else None,
        farmer_name=user.full_name if user else "Guest Farmer",
        state=payload.state,
        district=payload.district,
        crop_slug=payload.crop_slug,
        symptoms=payload.symptoms,
        language=payload.language,
        consultation_channel=payload.consultation_channel,
        photo_base64=payload.photo_base64,
        photo_filename=payload.photo_filename,
    )


@router.get("/crop-doctor/consultations")
def api_list_crop_doctor_consultations(
    mine_only: bool = False,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(CropDoctorConsultation)
    if mine_only and user:
        q = q.filter(CropDoctorConsultation.farmer_user_id == user.id)
    rows = q.order_by(CropDoctorConsultation.created_at.desc()).limit(30).all()
    return [serialize_consultation(r) for r in rows]


@router.post("/crop-doctor/consultations/{consultation_id}/respond")
def api_doctor_respond(
    consultation_id: str,
    payload: DoctorRespondRequest,
    doctor: User = Depends(require_roles("agricultural_expert", "gov_info_admin", "platform_admin")),
    db: Session = Depends(get_db),
):
    try:
        return doctor_respond_consultation(
            db,
            consultation_id=consultation_id,
            doctor_user_id=doctor.id,
            doctor_tier=payload.doctor_tier,
            diagnosis_and_advice=payload.diagnosis_and_advice,
            prescribed_pesticides=payload.prescribed_pesticides,
            recommended_fertilizers=payload.recommended_fertilizers,
            weather_based_seeds=payload.weather_based_seeds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/static-departments")
def api_static_departments(department_id: str | None = None):
    return get_static_departments(department_id=department_id)


@router.get("/search")
def api_unified_search(
    q: str,
    lang: str = "en",
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return unified_search(db, query=q, lang=lang, user_id=user.id if user else None)


@router.get("/state-districts")
def api_state_districts(state: str | None = None):
    return get_state_districts(state=state)


@router.post("/voice-analyze")
def api_voice_analyze(
    payload: VoiceAnalyzeRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Analyze spoken text across all 22 Scheduled Indian Languages & run unified search."""
    normalized = normalize_multilingual_query(payload.spoken_text)
    search_res = unified_search(db, query=payload.spoken_text, lang=payload.language, user_id=user.id if user else None)
    return {
        "spoken_text": payload.spoken_text,
        "language": payload.language,
        "normalized_query": normalized,
        "search_results": search_res,
    }


@router.get("/doctor-blogs")
def api_list_doctor_blogs(q: str | None = None, db: Session = Depends(get_db)):
    return list_doctor_blogs(db, q=q)


@router.post("/doctor-blogs", status_code=201)
def api_create_doctor_blog(
    payload: DoctorBlogCreateRequest,
    doctor: User = Depends(require_roles("agricultural_expert", "gov_info_admin", "platform_admin")),
    db: Session = Depends(get_db),
):
    return create_doctor_blog(
        db,
        author_user_id=doctor.id,
        author_name=doctor.full_name,
        title=payload.title,
        category=payload.category,
        crop_slug=payload.crop_slug,
        summary=payload.summary,
        content=payload.content,
        state_applicability=payload.state_applicability,
    )


@router.get("/info-requests")
def api_list_info_requests(
    mine_only: bool = False,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return list_farmer_info_requests(db, farmer_user_id=user.id if (mine_only and user) else None)


@router.post("/info-requests", status_code=201)
def api_create_info_request(
    payload: FarmerInfoRequestCreate,
    user: User = Depends(require_roles("individual_farmer", "farmer_group_member", "farmer_group_admin", "fpo_admin")),
    db: Session = Depends(get_db),
):
    return create_farmer_info_request(
        db,
        farmer_user_id=user.id,
        farmer_name=user.full_name,
        state=payload.state,
        district=payload.district,
        crop_slug=payload.crop_slug,
        question_topic=payload.question_topic,
    )


@router.post("/info-requests/{request_id}/reply")
def api_reply_info_request(
    request_id: str,
    payload: DoctorInfoReplyRequest,
    doctor: User = Depends(require_roles("agricultural_expert", "gov_info_admin", "platform_admin")),
    db: Session = Depends(get_db),
):
    try:
        return reply_farmer_info_request(
            db,
            request_id=request_id,
            doctor_name=doctor.full_name,
            reply_text=payload.reply_text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/distance")
def api_distance(origin: str, destination: str):
    return calculate_distance_km(origin=origin, destination=destination)


@router.get("/providers/status")
def api_providers_status():
    return get_provider_status()


@router.get("/market-prices")
def api_market_prices(
    crop: str,
    district: str | None = None,
    market: str | None = None,
    target_date: date | None = None,
    db: Session = Depends(get_db),
):
    return get_market_prices(db, crop=crop, district=district, market=market, target_date=target_date)


@router.get("/suggest-d2c-price")
def api_suggest_fair_d2c_price(
    crop: str,
    state: str,
    district: str,
    quantity_kg: float,
    quality_grade: str = "A",
    db: Session = Depends(get_db),
):
    return suggest_fair_d2c_price(
        db,
        crop=crop,
        state=state,
        district=district,
        quantity_kg=quantity_kg,
        quality_grade=quality_grade,
    )


@router.get("/rag/query")
def api_rag_query(
    q: str,
    state: str | None = None,
    language: str = "en",
    db: Session = Depends(get_db),
):
    return rag_index.retrieve(db, q, state=state, language=language)


@router.post("/voice-assistant")
def api_voice_assistant(
    payload: VoiceQueryRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first() if user else None
    return handle_voice_query(
        db,
        query=payload.query,
        language=payload.language,
        state=payload.state,
        district=payload.district,
        farmer_profile=fp,
    )
