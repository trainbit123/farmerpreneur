from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.security import FARMER_ROLES
from app.models.orm import Expense, FarmerProfile, Notification, User
from app.schemas.api_schemas import ExpenseCreateRequest
from app.services.farm_business_service import calculate_farmer_profit, parse_voice_expense, record_expense
from app.services.schemes_export_service import get_export_readiness_guidance, get_government_schemes


router = APIRouter(prefix="/api/v1/business", tags=["Farm Business, Govt Schemes & Export"])


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
def api_record_expense(
    payload: ExpenseCreateRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    exp = record_expense(
        db,
        farmer_id=fp.id,
        category=payload.category,
        amount_inr=payload.amount_inr,
        expense_date=payload.expense_date,
        crop_cycle_id=payload.crop_cycle_id,
        description=payload.description,
        entered_via_voice=payload.entered_via_voice,
        client_sync_id=payload.client_sync_id,
    )
    return {"id": exp.id, "category": exp.category, "amount_inr": exp.amount_inr, "expense_date": str(exp.expense_date)}


@router.post("/expenses/voice-parse")
def api_voice_parse_expense(spoken_text: str, user: User = Depends(require_roles(*FARMER_ROLES))):
    return parse_voice_expense(spoken_text)


@router.get("/expenses/{farmer_id}")
def api_list_farmer_expenses(
    farmer_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Strict privacy: a farmer can never view another farmer's private financial records."""
    fp = db.query(FarmerProfile).filter(FarmerProfile.id == farmer_id).first()
    if not fp:
        raise HTTPException(status_code=404, detail="Farmer profile not found.")
    if fp.user_id != user.id and user.role != "platform_admin":
        raise HTTPException(status_code=403, detail="Access denied to another farmer's private financial records.")
    rows = db.query(Expense).filter(Expense.farmer_id == farmer_id).order_by(Expense.expense_date.desc()).all()
    return [
        {
            "id": r.id,
            "category": r.category,
            "amount_inr": r.amount_inr,
            "description": r.description,
            "expense_date": str(r.expense_date),
            "entered_via_voice": r.entered_via_voice,
        }
        for r in rows
    ]


@router.get("/profit/{farmer_id}")
def api_calculate_farmer_profit(
    farmer_id: str,
    crop_cycle_id: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Strict privacy: profit & revenue dashboard restricted to owning farmer or platform admin."""
    fp = db.query(FarmerProfile).filter(FarmerProfile.id == farmer_id).first()
    if not fp:
        raise HTTPException(status_code=404, detail="Farmer profile not found.")
    if fp.user_id != user.id and user.role != "platform_admin":
        raise HTTPException(status_code=403, detail="Access denied to another farmer's profit ledger.")
    return calculate_farmer_profit(db, farmer_id=farmer_id, crop_cycle_id=crop_cycle_id)


@router.get("/schemes")
def api_get_government_schemes(
    state: str = "ALL",
    farmer_category: str = "small",
    cultivation_status: str | None = None,
    db: Session = Depends(get_db),
):
    return get_government_schemes(
        db,
        state=state,
        farmer_category=farmer_category,
        cultivation_status=cultivation_status,
    )


@router.get("/export-guidance")
def api_export_guidance():
    return get_export_readiness_guidance()


@router.get("/notifications")
def api_list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(20).all()
    return [
        {"id": n.id, "category": n.category, "title": n.title, "body": n.body, "is_read": n.is_read, "created_at": n.created_at.isoformat()}
        for n in rows
    ]
