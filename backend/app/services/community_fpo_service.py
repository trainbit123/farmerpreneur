import hashlib
import uuid
from datetime import date
from typing import Any
from sqlalchemy.orm import Session

from app.models.orm import (
    CommunityMember,
    CommunityMessage,
    FarmerCommunity,
    PooledProduceLot,
    ProductListing,
    Translation,
)


def _make_invite_code(name: str) -> str:
    prefix = "".join(ch for ch in name.upper() if ch.isalpha())[:3] or "FRM"
    return f"FP-{prefix}-{uuid.uuid4().hex[:4].upper()}"


def create_community(
    db: Session,
    *,
    admin_user_id: str,
    name: str,
    entity_type: str,
    community_focus: str = "farm_and_field",
    is_private: bool = True,
    registration_number: str | None,
    state: str,
    district: str,
    mandal_taluk: str | None,
    village: str | None,
    primary_crops: list[str],
) -> FarmerCommunity:
    """
    Create a farmer group or legally registered FPO grouped around farms, fields, weather zones, or govt schemes.
    Private communities (default True) are visible only to creator and members who join via invite link/code.
    """
    is_fpo = entity_type in {"registered_fpo", "producer_company"}
    if is_fpo and not (registration_number and registration_number.strip()):
        raise ValueError("Registered FPO / Producer Company must include a valid legal registration number (CIN/Co-op ID).")
    if not is_fpo and registration_number:
        registration_number = None

    community = FarmerCommunity(
        name=name,
        entity_type=entity_type,
        community_focus=community_focus,
        invite_code=_make_invite_code(name),
        is_private=is_private,
        registration_number=registration_number,
        is_legally_registered_fpo=is_fpo,
        state=state,
        district=district,
        mandal_taluk=mandal_taluk,
        village=village,
        primary_crops=primary_crops,
        admin_user_id=admin_user_id,
    )
    db.add(community)
    db.flush()

    member = CommunityMember(
        community_id=community.id,
        user_id=admin_user_id,
        member_role="admin",
        is_verified=True,
    )
    db.add(member)
    db.commit()
    db.refresh(community)
    return community


def match_farmer_community(
    db: Session,
    village: str | None,
    district: str,
    state: str,
    crop: str | None = None,
    community_focus: str | None = None,
    viewer_user_id: str | None = None,
) -> list[dict[str, Any]]:
    """Find public communities or private communities the viewer is already a member of."""
    all_groups = db.query(FarmerCommunity).filter(FarmerCommunity.state.ilike(f"%{state.strip()}%")).all() if state else db.query(FarmerCommunity).all()
    if not all_groups:
        all_groups = db.query(FarmerCommunity).all()

    member_ids = (
        {m.community_id for m in db.query(CommunityMember).filter(CommunityMember.user_id == viewer_user_id).all()}
        if viewer_user_id
        else set()
    )
    all_groups = [g for g in all_groups if (not g.is_private) or (g.id in member_ids)]

    if community_focus:
        focused = [g for g in all_groups if g.community_focus == community_focus]
        if focused:
            all_groups = focused

    scored: list[tuple[int, FarmerCommunity]] = []
    for g in all_groups:
        score = 10
        if district and district.lower() in g.district.lower():
            score += 30
        if village and g.village and village.lower() in g.village.lower():
            score += 40
        if crop and any(crop.lower() in c.lower() for c in (g.primary_crops or [])):
            score += 25
        scored.append((score, g))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for score, g in scored:
        member_count = db.query(CommunityMember).filter(CommunityMember.community_id == g.id).count()
        results.append(
            {
                "id": g.id,
                "name": g.name,
                "entity_type": g.entity_type,
                "community_focus": g.community_focus,
                "is_private": g.is_private,
                "invite_code": g.invite_code,
                "share_path": f"/?join={g.invite_code or g.id}",
                "legal_status_label": (
                    f"Legally Registered FPO ({g.registration_number})"
                    if g.is_legally_registered_fpo
                    else "Informal Farmer Community Group (Not a legally registered FPO)"
                ),
                "is_legally_registered_fpo": g.is_legally_registered_fpo,
                "state": g.state,
                "district": g.district,
                "mandal_taluk": g.mandal_taluk,
                "village": g.village,
                "primary_crops": g.primary_crops,
                "member_count": member_count,
                "match_score": score,
            }
        )
    return results


