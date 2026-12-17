from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes_admin import router as admin_router
from app.api.routes_auth import router as auth_router
from app.api.routes_business import router as business_router
from app.api.routes_community import router as community_router
from app.api.routes_intelligence import router as intelligence_router
from app.api.routes_marketplace import router as marketplace_router
from app.api.routes_sync import router as sync_router
from app.core.config import ROOT_DIR, settings
from app.core.database import Base, SessionLocal, engine
from app.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="India's AI-Powered, Offline-First Digital Agriculture and Farmer Business Ecosystem",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(intelligence_router)
app.include_router(marketplace_router)
app.include_router(community_router)
app.include_router(business_router)
app.include_router(sync_router)
app.include_router(admin_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "offline_packs_dir": settings.knowledge_base_dir,
    }


admin_dir = Path(ROOT_DIR) / "admin_dashboard"
if admin_dir.exists():
    app.mount("/admin", StaticFiles(directory=str(admin_dir), html=True), name="admin_dashboard")

assets_dir = Path(ROOT_DIR) / "assets"
if assets_dir.exists():
    app.mount("/static", StaticFiles(directory=str(assets_dir)), name="static_assets")

uploads_dir = Path(settings.uploads_dir)
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

frontend_dir = Path(ROOT_DIR) / "frontend_web"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend_web")
