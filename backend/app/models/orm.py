import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. users
class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    full_name: Mapped[str] = mapped_column(String(150))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(40), index=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_data_sharing: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    farmer_profile: Mapped["FarmerProfile | None"] = relationship(back_populates="user", uselist=False)
    buyer_profile: Mapped["Buyer | None"] = relationship(back_populates="user", uselist=False)


# 2. farmer_profiles
class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    mandal_taluk: Mapped[str | None] = mapped_column(String(100), nullable=True)
    village: Mapped[str | None] = mapped_column(String(120), nullable=True)
    farmer_category: Mapped[str] = mapped_column(String(30), default="small")
    cultivation_status: Mapped[str] = mapped_column(String(40), default="owner")
    preferred_selling_methods: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["d2c", "mandi"])
    farm_equipment: Mapped[list[str]] = mapped_column(JSON, default=list)
    kyc_status: Mapped[str] = mapped_column(String(30), default="not_submitted")
    aadhaar_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    aadhaar_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    documents_metadata: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user: Mapped["User"] = relationship(back_populates="farmer_profile")
    farms: Mapped[list["Farm"]] = relationship(back_populates="farmer", cascade="all, delete-orphan")


# 3. farms
class Farm(Base):
    __tablename__ = "farms"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), index=True)
    farm_name: Mapped[str] = mapped_column(String(120))
    total_area_acres: Mapped[float] = mapped_column(Float)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    irrigation_facilities: Mapped[list[str]] = mapped_column(JSON, default=list)
    primary_soil_type: Mapped[str] = mapped_column(String(60))
    ownership_type: Mapped[str] = mapped_column(String(40), default="owned")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    farmer: Mapped["FarmerProfile"] = relationship(back_populates="farms")
    fields: Mapped[list["FarmField"]] = relationship(back_populates="farm", cascade="all, delete-orphan")


# 4. farm_fields
class FarmField(Base):
    __tablename__ = "farm_fields"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farm_id: Mapped[str] = mapped_column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), index=True)
    field_name: Mapped[str] = mapped_column(String(100))
    area_acres: Mapped[float] = mapped_column(Float)
    soil_type: Mapped[str] = mapped_column(String(60))
    irrigation_source: Mapped[str] = mapped_column(String(60))
    soil_health_metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    farm: Mapped["Farm"] = relationship(back_populates="fields")


# 5. crops
class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    common_name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(50), index=True)
    local_names: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    suitable_soils: Mapped[list[str]] = mapped_column(JSON, default=list)
    seasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    requires_standing_crop_contract: Mapped[bool] = mapped_column(Boolean, default=False)
    cultivation_guide: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    region_specific_attributes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 6. crop_cycles
class CropCycle(Base):
    __tablename__ = "crop_cycles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    field_id: Mapped[str] = mapped_column(String(36), ForeignKey("farm_fields.id", ondelete="CASCADE"))
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), index=True)
    crop_id: Mapped[str] = mapped_column(String(36), ForeignKey("crops.id"))
    variety: Mapped[str | None] = mapped_column(String(100), nullable=True)
    season: Mapped[str] = mapped_column(String(40))
    sowing_date: Mapped[date] = mapped_column(Date)
    expected_harvest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_harvest_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    area_acres: Mapped[float] = mapped_column(Float)
    growth_stage: Mapped[str] = mapped_column(String(60), default="vegetative")
    status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 7. harvest_records
class HarvestRecord(Base):
    __tablename__ = "harvest_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_cycle_id: Mapped[str] = mapped_column(String(36), ForeignKey("crop_cycles.id", ondelete="CASCADE"))
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), index=True)
    harvest_date: Mapped[date] = mapped_column(Date)
    quantity_kg: Mapped[float] = mapped_column(Float)
    quality_grade: Mapped[str] = mapped_column(String(30), default="A")
    storage_location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 8. agricultural_knowledge
