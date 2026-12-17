from typing import Any


STATIC_DEPARTMENTS: list[dict[str, Any]] = [
    {
        "id": "seeds",
        "department_name": "Seeds Department (Certified Varieties & Seed Care)",
        "badge": "PRIORITY OFFLINE GUIDE",
        "image_url": "/static/images/seeds_guide.jpg",
        "summary": "Choose high-yielding, disease-resistant certified seeds, verify germination before sowing, and apply bio-priming.",
        "seed_types": [
            {
                "crop": "Paddy (Rice)",
                "certified_varieties": ["MTU-1010 (120d)", "BPT-5204 Sona Masoori (145d)", "PR-126 (123d)", "Swarna MTU-7029 (150d)"],
                "seed_rate_per_acre": "20–25 kg (Transplanted) | 8–10 kg (SRI) | 12–15 kg (DSR)",
                "selection_test": "Salt-water flotation: mix 1.6 kg salt in 10 L water; discard floating chaffy seeds, wash heavy sunken seeds 3 times.",
                "treatment": "Trichoderma viride 10 g/kg seed or Pseudomonas fluorescens to prevent blast and sheath blight.",
            },
            {
                "crop": "Pulses (Tur / Red Gram & Bengal Gram)",
                "certified_varieties": ["ICPL-87119 Asha (Wilt resistant)", "BSMR-736", "PRG-176", "JG-11 (Chana)"],
                "seed_rate_per_acre": "4–5 kg (Sole Tur) | 2–3 kg (Intercrop)",
                "selection_test": "Rag-doll 100-seed germination test on wet gunny cloth for 5 days; sow only if germination >= 75%.",
                "treatment": "Rhizobium bio-fertilizer + PSB + Trichoderma 5 g/kg seed for strong root nodulation.",
            },
            {
                "crop": "Sugarcane (Setts)",
                "certified_varieties": ["Co-86032", "Co-0238", "CoM-0265", "CoA-92081"],
                "seed_rate_per_acre": "10,000–12,000 healthy 3-bud setts from 7–8 month nursery crop",
                "selection_test": "Split sample cane lengthwise—reject entire lot if red internal streaks or sour smell appear (Red Rot).",
                "treatment": "Moist Hot Air / Hot Water Treatment (50°C for 2 hrs) + Carbendazim/Trichoderma dip.",
            },
            {
                "crop": "Cotton",
                "certified_varieties": ["BG-II Hybrids (State approved)", "Suraj", "Suvin ELS", "Desi G-Cot"],
                "seed_rate_per_acre": "900 g – 1.35 kg (2–3 packets of 450 g + mandatory refuge non-Bt border packet)",
                "selection_test": "Always verify QR code & expiry on sealed seed packet; keep bill for crop insurance/consumer protection.",
                "treatment": "Pre-treated acid-delinted seed; avoid planting beyond May/June window to curb Pink Bollworm.",
            },
            {
                "crop": "Millets (Ragi / Bajra / Jowar)",
                "certified_varieties": ["GPU-28 (Ragi)", "HHB-67 Improved (Bajra)", "Maldandi M35-1 (Jowar)"],
                "seed_rate_per_acre": "2–4 kg/acre",
                "selection_test": "Clean dry bold grain free of ergot/smut sclerotia.",
                "treatment": "Azospirillum 200 g/acre seed coating for drought resilience.",
            },
        ],
        "key_rules": [
            "Buy Certified (Blue Tag) or Foundation (White Tag) seeds from KVK, State Seed Corp, or RBK.",
            "Never discard your seed purchase bill—it protects your right to compensation if germination fails.",
            "Test 100 seeds in a damp cloth 7 days before monsoon sowing.",
        ],
    },
    {
        "id": "soil_fertilizer",
        "department_name": "Soil & Fertilizer Department",
        "badge": "OFFLINE GUIDE",
        "image_url": "/static/images/crop_paddy.jpg",
        "summary": "Match crops to soil type (Black Cotton, Red Loam, Alluvial, Sandy) and balance NPK using Soil Health Card.",
        "key_rules": [
            "Test soil every 2 years (free under Soil Health Card Scheme) for 12 parameters including Zinc, Boron, pH, Organic Carbon.",
            "Apply Urea in 3 split doses rather than 1 heavy dose—excess nitrogen invites Rice Blast and Brown Plant Hopper.",
            "In red/sandy soils for Groundnut, apply Gypsum 200 kg/acre at flowering for full pod development.",
        ],
    },
    {
        "id": "irrigation",
        "department_name": "Irrigation & Water Management Department",
        "badge": "OFFLINE GUIDE",
        "image_url": "/static/images/weather_advisory.svg",
        "summary": "Save 25–40% water and prevent root rot using Alternate Wetting & Drying (AWD) and drip fertigation.",
        "key_rules": [
            "Wheat: Crown Root Initiation (21 days after sowing) is the single most critical irrigation stage.",
            "Paddy: Maintain 2–5 cm water at tillering & flowering; drain temporarily if BPH hoppers exceed 10/hill.",
            "Sugarcane & Vegetables: Drip irrigation + trash/plastic mulching raises yield 20–30%.",
        ],
    },
    {
        "id": "pest_disease",
        "department_name": "Pest, Disease & CIBRC Pesticide Department",
        "badge": "SAFETY CRITICAL",
        "image_url": "/static/images/disease_leaf_blast.jpg",
        "summary": "Visual identification + Integrated Pest Management (IPM) + verified CIBRC safety rules.",
        "key_rules": [
            "Install 5 pheromone traps/acre and yellow sticky traps before resorting to chemical sprays.",
            "NEVER use banned pesticides (e.g., Monocrotophos on vegetables) and NEVER spray during rain or wind >18 km/h.",
            "Wear nitrile gloves, mask, and goggles; respect Pre-Harvest Interval (PHI) before selling produce.",
        ],
    },
    {
        "id": "harvest_storage",
        "department_name": "Harvesting & Post-Harvest Storage Department",
        "badge": "OFFLINE GUIDE",
        "image_url": "/static/images/marketplace_produce.jpg",
        "summary": "Reduce post-harvest losses from 12% to <2% using proper moisture drying and hermetic storage.",
        "key_rules": [
            "Dry paddy/wheat to 12% moisture and groundnut pods to <8% moisture (prevents toxic aflatoxin).",
            "NEVER use calcium carbide to ripen mangoes or bananas—use approved ethylene chambers.",
            "Standing Sugarcane: DO NOT cut without a confirmed sugar mill cutting order (sucrose drops within 24 hrs).",
        ],
    },
    {
        "id": "machinery_fpo",
        "department_name": "Farm Machinery & FPO Business Department",
        "badge": "BUSINESS GUIDE",
        "image_url": "/static/images/farmer_community.svg",
        "summary": "Pool produce, cut transport costs, and access 40%–80% SMAM mechanization subsidies.",
        "key_rules": [
            "Informal groups can pool produce (e.g., 5 farmers × 2 quintals = 10 quintals) for bulk buyer rates.",
            "Legally registered FPOs/Producer Companies can apply for 80% Custom Hiring Centre grants and APEDA export licenses.",
        ],
    },
]


def get_static_departments(department_id: str | None = None) -> dict[str, Any]:
    items = STATIC_DEPARTMENTS
    if department_id:
        items = [d for d in STATIC_DEPARTMENTS if d["id"] == department_id]
    return {
        "offline_pack_version": "2.0.0",
        "is_offline_ready": True,
        "departments": items,
    }