def get_user_communities(db: Session, user_id: str) -> list[dict[str, Any]]:
    """Return ONLY communities created or joined via invite link/code by this user."""
    memberships = db.query(CommunityMember).filter(CommunityMember.user_id == user_id).all()
    cids = [m.community_id for m in memberships]
    if not cids:
        return []
    groups = db.query(FarmerCommunity).filter(FarmerCommunity.id.in_(cids)).order_by(FarmerCommunity.created_at.desc()).all()
    out = []
    for g in groups:
        cnt = db.query(CommunityMember).filter(CommunityMember.community_id == g.id).count()
        out.append(
            {
                "id": g.id,
                "name": g.name,
                "entity_type": g.entity_type,
                "community_focus": g.community_focus,
                "is_private": g.is_private,
                "invite_code": g.invite_code,
                "share_path": f"/?join={g.invite_code or g.id}",
                "legal_status_label": (
                    f"Legally Registered FPO ({g.registration_number})"
                    if g.is_legally_registered_fpo
                    else "Private Invite-Only Farmer Community" if g.is_private else "Farmer Community Group"
                ),
                "is_legally_registered_fpo": g.is_legally_registered_fpo,
                "state": g.state,
                "district": g.district,
                "primary_crops": g.primary_crops,
                "member_count": cnt,
            }
        )
    return out


def create_pooled_produce_lot(
    db: Session,
    group_id: str,
    crop: str,
    contributions: list[dict[str, Any]],
    *,
    quality_grade: str = "A",
    target_price_per_kg: float = 80.0,
    shared_transport_cost: float = 0.0,
    logistics_expenses: float = 0.0,
    publish_listing: bool = True,
) -> dict[str, Any]:
    """
    Required Function: create_pooled_produce_lot(group_id, crop, quantity/contributions)
    Combines individual farmer quantities (e.g., 5 farmers x 2 quintals = 10 quintals) into
    one pooled listing and computes transparent individual revenue shares & logistics deductions.
    """
    group = db.query(FarmerCommunity).filter(FarmerCommunity.id == group_id).first()
    if not group:
        raise ValueError("Farmer community / FPO not found.")
    if not contributions:
        raise ValueError("At least one farmer contribution is required.")

    total_qty = round(sum(float(c["quantity_kg"]) for c in contributions), 2)
    if total_qty <= 0:
        raise ValueError("Total pooled quantity must be positive.")

    gross_revenue = round(total_qty * target_price_per_kg, 2)
    total_expenses = round(shared_transport_cost + logistics_expenses, 2)
    net_distributable = round(gross_revenue - total_expenses, 2)

    member_payouts = []
    for c in contributions:
        qty = float(c["quantity_kg"])
        share_ratio = qty / total_qty
        member_gross = round(gross_revenue * share_ratio, 2)
        member_expense = round(total_expenses * share_ratio, 2)
        member_net = round(member_gross - member_expense, 2)
        member_payouts.append(
            {
                "farmer_user_id": c["farmer_user_id"],
                "farmer_name": c["farmer_name"],
                "quantity_kg": qty,
                "share_percentage": round(share_ratio * 100.0, 2),
                "gross_revenue_inr": member_gross,
                "shared_logistics_deduction_inr": member_expense,
                "net_payout_inr": member_net,
            }
        )

    breakdown = {
        "total_quantity_kg": total_qty,
        "total_quantity_quintals": round(total_qty / 100.0, 2),
        "target_price_per_kg": target_price_per_kg,
        "gross_revenue_inr": gross_revenue,
        "shared_transport_cost_inr": shared_transport_cost,
        "logistics_expenses_inr": logistics_expenses,
        "total_expenses_inr": total_expenses,
        "net_distributable_inr": net_distributable,
        "member_payouts": member_payouts,
    }

    lot = PooledProduceLot(
        community_id=group.id,
        crop_slug=crop,
        quality_grade=quality_grade,
        total_quantity_kg=total_qty,
        target_price_per_kg=target_price_per_kg,
        shared_transport_cost=shared_transport_cost,
        logistics_expenses=logistics_expenses,
        contributions=contributions,
        distribution_breakdown=breakdown,
        status="listed" if publish_listing else "open",
    )
    db.add(lot)
    db.flush()

    listing_id = None
    if publish_listing:
        listing = ProductListing(
            farmer_id=None,
            pooled_lot_id=lot.id,
            crop_name=crop,
            quantity_kg=total_qty,
            available_quantity_kg=total_qty,
            quality_grade=quality_grade,
            asking_price_per_kg=target_price_per_kg,
            state=group.state,
            district=group.district,
            village=group.village,
            harvest_availability_date=date.today(),
            status="active",
        )
        db.add(listing)
        db.flush()
        listing_id = listing.id

    db.commit()
    db.refresh(lot)
    return {
        "pooled_lot_id": lot.id,
        "community_id": group.id,
        "community_name": group.name,
        "is_legally_registered_fpo": group.is_legally_registered_fpo,
        "marketplace_listing_id": listing_id,
        "distribution_breakdown": breakdown,
    }


