-- ============================================================================
-- FARPRENEUR - Normalized PostgreSQL Database Schema
-- India's AI-Powered, Offline-First Digital Agriculture & Farmer Business OS
-- Covers all 32 core tables with foreign keys, indexes, timestamps & JSONB
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. USERS (RBAC across 13 distinct platform roles)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone VARCHAR(20) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(40) NOT NULL CHECK (role IN (
        'individual_farmer',
        'farmer_group_member',
        'farmer_group_admin',
        'fpo_admin',
        'consumer',
        'retailer',
        'wholesaler',
        'agricultural_processor',
        'sugar_mill_buyer',
        'transport_provider',
        'agricultural_expert',
        'gov_info_admin',
        'platform_admin'
    )),
    preferred_language VARCHAR(10) NOT NULL DEFAULT 'en',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    consent_data_sharing BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_phone ON users(phone);

-- 2. FARMER PROFILES (No Aadhaar required to browse agricultural info)
CREATE TABLE IF NOT EXISTS farmer_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    mandal_taluk VARCHAR(100),
    village VARCHAR(120),
    farmer_category VARCHAR(30) NOT NULL DEFAULT 'small' CHECK (farmer_category IN ('marginal', 'small', 'medium', 'large')),
    cultivation_status VARCHAR(40) NOT NULL DEFAULT 'owner' CHECK (cultivation_status IN ('owner', 'tenant', 'sharecropper', 'family_managed')),
    preferred_selling_methods JSONB NOT NULL DEFAULT '["d2c", "mandi"]'::jsonb,
    farm_equipment JSONB NOT NULL DEFAULT '[]'::jsonb,
    kyc_status VARCHAR(30) NOT NULL DEFAULT 'not_submitted' CHECK (kyc_status IN ('not_submitted', 'optional_pending', 'verified')),
    documents_metadata JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_farmer_profiles_location ON farmer_profiles(state, district, mandal_taluk);

-- 3. FARMS
CREATE TABLE IF NOT EXISTS farms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    farm_name VARCHAR(120) NOT NULL,
    total_area_acres NUMERIC(10, 2) NOT NULL CHECK (total_area_acres > 0),
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    irrigation_facilities JSONB NOT NULL DEFAULT '[]'::jsonb,
    primary_soil_type VARCHAR(60) NOT NULL,
    ownership_type VARCHAR(40) NOT NULL DEFAULT 'owned',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_farms_farmer_id ON farms(farmer_id);

