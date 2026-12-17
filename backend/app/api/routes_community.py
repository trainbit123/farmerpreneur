from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user, require_roles
from app.core.database import get_db
from app.core.security import FARMER_ROLES
from app.models.orm import CommunityMember, CommunityMessage, FarmerCommunity, User
from app.schemas.api_schemas import (
    CommunityCreateRequest,
    CommunityMessageCreateRequest,
    PooledLotCreateRequest,
)
from app.services.community_fpo_service import (
    create_community,
    create_pooled_produce_lot,
    get_user_communities,
    match_farmer_community,
    translate_community_message,
)
from app.services.voice_assistant_service import handle_voice_query


router = APIRouter(prefix="/api/v1/community", tags=["Farmer Communities & FPO Ecosystem"])


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, list[WebSocket]] = {}

    async def connect(self, room_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._rooms.setdefault(room_id, []).append(websocket)

    def disconnect(self, room_id: str, websocket: WebSocket) -> None:
        if room_id in self._rooms and websocket in self._rooms[room_id]:
            self._rooms[room_id].remove(websocket)

    async def broadcast(self, room_id: str, payload: dict) -> None:
        for ws in list(self._rooms.get(room_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(room_id, ws)


ws_manager = ConnectionManager()


@router.get("/my-communities")
def api_my_communities(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Strictly returns only communities this user created or joined via invite link/code."""
    return get_user_communities(db, user_id=user.id)


@router.get("/match")
def api_match_communities(
    state: str = "",
    district: str = "",
    village: str | None = None,
    crop: str | None = None,
    community_focus: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return match_farmer_community(
        db,
        village=village,
        district=district,
        state=state,
        crop=crop,
        community_focus=community_focus,
        viewer_user_id=user.id if user else None,
    )


@router.post("/groups", status_code=status.HTTP_201_CREATED)
def api_create_group(
    payload: CommunityCreateRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    try:
        group = create_community(
            db,
            admin_user_id=user.id,
            name=payload.name,
            entity_type=payload.entity_type,
            community_focus=payload.community_focus,
            is_private=payload.is_private,
            registration_number=payload.registration_number,
            state=payload.state,
            district=payload.district,
            mandal_taluk=payload.mandal_taluk,
            village=payload.village,
            primary_crops=payload.primary_crops,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "id": group.id,
        "name": group.name,
        "entity_type": group.entity_type,
        "community_focus": group.community_focus,
        "invite_code": group.invite_code,
        "share_path": f"/?join={group.invite_code or group.id}",
        "is_legally_registered_fpo": group.is_legally_registered_fpo,
        "registration_number": group.registration_number,
    }


@router.post("/join-by-code/{invite_code}")
def api_join_by_code(
    invite_code: str,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    group = (
        db.query(FarmerCommunity)
        .filter((FarmerCommunity.invite_code == invite_code) | (FarmerCommunity.id == invite_code))
        .first()
    )
    if not group:
        raise HTTPException(status_code=404, detail="Community invite link or code is invalid.")
    existing = (
        db.query(CommunityMember)
        .filter(CommunityMember.community_id == group.id, CommunityMember.user_id == user.id)
        .first()
    )
    if not existing:
        db.add(CommunityMember(community_id=group.id, user_id=user.id, member_role="member", is_verified=False))
        db.commit()
    return {"status": "joined", "community_id": group.id, "community_name": group.name, "invite_code": group.invite_code}


@router.post("/groups/{group_id}/ask-bot", status_code=status.HTTP_201_CREATED)
async def api_ask_community_bot(
    group_id: str,
    question: str,
    language: str = "en",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """In-group WhatsApp-style helper bot answering pesticides, fertilizers & past-crop questions."""
    group = db.query(FarmerCommunity).filter(FarmerCommunity.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Community not found.")
    if group.is_private:
        is_member = db.query(CommunityMember).filter(CommunityMember.community_id == group_id, CommunityMember.user_id == user.id).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Private community: join via invite link/code first.")

    user_msg = CommunityMessage(
        community_id=group_id,
        sender_user_id=user.id,
        message_type="text",
        original_language=language,
        content=question,
    )
    db.add(user_msg)

    ai_res = handle_voice_query(db, query=question, language=language, state=group.state, district=group.district)
    bot_text = f"🤖 Community Helper Bot: {ai_res.get('localized_response_text') or ai_res.get('response_text')}"
    bot_msg = CommunityMessage(
        community_id=group_id,
        sender_user_id=group.admin_user_id,
        message_type="announcement",
        original_language=language,
        content=bot_text,
    )
    db.add(bot_msg)
    db.commit()
    db.refresh(bot_msg)
    return {"question_saved": True, "bot_reply": bot_text, "message_id": bot_msg.id}


@router.post("/groups/{group_id}/join")
def api_join_group(
    group_id: str,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    group = db.query(FarmerCommunity).filter(FarmerCommunity.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Community not found.")
    if group.is_private:
        is_member = db.query(CommunityMember).filter(CommunityMember.community_id == group_id, CommunityMember.user_id == user.id).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Private community: join via invite link/code to chat.")
    existing = (
        db.query(CommunityMember)
        .filter(CommunityMember.community_id == group_id, CommunityMember.user_id == user.id)
        .first()
    )
    if existing:
        return {"status": "already_member", "community_id": group_id}
    db.add(CommunityMember(community_id=group_id, user_id=user.id, member_role="member", is_verified=False))
    db.commit()
    return {"status": "joined", "community_id": group_id}


@router.post("/groups/{group_id}/messages", status_code=status.HTTP_201_CREATED)
async def api_post_message(
    group_id: str,
    payload: CommunityMessageCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group = db.query(FarmerCommunity).filter(FarmerCommunity.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Community not found.")
    if group.is_private:
        is_member = db.query(CommunityMember).filter(CommunityMember.community_id == group_id, CommunityMember.user_id == user.id).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Private community: join via invite link/code to chat.")

    translations_cache = {}
    if payload.target_language and payload.target_language != payload.original_language:
        tr = translate_community_message(db, payload.content, payload.original_language, payload.target_language)
        translations_cache[payload.target_language] = tr["translated_text"]

    msg = CommunityMessage(
        community_id=group_id,
        sender_user_id=user.id,
        message_type=payload.message_type,
        original_language=payload.original_language,
        content=payload.content,
        translations_cache=translations_cache,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    event_payload = {
        "id": msg.id,
        "community_id": group_id,
        "sender_name": user.full_name,
        "message_type": msg.message_type,
        "original_language": msg.original_language,
        "content": msg.content,
        "translations_cache": msg.translations_cache,
        "created_at": msg.created_at.isoformat(),
    }
    await ws_manager.broadcast(group_id, event_payload)
    return event_payload


@router.get("/groups/{group_id}/messages")
def api_get_messages(
    group_id: str,
    target_language: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    group = db.query(FarmerCommunity).filter(FarmerCommunity.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Community not found.")
    if group.is_private:
        if not user:
            raise HTTPException(status_code=401, detail="Login required for private community.")
        is_member = db.query(CommunityMember).filter(CommunityMember.community_id == group_id, CommunityMember.user_id == user.id).first()
        if not is_member:
            raise HTTPException(status_code=403, detail="Private community: join via invite link/code to view messages.")
    msgs = (
        db.query(CommunityMessage)
        .filter(CommunityMessage.community_id == group_id)
        .order_by(CommunityMessage.created_at.desc())
        .limit(50)
        .all()
    )
    out = []
    for m in msgs:
        translated = None
        if target_language and target_language != m.original_language:
            translated = (m.translations_cache or {}).get(target_language)
            if not translated:
                translated = translate_community_message(db, m.content, m.original_language, target_language)["translated_text"]
        sender = db.query(User).filter(User.id == m.sender_user_id).first()
        out.append(
            {
                "id": m.id,
                "sender_user_id": m.sender_user_id,
                "sender_name": sender.full_name if sender else "Farmer",
                "message_type": m.message_type,
                "original_language": m.original_language,
                "content": m.content,
                "translated_content": translated,
                "created_at": m.created_at.isoformat(),
            }
        )
    return out


@router.post("/pooled-lots", status_code=status.HTTP_201_CREATED)
def api_create_pooled_lot(
    payload: PooledLotCreateRequest,
    user: User = Depends(require_roles(*FARMER_ROLES)),
    db: Session = Depends(get_db),
):
    try:
        return create_pooled_produce_lot(
            db,
            group_id=payload.community_id,
            crop=payload.crop_slug,
            contributions=[c.model_dump() for c in payload.contributions],
            quality_grade=payload.quality_grade,
            target_price_per_kg=payload.target_price_per_kg,
            shared_transport_cost=payload.shared_transport_cost,
            logistics_expenses=payload.logistics_expenses,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/translate")
def api_translate_message(
    message: str,
    source_language: str,
    target_language: str,
    db: Session = Depends(get_db),
):
    return translate_community_message(db, message, source_language, target_language)


@router.websocket("/ws/{group_id}")
async def community_websocket(websocket: WebSocket, group_id: str):
    await ws_manager.connect(group_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await ws_manager.broadcast(group_id, data)
    except WebSocketDisconnect:
        ws_manager.disconnect(group_id, websocket)
