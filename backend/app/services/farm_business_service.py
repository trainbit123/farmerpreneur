import re
from datetime import date
from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import (
    CropContract,
    CropCycle,
    Expense,
    FarmerProfile,
    Payment,
    ProductListing,
    PurchaseOrder,
)


def parse_voice_expense(text: str) -> dict[str, Any]:
    """Parse spoken expense like 'Spent 1500 rupees on fertilizer today'."""
    lower = text.lower()
    amount_match = re.search(r"(\d+(?:\.\d+)?)", lower)
    amount = float(amount_match.group(1)) if amount_match else 0.0

    category_map = {
        "seed": ["seed", "seeds", "beej", "vittanam"],
        "fertilizer": ["fertilizer", "urea", "dap", "npk", "khad", "eruvu"],
        "pesticide": ["pesticide", "spray", "insecticide", "fungicide", "neem"],
        "labour": ["labour", "labor", "worker", "mazdoor", "coolie"],
        "irrigation": ["irrigation", "water", "diesel", "pump", "bore"],
        "machinery_rental": ["tractor", "harvester", "rotavator", "rental"],
        "transportation": ["transport", "lorry", "auto", "freight", "tractor"],
        "storage": ["storage", "godown", "warehouse"],
        "loan_interest": ["interest", "loan", "emi"],
    }
    matched_category = "other"
    for cat, keywords in category_map.items():
        if any(k in lower for k in keywords):
            matched_category = cat
            break

    return {
        "category": matched_category,
        "amount_inr": amount,
        "description": text,
        "entered_via_voice": True,
        "expense_date": str(date.today()),
    }


def record_expense(
    db: Session,
    *,
    farmer_id: str,
    category: str,
    amount_inr: float,
    expense_date: date,
    crop_cycle_id: str | None = None,
    description: str | None = None,
    entered_via_voice: bool = False,
    client_sync_id: str | None = None,
) -> Expense:
    exp = Expense(
        farmer_id=farmer_id,
        crop_cycle_id=crop_cycle_id,
        category=category,
        amount_inr=amount_inr,
        description=description,
        entered_via_voice=entered_via_voice,
        expense_date=expense_date,
        client_sync_id=client_sync_id,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp


def calculate_farmer_profit(
    db: Session,
    farmer_id: str,
    crop_cycle_id: str | None = None,
) -> dict[str, Any]:
    """
    Required Function: calculate_farmer_profit(farmer_id, crop_cycle_id)
    Computes total cultivation/business expenses, revenue from accepted/delivered orders & contracts,
    net profit, acre-wise cost, pending orders, and outstanding payments.
    """
    farmer = db.query(FarmerProfile).filter(FarmerProfile.id == farmer_id).first()
    if not farmer:
        raise ValueError("Farmer profile not found.")

    exp_query = db.query(Expense).filter(Expense.farmer_id == farmer_id)
    if crop_cycle_id:
        exp_query = exp_query.filter(Expense.crop_cycle_id == crop_cycle_id)
    expenses = exp_query.all()

    by_category: dict[str, float] = {}
    total_expenses = 0.0
    for e in expenses:
        by_category[e.category] = round(by_category.get(e.category, 0.0) + e.amount_inr, 2)
        total_expenses += e.amount_inr
    total_expenses = round(total_expenses, 2)

    # Revenue from D2C harvest listings
    listings = db.query(ProductListing).filter(ProductListing.farmer_id == farmer_id).all()
    listing_ids = [l.id for l in listings]
    orders = (
        db.query(PurchaseOrder).filter(PurchaseOrder.listing_id.in_(listing_ids)).all()
        if listing_ids
        else []
    )
    d2c_revenue = round(
        sum(o.total_amount for o in orders if o.order_status in {"accepted", "in_transit", "delivered"}),
        2,
    )
    pending_orders_count = sum(1 for o in orders if o.order_status == "pending_farmer_approval")

    # Revenue from standing crop contracts
    contracts = db.query(CropContract).filter(CropContract.farmer_id == farmer_id).all()
    contract_revenue = round(
        sum(c.estimated_net_realization for c in contracts if c.contract_status in {"active", "in_harvest", "delivered", "settled"}),
        2,
    )

    total_revenue = round(d2c_revenue + contract_revenue, 2)
    net_profit = round(total_revenue - total_expenses, 2)

    # Acreage calculation
    cycles_query = db.query(CropCycle).filter(CropCycle.farmer_id == farmer_id)
    if crop_cycle_id:
        cycles_query = cycles_query.filter(CropCycle.id == crop_cycle_id)
    cycles = cycles_query.all()
    total_acres = sum(c.area_acres for c in cycles) or 1.0

    # Payment tracking
    payments = db.query(Payment).filter(Payment.payee_user_id == farmer.user_id).all()
    received_payments = round(sum(p.amount_inr for p in payments if p.payment_status == "released"), 2)
    outstanding_payments = round(sum(p.amount_inr for p in payments if p.payment_status in {"pending", "escrow_held"}), 2)

    return {
        "farmer_id": farmer_id,
        "crop_cycle_id": crop_cycle_id,
        "total_expenses_inr": total_expenses,
        "expense_breakdown_by_category": by_category,
        "expense_per_acre_inr": round(total_expenses / total_acres, 2),
        "d2c_confirmed_revenue_inr": d2c_revenue,
        "standing_contract_estimated_revenue_inr": contract_revenue,
        "total_revenue_inr": total_revenue,
        "net_profit_inr": net_profit,
        "profit_status": "profit" if net_profit >= 0 else "loss",
        "pending_orders_count": pending_orders_count,
        "payments_received_inr": received_payments,
        "outstanding_payments_inr": outstanding_payments,
    }
