# FARPRENEUR

**One Farmer. One Business. A Stronger Farming Community.**

India's AI-Powered, Offline-First Digital Agriculture and Farmer Business Ecosystem built for small, marginal, and commercial farmers, farmer groups, FPOs, buyers, sugar mills, processors, agricultural experts, and administrators.

## Implemented Architecture & Deliverables

1. **Normalized PostgreSQL & SQLite Database (`database/schema.sql`, `backend/app/models/orm.py`)**: 32 normalized tables covering users (13 RBAC roles), farmer profiles, farms, fields, crop cycles, harvests, RAG knowledge, pests/diseases, CIBRC-verified pesticide references, weather, mandi prices, communities vs. FPOs, pooled lots, D2C listings, standing crop listings, procurement bids, crop contracts, deliveries, payments, expenses, government schemes, translations, offline sync queue, and audit logs.
2. **Modular FastAPI Backend (`backend/app/`)**:
   - **No Aadhaar required to browse** crops, schemes, weather, or mandi prices.
   - **Strict farmer financial privacy**: one farmer cannot access another farmer's private expenses or profit ledger.
   - **Harvested D2C Marketplace** + `suggest_fair_d2c_price()` transparent breakdown.
   - **Standing Crop Contract Marketplace** (`compare_crop_contracts()`) comparing bids by **NET farmer realization** after harvesting, transportation, and quality deductions, with buyer verification, consultation confirmation, and dispute/cancellation handling.
   - **Community & FPO Ecosystem** separating informal groups from legally registered FPOs and computing pooled produce lot revenue splits.
   - **Grounded RAG & Crop Doctor** with official source citations, CIBRC label-only pesticide guidance (never inventing dosages), and expert escalation.
   - **Idempotent Offline Sync** (`synchronize_offline_data()`) with deduplication (`client_mutation_id`) and stock conflict detection.
3. **Offline-First Knowledge Packs (`knowledge_base/`)**: Versioned JSON packs covering 22 Scheduled Indian Languages, 12+ major Indian crops across categories, pest/pesticide safety references, government schemes, weather advisory rules, FPO/export guides (DGFT/APEDA/FSSAI), and clearly labeled sample mandi price references.
4. **Flutter Mobile App (`mobile/`)**: Material 3 rural-friendly 5-tab UI (`Home`, `My Farm`, `Marketplace`, `Community`, `Assistant`) + `More`, GoRouter `StatefulShellRoute`, Riverpod, Drift SQLite offline tables, and `OfflineSyncEngine`.
5. **Admin Governance Console (`admin_dashboard/`)**: Accessible semantic HTML5/CSS/JS portal served at `/admin/` for buyer verification, contract dispute monitoring, ecosystem metrics, and audit log review.
6. **Infrastructure & Docs (`docker-compose.yml`, `backend/Dockerfile`, `.github/workflows/ci.yml`, `docs/`)**.

## Demo Accounts (Sample Data — Password: `Farpreneur@123`)

| Role | Phone | Notes |
| --- | --- | --- |
| `platform_admin` | `9000000001` | Access `/admin/` console & buyer verification |
| `individual_farmer` | `9876543210` | Ramesh Reddy (Guntur, AP) — Paddy D2C & expenses |
| `farmer_group_admin` | `9876543211` | Suresh Patil (Kolhapur, MH) — Standing Sugarcane bids |
| `fpo_admin` | `9876543212` | Kavitha Devi (Nizamabad, TS) — Registered FPO |
| `sugar_mill_buyer` | `9876543213` | Sahyadri Cooperative Sugar Mill (Verified) |
| `agricultural_processor` | `9876543214` | Deccan Cane Contractors (Pending verification) |
| `consumer` | `9876543215` | Ananya Sharma (D2C buyer) |

## Offline vs. Online Capability Boundary

- **Works Offline**: Downloaded 22-language agricultural packs, crop cultivation guides, pest/disease references, verified pesticide safety tables, government scheme rules, cached weather & mandi prices (explicitly marked cached with date), local farm expense logging, harvest listing drafts, order drafts (`server_verified = false`), and queued mutations.
- **Requires Internet**: Real-time Agmarknet/e-NAM & IMD live feeds (sample/cached data is clearly labeled when offline), WebSocket community chat, server verification & confirmation of marketplace orders/escrow payments, and full neural machine translation/cloud speech for languages without on-device STT/TTS.

## Running Backend Tests

```bash
backend\.venv\Scripts\python -m pytest backend\tests -v
```
