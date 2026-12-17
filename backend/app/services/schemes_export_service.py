import json
from pathlib import Path
from typing import Any
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.orm import GovernmentScheme


def get_government_schemes(
    db: Session,
    state: str,
    farmer_category: str = "small",
    cultivation_status: str | None = None,
) -> dict[str, Any]:
    """
    Required Function: get_government_schemes(state, farmer_category)
    Evaluates actual scheme eligibility rules instead of blindly claiming eligibility.
    """
    state_norm = state.strip().lower()
    cat_norm = farmer_category.strip().lower()
    all_schemes = db.query(GovernmentScheme).all()

    results = []
    for s in all_schemes:
        state_match = s.state_applicability.lower() == "all" or state_norm in s.state_applicability.lower()
        if not state_match:
            continue

        cat_ok = cat_norm in [c.lower() for c in (s.eligible_categories or [])]
        rules = s.eligibility_rules or {}
        eligibility_status = "conditionally_eligible"
        missing_checks: list[str] = []

        if not cat_ok:
            eligibility_status = "not_eligible_category"
            missing_checks.append(f"Farmer category '{farmer_category}' is outside listed categories.")
        elif rules.get("requires_land_ownership") and cultivation_status in {"tenant", "sharecropper"}:
            eligibility_status = "verification_required_non_owner"
            missing_checks.append("Scheme requires land ownership records (RoR); tenant cultivators must verify state exemptions.")
        elif rules.get("requires_registered_fpo_or_forming_group"):
            eligibility_status = "fpo_membership_required"
            missing_checks.append("Applicable via a registered FPO / Producer Company or forming CBBO cluster.")
        else:
            missing_checks.append("Verify Aadhaar/bank seeding, e-Crop/land records, and income/tax exclusion rules on official portal.")

        results.append(
            {
                "scheme_code": s.scheme_code,
                "scheme_name": s.scheme_name,
                "responsible_department": s.responsible_department,
                "state_applicability": s.state_applicability,
                "eligibility_status": eligibility_status,
                "eligibility_checks": missing_checks,
                "benefits_summary": s.benefits_summary,
                "required_documents": s.required_documents,
                "application_procedure": s.application_procedure,
                "official_application_link": s.official_application_link,
                "important_dates": s.important_dates,
                "last_verified_date": str(s.last_verified_date),
            }
        )

    return {
        "state": state,
        "farmer_category": farmer_category,
        "cultivation_status": cultivation_status or "not_specified",
        "disclaimer": "Eligibility is indicative only; official verification by the concerned department is mandatory.",
        "schemes": results,
    }


def get_export_readiness_guidance() -> dict[str, Any]:
    """Return DGFT, APEDA, FSSAI, Customs & FPO export readiness guidance."""
    path = Path(settings.knowledge_base_dir) / "export_fpo_guides.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            **data,
            "regulatory_notice": (
                "Listing a product on FARPRENEUR does NOT automatically authorize international export. "
                "DGFT IEC, APEDA RCMC, FSSAI Export License, and Plant Quarantine clearances are mandatory."
            ),
        }
    return {"export_readiness_checklist": [], "export_catalog_highlights": []}
