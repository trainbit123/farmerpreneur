from datetime import date, datetime
from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import Expense, FarmerProfile, OfflineSyncQueue, ProductListing, PurchaseOrder
from app.services.marketplace_service import create_harvest_listing


def synchronize_offline_data(
    db: Session,
    *,
    user_id: str,
    device_id: str,
    changes: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Required Function: synchronize_offline_data(device_id, changes)
    Processes queued offline mutations with idempotency (deduplicating client_mutation_id),
    conflict detection, and strict rule that offline orders cannot self-confirm payment.
    """
    results: list[dict[str, Any]] = []
    farmer = db.query(FarmerProfile).filter(FarmerProfile.user_id == user_id).first()

    for ch in changes:
        mut_id = ch["client_mutation_id"]
        entity = ch["entity_type"]
        op = ch["operation"]
        payload = ch["payload"]

        existing = (
            db.query(OfflineSyncQueue)
            .filter(OfflineSyncQueue.device_id == device_id, OfflineSyncQueue.client_mutation_id == mut_id)
            .first()
        )
        if existing:
            results.append(
                {
                    "client_mutation_id": mut_id,
                    "status": "duplicate_skipped",
                    "previous_sync_status": existing.sync_status,
                }
            )
            continue

        sync_status = "applied"
        conflict_details = None
        created_entity_id = None

        try:
            if entity == "expense" and op == "create":
                if not farmer:
                    raise ValueError("Farmer profile required for expense sync.")
                exp_date = date.fromisoformat(str(payload.get("expense_date", date.today())))
                exp = Expense(
                    farmer_id=farmer.id,
                    crop_cycle_id=payload.get("crop_cycle_id"),
                    category=payload.get("category", "other"),
                    amount_inr=float(payload.get("amount_inr", 0.0)),
                    description=payload.get("description"),
                    entered_via_voice=bool(payload.get("entered_via_voice", False)),
                    expense_date=exp_date,
                    client_sync_id=mut_id,
                )
                db.add(exp)
                db.flush()
                created_entity_id = exp.id

            elif entity == "harvest_listing" and op == "create":
                if not farmer:
                    raise ValueError("Farmer profile required for listing sync.")
                avail_date = date.fromisoformat(str(payload.get("harvest_availability_date", date.today())))
                res = create_harvest_listing(
                    db,
                    farmer_id=farmer.id,
                    crop=payload["crop_name"],
                    quantity=float(payload["quantity_kg"]),
                    quality=payload.get("quality_grade", "A"),
                    price=payload.get("asking_price_per_kg"),
                    state=payload.get("state", farmer.state),
                    district=payload.get("district", farmer.district),
                    harvest_availability_date=avail_date,
                    village=payload.get("village", farmer.village),
                    photos=payload.get("photos", []),
                    is_offline_draft=bool(payload.get("is_offline_draft", False)),
                    client_sync_id=mut_id,
                )
                created_entity_id = res["id"]

            elif entity == "purchase_order" and op == "create":
                # Offline order drafts MUST undergo server stock verification and stay pending_farmer_approval
                listing = db.query(ProductListing).filter(ProductListing.id == payload.get("listing_id")).first()
                qty = float(payload.get("quantity_kg", 0))
                if not listing or listing.available_quantity_kg < qty:
                    sync_status = "conflict"
                    conflict_details = "Insufficient available stock on server when offline order draft synced."
                else:
                    order = PurchaseOrder(
                        listing_id=listing.id,
                        buyer_id=payload["buyer_id"],
                        quantity_kg=qty,
                        unit_price_per_kg=listing.asking_price_per_kg,
                        total_amount=round(qty * listing.asking_price_per_kg, 2),
                        delivery_option=payload.get("delivery_option", "farm_pickup"),
                        order_status="pending_farmer_approval",
                        server_verified=True,
                        client_sync_id=mut_id,
                    )
                    db.add(order)
                    db.flush()
                    created_entity_id = order.id
            else:
                sync_status = "rejected"
                conflict_details = f"Unsupported offline entity/operation: {entity}/{op}"
        except Exception as exc:
            sync_status = "conflict"
            conflict_details = str(exc)

        queue_rec = OfflineSyncQueue(
            user_id=user_id,
            device_id=device_id,
            client_mutation_id=mut_id,
            entity_type=entity,
            operation=op,
            payload=payload,
            sync_status=sync_status,
            conflict_details=conflict_details,
        )
        db.add(queue_rec)
        db.commit()

        results.append(
            {
                "client_mutation_id": mut_id,
                "entity_type": entity,
                "status": sync_status,
                "created_entity_id": created_entity_id,
                "conflict_details": conflict_details,
            }
        )

    return {
        "device_id": device_id,
        "processed_count": len(results),
        "results": results,
    }