class AgriculturalKnowledge(Base):
    __tablename__ = "agricultural_knowledge"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    pack_version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    category: Mapped[str] = mapped_column(String(60), index=True)
    title: Mapped[str] = mapped_column(String(250))
    content: Mapped[str] = mapped_column(Text)
    source_institution: Mapped[str] = mapped_column(String(150))
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    state_applicability: Mapped[str] = mapped_column(String(80), default="ALL", index=True)
    district_applicability: Mapped[str] = mapped_column(String(80), default="ALL")
    language_code: Mapped[str] = mapped_column(String(10), default="en", index=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    verification_date: Mapped[date] = mapped_column(Date)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True)
    doc_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 9. pest_disease_records
class PestDiseaseRecord(Base):
    __tablename__ = "pest_disease_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_slug: Mapped[str] = mapped_column(String(80), index=True)
    name: Mapped[str] = mapped_column(String(150))
    record_type: Mapped[str] = mapped_column(String(20))
    visual_symptoms: Mapped[list[str]] = mapped_column(JSON, default=list)
    causes: Mapped[str] = mapped_column(Text)
    prevention_measures: Mapped[list[str]] = mapped_column(JSON, default=list)
    immediate_safe_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    ipm_recommendations: Mapped[list[str]] = mapped_column(JSON, default=list)
    expert_escalation_required: Mapped[bool] = mapped_column(Boolean, default=False)
    source_reference: Mapped[str] = mapped_column(String(150))
    verification_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 10. pesticide_reference
class PesticideReference(Base):
    __tablename__ = "pesticide_reference"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    product_name: Mapped[str] = mapped_column(String(150))
    active_ingredient: Mapped[str] = mapped_column(String(150))
    approved_crop: Mapped[str] = mapped_column(String(150), index=True)
    target_pest_or_disease: Mapped[str] = mapped_column(String(150))
    registered_use: Mapped[str] = mapped_column(Text)
    label_application_instructions: Mapped[str] = mapped_column(Text)
    toxicity_class: Mapped[str] = mapped_column(String(40))
    safety_precautions: Mapped[str] = mapped_column(Text)
    protective_equipment: Mapped[str] = mapped_column(Text)
    pre_harvest_interval_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    re_entry_interval_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    storage_disposal_instructions: Mapped[str] = mapped_column(Text)
    pollinator_warning: Mapped[str | None] = mapped_column(Text, nullable=True)
    regulatory_status: Mapped[str] = mapped_column(String(40), index=True)
    reference_source: Mapped[str] = mapped_column(String(150))
    last_verified_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 11. weather_records
class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    forecast_date: Mapped[date] = mapped_column(Date, index=True)
    temperature_min_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_max_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    rain_probability_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed_kmph: Mapped[float | None] = mapped_column(Float, nullable=True)
    extreme_alert: Mapped[str | None] = mapped_column(String(80), nullable=True)
    farmer_advisories: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    source_name: Mapped[str] = mapped_column(String(100))
    is_cached_data: Mapped[bool] = mapped_column(Boolean, default=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 12. market_prices
class MarketPrice(Base):
    __tablename__ = "market_prices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    commodity: Mapped[str] = mapped_column(String(80), index=True)
    variety: Mapped[str | None] = mapped_column(String(80), nullable=True)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    market_name: Mapped[str] = mapped_column(String(120))
    price_date: Mapped[date] = mapped_column(Date, index=True)
    min_price_per_quintal: Mapped[float] = mapped_column(Float)
    max_price_per_quintal: Mapped[float] = mapped_column(Float)
    modal_price_per_quintal: Mapped[float] = mapped_column(Float)
    retail_reference_per_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_name: Mapped[str] = mapped_column(String(80))
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 13. farmer_communities
class FarmerCommunity(Base):
    __tablename__ = "farmer_communities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(150))
    entity_type: Mapped[str] = mapped_column(String(30))  # informal_group | registered_fpo | producer_company
    community_focus: Mapped[str] = mapped_column(String(40), default="farm_and_field")  # farm_and_field | weather_zone | government_schemes | crop_fpo
    invite_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True)
    registration_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_legally_registered_fpo: Mapped[bool] = mapped_column(Boolean, default=False)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    mandal_taluk: Mapped[str | None] = mapped_column(String(100), nullable=True)
    village: Mapped[str | None] = mapped_column(String(120), nullable=True)
    primary_crops: Mapped[list[str]] = mapped_column(JSON, default=list)
    admin_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    shared_resources: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 14. community_members
