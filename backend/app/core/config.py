from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "FARPRENEUR Agricultural Business OS"
    app_version: str = "2.0.0"
    database_url: str = f"sqlite:///{(ROOT_DIR / 'backend' / 'farpreneur.db').as_posix()}"
    redis_url: str | None = None
    jwt_secret_key: str = "farpreneur-dev-secret-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    knowledge_base_dir: str = str(ROOT_DIR / "knowledge_base")
    assets_dir: str = str(ROOT_DIR / "assets")
    uploads_dir: str = str(ROOT_DIR / "backend" / "uploads")
    enable_demo_seed: bool = True

    # Selected Ecosystem Providers (optional keys enable live cloud integrations; offline/SQLite fallback always works)
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    bhashini_user_id: str | None = None
    bhashini_api_key: str | None = None
    bhashini_ulca_key: str | None = None
    data_gov_api_key: str | None = None
    mappls_access_token: str | None = None
    google_routes_api_key: str | None = None
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    fcm_server_key: str | None = None
    enable_open_meteo_live: bool = False  # Opt-in live fetch; tests & offline mode use deterministic cache first
    enable_online_translation: bool = True  # Live 22-language portal translation cached in SQLite (skipped in pytest)


settings = Settings()
