from datetime import date
from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import (
    Buyer,
    BuyerVerification,
    CropContract,
    FarmerProfile,
    ProcurementBid,
    StandingCropListing,
    User,
)


def create_standing_crop_listing(
    db: Session,
    farmer_id: str,
    crop: str,
    acreage: float,
    expected_yield: float,
    harvest_date: date,
    *,
    crop_variety: str | None = None,
    state: str = "",
    district: str = "",
    village: str = "",
    planting_date: date | None = None,
    growth_stage: str = "grand_growth",
    irrigation_info: str = "drip",
    crop_condition: str = "healthy",
    expected_price_per_tonne: float = 3400.0,
    harvesting_requirements: str | None = None,
) -> dict[str, Any]:
    """
    Create a pre-harvest standing crop listing (e.g., Sugarcane, Cotton, Tobacco).
    Enforces mandatory farmer protection: yield is clearly flagged as estimate only and
    farmers are warned not to harvest without a confirmed buyer contract.
    """
    listing = StandingCropListing(
        farmer_id=farmer_id,
        crop_name=crop,
        crop_variety=crop_variety,
        state=state,
        district=district,
        village=village,
        cultivated_acreage=acreage,
        planting_date=planting_date or date.today(),
        growth_stage=growth_stage,
        expected_harvest_date=harvest_date,
        estimated_yield_tonnes=expected_yield,
        yield_is_estimate_only=True,
        irrigation_info=irrigation_info,
        crop_condition=crop_condition,
        expected_price_per_tonne=expected_price_per_tonne,
        harvesting_requirements=harvesting_requirements,
        status="open_for_bids",
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return {
        "id": listing.id,
        "farmer_id": listing.farmer_id,
        "crop_name": listing.crop_name,
        "crop_variety": listing.crop_variety,
        "location": f"{listing.village}, {listing.district}, {listing.state}",
        "cultivated_acreage": listing.cultivated_acreage,
        "expected_harvest_date": str(listing.expected_harvest_date),
        "estimated_yield_tonnes": listing.estimated_yield_tonnes,
        "yield_is_estimate_only": listing.yield_is_estimate_only,
        "expected_price_per_tonne": listing.expected_price_per_tonne,
        "status": listing.status,
        "farmer_protection_advisory": (
            "IMPORTANT: Do NOT harvest standing sugarcane/perishable industrial crops without a confirmed, "
            "signed cutting order and buyer agreement. Estimated yield is indicative and subject to weighbridge weight."
        ),
    }


def find_procurement_buyers(
    db: Session,
    location: str,
    crop: str,
    buyer_type: str | None = None,
) -> list[dict[str, Any]]:
    """Find eligible and verified procurement buyers (sugar mills, processors, contractors)."""
    eligible_types = {
        "sugar_mill",
        "agricultural_processor",
        "verified_contractor",
        "industrial_buyer",
        "bulk_procurement_company",
        "wholesaler",
        "exporter",
    }
    query = db.query(Buyer).filter(Buyer.buyer_type.in_(eligible_types))
    if buyer_type:
        query = query.filter(Buyer.buyer_type == buyer_type)

    loc_norm = location.strip().lower()
    buyers = query.all()
    results = []
    for b in buyers:
        user = db.query(User).filter(User.id == b.user_id).first()
        ver = (
            db.query(BuyerVerification)
            .filter(BuyerVerification.buyer_id == b.id)
            .order_by(BuyerVerification.created_at.desc())
            .first()
        )
        ver_status = ver.verification_status if ver else "pending"
        location_match = (not loc_norm) or (loc_norm in b.state.lower()) or (loc_norm in b.district.lower())
        results.append(
            {
                "buyer_id": b.id,
                "business_name": b.business_name or (user.full_name if user else "Verified Buyer"),
                "buyer_type": b.buyer_type,
                "state": b.state,
                "district": b.district,
                "gst_or_license_ref": b.gst_or_license_ref,
                "verification_status": ver_status,
                "location_match": location_match,
                "crop_interest": crop,
            }
        )
    results.sort(key=lambda r: (r["verification_status"] == "verified", r["location_match"]), reverse=True)
    return results


def submit_procurement_bid(
    db: Session,
    buyer_id: str,
    listing_id: str,
    offer: dict[str, Any],
) -> dict[str, Any]:
    """Submit an advance procurement bid for a standing crop listing."""
    listing = db.query(StandingCropListing).filter(StandingCropListing.id == listing_id).first()
    if not listing:
        raise ValueError("Standing crop listing not found.")
    if listing.status not in {"open_for_bids", "under_negotiation"}:
        raise ValueError("Listing is no longer accepting bids.")

    bid = ProcurementBid(
        standing_listing_id=listing.id,
        buyer_id=buyer_id,
        offered_price_per_tonne=offer["offered_price_per_tonne"],
        harvesting_responsibility=offer["harvesting_responsibility"],
        estimated_harvesting_cost_farmer=offer.get("estimated_harvesting_cost_farmer", 0.0),
        transportation_responsibility=offer["transportation_responsibility"],
        estimated_transport_cost_farmer=offer.get("estimated_transport_cost_farmer", 0.0),
        weighing_conditions=offer["weighing_conditions"],
        quality_deduction_terms=offer["quality_deduction_terms"],
        estimated_quality_deduction_pct=offer.get("estimated_quality_deduction_pct", 0.0),
        payment_terms=offer["payment_terms"],
        payment_timeline_days=offer.get("payment_timeline_days", 14),
        cancellation_conditions=offer["cancellation_conditions"],
        status="submitted",
    )
    listing.status = "under_negotiation"
    db.add(bid)
    db.commit()
    db.refresh(bid)
    return {"bid_id": bid.id, "standing_listing_id": listing.id, "status": bid.status}


def compare_crop_contracts(db: Session, listing_id: str) -> dict[str, Any]:
    """
    Required Function: compare_crop_contracts(listing_id)
    Computes side-by-side NET farmer realization after harvesting costs, transportation costs,
    and quality deductions—not merely headline quoted price—plus risks and buyer verification status.
    """
    listing = db.query(StandingCropListing).filter(StandingCropListing.id == listing_id).first()
    if not listing:
        raise ValueError("Standing crop listing not found.")

    bids = (
        db.query(ProcurementBid)
        .filter(ProcurementBid.standing_listing_id == listing_id, ProcurementBid.status.in_(["submitted", "negotiating", "accepted"]))
        .all()
    )

    comparisons = []
    for bid in bids:
        buyer = db.query(Buyer).filter(Buyer.id == bid.buyer_id).first()
        ver = (
            db.query(BuyerVerification)
            .filter(BuyerVerification.buyer_id == bid.buyer_id)
            .order_by(BuyerVerification.created_at.desc())
            .first()
        )
        ver_status = ver.verification_status if ver else "pending"

        gross_revenue = round(bid.offered_price_per_tonne * listing.estimated_yield_tonnes, 2)
        quality_deduction = round(gross_revenue * (bid.estimated_quality_deduction_pct / 100.0), 2)
        harvest_cost = round(bid.estimated_harvesting_cost_farmer, 2)
        transport_cost = round(bid.estimated_transport_cost_farmer, 2)
        net_realization = round(gross_revenue - quality_deduction - harvest_cost - transport_cost, 2)
        effective_net_per_tonne = round(net_realization / max(listing.estimated_yield_tonnes, 0.01), 2)

        risks: list[str] = []
        if ver_status != "verified":
            risks.append("Buyer is NOT yet verified by platform admin; consult local group/FPO before signing.")
        if bid.harvesting_responsibility == "farmer":
            risks.append("Farmer bears labour/harvesting coordination risk and cutting delay losses.")
        if bid.transportation_responsibility == "farmer":
            risks.append("Farmer bears vehicle shortage and diesel/freight cost risk.")
        if bid.payment_timeline_days > 14:
            risks.append(f"Delayed payment timeline ({bid.payment_timeline_days} days post-delivery).")
        if bid.estimated_quality_deduction_pct >= 5.0:
            risks.append(f"High potential quality/trash deduction ({bid.estimated_quality_deduction_pct}%).")

        comparisons.append(
            {
                "bid_id": bid.id,
                "buyer_id": bid.buyer_id,
                "buyer_name": buyer.business_name if buyer else "Buyer",
                "buyer_type": buyer.buyer_type if buyer else "unknown",
                "buyer_verification_status": ver_status,
                "offered_price_per_tonne": bid.offered_price_per_tonne,
                "estimated_yield_tonnes": listing.estimated_yield_tonnes,
                "estimated_total_revenue": gross_revenue,
                "harvesting_responsibility": bid.harvesting_responsibility,
                "harvesting_cost_farmer": harvest_cost,
                "transportation_responsibility": bid.transportation_responsibility,
                "transportation_cost_farmer": transport_cost,
                "weighing_conditions": bid.weighing_conditions,
                "quality_deduction_terms": bid.quality_deduction_terms,
                "estimated_quality_deduction_inr": quality_deduction,
                "estimated_net_farmer_realization": net_realization,
                "effective_net_price_per_tonne": effective_net_per_tonne,
                "payment_terms": bid.payment_terms,
                "payment_timeline_days": bid.payment_timeline_days,
                "cancellation_conditions": bid.cancellation_conditions,
                "contract_risks": risks,
                "status": bid.status,
            }
        )

    comparisons.sort(key=lambda c: c["estimated_net_farmer_realization"], reverse=True)
    best_bid_id = comparisons[0]["bid_id"] if comparisons else None

    return {
        "standing_listing_id": listing.id,
        "crop_name": listing.crop_name,
        "cultivated_acreage": listing.cultivated_acreage,
        "estimated_yield_tonnes": listing.estimated_yield_tonnes,
        "yield_disclaimer": "Estimated yield is NOT guaranteed; final payout depends on certified weighbridge net weight and agreed quality terms.",
        "recommended_best_net_bid_id": best_bid_id,
        "comparisons": comparisons,
    }


def accept_crop_contract(
    db: Session,
    *,
    listing_id: str,
    bid_id: str,
    farmer_profile: FarmerProfile,
    farmer_consulted_confirmed: bool,
) -> dict[str, Any]:
    listing = db.query(StandingCropListing).filter(StandingCropListing.id == listing_id).first()
    if not listing or listing.farmer_id != farmer_profile.id:
        raise PermissionError("Only the owning farmer can accept a standing crop contract.")
    if not farmer_consulted_confirmed:
        raise ValueError(
            "Farmer protection rule: Confirm that you have reviewed payment terms, weighing conditions, "
            "cancellation rules, and consulted your family/FPO/advisor if needed before accepting."
        )

    comparison = compare_crop_contracts(db, listing_id)
    selected = next((c for c in comparison["comparisons"] if c["bid_id"] == bid_id), None)
    if not selected:
        raise ValueError("Selected bid does not belong to this listing.")

    bid = db.query(ProcurementBid).filter(ProcurementBid.id == bid_id).first()
    if not bid:
        raise ValueError("Bid not found.")

    bid.status = "accepted"
    listing.status = "contracted"
    for other in db.query(ProcurementBid).filter(
        ProcurementBid.standing_listing_id == listing_id, ProcurementBid.id != bid_id
    ).all():
        if other.status in {"submitted", "negotiating"}:
            other.status = "rejected"

    contract = CropContract(
        standing_listing_id=listing.id,
        accepted_bid_id=bid.id,
        farmer_id=farmer_profile.id,
        buyer_id=bid.buyer_id,
        contract_terms_snapshot=selected,
        estimated_gross_revenue=selected["estimated_total_revenue"],
        estimated_net_realization=selected["estimated_net_farmer_realization"],
        farmer_consulted_confirmed=True,
        contract_status="active",
    )
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return {
        "contract_id": contract.id,
        "status": contract.contract_status,
        "estimated_net_realization": contract.estimated_net_realization,
        "terms_snapshot": contract.contract_terms_snapshot,
    }


def handle_contract_dispute(
    db: Session,
    *,
    contract_id: str,
    actor_user_id: str,
    action: str,
    reason: str,
) -> dict[str, Any]:
    contract = db.query(CropContract).filter(CropContract.id == contract_id).first()
    if not contract:
        raise ValueError("Contract not found.")
    contract.contract_status = "disputed" if action == "dispute" else "cancelled"
    contract.dispute_reason = f"[{actor_user_id}] {reason}"
    db.commit()
    db.refresh(contract)
    return {
        "contract_id": contract.id,
        "contract_status": contract.contract_status,
        "dispute_reason": contract.dispute_reason,
    }