class CommunityMember(Base):
    __tablename__ = "community_members"
    __table_args__ = (UniqueConstraint("community_id", "user_id", name="uq_community_member"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_communities.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    member_role: Mapped[str] = mapped_column(String(30), default="member")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 15. community_messages
class CommunityMessage(Base):
    __tablename__ = "community_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_communities.id", ondelete="CASCADE"), index=True)
    sender_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    message_type: Mapped[str] = mapped_column(String(20), default="text")
    original_language: Mapped[str] = mapped_column(String(10), default="en")
    content: Mapped[str] = mapped_column(Text)
    voice_audio_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    translations_cache: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 16. pooled_produce_lots
class PooledProduceLot(Base):
    __tablename__ = "pooled_produce_lots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_communities.id", ondelete="CASCADE"), index=True)
    crop_slug: Mapped[str] = mapped_column(String(80))
    quality_grade: Mapped[str] = mapped_column(String(30))
    total_quantity_kg: Mapped[float] = mapped_column(Float)
    target_price_per_kg: Mapped[float] = mapped_column(Float)
    shared_transport_cost: Mapped[float] = mapped_column(Float, default=0.0)
    logistics_expenses: Mapped[float] = mapped_column(Float, default=0.0)
    contributions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    distribution_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(30), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 17. marketplace_products
class MarketplaceProduct(Base):
    __tablename__ = "marketplace_products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("crops.id"), nullable=True)
    product_name: Mapped[str] = mapped_column(String(120))
    unit: Mapped[str] = mapped_column(String(20), default="kg")
    supports_d2c: Mapped[bool] = mapped_column(Boolean, default=True)
    supports_standing_contract: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 18. product_listings
class ProductListing(Base):
    __tablename__ = "product_listings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("farmer_profiles.id"), nullable=True, index=True)
    pooled_lot_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("pooled_produce_lots.id"), nullable=True)
    product_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("marketplace_products.id"), nullable=True)
    crop_name: Mapped[str] = mapped_column(String(100), index=True)
    quantity_kg: Mapped[float] = mapped_column(Float)
    available_quantity_kg: Mapped[float] = mapped_column(Float)
    quality_grade: Mapped[str] = mapped_column(String(30))
    asking_price_per_kg: Mapped[float] = mapped_column(Float)
    ai_suggested_price_per_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    price_benchmark_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    photos: Mapped[list[str]] = mapped_column(JSON, default=list)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    village: Mapped[str | None] = mapped_column(String(120), nullable=True)
    harvest_availability_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), default="active", index=True)
    is_offline_draft: Mapped[bool] = mapped_column(Boolean, default=False)
    client_sync_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 19. buyers
class Buyer(Base):
    __tablename__ = "buyers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    buyer_type: Mapped[str] = mapped_column(String(40), index=True)
    business_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    gst_or_license_ref: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped["User"] = relationship(back_populates="buyer_profile")
    verifications: Mapped[list["BuyerVerification"]] = relationship(back_populates="buyer", cascade="all, delete-orphan")


# 20. buyer_verifications
class BuyerVerification(Base):
    __tablename__ = "buyer_verifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("buyers.id", ondelete="CASCADE"))
    verification_status: Mapped[str] = mapped_column(String(30), default="pending")
    verified_by_admin_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    buyer: Mapped["Buyer"] = relationship(back_populates="verifications")


# 21. purchase_orders
class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("product_listings.id"), index=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("buyers.id"), index=True)
    quantity_kg: Mapped[float] = mapped_column(Float)
    unit_price_per_kg: Mapped[float] = mapped_column(Float)
    total_amount: Mapped[float] = mapped_column(Float)
    delivery_option: Mapped[str] = mapped_column(String(40), default="farm_pickup")
    order_status: Mapped[str] = mapped_column(String(30), default="pending_farmer_approval", index=True)
    server_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    client_sync_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 22. standing_crop_listings
