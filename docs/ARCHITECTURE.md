# FARPRENEUR System Architecture

## High-Level Ecosystem Architecture

```mermaid
flowchart TB
    subgraph Mobile["Flutter Android App (Offline-First)"]
        UI["5-Tab Rural UI + Voice Assistant (22 Languages)"]
        State["Riverpod + GoRouter + MVVM"]
        Drift["SQLite (Drift) Local Store + Knowledge Packs"]
        SyncQ["Persistent Offline Sync Queue"]
        UI --> State --> Drift
        State --> SyncQ
    end

    subgraph Web["Admin Governance Console"]
        AdminUI["HTML5/CSS/JS Portal (/admin)"]
    end

    subgraph Backend["FastAPI Modular Backend"]
        API["REST + WebSocket APIs + RBAC (13 Roles)"]
        Services["Crop, Crop Doctor, Weather, Standing Crop, D2C, Community/FPO, Business, Schemes"]
        RAG["Grounded RAG Engine (TF-IDF / Vector + Source Metadata)"]
        SyncSrv["Idempotent Sync & Conflict Engine"]
        API --> Services
        API --> RAG
        API --> SyncSrv
    end

    subgraph Data["Persistence & Cache"]
        PG["PostgreSQL (32 Normalized Tables)"]
        Redis["Redis Cache + In-Memory Fallback"]
    end

    SyncQ -- "Batch Sync when Online" --> SyncSrv
    State -- "REST / WebSocket" --> API
    AdminUI -- "JWT Admin RBAC" --> API
    Services --> PG
    Services --> Redis
    RAG --> PG
```

## Harvested D2C vs. Standing Crop Procurement Workflows

```mermaid
flowchart LR
    Crop["Farmer Crop Selection"] --> Check{"Requires Pre-Harvest Buyer?"}
    Check -- "No (Paddy, Pulses, Vegetables)" --> D2C["Harvested Produce D2C"]
    D2C --> AIPrice["suggest_fair_d2c_price()"]
    AIPrice --> ListH["Publish Harvest Listing"]
    ListH --> Orders["Buyer Order -> Farmer Approval -> Escrow"]

    Check -- "Yes (Sugarcane, Cotton, Tobacco)" --> Standing["Standing Crop Marketplace"]
    Standing --> Protect["Warning: Do NOT harvest without confirmed buyer"]
    Protect --> Bids["Sugar Mills & Processors Submit Bids"]
    Bids --> Compare["compare_crop_contracts(): Net Realization = Gross - Quality - Harvest - Transport"]
    Compare --> Sign["Farmer Consultation Confirmation -> Documented Contract"]
```

## Offline-First Synchronization Sequence

```mermaid
sequenceDiagram
    participant Farmer as Farmer Phone (Offline)
    participant Drift as Drift SQLite + SyncQueue
    participant API as FastAPI /api/v1/sync/offline-batch
    participant DB as PostgreSQL/SQLite

    Farmer->>Drift: Create Expense / Listing Draft / Order Draft (server_verified=false)
    Drift->>Drift: Assign UUID client_mutation_id
    Note over Farmer,Drift: Network Returns
    Drift->>API: POST batch (device_id, changes[])
    API->>DB: Check (device_id, client_mutation_id) uniqueness
    alt New Mutation
        API->>DB: Validate stock/rules & apply mutation
        API-->>Drift: status = applied (or conflict if stock insufficient)
    else Duplicate Retry
        API-->>Drift: status = duplicate_skipped
    end
```
