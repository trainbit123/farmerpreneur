from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    phone: str = Field(min_length=8, max_length=20)
    email: str | None = None
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=6, max_length=128)
    aadhaar_number: str | None = None
    role: str = "individual_farmer"
    preferred_language: str = "en"
    consent_data_sharing: bool = False
    state: str = "Andhra Pradesh"
    district: str = "Guntur"
    mandal_taluk: str | None = None
    village: str | None = None
    farmer_category: str = "small"
    cultivation_status: str = "owner"
    buyer_type: str | None = None
    business_name: str | None = None


class LoginRequest(BaseModel):
    phone: str
    password: str
    full_name: str | None = None
    email: str | None = None
    aadhaar_number: str | None = None
    preferred_language: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: str
    full_name: str
    preferred_language: str


class FarmCreateRequest(BaseModel):
    farm_name: str
    total_area_acres: float = Field(gt=0)
    primary_soil_type: str
    irrigation_facilities: list[str] = Field(default_factory=list)
    ownership_type: str = "owned"
    latitude: float | None = None
    longitude: float | None = None


class FieldCreateRequest(BaseModel):
    farm_id: str
    field_name: str
    area_acres: float = Field(gt=0)
    soil_type: str
    irrigation_source: str
    soil_health_metrics: dict[str, Any] = Field(default_factory=dict)


class CropCycleCreateRequest(BaseModel):
    field_id: str
    crop_slug: str
    variety: str | None = None
    season: str = "kharif"
    sowing_date: date
    expected_harvest_date: date | None = None
    area_acres: float = Field(gt=0)


class HarvestListingCreateRequest(BaseModel):
    crop_name: str
    quantity_kg: float = Field(gt=0)
    quality_grade: str = "A"
    asking_price_per_kg: float | None = Field(default=None, gt=0)
    state: str
    district: str
    village: str | None = None
    harvest_availability_date: date
    photos: list[str] = Field(default_factory=list)
    is_offline_draft: bool = False
    client_sync_id: str | None = None


class PurchaseOrderCreateRequest(BaseModel):
    listing_id: str
    quantity_kg: float = Field(gt=0)
    delivery_option: str = "farm_pickup"
    client_sync_id: str | None = None


class OrderDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(accept|reject)$")


class StandingCropListingCreateRequest(BaseModel):
    crop_name: str
    crop_variety: str | None = None
    state: str
    district: str
    village: str
    cultivated_acreage: float = Field(gt=0)
    planting_date: date
    growth_stage: str
    expected_harvest_date: date
    estimated_yield_tonnes: float = Field(gt=0)
    irrigation_info: str
    crop_condition: str
    expected_price_per_tonne: float = Field(gt=0)
    harvesting_requirements: str | None = None


class ProcurementBidCreateRequest(BaseModel):
    standing_listing_id: str
    offered_price_per_tonne: float = Field(gt=0)
    harvesting_responsibility: str = Field(pattern="^(buyer|farmer|shared)$")
    estimated_harvesting_cost_farmer: float = Field(default=0.0, ge=0)
    transportation_responsibility: str = Field(pattern="^(buyer|farmer|shared)$")
    estimated_transport_cost_farmer: float = Field(default=0.0, ge=0)
    weighing_conditions: str
    quality_deduction_terms: str
    estimated_quality_deduction_pct: float = Field(default=0.0, ge=0, le=50)
    payment_terms: str
    payment_timeline_days: int = Field(default=14, ge=0, le=180)
    cancellation_conditions: str


class ContractAcceptRequest(BaseModel):
    bid_id: str
    farmer_consulted_confirmed: bool = False


class ContractDisputeRequest(BaseModel):
    action: str = Field(pattern="^(dispute|cancel)$")
    reason: str = Field(min_length=5)