class StandingCropListing(Base):
    __tablename__ = "standing_crop_listings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), index=True)
    crop_name: Mapped[str] = mapped_column(String(100), index=True)
    crop_variety: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str] = mapped_column(String(80), index=True)
    village: Mapped[str] = mapped_column(String(120))
    cultivated_acreage: Mapped[float] = mapped_column(Float)
    planting_date: Mapped[date] = mapped_column(Date)
    growth_stage: Mapped[str] = mapped_column(String(60))
    expected_harvest_date: Mapped[date] = mapped_column(Date, index=True)
    estimated_yield_tonnes: Mapped[float] = mapped_column(Float)
    yield_is_estimate_only: Mapped[bool] = mapped_column(Boolean, default=True)
    irrigation_info: Mapped[str] = mapped_column(String(150))
    crop_condition: Mapped[str] = mapped_column(String(150))
    expected_price_per_tonne: Mapped[float] = mapped_column(Float)
    harvesting_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="open_for_bids", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 23. procurement_bids
class ProcurementBid(Base):
    __tablename__ = "procurement_bids"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    standing_listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("standing_crop_listings.id", ondelete="CASCADE"), index=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("buyers.id"))
    offered_price_per_tonne: Mapped[float] = mapped_column(Float)
    harvesting_responsibility: Mapped[str] = mapped_column(String(30))
    estimated_harvesting_cost_farmer: Mapped[float] = mapped_column(Float, default=0.0)
    transportation_responsibility: Mapped[str] = mapped_column(String(30))
    estimated_transport_cost_farmer: Mapped[float] = mapped_column(Float, default=0.0)
    weighing_conditions: Mapped[str] = mapped_column(Text)
    quality_deduction_terms: Mapped[str] = mapped_column(Text)
    estimated_quality_deduction_pct: Mapped[float] = mapped_column(Float, default=0.0)
    payment_terms: Mapped[str] = mapped_column(Text)
    payment_timeline_days: Mapped[int] = mapped_column(Integer, default=14)
    cancellation_conditions: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="submitted", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 24. crop_contracts
class CropContract(Base):
    __tablename__ = "crop_contracts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    standing_listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("standing_crop_listings.id"))
    accepted_bid_id: Mapped[str] = mapped_column(String(36), ForeignKey("procurement_bids.id"))
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id"))
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("buyers.id"))
    contract_terms_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    estimated_gross_revenue: Mapped[float] = mapped_column(Float)
    estimated_net_realization: Mapped[float] = mapped_column(Float)
    farmer_consulted_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    contract_status: Mapped[str] = mapped_column(String(30), default="active")
    dispute_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    signed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 25. delivery_records
class DeliveryRecord(Base):
    __tablename__ = "delivery_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    purchase_order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("purchase_orders.id"), nullable=True)
    crop_contract_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("crop_contracts.id"), nullable=True)
    transport_provider_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    gross_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    tare_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    net_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    weighbridge_receipt_ref: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(30), default="scheduled")
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 26. payments
class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    purchase_order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("purchase_orders.id"), nullable=True)
    crop_contract_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("crop_contracts.id"), nullable=True)
    payer_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    payee_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    amount_inr: Mapped[float] = mapped_column(Float)
    payment_method: Mapped[str] = mapped_column(String(40), default="upi_escrow")
    payment_status: Mapped[str] = mapped_column(String(30), default="pending")
    server_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    gateway_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 27. expenses
class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_id: Mapped[str] = mapped_column(String(36), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), index=True)
    crop_cycle_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("crop_cycles.id"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(40))
    amount_inr: Mapped[float] = mapped_column(Float)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    entered_via_voice: Mapped[bool] = mapped_column(Boolean, default=False)
    expense_date: Mapped[date] = mapped_column(Date)
    client_sync_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 28. government_schemes