-- 4. FARM FIELDS (Multiple field registration per farm)
CREATE TABLE IF NOT EXISTS farm_fields (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    field_name VARCHAR(100) NOT NULL,
    area_acres NUMERIC(8, 2) NOT NULL CHECK (area_acres > 0),
    soil_type VARCHAR(60) NOT NULL,
    irrigation_source VARCHAR(60) NOT NULL,
    soil_health_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_farm_fields_farm_id ON farm_fields(farm_id);

-- 5. CROPS (Master crop catalog with flexible region-specific attributes)
CREATE TABLE IF NOT EXISTS crops (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug VARCHAR(80) UNIQUE NOT NULL,
    common_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    local_names JSONB NOT NULL DEFAULT '{}'::jsonb,
    suitable_soils JSONB NOT NULL DEFAULT '[]'::jsonb,
    seasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    requires_standing_crop_contract BOOLEAN NOT NULL DEFAULT FALSE,
    cultivation_guide JSONB NOT NULL DEFAULT '{}'::jsonb,
    region_specific_attributes JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_crops_category ON crops(category);

-- 6. CROP CYCLES
CREATE TABLE IF NOT EXISTS crop_cycles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    field_id UUID NOT NULL REFERENCES farm_fields(id) ON DELETE CASCADE,
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    crop_id UUID NOT NULL REFERENCES crops(id),
    variety VARCHAR(100),
    season VARCHAR(40) NOT NULL CHECK (season IN ('kharif', 'rabi', 'zaid', 'perennial')),
    sowing_date DATE NOT NULL,
    expected_harvest_date DATE,
    actual_harvest_date DATE,
    area_acres NUMERIC(8, 2) NOT NULL CHECK (area_acres > 0),
    growth_stage VARCHAR(60) NOT NULL DEFAULT 'vegetative',
    status VARCHAR(30) NOT NULL DEFAULT 'active' CHECK (status IN ('planned', 'active', 'contracted', 'harvested', 'closed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_crop_cycles_farmer ON crop_cycles(farmer_id, status);

-- 7. HARVEST RECORDS
CREATE TABLE IF NOT EXISTS harvest_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    crop_cycle_id UUID NOT NULL REFERENCES crop_cycles(id) ON DELETE CASCADE,
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    harvest_date DATE NOT NULL,
    quantity_kg NUMERIC(12, 2) NOT NULL CHECK (quantity_kg >= 0),
    quality_grade VARCHAR(30) NOT NULL DEFAULT 'A',
    storage_location VARCHAR(120),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_harvest_records_farmer ON harvest_records(farmer_id, harvest_date);

-- 8. AGRICULTURAL KNOWLEDGE (RAG source governance & offline packs)
CREATE TABLE IF NOT EXISTS agricultural_knowledge (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pack_version VARCHAR(20) NOT NULL DEFAULT '1.0.0',
    category VARCHAR(60) NOT NULL,
    title VARCHAR(250) NOT NULL,
    content TEXT NOT NULL,
    source_institution VARCHAR(150) NOT NULL,
    source_url TEXT,
    state_applicability VARCHAR(80) NOT NULL DEFAULT 'ALL',
    district_applicability VARCHAR(80) NOT NULL DEFAULT 'ALL',
    language_code VARCHAR(10) NOT NULL DEFAULT 'en',
    publication_date DATE,
    verification_date DATE NOT NULL,
    is_official BOOLEAN NOT NULL DEFAULT TRUE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_agri_knowledge_cat_state ON agricultural_knowledge(category, state_applicability, language_code);

-- 9. PEST & DISEASE RECORDS
CREATE TABLE IF NOT EXISTS pest_disease_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    crop_slug VARCHAR(80) NOT NULL,
    name VARCHAR(150) NOT NULL,
    record_type VARCHAR(20) NOT NULL CHECK (record_type IN ('disease', 'pest', 'deficiency')),
    visual_symptoms JSONB NOT NULL DEFAULT '[]'::jsonb,
    causes TEXT NOT NULL,
    prevention_measures JSONB NOT NULL DEFAULT '[]'::jsonb,
    immediate_safe_actions JSONB NOT NULL DEFAULT '[]'::jsonb,
    ipm_recommendations JSONB NOT NULL DEFAULT '[]'::jsonb,
    expert_escalation_required BOOLEAN NOT NULL DEFAULT FALSE,
    source_reference VARCHAR(150) NOT NULL,
    verification_date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_pest_disease_crop ON pest_disease_records(crop_slug);

-- 10. PESTICIDE REFERENCE (Regulatory-verified labels only; never invent dosages)
CREATE TABLE IF NOT EXISTS pesticide_reference (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_name VARCHAR(150) NOT NULL,
    active_ingredient VARCHAR(150) NOT NULL,
    approved_crop VARCHAR(100) NOT NULL,
    target_pest_or_disease VARCHAR(150) NOT NULL,
    registered_use TEXT NOT NULL,
    label_application_instructions TEXT NOT NULL,
    toxicity_class VARCHAR(40) NOT NULL,
    safety_precautions TEXT NOT NULL,
    protective_equipment TEXT NOT NULL,
    pre_harvest_interval_days INTEGER,
    re_entry_interval_hours INTEGER,
    storage_disposal_instructions TEXT NOT NULL,
    pollinator_warning TEXT,
    regulatory_status VARCHAR(40) NOT NULL CHECK (regulatory_status IN ('approved', 'restricted', 'banned')),
    reference_source VARCHAR(150) NOT NULL,
    last_verified_date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_pesticide_crop_status ON pesticide_reference(approved_crop, regulatory_status);

-- 11. WEATHER RECORDS (Prioritizing IMD, explicit live vs cached flags)
CREATE TABLE IF NOT EXISTS weather_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    forecast_date DATE NOT NULL,
    temperature_min_c NUMERIC(5, 2),
    temperature_max_c NUMERIC(5, 2),
    humidity_pct NUMERIC(5, 2),
    rain_probability_pct NUMERIC(5, 2),
    rainfall_mm NUMERIC(7, 2),
    wind_speed_kmph NUMERIC(5, 2),
    extreme_alert VARCHAR(80),
    farmer_advisories JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_name VARCHAR(100) NOT NULL,
    is_cached_data BOOLEAN NOT NULL DEFAULT FALSE,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_weather_location_date ON weather_records(state, district, forecast_date);

-- 12. MARKET PRICES (Agmarknet / e-NAM with strict freshness metadata)
CREATE TABLE IF NOT EXISTS market_prices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    commodity VARCHAR(80) NOT NULL,
    variety VARCHAR(80),
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    market_name VARCHAR(120) NOT NULL,
    price_date DATE NOT NULL,
    min_price_per_quintal NUMERIC(10, 2) NOT NULL,
    max_price_per_quintal NUMERIC(10, 2) NOT NULL,
    modal_price_per_quintal NUMERIC(10, 2) NOT NULL,
    retail_reference_per_kg NUMERIC(10, 2),
    source_name VARCHAR(80) NOT NULL,
    is_sample_data BOOLEAN NOT NULL DEFAULT FALSE,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_market_prices_lookup ON market_prices(commodity, state, district, price_date DESC);

-- 13. FARMER COMMUNITIES (Explicitly separates informal groups from registered FPOs)
CREATE TABLE IF NOT EXISTS farmer_communities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(150) NOT NULL,
    entity_type VARCHAR(30) NOT NULL CHECK (entity_type IN ('informal_group', 'registered_fpo', 'producer_company')),
    community_focus VARCHAR(40) NOT NULL DEFAULT 'farm_and_field' CHECK (community_focus IN ('farm_and_field', 'weather_zone', 'government_schemes', 'crop_fpo')),
    invite_code VARCHAR(32) UNIQUE,
    is_private BOOLEAN NOT NULL DEFAULT TRUE,
    registration_number VARCHAR(100),
    is_legally_registered_fpo BOOLEAN NOT NULL DEFAULT FALSE,
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    mandal_taluk VARCHAR(100),
    village VARCHAR(120),
    primary_crops JSONB NOT NULL DEFAULT '[]'::jsonb,
    admin_user_id UUID NOT NULL REFERENCES users(id),
    shared_resources JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_fpo_registration CHECK (
        (is_legally_registered_fpo = FALSE AND entity_type = 'informal_group') OR
        (is_legally_registered_fpo = TRUE AND registration_number IS NOT NULL)
    )
);
CREATE INDEX idx_communities_location ON farmer_communities(state, district);

-- 14. COMMUNITY MEMBERS
CREATE TABLE IF NOT EXISTS community_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    community_id UUID NOT NULL REFERENCES farmer_communities(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    member_role VARCHAR(30) NOT NULL DEFAULT 'member' CHECK (member_role IN ('member', 'board_director', 'admin')),
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (community_id, user_id)
);

-- 15. COMMUNITY MESSAGES (Multilingual + voice support)
CREATE TABLE IF NOT EXISTS community_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    community_id UUID NOT NULL REFERENCES farmer_communities(id) ON DELETE CASCADE,
    sender_user_id UUID NOT NULL REFERENCES users(id),
    message_type VARCHAR(20) NOT NULL DEFAULT 'text' CHECK (message_type IN ('text', 'voice', 'announcement', 'planning')),
    original_language VARCHAR(10) NOT NULL DEFAULT 'en',
    content TEXT NOT NULL,
    voice_audio_url TEXT,
    translations_cache JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_community_messages_comm ON community_messages(community_id, created_at DESC);

-- 16. POOLED PRODUCE LOTS (Collective selling & transparent revenue split)
CREATE TABLE IF NOT EXISTS pooled_produce_lots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    community_id UUID NOT NULL REFERENCES farmer_communities(id) ON DELETE CASCADE,
    crop_slug VARCHAR(80) NOT NULL,
    quality_grade VARCHAR(30) NOT NULL,
    total_quantity_kg NUMERIC(12, 2) NOT NULL CHECK (total_quantity_kg > 0),
    target_price_per_kg NUMERIC(10, 2) NOT NULL,
    shared_transport_cost NUMERIC(10, 2) NOT NULL DEFAULT 0,
    logistics_expenses NUMERIC(10, 2) NOT NULL DEFAULT 0,
    contributions JSONB NOT NULL DEFAULT '[]'::jsonb,
    distribution_breakdown JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(30) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'listed', 'sold', 'settled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 17. MARKETPLACE PRODUCTS
CREATE TABLE IF NOT EXISTS marketplace_products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    crop_id UUID REFERENCES crops(id),
    product_name VARCHAR(120) NOT NULL,
    unit VARCHAR(20) NOT NULL DEFAULT 'kg',
    supports_d2c BOOLEAN NOT NULL DEFAULT TRUE,
    supports_standing_contract BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 18. PRODUCT LISTINGS (Harvested Produce D2C)
CREATE TABLE IF NOT EXISTS product_listings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_id UUID REFERENCES farmer_profiles(id),
    pooled_lot_id UUID REFERENCES pooled_produce_lots(id),
    product_id UUID REFERENCES marketplace_products(id),
    crop_name VARCHAR(100) NOT NULL,
    quantity_kg NUMERIC(12, 2) NOT NULL CHECK (quantity_kg > 0),
    available_quantity_kg NUMERIC(12, 2) NOT NULL CHECK (available_quantity_kg >= 0),
    quality_grade VARCHAR(30) NOT NULL,
    asking_price_per_kg NUMERIC(10, 2) NOT NULL CHECK (asking_price_per_kg > 0),
    ai_suggested_price_per_kg NUMERIC(10, 2),
    price_benchmark_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    photos JSONB NOT NULL DEFAULT '[]'::jsonb,
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    village VARCHAR(120),
    harvest_availability_date DATE NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'active' CHECK (status IN ('draft', 'active', 'partially_sold', 'sold_out', 'cancelled')),
    is_offline_draft BOOLEAN NOT NULL DEFAULT FALSE,
    client_sync_id VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_product_listings_loc ON product_listings(state, district, status);

-- 19. BUYERS
CREATE TABLE IF NOT EXISTS buyers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    buyer_type VARCHAR(40) NOT NULL CHECK (buyer_type IN (
        'individual_consumer', 'restaurant', 'retail_shop', 'grocery_store',
        'wholesaler', 'agricultural_processor', 'sugar_mill', 'verified_contractor',
        'industrial_buyer', 'bulk_procurement_company', 'exporter'
    )),
    business_name VARCHAR(180),
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    gst_or_license_ref VARCHAR(80),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 20. BUYER VERIFICATIONS
CREATE TABLE IF NOT EXISTS buyer_verifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    buyer_id UUID NOT NULL REFERENCES buyers(id) ON DELETE CASCADE,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'rejected', 'suspended')),
    verified_by_admin_id UUID REFERENCES users(id),
    verification_notes TEXT,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 21. PURCHASE ORDERS (Never confirmed/paid from offline draft without server verification)
CREATE TABLE IF NOT EXISTS purchase_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    listing_id UUID NOT NULL REFERENCES product_listings(id),
    buyer_id UUID NOT NULL REFERENCES buyers(id),
    quantity_kg NUMERIC(12, 2) NOT NULL CHECK (quantity_kg > 0),
    unit_price_per_kg NUMERIC(10, 2) NOT NULL,
    total_amount NUMERIC(14, 2) NOT NULL,
    delivery_option VARCHAR(40) NOT NULL DEFAULT 'farm_pickup',
    order_status VARCHAR(30) NOT NULL DEFAULT 'pending_farmer_approval' CHECK (order_status IN (
        'offline_draft', 'pending_farmer_approval', 'accepted', 'rejected',
        'in_transit', 'delivered', 'cancelled', 'disputed'
    )),
    server_verified BOOLEAN NOT NULL DEFAULT TRUE,
    client_sync_id VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_purchase_orders_listing ON purchase_orders(listing_id, order_status);

-- 22. STANDING CROP LISTINGS (Mandatory pre-harvest contract module)
CREATE TABLE IF NOT EXISTS standing_crop_listings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    crop_name VARCHAR(100) NOT NULL,
    crop_variety VARCHAR(100),
    state VARCHAR(80) NOT NULL,
    district VARCHAR(80) NOT NULL,
    village VARCHAR(120) NOT NULL,
    cultivated_acreage NUMERIC(10, 2) NOT NULL CHECK (cultivated_acreage > 0),
    planting_date DATE NOT NULL,
    growth_stage VARCHAR(60) NOT NULL,
    expected_harvest_date DATE NOT NULL,
    estimated_yield_tonnes NUMERIC(10, 2) NOT NULL CHECK (estimated_yield_tonnes > 0),
    yield_is_estimate_only BOOLEAN NOT NULL DEFAULT TRUE,
    irrigation_info VARCHAR(150) NOT NULL,
    crop_condition VARCHAR(150) NOT NULL,
    expected_price_per_tonne NUMERIC(10, 2) NOT NULL,
    harvesting_requirements TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'open_for_bids' CHECK (status IN ('open_for_bids', 'under_negotiation', 'contracted', 'harvesting', 'completed', 'cancelled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_standing_crop_loc ON standing_crop_listings(crop_name, state, district, expected_harvest_date);

-- 23. PROCUREMENT BIDS (Sugar mills, processors, contractors)
CREATE TABLE IF NOT EXISTS procurement_bids (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    standing_listing_id UUID NOT NULL REFERENCES standing_crop_listings(id) ON DELETE CASCADE,
    buyer_id UUID NOT NULL REFERENCES buyers(id),
    offered_price_per_tonne NUMERIC(10, 2) NOT NULL CHECK (offered_price_per_tonne > 0),
    harvesting_responsibility VARCHAR(30) NOT NULL CHECK (harvesting_responsibility IN ('buyer', 'farmer', 'shared')),
    estimated_harvesting_cost_farmer NUMERIC(12, 2) NOT NULL DEFAULT 0,
    transportation_responsibility VARCHAR(30) NOT NULL CHECK (transportation_responsibility IN ('buyer', 'farmer', 'shared')),
    estimated_transport_cost_farmer NUMERIC(12, 2) NOT NULL DEFAULT 0,
    weighing_conditions TEXT NOT NULL,
    quality_deduction_terms TEXT NOT NULL,
    estimated_quality_deduction_pct NUMERIC(5, 2) NOT NULL DEFAULT 0,
    payment_terms TEXT NOT NULL,
    payment_timeline_days INTEGER NOT NULL DEFAULT 14,
    cancellation_conditions TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'negotiating', 'accepted', 'rejected', 'withdrawn')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_procurement_bids_listing ON procurement_bids(standing_listing_id, status);

-- 24. CROP CONTRACTS (Documented agreements with farmer protections)
CREATE TABLE IF NOT EXISTS crop_contracts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    standing_listing_id UUID NOT NULL REFERENCES standing_crop_listings(id),
    accepted_bid_id UUID NOT NULL REFERENCES procurement_bids(id),
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id),
    buyer_id UUID NOT NULL REFERENCES buyers(id),
    contract_terms_snapshot JSONB NOT NULL,
    estimated_gross_revenue NUMERIC(14, 2) NOT NULL,
    estimated_net_realization NUMERIC(14, 2) NOT NULL,
    farmer_consulted_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    contract_status VARCHAR(30) NOT NULL DEFAULT 'active' CHECK (contract_status IN ('active', 'in_harvest', 'delivered', 'settled', 'disputed', 'cancelled')),
    dispute_reason TEXT,
    signed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 25. DELIVERY RECORDS (Weighing & logistics tracking)
CREATE TABLE IF NOT EXISTS delivery_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    purchase_order_id UUID REFERENCES purchase_orders(id),
    crop_contract_id UUID REFERENCES crop_contracts(id),
    transport_provider_id UUID REFERENCES users(id),
    gross_weight_kg NUMERIC(12, 2),
    tare_weight_kg NUMERIC(12, 2),
    net_weight_kg NUMERIC(12, 2),
    weighbridge_receipt_ref VARCHAR(120),
    delivery_status VARCHAR(30) NOT NULL DEFAULT 'scheduled' CHECK (delivery_status IN ('scheduled', 'dispatched', 'weighed', 'delivered', 'disputed')),
    dispatched_at TIMESTAMPTZ,
    delivered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 26. PAYMENTS (Server-verified settlements)
CREATE TABLE IF NOT EXISTS payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    purchase_order_id UUID REFERENCES purchase_orders(id),
    crop_contract_id UUID REFERENCES crop_contracts(id),
    payer_user_id UUID NOT NULL REFERENCES users(id),
    payee_user_id UUID NOT NULL REFERENCES users(id),
    amount_inr NUMERIC(14, 2) NOT NULL CHECK (amount_inr >= 0),
    payment_method VARCHAR(40) NOT NULL DEFAULT 'upi_escrow',
    payment_status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (payment_status IN ('pending', 'escrow_held', 'released', 'failed', 'refunded')),
    server_verified BOOLEAN NOT NULL DEFAULT TRUE,
    gateway_reference VARCHAR(120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 27. EXPENSES (Farm business accounting)
CREATE TABLE IF NOT EXISTS expenses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_id UUID NOT NULL REFERENCES farmer_profiles(id) ON DELETE CASCADE,
    crop_cycle_id UUID REFERENCES crop_cycles(id),
    category VARCHAR(40) NOT NULL CHECK (category IN (
        'seed', 'fertilizer', 'pesticide', 'labour', 'irrigation',
        'machinery_rental', 'transportation', 'storage', 'loan_interest', 'other'
    )),
    amount_inr NUMERIC(12, 2) NOT NULL CHECK (amount_inr >= 0),
    description TEXT,
    entered_via_voice BOOLEAN NOT NULL DEFAULT FALSE,
    expense_date DATE NOT NULL,
    client_sync_id VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_expenses_farmer_cycle ON expenses(farmer_id, crop_cycle_id);

-- 28. GOVERNMENT SCHEMES
CREATE TABLE IF NOT EXISTS government_schemes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scheme_code VARCHAR(60) UNIQUE NOT NULL,
    scheme_name VARCHAR(200) NOT NULL,
    responsible_department VARCHAR(180) NOT NULL,
    state_applicability VARCHAR(80) NOT NULL DEFAULT 'ALL',
    eligible_categories JSONB NOT NULL DEFAULT '[]'::jsonb,
    eligibility_rules JSONB NOT NULL DEFAULT '{}'::jsonb,
    benefits_summary TEXT NOT NULL,
    required_documents JSONB NOT NULL DEFAULT '[]'::jsonb,
    application_procedure TEXT NOT NULL,
    official_application_link TEXT NOT NULL,
    important_dates TEXT,
    last_verified_date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 29. NOTIFICATIONS
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category VARCHAR(40) NOT NULL,
    title VARCHAR(180) NOT NULL,
    body TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_notifications_user ON notifications(user_id, is_read);

-- 30. TRANSLATIONS (Multilingual agricultural terms & cached translations)
CREATE TABLE IF NOT EXISTS translations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_hash VARCHAR(64) NOT NULL,
    source_language VARCHAR(10) NOT NULL,
    target_language VARCHAR(10) NOT NULL,
    source_text TEXT NOT NULL,
    translated_text TEXT NOT NULL,
    domain VARCHAR(40) NOT NULL DEFAULT 'general',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_hash, source_language, target_language)
);

-- 31. OFFLINE SYNC QUEUE (Idempotent server-side tracking)
CREATE TABLE IF NOT EXISTS offline_sync_queue (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    device_id VARCHAR(120) NOT NULL,
    client_mutation_id VARCHAR(120) NOT NULL,
    entity_type VARCHAR(60) NOT NULL,
    operation VARCHAR(20) NOT NULL CHECK (operation IN ('create', 'update', 'delete')),
    payload JSONB NOT NULL,
    sync_status VARCHAR(20) NOT NULL DEFAULT 'applied' CHECK (sync_status IN ('applied', 'conflict', 'rejected')),
    conflict_details TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (device_id, client_mutation_id)
);

-- 32. AUDIT LOGS (Security, compliance, dispute & admin actions)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    actor_user_id UUID REFERENCES users(id),
    action VARCHAR(80) NOT NULL,
    target_entity VARCHAR(60) NOT NULL,
    target_id VARCHAR(80),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_logs_actor ON audit_logs(actor_user_id, created_at DESC);

-- 33. CROP DOCTOR CONSULTATIONS (Chatbot photo + State & Central Govt Doctor escalation)
CREATE TABLE IF NOT EXISTS crop_doctor_consultations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_user_id UUID REFERENCES users(id),
    farmer_name VARCHAR(150) NOT NULL DEFAULT 'Farmer',
    state VARCHAR(80) NOT NULL DEFAULT 'Andhra Pradesh',
    district VARCHAR(80) NOT NULL DEFAULT 'Guntur',
    crop_slug VARCHAR(80) NOT NULL,
    symptoms TEXT NOT NULL,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    photo_url TEXT,
    ai_diagnosis JSONB NOT NULL DEFAULT '{}'::jsonb,
    routed_to_state_govt BOOLEAN NOT NULL DEFAULT TRUE,
    routed_to_central_govt BOOLEAN NOT NULL DEFAULT TRUE,
    state_doctor_response TEXT,
    central_doctor_response TEXT,
    prescribed_pesticides JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommended_fertilizers JSONB NOT NULL DEFAULT '[]'::jsonb,
    weather_based_seeds JSONB NOT NULL DEFAULT '[]'::jsonb,
    consultation_channel VARCHAR(30) NOT NULL DEFAULT 'govt_doctor',
    responded_by_doctor_id UUID REFERENCES users(id),
    status VARCHAR(30) NOT NULL DEFAULT 'routed_to_govt_doctors',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_crop_doctor_consultations_status ON crop_doctor_consultations(status, created_at DESC);

-- 34. DOCTOR BLOGS (Additional crop-growing & disease guidance published by Govt Doctors)
CREATE TABLE IF NOT EXISTS doctor_blogs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    author_user_id UUID NOT NULL REFERENCES users(id),
    author_name VARCHAR(150) NOT NULL,
    title VARCHAR(220) NOT NULL,
    category VARCHAR(60) NOT NULL DEFAULT 'crop_growth',
    crop_slug VARCHAR(80) NOT NULL DEFAULT 'general',
    summary TEXT NOT NULL,
    content TEXT NOT NULL,
    state_applicability VARCHAR(80) NOT NULL DEFAULT 'ALL',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 35. FARMER INFO REQUESTS (Farmers request additional growing guidance from Doctors)
CREATE TABLE IF NOT EXISTS farmer_info_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_user_id UUID NOT NULL REFERENCES users(id),
    farmer_name VARCHAR(150) NOT NULL,
    state VARCHAR(80) NOT NULL DEFAULT 'Andhra Pradesh',
    district VARCHAR(80) NOT NULL DEFAULT 'Guntur',
    crop_slug VARCHAR(80) NOT NULL DEFAULT 'general',
    question_topic TEXT NOT NULL,
    doctor_reply TEXT,
    replied_by_doctor_name VARCHAR(150),
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
