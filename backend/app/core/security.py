from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings


ALL_ROLES = {
    "individual_farmer",
    "farmer_group_member",
    "farmer_group_admin",
    "fpo_admin",
    "consumer",
    "retailer",
    "wholesaler",
    "agricultural_processor",
    "sugar_mill_buyer",
    "transport_provider",
    "agricultural_expert",
    "gov_info_admin",
    "platform_admin",
}

FARMER_ROLES = {
    "individual_farmer",
    "farmer_group_member",
    "farmer_group_admin",
    "fpo_admin",
}

PROCUREMENT_BUYER_ROLES = {
    "sugar_mill_buyer",
    "agricultural_processor",
    "wholesaler",
    "retailer",
    "consumer",
}

ADMIN_ROLES = {"platform_admin", "gov_info_admin"}


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: str, role: str, extra: dict[str, Any] | None = None) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])


def record_audit_log(
    db: Session,
    *,
    actor_user_id: str | None,
    action: str,
    target_entity: str,
    target_id: str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> None:
    from app.models.orm import AuditLog

    log = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_entity=target_entity,
        target_id=target_id,
        details=details or {},
        ip_address=ip_address,
    )
    db.add(log)
