import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.orm import User
from app.schemas.api_schemas import OfflineSyncBatchRequest
from app.services.i18n_service import get_i18n_bundle, translate_batch
from app.services.sync_service import synchronize_offline_data


router = APIRouter(prefix="/api/v1/sync", tags=["Offline Knowledge Packs & Synchronization"])


class TranslateBatchRequest(BaseModel):
    texts: list[str]
    target_language: str


@router.get("/i18n/bundle")
def api_get_i18n_bundle(lang: str = "en"):
    """Backend-driven 22-language UI & agricultural glossary bundle."""
    return get_i18n_bundle(lang=lang)


@router.post("/i18n/translate-batch")
def api_translate_batch(payload: TranslateBatchRequest, db: Session = Depends(get_db)):
    """Batch-translate any dynamic portal strings into the farmer's selected language."""
    return {
        "target_language": payload.target_language,
        "translations": translate_batch(db, payload.texts, payload.target_language),
    }


@router.get("/languages")
def get_supported_languages():
    path = Path(settings.knowledge_base_dir) / "languages_22.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Language pack catalog not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/knowledge-pack/manifest")
def get_knowledge_pack_manifest():
    path = Path(settings.knowledge_base_dir) / "manifest.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Manifest not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/knowledge-pack/file/{filename}")
def download_knowledge_pack_file(filename: str):
    safe_name = Path(filename).name
    path = Path(settings.knowledge_base_dir) / safe_name
    if not path.exists() or path.suffix != ".json":
        raise HTTPException(status_code=404, detail="Knowledge pack file not found.")
    return json.loads(path.read_text(encoding="utf-8"))


@router.post("/offline-batch")
def api_synchronize_offline_data(
    payload: OfflineSyncBatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return synchronize_offline_data(
        db,
        user_id=user.id,
        device_id=payload.device_id,
        changes=[c.model_dump() for c in payload.changes],
    )
