from datetime import date
from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import Buyer, FarmerProfile, MarketPrice, Payment, ProductListing, PurchaseOrder, User
from app.services.market_rag_service import suggest_fair_d2c_price


def create_harvest_listing(
    db: Session,
    farmer_id: str,
    crop: str,
    quantity: float,
    quality: str,
    price: float | None,
    state: str,
    district: str,
    harvest_availability_date: date,
    village: str | None = None,
    photos: list[str] | None = None,
    is_offline_draft: bool = False,
    client_sync_id: str | None = None,
) -> dict[str, Any]:
    """Create a harvested produce D2C listing with AI fair price recommendation & savings breakdown."""
    fair = suggest_fair_d2c_price(db, crop=crop, state=state, district=district, quantity_kg=quantity, quality_grade=quality)
    ai_price = fair.get("suggested_farmer_price_per_kg") if fair.get("price_available") else None
    asking = price if price is not None else (ai_price or 30.0)

    listing = ProductListing(
        farmer_id=farmer_id,
        crop_name=crop,
        quantity_kg=quantity,
        available_quantity_kg=quantity,
        quality_grade=quality,
        asking_price_per_kg=asking,
        ai_suggested_price_per_kg=ai_price,
        price_benchmark_metadata=fair,
        photos=photos or [],
        state=state,
        district=district,
        village=village,
        harvest_availability_date=harvest_availability_date,
        status="draft" if is_offline_draft else "active",
        is_offline_draft=is_offline_draft,
        client_sync_id=client_sync_id,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return serialize_harvest_listing(listing)


def serialize_harvest_listing(listing: ProductListing) -> dict[str, Any]:
    benchmark = listing.price_benchmark_metadata or {}
    transparency = benchmark.get("transparency_breakdown") or {}
    return {
        "id": listing.id,
        "farmer_id": listing.farmer_id,
        "pooled_lot_id": listing.pooled_lot_id,
        "crop_name": listing.crop_name,
        "quantity_kg": listing.quantity_kg,
        "available_quantity_kg": listing.available_quantity_kg,
        "quality_grade": listing.quality_grade,
        "asking_price_per_kg": listing.asking_price_per_kg,
        "ai_suggested_price_per_kg": listing.ai_suggested_price_per_kg,
        "savings_breakdown": transparency if transparency else None,
        "photos": listing.photos,
        "state": listing.state,
        "district": listing.district,
        "village": listing.village,
        "harvest_availability_date": str(listing.harvest_availability_date),
        "status": listing.status,
        "is_offline_draft": listing.is_offline_draft,
        "created_at": listing.created_at.isoformat(),
    }


def place_purchase_order(
    db: Session,
    *,
    listing_id: str,
    buyer: Buyer,
    quantity_kg: float,
    delivery_option: str,
    client_sync_id: str | None = None,
) -> PurchaseOrder:
    listing = db.query(ProductListing).filter(ProductListing.id == listing_id).first()
    if not listing or listing.status not in {"active", "partially_sold"}:
        raise ValueError("Listing is not available for ordering.")
    if quantity_kg > listing.available_quantity_kg:
        raise ValueError(f"Requested {quantity_kg} kg exceeds available {listing.available_quantity_kg} kg.")

    total_amount = round(quantity_kg * listing.asking_price_per_kg, 2)
    order = PurchaseOrder(
        listing_id=listing.id,
        buyer_id=buyer.id,
        quantity_kg=quantity_kg,
        unit_price_per_kg=listing.asking_price_per_kg,
        total_amount=total_amount,
        delivery_option=delivery_option,
        order_status="pending_farmer_approval",
        server_verified=True,
        client_sync_id=client_sync_id,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_consumer_marketplace_feed(db: Session, crop: str | None = None) -> list[dict[str, Any]]:
    """
    Consumer-focused marketplace view: clearly shows WHO is selling (farmer name & village),
    today's D2C price vs. previous/old market prices, available quantity, and quality grade.
    """
    q = db.query(ProductListing).filter(ProductListing.status.in_(["active", "partially_sold"]))
    if crop:
        q = q.filter(ProductListing.crop_name.ilike(f"%{crop.strip()}%"))

    listings = q.order_by(ProductListing.created_at.desc()).all()
    feed = []
    for l in listings:
        seller_name = "Verified Farmer Group"
        if l.farmer_id:
            fp = db.query(FarmerProfile).filter(FarmerProfile.id == l.farmer_id).first()
            if fp:
                u = db.query(User).filter(User.id == fp.user_id).first()
                if u:
                    seller_name = u.full_name

        # Fetch today's & old/previous reference mandi prices for comparison
        price_history = (
            db.query(MarketPrice)
            .filter(MarketPrice.commodity.ilike(f"%{l.crop_name}%"))
            .order_by(MarketPrice.price_date.desc())
            .limit(4)
            .all()
        )
        history_list = [
            {
                "date": str(p.price_date),
                "market": p.market_name,
                "modal_price_per_kg": round(p.modal_price_per_quintal / 100.0, 2),
                "retail_reference_per_kg": p.retail_reference_per_kg,
            }
            for p in price_history
        ]
        previous_mandi_kg = history_list[1]["modal_price_per_kg"] if len(history_list) > 1 else (
            history_list[0]["modal_price_per_kg"] if history_list else None
        )
        retail_kg = history_list[0]["retail_reference_per_kg"] if history_list else None

        item = serialize_harvest_listing(l)
        item.update(
            {
                "seller_name": seller_name,
                "todays_price_per_kg": l.asking_price_per_kg,
                "previous_mandi_price_per_kg": previous_mandi_kg,
                "comparable_retail_price_per_kg": retail_kg,
                "price_history": history_list,
            }
        )
        feed.append(item)
    return feed


def decide_purchase_order(
    db: Session,
    *,
    order_id: str,
    farmer_profile: FarmerProfile,
    decision: str,
) -> PurchaseOrder:
    order = db.query(PurchaseOrder).filter(PurchaseOrder.id == order_id).first()
    if not order:
        raise ValueError("Order not found.")
    listing = db.query(ProductListing).filter(ProductListing.id == order.listing_id).first()
    if not listing or listing.farmer_id != farmer_profile.id:
        raise PermissionError("Only the listing farmer can accept or reject this order.")
    if order.order_status != "pending_farmer_approval":
        raise ValueError(f"Order is already {order.order_status}.")

    if decision == "accept":
        if order.quantity_kg > listing.available_quantity_kg:
            raise ValueError("Insufficient remaining stock on listing.")
        listing.available_quantity_kg = round(listing.available_quantity_kg - order.quantity_kg, 2)
        listing.status = "sold_out" if listing.available_quantity_kg <= 0 else "partially_sold"
        order.order_status = "accepted"

        buyer = db.query(Buyer).filter(Buyer.id == order.buyer_id).first()
        if buyer:
            payment = Payment(
                purchase_order_id=order.id,
                payer_user_id=buyer.user_id,
                payee_user_id=farmer_profile.user_id,
                amount_inr=order.total_amount,
                payment_method="upi_escrow",
                payment_status="escrow_held",
                server_verified=True,
            )
            db.add(payment)
    else:
        order.order_status = "rejected"

    db.commit()
    db.refresh(order)
    return order


def get_consumer_marketplace_feed(db: Session, crop: str | None = None) -> list[dict[str, Any]]:
    """
    Consumer-focused marketplace view: clearly shows WHO is selling (farmer name & village),
    today's D2C price vs. previous/old market prices, available quantity, and quality grade.
    """
    q = db.query(ProductListing).filter(ProductListing.status.in_(["active", "partially_sold"]))
    if crop:
        q = q.filter(ProductListing.crop_name.ilike(f"%{crop.strip()}%"))

    listings = q.order_by(ProductListing.created_at.desc()).all()
    feed = []
    for l in listings:
        seller_name = "Verified Farmer Group"
        if l.farmer_id:
            fp = db.query(FarmerProfile).filter(FarmerProfile.id == l.farmer_id).first()
            if fp:
                u = db.query(User).filter(User.id == fp.user_id).first()
                if u:
                    seller_name = u.full_name

        # Fetch today's & old/previous reference mandi prices for comparison
        price_history = (
            db.query(MarketPrice)
            .filter(MarketPrice.commodity.ilike(f"%{l.crop_name}%"))
            .order_by(MarketPrice.price_date.desc())
            .limit(4)
            .all()
        )
        history_list = [
            {
                "date": str(p.price_date),
                "market": p.market_name,
                "modal_price_per_kg": round(p.modal_price_per_quintal / 100.0, 2),
                "retail_reference_per_kg": p.retail_reference_per_kg,
            }
            for p in price_history
        ]
        previous_mandi_kg = history_list[1]["modal_price_per_kg"] if len(history_list) > 1 else (
            history_list[0]["modal_price_per_kg"] if history_list else None
        )
        retail_kg = history_list[0]["retail_reference_per_kg"] if history_list else None

        item = serialize_harvest_listing(l)
        item.update(
            {
                "seller_name": seller_name,
                "todays_price_per_kg": l.asking_price_per_kg,
                "previous_mandi_price_per_kg": previous_mandi_kg,
                "comparable_retail_price_per_kg": retail_kg,
                "price_history": history_list,
            }
        )
        feed.append(item)
    return feed