class GovernmentScheme(Base):
    __tablename__ = "government_schemes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    scheme_code: Mapped[str] = mapped_column(String(60), unique=True)
    scheme_name: Mapped[str] = mapped_column(String(200))
    responsible_department: Mapped[str] = mapped_column(String(180))
    state_applicability: Mapped[str] = mapped_column(String(80), default="ALL", index=True)
    eligible_categories: Mapped[list[str]] = mapped_column(JSON, default=list)
    eligibility_rules: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    benefits_summary: Mapped[str] = mapped_column(Text)
    required_documents: Mapped[list[str]] = mapped_column(JSON, default=list)
    application_procedure: Mapped[str] = mapped_column(Text)
    official_application_link: Mapped[str] = mapped_column(Text)
    important_dates: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_verified_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 29. notifications
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(180))
    body: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 30. translations
class Translation(Base):
    __tablename__ = "translations"
    __table_args__ = (UniqueConstraint("source_hash", "source_language", "target_language", name="uq_translation_lookup"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_hash: Mapped[str] = mapped_column(String(64))
    source_language: Mapped[str] = mapped_column(String(10))
    target_language: Mapped[str] = mapped_column(String(10))
    source_text: Mapped[str] = mapped_column(Text)
    translated_text: Mapped[str] = mapped_column(Text)
    domain: Mapped[str] = mapped_column(String(40), default="general")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 31. offline_sync_queue
class OfflineSyncQueue(Base):
    __tablename__ = "offline_sync_queue"
    __table_args__ = (UniqueConstraint("device_id", "client_mutation_id", name="uq_device_mutation"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    device_id: Mapped[str] = mapped_column(String(120))
    client_mutation_id: Mapped[str] = mapped_column(String(120))
    entity_type: Mapped[str] = mapped_column(String(60))
    operation: Mapped[str] = mapped_column(String(20))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    sync_status: Mapped[str] = mapped_column(String(20), default="applied")
    conflict_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 32. audit_logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80))
    target_entity: Mapped[str] = mapped_column(String(60))
    target_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 33. crop_doctor_consultations (Chatbot photo + State & Central Govt Agriculture Doctor Escalation)
class CropDoctorConsultation(Base):
    __tablename__ = "crop_doctor_consultations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    farmer_name: Mapped[str] = mapped_column(String(150), default="Farmer")
    state: Mapped[str] = mapped_column(String(80), default="Andhra Pradesh")
    district: Mapped[str] = mapped_column(String(80), default="Guntur")
    crop_slug: Mapped[str] = mapped_column(String(80), index=True)
    symptoms: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(10), default="en")
    photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_diagnosis: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    routed_to_state_govt: Mapped[bool] = mapped_column(Boolean, default=True)
    routed_to_central_govt: Mapped[bool] = mapped_column(Boolean, default=True)
    state_doctor_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    central_doctor_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    prescribed_pesticides: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommended_fertilizers: Mapped[list[str]] = mapped_column(JSON, default=list)
    weather_based_seeds: Mapped[list[str]] = mapped_column(JSON, default=list)
    consultation_channel: Mapped[str] = mapped_column(String(30), default="govt_doctor")
    responded_by_doctor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="routed_to_govt_doctors", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


# 34. doctor_blogs (Separate Doctor Blog section for crop growing & disease knowledge)
class DoctorBlog(Base):
    __tablename__ = "doctor_blogs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    author_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    author_name: Mapped[str] = mapped_column(String(150))
    title: Mapped[str] = mapped_column(String(220))
    category: Mapped[str] = mapped_column(String(60), default="crop_growth")  # disease_alert | crop_growth | fertilizer_guide | seed_guide
    crop_slug: Mapped[str] = mapped_column(String(80), default="general")
    summary: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    state_applicability: Mapped[str] = mapped_column(String(80), default="ALL")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# 35. farmer_info_requests (Farmers request extra crop-growing info; Doctors send back guides/solutions)
class FarmerInfoRequest(Base):
    __tablename__ = "farmer_info_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    farmer_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    farmer_name: Mapped[str] = mapped_column(String(150))
    state: Mapped[str] = mapped_column(String(80), default="Andhra Pradesh")
    district: Mapped[str] = mapped_column(String(80), default="Guntur")
    crop_slug: Mapped[str] = mapped_column(String(80), default="general")
    question_topic: Mapped[str] = mapped_column(Text)
    doctor_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    replied_by_doctor_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)