# Deterministic agricultural phrase/term translation table for offline-safe multilingual support
_AGRI_TRANSLATION_TERMS: dict[str, dict[str, str]] = {
    "hi": {
        "paddy": "धान",
        "pulses": "दलहन",
        "sugarcane": "गन्ना",
        "quintal": "क्विंटल",
        "price": "भाव",
        "harvest": "कटाई",
        "transport": "परिवहन",
        "water": "सिंचाई",
        "rain": "बारिश",
        "group": "किसान समूह",
        "tomorrow": "कल",
    },
    "te": {
        "paddy": "వరి",
        "pulses": "పప్పుధాన్యాలు",
        "sugarcane": "చెరకు",
        "quintal": "క్వింటాలు",
        "price": "ధర",
        "harvest": "కోత",
        "transport": "రవాణా",
        "water": "నీటిపారుదల",
        "rain": "వర్షం",
        "group": "రైతు సంఘం",
        "tomorrow": "రేపు",
    },
    "ta": {
        "paddy": "நெல்",
        "pulses": "பயறு",
        "sugarcane": "கரும்பு",
        "quintal": "குவிண்டால்",
        "price": "விலை",
        "harvest": "அறுவடை",
        "transport": "போக்குவரத்து",
    },
    "kn": {
        "paddy": "ಭತ್ತ",
        "pulses": "ಬೇಳೆಕಾಳು",
        "sugarcane": "ಕಬ್ಬು",
        "quintal": "ಕ್ವಿಂಟಾಲ್",
        "price": "ಬೆಲೆ",
    },
    "mr": {
        "paddy": "भात",
        "pulses": "कडधान्य",
        "sugarcane": "ऊस",
        "quintal": "क्विंटल",
        "price": "भाव",
    },
}


def translate_community_message(
    db: Session,
    message: str,
    source_language: str,
    target_language: str,
) -> dict[str, Any]:
    """
    Required Function: translate_community_message(message, source_language, target_language)
    Checks cached translations table first, then applies domain glossary enrichment + honest
    indication when full neural MT requires online service.
    """
    if source_language == target_language:
        return {
            "source_language": source_language,
            "target_language": target_language,
            "translated_text": message,
            "translation_mode": "identity",
        }

    src_hash = hashlib.sha256(message.strip().encode("utf-8")).hexdigest()
    cached = (
        db.query(Translation)
        .filter(
            Translation.source_hash == src_hash,
            Translation.source_language == source_language,
            Translation.target_language == target_language,
        )
        .first()
    )
    if cached:
        return {
            "source_language": source_language,
            "target_language": target_language,
            "translated_text": cached.translated_text,
            "translation_mode": "cached",
        }

    glossary = _AGRI_TRANSLATION_TERMS.get(target_language, {})
    words = message.split()
    replaced = []
    hits = 0
    for w in words:
        clean = w.lower().strip(".,!?")
        if clean in glossary:
            replaced.append(f"{glossary[clean]} ({w})")
            hits += 1
        else:
            replaced.append(w)

    translated = (
        " ".join(replaced)
        if hits > 0
        else f"[{target_language.upper()} glossary preview] {message}"
    )

    rec = Translation(
        source_hash=src_hash,
        source_language=source_language,
        target_language=target_language,
        source_text=message,
        translated_text=translated,
        domain="community",
    )
    db.add(rec)
    db.commit()

    return {
        "source_language": source_language,
        "target_language": target_language,
        "translated_text": translated,
        "translation_mode": "glossary_assisted_offline_safe",
    }
