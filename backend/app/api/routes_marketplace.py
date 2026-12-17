from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.security import FARMER_ROLES, PROCUREMENT_BUYER_ROLES, record_audit_log
from app.models.orm import (
    Buyer,
    CropContract,
    FarmerProfile,
    ProductListing,
    PurchaseOrder,
    StandingCropListing,
    User,
)
from app.schemas.api_schemas import (
    ContractAcceptRequest,
    ContractDisputeRequest,
    HarvestListingCreateRequest,
    OrderDecisionRequest,
    ProcurementBidCreateRequest,
    PurchaseOrderCreateRequest,
    RazorpayOrderRequest,
    StandingCropListingCreateRequest,
)
from app.services.providers_gateway import create_razorpay_order
from app.services.marketplace_service import (
    create_harvest_listing,
    decide_purchase_order,
    get_consumer_marketplace_feed,
    place_purchase_order,
    serialize_harvest_listing,
)
from app.services.standing_crop_service import (
    accept_crop_contract,
    compare_crop_contracts,
    create_standing_crop_listing,
    find_procurement_buyers,
    handle_contract_dispute,
    submit_procurement_bid,
)


router = APIRouter(prefix="/api/v1/marketplace", tags=["Harvest D2C & Standing Crop Contracts"])


@router.get("/harvest-listings")
def browse_harvest_listings(
    crop: str | None = None,
    state: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(ProductListing).filter(ProductListing.status.in_(["active", "partially_sold"]))
    if crop:
        q = q.filter(ProductListing.crop_name.ilike(f"%{crop}%"))
    if state:
        q = q.filter(ProductListing.state.ilike(f"%{state}%"))
    if district:
        q = q.filter(ProductListing.district.ilike(f"%{district}%"))
    return [serialize_harvest_listing(item) for item in q.order_by(ProductListing.created_at.desc()).all()]


@router.get("/consumer-feed")
def api_consumer_feed(crop: str | None = None, db: Session = Depends(get_db)):
    return get_consumer_marketplace_feed(db, crop=crop)


@router.get("/my-orders")
def api_my_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first()
    if buyer:
        orders = db.query(PurchaseOrder).filter(PurchaseOrder.buyer_id == buyer.id).order_by(PurchaseOrder.created_at.desc()).all()
    else:
        fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
        if not fp:
            return []
        lids = [l.id for l in db.query(ProductListing).filter(ProductListing.farmer_id == fp.id).all()]
        orders = db.query(PurchaseOrder).filter(PurchaseOrder.listing_id.in_(lids)).order_by(PurchaseOrder.created_at.desc()).all() if lids else []
    out = []
    for o in orders:
        l = db.query(ProductListing).filter(ProductListing.id == o.listing_id).first()
        out.append(
            {
                "order_id": o.id,
                "crop_name": l.crop_name if l else "Produce",
                "quantity_kg": o.quantity_kg,
                "unit_price_per_kg": o.unit_price_per_kg,
                "total_amount": o.total_amount,
                "order_status": o.order_status,
                "created_at": o.created_at.isoformat(),
            }
        )
    return out


@router.post("/harvest-listings", status_code=status.HTTP_201_CREATED)
def api_create_harvest_listing(
    payload: HarvestListingCreateRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    return create_harvest_listing(
        db,
        farmer_id=fp.id,
        crop=payload.crop_name,
        quantity=payload.quantity_kg,
        quality=payload.quality_grade,
        price=payload.asking_price_per_kg,
        state=payload.state,
        district=payload.district,
        harvest_availability_date=payload.harvest_availability_date,
        village=payload.village,
        photos=payload.photos,
        is_offline_draft=payload.is_offline_draft,
        client_sync_id=payload.client_sync_id,
    )


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def api_place_order(
    payload: PurchaseOrderCreateRequest,
    user: User = Depends(require_roles(*(PROCUREMENT_BUYER_ROLES | FARMER_ROLES))),
    db: Session = Depends(get_db),
):
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first()
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not buyer:
        # Allow a farmer to buy produce from other farmers seamlessly
        buyer = Buyer(
            user_id=user.id,
            buyer_type="individual_consumer",
            business_name=user.full_name,
            state=fp.state if fp else "Andhra Pradesh",
            district=fp.district if fp else "Guntur",
        )
        db.add(buyer)
        db.flush()
    listing = db.query(ProductListing).filter(ProductListing.id == payload.listing_id).first()
    if fp and listing and listing.farmer_id == fp.id:
        raise HTTPException(status_code=400, detail="You cannot place a purchase order on your own produce listing.")
    try:
        order = place_purchase_order(
            db,
            listing_id=payload.listing_id,
            buyer=buyer,
            quantity_kg=payload.quantity_kg,
            delivery_option=payload.delivery_option,
            client_sync_id=payload.client_sync_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "order_id": order.id,
        "listing_id": order.listing_id,
        "quantity_kg": order.quantity_kg,
        "total_amount": order.total_amount,
        "order_status": order.order_status,
        "server_verified": order.server_verified,
    }


@router.post("/orders/{order_id}/decision")
def api_decide_order(
    order_id: str,
    payload: OrderDecisionRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    try:
        order = decide_purchase_order(db, order_id=order_id, farmer_profile=fp, decision=payload.decision)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"order_id": order.id, "order_status": order.order_status}


@router.post("/payments/razorpay-order")
def api_razorpay_order(payload: RazorpayOrderRequest, user: User = Depends(get_current_user)):
    ref = payload.purchase_order_id or payload.crop_contract_id or user.id
    return create_razorpay_order(amount_inr=payload.amount_inr, receipt_ref=str(ref)[:32])


# === STANDING CROP / ADVANCE PROCUREMENT MARKETPLACE ===

@router.get("/standing-crops")
def list_standing_crops(
    crop: str | None = None,
    state: str | None = None,
    district: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(StandingCropListing)
    if crop:
        q = q.filter(StandingCropListing.crop_name.ilike(f"%{crop}%"))
    if state:
        q = q.filter(StandingCropListing.state.ilike(f"%{state}%"))
    if district:
        q = q.filter(StandingCropListing.district.ilike(f"%{district}%"))
    items = q.order_by(StandingCropListing.expected_harvest_date.asc()).all()
    return [
        {
            "id": i.id,
            "farmer_id": i.farmer_id,
            "crop_name": i.crop_name,
            "crop_variety": i.crop_variety,
            "state": i.state,
            "district": i.district,
            "village": i.village,
            "cultivated_acreage": i.cultivated_acreage,
            "expected_harvest_date": str(i.expected_harvest_date),
            "estimated_yield_tonnes": i.estimated_yield_tonnes,
            "yield_is_estimate_only": i.yield_is_estimate_only,
            "expected_price_per_tonne": i.expected_price_per_tonne,
            "status": i.status,
        }
        for i in items
    ]


@router.post("/standing-crops", status_code=status.HTTP_201_CREATED)
def api_create_standing_crop(
    payload: StandingCropListingCreateRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    return create_standing_crop_listing(
        db,
        farmer_id=fp.id,
        crop=payload.crop_name,
        acreage=payload.cultivated_acreage,
        expected_yield=payload.estimated_yield_tonnes,
        harvest_date=payload.expected_harvest_date,
        crop_variety=payload.crop_variety,
        state=payload.state,
        district=payload.district,
        village=payload.village,
        planting_date=payload.planting_date,
        growth_stage=payload.growth_stage,
        irrigation_info=payload.irrigation_info,
        crop_condition=payload.crop_condition,
        expected_price_per_tonne=payload.expected_price_per_tonne,
        harvesting_requirements=payload.harvesting_requirements,
    )


@router.get("/procurement-buyers")
def api_find_procurement_buyers(
    location: str = "",
    crop: str = "sugarcane",
    buyer_type: str | None = None,
    db: Session = Depends(get_db),
):
    return find_procurement_buyers(db, location=location, crop=crop, buyer_type=buyer_type)


@router.post("/standing-crops/bids", status_code=status.HTTP_201_CREATED)
def api_submit_procurement_bid(
    payload: ProcurementBidCreateRequest,
    user: User = Depends(require_roles("sugar_mill_buyer", "agricultural_processor", "wholesaler")),
    db: Session = Depends(get_db),
):
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first()
    if not buyer:
        raise HTTPException(status_code=400, detail="Procurement buyer profile required.")
    try:
        return submit_procurement_bid(db, buyer_id=buyer.id, listing_id=payload.standing_listing_id, offer=payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/standing-crops/{listing_id}/compare-contracts")
def api_compare_crop_contracts(listing_id: str, db: Session = Depends(get_db)):
    try:
        return compare_crop_contracts(db, listing_id=listing_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/standing-crops/{listing_id}/accept-contract")
def api_accept_contract(
    listing_id: str,
    payload: ContractAcceptRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    fp = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    if not fp:
        raise HTTPException(status_code=400, detail="Farmer profile missing.")
    try:
        res = accept_crop_contract(
            db,
            listing_id=listing_id,
            bid_id=payload.bid_id,
            farmer_profile=fp,
            farmer_consulted_confirmed=payload.farmer_consulted_confirmed,
        )
        record_audit_log(
            db,
            actor_user_id=user.id,
            action="crop_contract_signed",
            target_entity="crop_contract",
            target_id=res["contract_id"],
        )
        db.commit()
        return res
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/contracts/{contract_id}/dispute")
def api_dispute_or_cancel_contract(
    contract_id: str,
    payload: ContractDisputeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        res = handle_contract_dispute(
            db,
            contract_id=contract_id,
            actor_user_id=user.id,
            action=payload.action,
            reason=payload.reason,
        )
        record_audit_log(
            db,
            actor_user_id=user.id,
            action=f"contract_{payload.action}",
            target_entity="crop_contract",
            target_id=contract_id,
            details={"reason": payload.reason},
        )
        db.commit()
        return res
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
