from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import Crop


def get_crop_information(
    db: Session,
    crop: str,
    state: str | None = None,
    district: str | None = None,
) -> dict[str, Any] | None:
    """Retrieve complete agronomic guide for a crop with regional context."""
    q = crop.strip().lower()
    crops = db.query(Crop).all()
    matched: Crop | None = None
    for item in crops:
        if item.slug.lower() == q or q in item.common_name.lower():
            matched = item
            break
        for local in (item.local_names or {}).values():
            if q in local.lower():
                matched = item
                break
        if matched:
            break

    if not matched:
        return None

    guide = dict(matched.cultivation_guide or {})
    states_major = guide.get("states_major", [])
    regional_note = (
        f"{matched.common_name} is widely cultivated in {state}."
        if state and any(state.lower() == s.lower() for s in states_major)
        else f"Verify local {district or state or 'KVK'} sowing calendar and soil suitability before planting."
    )

    return {
        "slug": matched.slug,
        "common_name": matched.common_name,
        "category": matched.category,
        "local_names": matched.local_names,
        "suitable_soils": matched.suitable_soils,
        "seasons": matched.seasons,
        "requires_standing_crop_contract": matched.requires_standing_crop_contract,
        "regional_context": {
            "state": state,
            "district": district,
            "advisory_note": regional_note,
            "major_states": states_major,
        },
        "cultivation_guide": guide,
        "region_specific_attributes": matched.region_specific_attributes,
    }


def recommend_crop(
    db: Session,
    soil_type: str,
    location: str,
    season: str,
    irrigation: str,
) -> dict[str, Any]:
    """Recommend region-appropriate crops based on soil, season, location, and irrigation."""
    soil_norm = soil_type.strip().lower().replace(" ", "_")
    season_norm = season.strip().lower()
    loc_norm = location.strip().lower()
    irrig_norm = irrigation.strip().lower()

    water_limited = any(k in irrig_norm for k in ("rainfed", "none", "dry", "limited"))
    crops = db.query(Crop).all()
    scored: list[tuple[int, Crop, list[str]]] = []

    for crop in crops:
        score = 0
        reasons: list[str] = []
        soils = [s.lower() for s in (crop.suitable_soils or [])]
        seasons = [s.lower() for s in (crop.seasons or [])]
        states_major = [s.lower() for s in (crop.cultivation_guide or {}).get("states_major", [])]

        if any(soil_norm in s or s in soil_norm for s in soils):
            score += 40
            reasons.append(f"Suitable for {soil_type} soil")
        if season_norm in seasons or "perennial" in seasons:
            score += 30
            reasons.append(f"Fits {season} season")
        if any(loc_norm in st or st in loc_norm for st in states_major):
            score += 20
            reasons.append(f"Proven in {location}")

        if water_limited:
            if crop.slug in {"millets_ragi_bajra", "tur_pulses", "groundnut", "soybean", "cotton"}:
                score += 20
                reasons.append("Resilient under rainfed / limited irrigation")
            elif crop.slug in {"paddy", "sugarcane"}:
                score -= 25
                reasons.append("Warning: high water requirement under limited irrigation")
        else:
            score += 10
            reasons.append(f"Compatible with {irrigation} irrigation")

        if score > 0:
            scored.append((score, crop, reasons))

    scored.sort(key=lambda x: x[0], reverse=True)
    recommendations = []
    for score, crop, reasons in scored[:5]:
        recommendations.append(
            {
                "slug": crop.slug,
                "common_name": crop.common_name,
                "category": crop.category,
                "fit_score": min(score, 100),
                "reasons": reasons,
                "requires_standing_crop_contract": crop.requires_standing_crop_contract,
                "selling_workflow": (
                    "Standing Crop Advance Contract (pre-harvest buyer agreement strongly recommended)"
                    if crop.requires_standing_crop_contract
                    else "Harvested Produce D2C / Pooled FPO / Mandi Marketplace"
                ),
                "expected_yield_range": (crop.cultivation_guide or {}).get("expected_yield_range_kg_per_acre"),
            }
        )

    return {
        "inputs": {
            "soil_type": soil_type,
            "location": location,
            "season": season,
            "irrigation": irrigation,
        },
        "recommendations": recommendations,
        "advisory_note": "Verify seed availability and local sowing window with your nearest Krishi Vigyan Kendra (KVK).",
    }
