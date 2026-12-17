import hashlib
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (
    ALL_ROLES,
    FARMER_ROLES,
    PROCUREMENT_BUYER_ROLES,
    create_access_token,
    hash_password,
    record_audit_log,
    verify_password,
)
from app.models.orm import (
    Buyer,
    BuyerVerification,
    Crop,
    CropCycle,
    Farm,
    FarmerProfile,
    FarmField,
    User,
)
from app.schemas.api_schemas import (
    CropCycleCreateRequest,
    FarmCreateRequest,
    FieldCreateRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)


router = APIRouter(prefix="/api/v1/auth", tags=["Auth & Farmer Profile"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if payload.role not in ALL_ROLES:
        raise HTTPException(status_code=400, detail=f"Unsupported role '{payload.role}'.")
    if db.query(User).filter(User.phone == payload.phone).first():
        raise HTTPException(status_code=409, detail="Phone number already registered.")

    user = User(
        phone=payload.phone,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        preferred_language=payload.preferred_language,
        consent_data_sharing=payload.consent_data_sharing,
    )
    db.add(user)
    db.flush()

    if payload.role in FARMER_ROLES:
        aadhaar_digits = "".join(ch for ch in (payload.aadhaar_number or "") if ch.isdigit())
        if payload.aadhaar_number and len(aadhaar_digits) != 12:
            raise HTTPException(status_code=400, detail="Aadhaar number must be exactly 12 digits if provided.")
        fp = FarmerProfile(
            user_id=user.id,
            state=payload.state,
            district=payload.district,
            mandal_taluk=payload.mandal_taluk,
            village=payload.village,
            farmer_category=payload.farmer_category,
            cultivation_status=payload.cultivation_status,
            kyc_status="verified" if len(aadhaar_digits) == 12 else "not_submitted",
            aadhaar_last4=aadhaar_digits[-4:] if len(aadhaar_digits) == 12 else None,
            aadhaar_hash=hashlib.sha256(aadhaar_digits.encode("utf-8")).hexdigest() if len(aadhaar_digits) == 12 else None,
        )
        db.add(fp)

    if payload.role in PROCUREMENT_BUYER_ROLES:
        buyer_type = payload.buyer_type or (
            "sugar_mill" if payload.role == "sugar_mill_buyer" else
            "agricultural_processor" if payload.role == "agricultural_processor" else
            "wholesaler" if payload.role == "wholesaler" else
            "retail_shop" if payload.role == "retailer" else
            "individual_consumer"
        )
        buyer = Buyer(
            user_id=user.id,
            buyer_type=buyer_type,
            business_name=payload.business_name or payload.full_name,
            state=payload.state,
            district=payload.district,
        )
        db.add(buyer)
        db.flush()
        db.add(BuyerVerification(buyer_id=buyer.id, verification_status="pending"))

    record_audit_log(db, actor_user_id=user.id, action="user_registered", target_entity="user", target_id=user.id)
    db.commit()
    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        role=user.role,
        full_name=user.full_name,
        preferred_language=user.preferred_language,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == payload.phone).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid phone or password.")
    if payload.preferred_language:
        user.preferred_language = payload.preferred_language
    if payload.email and not user.email:
        user.email = payload.email
    if payload.aadhaar_number:
        aadhaar_digits = "".join(ch for ch in payload.aadhaar_number if ch.isdigit())
        if len(aadhaar_digits) != 12:
            raise HTTPException(status_code=400, detail="Aadhaar number must be 12 digits.")
        fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
        if fp:
            fp.aadhaar_last4 = aadhaar_digits[-4:]
            fp.aadhaar_hash = hashlib.sha256(aadhaar_digits.encode("utf-8")).hexdigest()
            fp.kyc_status = "verified"
    db.commit()
    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        role=user.role,
        full_name=user.full_name,
        preferred_language=user.preferred_language,
    )


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first()
    farms = db.query(Farm).filter(Farm.farmer_id == fp.id).all() if fp else []
    return {
        "user": {
            "id": user.id,
            "phone": user.phone,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "preferred_language": user.preferred_language,
            "is_verified": user.is_verified,
            "consent_data_sharing": user.consent_data_sharing,
        },
        "farmer_profile": {
            "id": fp.id,
            "state": fp.state,
            "district": fp.district,
            "mandal_taluk": fp.mandal_taluk,
            "village": fp.village,
            "farmer_category": fp.farmer_category,
            "cultivation_status": fp.cultivation_status,
            "kyc_status": fp.kyc_status,
            "aadhaar_masked": f"XXXX-XXXX-{fp.aadhaar_last4}" if fp.aadhaar_last4 else None,
            "farms_count": len(farms),
        } if fp else None,
        "buyer_profile": {
            "id": buyer.id,
            "buyer_type": buyer.buyer_type,
            "business_name": buyer.business_name,
            "state": buyer.state,
            "district": buyer.district,
        } if buyer else None,
    }


@router.patch("/language")
def update_language(preferred_language: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.preferred_language = preferred_language
    db.commit()
    return {"preferred_language": user.preferred_language}


@router.post("/farms", status_code=201)
def create_farm(payload: FarmCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=403, detail="Only farmer accounts can register farms.")
    farm = Farm(
        farmer_id=fp.id,
        farm_name=payload.farm_name,
        total_area_acres=payload.total_area_acres,
        primary_soil_type=payload.primary_soil_type,
        irrigation_facilities=payload.irrigation_facilities,
        ownership_type=payload.ownership_type,
        latitude=payload.latitude,
        longitude=payload.longitude,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return {"id": farm.id, "farm_name": farm.farm_name, "total_area_acres": farm.total_area_acres}


@router.post("/fields", status_code=201)
def create_field(payload: FieldCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    farm = db.query(Farm).filter(Farm.id == payload.farm_id).first()
    if not fp or not farm or farm.farmer_id != fp.id:
        raise HTTPException(status_code=403, detail="Farm not found or access denied.")
    field = FarmField(
        farm_id=farm.id,
        field_name=payload.field_name,
        area_acres=payload.area_acres,
        soil_type=payload.soil_type,
        irrigation_source=payload.irrigation_source,
        soil_health_metrics=payload.soil_health_metrics,
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    return {"id": field.id, "field_name": field.field_name, "area_acres": field.area_acres}


@router.post("/crop-cycles", status_code=201)
def create_crop_cycle(payload: CropCycleCreateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    field = db.query(FarmField).filter(FarmField.id == payload.field_id).first()
    if not fp or not field:
        raise HTTPException(status_code=404, detail="Field or farmer profile not found.")
    farm = db.query(Farm).filter(Farm.id == field.farm_id).first()
    if not farm or farm.farmer_id != fp.id:
        raise HTTPException(status_code=403, detail="Access denied to this farm field.")
    crop = db.query(Crop).filter(Crop.slug == payload.crop_slug).first()
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found in catalog.")
    cycle = CropCycle(
        field_id=field.id,
        farmer_id=fp.id,
        crop_id=crop.id,
        variety=payload.variety,
        season=payload.season,
        sowing_date=payload.sowing_date,
        expected_harvest_date=payload.expected_harvest_date,
        area_acres=payload.area_acres,
    )
    db.add(cycle)
    db.commit()
    db.refresh(cycle)
    return {"id": cycle.id, "crop_slug": crop.slug, "status": cycle.status}
