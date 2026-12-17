# FARPRENEUR Deployment Guide

## 1. Local Development (Python FastAPI + SQLite + Admin Portal)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints once running:
- API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`
- Admin Governance Console: `http://localhost:8000/admin/`

## 2. Production Stack with Docker (PostgreSQL + Redis + FastAPI)

```bash
docker compose up --build -d
```

This provisions:
- PostgreSQL 16 initialized with `database/schema.sql` (all 32 normalized tables)
- Redis 7 for caching and real-time pub/sub
- FastAPI backend on port `8000`

## 3. Flutter Android Application

Requires Flutter SDK (`>= 3.24`) and Android SDK:

```bash
cd mobile
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter gen-l10n
flutter test
flutter build apk --release
```

Update `FarpreneurApiClient.baseUrl` in `mobile/lib/core/network/api_client.dart` to point to your deployed HTTPS backend URL (default `http://10.0.2.2:8000` targets the host machine from an Android Emulator).
