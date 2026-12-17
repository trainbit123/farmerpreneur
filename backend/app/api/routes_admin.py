from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.orm import CropContract, User
from app.schemas.api_schemas import AdminVerificationDecision
from app.services.admin_service import (
    decide_buyer_verification,
    get_admin_overview,
    get_live_platform_monitor,
    list_audit_logs,
    list_buyer_verifications,
)


router = APIRouter(prefix="/api/v1/admin", tags=["Admin Dashboard"])


@router.get("/overview")
def api_admin_overview(
    _admin: User = Depends(require_roles("platform_admin", "gov_info_admin")),
    db: Session = Depends(get_db),
):
    return get_admin_overview(db)


@router.get("/live-monitor")
def api_admin_live_monitor(
    _admin: User = Depends(require_roles("platform_admin")),
    db: Session = Depends(get_db),
):
    return get_live_platform_monitor(db)


@router.get("/buyers")
def api_list_buyers(
    _admin: User = Depends(require_roles("platform_admin")),
    db: Session = Depends(get_db),
):
    return list_buyer_verifications(db)


@router.post("/buyers/{buyer_id}/verify")
def api_verify_buyer(
    buyer_id: str,
    payload: AdminVerificationDecision,
    admin: User = Depends(require_roles("platform_admin")),
    db: Session = Depends(get_db),
):
    try:
        return decide_buyer_verification(
            db,
            buyer_id=buyer_id,
            admin_user_id=admin.id,
            status=payload.status,
            notes=payload.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/disputes")
def api_list_disputes(
    _admin: User = Depends(require_roles("platform_admin")),
    db: Session = Depends(get_db),
):
    disputed = db.query(CropContract).filter(CropContract.contract_status.in_(["disputed", "cancelled"])).all()
    return [
        {
            "contract_id": c.id,
            "standing_listing_id": c.standing_listing_id,
            "farmer_id": c.farmer_id,
            "buyer_id": c.buyer_id,
            "contract_status": c.contract_status,
            "dispute_reason": c.dispute_reason,
            "updated_at": c.updated_at.isoformat(),
        }
        for c in disputed
    ]


@router.get("/audit-logs")
def api_audit_logs(
    _admin: User = Depends(require_roles("platform_admin")),
    db: Session = Depends(get_db),
):
    return list_audit_logs(db)