class CommunityCreateRequest(BaseModel):
    name: str
    entity_type: str = Field(pattern="^(informal_group|registered_fpo|producer_company)$")
    community_focus: str = Field(default="farm_and_field", pattern="^(farm_and_field|weather_zone|government_schemes|crop_fpo)$")
    is_private: bool = True
    registration_number: str | None = None
    state: str
    district: str
    mandal_taluk: str | None = None
    village: str | None = None
    primary_crops: list[str] = Field(default_factory=list)

    @field_validator("registration_number")
    @classmethod
    def check_fpo_reg(cls, v: str | None, info) -> str | None:
        return v


class CommunityMessageCreateRequest(BaseModel):
    content: str = Field(min_length=1)
    message_type: str = "text"
    original_language: str = "en"
    target_language: str | None = None


class PooledLotContribution(BaseModel):
    farmer_user_id: str
    farmer_name: str
    quantity_kg: float = Field(gt=0)


class PooledLotCreateRequest(BaseModel):
    community_id: str
    crop_slug: str
    quality_grade: str = "A"
    target_price_per_kg: float = Field(gt=0)
    shared_transport_cost: float = Field(default=0.0, ge=0)
    logistics_expenses: float = Field(default=0.0, ge=0)
    contributions: list[PooledLotContribution] = Field(min_length=1)


class ExpenseCreateRequest(BaseModel):
    crop_cycle_id: str | None = None
    category: str
    amount_inr: float = Field(ge=0)
    description: str | None = None
    entered_via_voice: bool = False
    expense_date: date
    client_sync_id: str | None = None


class VoiceQueryRequest(BaseModel):
    query: str = Field(min_length=1)
    language: str = "en"
    state: str | None = None
    district: str | None = None


class CropDoctorRequest(BaseModel):
    crop_slug: str
    symptoms: str = Field(min_length=2)
    image_hint: str | None = None
    language: str = "en"


class CropDoctorConsultRequest(BaseModel):
    crop_slug: str = "general"
    symptoms: str = Field(default="")
    language: str = "en"
    state: str = "Andhra Pradesh"
    district: str = "Guntur"
    consultation_channel: str = Field(default="govt_doctor", pattern="^(ai_doctor|govt_doctor|both)$")
    photo_base64: str | None = None
    photo_filename: str | None = None


class DoctorRespondRequest(BaseModel):
    doctor_tier: str = Field(pattern="^(state_govt|central_govt)$")
    diagnosis_and_advice: str = Field(min_length=5)
    prescribed_pesticides: list[str] = Field(default_factory=list)
    recommended_fertilizers: list[str] = Field(default_factory=list)
    weather_based_seeds: list[str] = Field(default_factory=list)


class RazorpayOrderRequest(BaseModel):
    purchase_order_id: str | None = None
    crop_contract_id: str | None = None
    amount_inr: float = Field(gt=0)


class DoctorBlogCreateRequest(BaseModel):
    title: str = Field(min_length=4, max_length=220)
    category: str = Field(default="crop_growth")
    crop_slug: str = "general"
    summary: str = Field(min_length=5)
    content: str = Field(min_length=10)
    state_applicability: str = "ALL"


class FarmerInfoRequestCreate(BaseModel):
    crop_slug: str = "general"
    question_topic: str = Field(min_length=4)
    state: str = "Andhra Pradesh"
    district: str = "Guntur"


class DoctorInfoReplyRequest(BaseModel):
    reply_text: str = Field(min_length=5)


class VoiceAnalyzeRequest(BaseModel):
    spoken_text: str = Field(min_length=1)
    language: str = "en"
    context: str = "search"  # search | doctor | chat


class OfflineSyncMutation(BaseModel):
    client_mutation_id: str
    entity_type: str
    operation: str = Field(pattern="^(create|update|delete)$")
    payload: dict[str, Any]
    client_timestamp: datetime | None = None


class OfflineSyncBatchRequest(BaseModel):
    device_id: str
    changes: list[OfflineSyncMutation]


class AdminVerificationDecision(BaseModel):
    status: str = Field(pattern="^(verified|rejected|suspended)$")
    notes: str = ""
