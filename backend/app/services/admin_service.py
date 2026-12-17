from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.core.security import record_audit_log
from app.models.orm import (
    AuditLog,
    Buyer,
    BuyerVerification,
    CommunityMessage,
    CropContract,
    CropDoctorConsultation,
    FarmerCommunity,
    FarmerProfile,
    MarketPrice,
    ProductListing,
    PurchaseOrder,
    StandingCropListing,
    User,
)


def get_admin_overview(db: Session) -> dict[str, Any]:
    return {
        "counts": {
            "total_users": db.query(User).count(),
            "farmers": db.query(FarmerProfile).count(),
            "buyers": db.query(Buyer).count(),
            "pending_buyer_verifications": db.query(BuyerVerification)
            .filter(BuyerVerification.verification_status == "pending")
            .count(),
            "communities_and_fpos": db.query(FarmerCommunity).count(),
            "registered_fpos": db.query(FarmerCommunity)
            .filter(FarmerCommunity.is_legally_registered_fpo.is_(True))
            .count(),
            "active_harvest_listings": db.query(ProductListing)
            .filter(ProductListing.status.in_(["active", "partially_sold"]))
            .count(),
            "standing_crop_listings": db.query(StandingCropListing).count(),
            "purchase_orders": db.query(PurchaseOrder).count(),
            "crop_contracts": db.query(CropContract).count(),
            "disputed_contracts": db.query(CropContract)
            .filter(CropContract.contract_status == "disputed")
            .count(),
            "market_price_records": db.query(MarketPrice).count(),
        }
    }


def list_buyer_verifications(db: Session) -> list[dict[str, Any]]:
    rows = db.query(Buyer, User).join(User, Buyer.user_id == User.id).all()
    items = []
    for buyer, user in rows:
        ver = (
            db.query(BuyerVerification)
            .filter(BuyerVerification.buyer_id == buyer.id)
            .order_by(BuyerVerification.created_at.desc())
            .first()
        )
        items.append(
            {
                "buyer_id": buyer.id,
                "user_id": user.id,
                "full_name": user.full_name,
                "business_name": buyer.business_name,
                "buyer_type": buyer.buyer_type,
                "state": buyer.state,
                "district": buyer.district,
                "gst_or_license_ref": buyer.gst_or_license_ref,
                "verification_status": ver.verification_status if ver else "pending",
                "verification_notes": ver.verification_notes if ver else None,
            }
        )
    return items


def decide_buyer_verification(
    db: Session,
    *,
    buyer_id: str,
    admin_user_id: str,
    status: str,
    notes: str,
) -> dict[str, Any]:
    buyer = db.query(Buyer).filter(Buyer.id == buyer_id).first()
    if not buyer:
        raise ValueError("Buyer not found.")

    ver = BuyerVerification(
        buyer_id=buyer.id,
        verification_status=status,
        verified_by_admin_id=admin_user_id,
        verification_notes=notes,
        verified_at=datetime.now(timezone.utc),
    )
    db.add(ver)

    user = db.query(User).filter(User.id == buyer.user_id).first()
    if user:
        user.is_verified = status == "verified"

    record_audit_log(
        db,
        actor_user_id=admin_user_id,
        action=f"buyer_verification_{status}",
        target_entity="buyer",
        target_id=buyer.id,
        details={"notes": notes},
    )
    db.commit()
    return {"buyer_id": buyer.id, "verification_status": status}


def list_audit_logs(db: Session, limit: int = 50) -> list[dict[str, Any]]:
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "action": l.action,
            "target_entity": l.target_entity,
            "target_id": l.target_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


def get_live_platform_monitor(db: Session) -> dict[str, Any]:
    """Unified oversight feed for the Platform Administrator across Farmers, Consumers, Govt Doctors & Communities."""
    farmers = []
    for fp in db.query(FarmerProfile).all():
        u = db.query(User).filter(User.id == fp.user_id).first()
        if u:
            farmers.append(
                {
                    "farmer_id": fp.id,
                    "name": u.full_name,
                    "phone": u.phone,
                    "location": f"{fp.village or ''}, {fp.district}, {fp.state}".strip(", "),
                    "language": u.preferred_language,
                    "aadhaar_verified": bool(fp.aadhaar_last4),
                }
            )

    orders = []
    for o in db.query(PurchaseOrder).order_by(PurchaseOrder.created_at.desc()).limit(25).all():
        listing = db.query(ProductListing).filter(ProductListing.id == o.listing_id).first()
        buyer = db.query(Buyer).filter(Buyer.id == o.buyer_id).first()
        buyer_user = db.query(User).filter(User.id == buyer.user_id).first() if buyer else None
        orders.append(
            {
                "order_id": o.id,
                "crop": listing.crop_name if listing else "Produce",
                "buyer_name": buyer_user.full_name if buyer_user else "Consumer",
                "quantity_kg": o.quantity_kg,
                "total_amount_inr": o.total_amount,
                "status": o.order_status,
                "created_at": o.created_at.isoformat(),
            }
        )

    doctor_cases = []
    for c in db.query(CropDoctorConsultation).order_by(CropDoctorConsultation.created_at.desc()).limit(25).all():
        doctor_cases.append(
            {
                "id": c.id,
                "farmer_name": c.farmer_name,
                "crop": c.crop_slug,
                "district": c.district,
                "status": c.status,
                "has_govt_solution": bool(c.state_doctor_response or c.central_doctor_response),
                "created_at": c.created_at.isoformat(),
            }
        )

    communities = []
    for g in db.query(FarmerCommunity).all():
        msg_count = db.query(CommunityMessage).filter(CommunityMessage.community_id == g.id).count()
        communities.append(
            {
                "id": g.id,
                "name": g.name,
                "focus": g.community_focus,
                "invite_code": g.invite_code,
                "district": g.district,
                "message_count": msg_count,
            }
        )

    return {
        "overview": get_admin_overview(db)["counts"],
        "farmers": farmers,
        "consumer_orders": orders,
        "doctor_cases": doctor_cases,
        "communities": communities,
        "buyers": list_buyer_verifications(db),
        "recent_audit_logs": list_audit_logs(db, limit=25),
    }
