# LostLink AI


https://github.com/user-attachments/assets/d17d2eea-3dc4-44ae-90f8-2baebb5c27cf

<img width="1350" height="734" alt="image" src="https://github.com/user-attachments/assets/624af832-cc50-4dac-820f-ab5ca96bf6f0" />

<img width="943" height="469" alt="Screenshot 2026-09-27 140123" src="https://github.com/user-attachments/assets/8ec30ee4-8ad8-4812-8135-082dd9e0e76b" />


A production-minded Lost & Found matching platform built around multimodal retrieval, metadata ranking, privacy-first ownership verification, and a real evaluation pipeline.

[![CI](https://github.com/Tech4Aditya/LostLink-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Tech4Aditya/LostLink-AI/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.116-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_18-pgvector-4169E1?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green.svg)




## What this repository contains

- `backend/` — FastAPI API, PostgreSQL/pgvector models, auth, reports, matching, verification
- `frontend/` — React + Vite dashboard and reporting UI
- `ai/` — model/evaluation/training utilities
- `infra/` — Docker Compose for PostgreSQL + pgvector and the application services
- `docs/` — architecture and ML/data specification
- `data/` — dataset manifest/templates
- `scripts/` — Windows/Linux helper scripts

The architecture deliberately separates the product from the ML system. If the model is unavailable, reporting and browsing still work and the backend falls back to deterministic text/metadata matching instead of crashing.

## Recommended development environment

- Docker Desktop
- Python 3.11+
- Node.js 20+
- Git

For local AI inference, expect the first SigLIP model download to be large. The model is loaded lazily, so the API can start before the model is downloaded.

## Quick start with Docker

1. Copy `.env.example` to `.env`.
2. Start services:

```bash
docker compose -f infra/docker-compose.yml up --build
```

3. Open:
   - Frontend: http://localhost:5173
   - API: http://localhost:8000
   - Swagger: http://localhost:8000/docs

The first AI inference downloads the configured Hugging Face model.

## Local development without Docker

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL="postgresql+psycopg://lostlink:lostlink@localhost:5432/lostlink"
uvicorn app.main:app --reload --port 8000
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

## 🏗️ Architecture Diagram

```mermaid
graph TD
    User([User / Browser]) -->|HTTP :5173| FE[Frontend: React 19 + Vite]
    FE -->|Vite Proxy /api/v1 & /uploads| API[Backend: FastAPI + Uvicorn :8000]

    subgraph Backend Services
        API --> Auth[JWT Auth & Argon2]
        API --> Reports[Reports & Uploads API]
        API --> MatchSvc[Matching & Ranking Service]
        Reports --> Storage[(Local Uploads /uploads)]
    end

    subgraph AI Layer - Lazy Loaded
        Reports -->|Text & Image| SigLIP[SigLIP Encoder<br/>google/siglip-base-patch16-224]
        SigLIP -->|768-dim Embeddings| Reports
        MatchSvc -.->|Fallback if AI_ENABLED=false| TokenFallback[Deterministic Token & Metadata Matcher]
    end

    subgraph Database
        API --> DB[(PostgreSQL 18 + pgvector<br/>users, reports, images, matches, claims)]
        MatchSvc --> DB
    end
```


## AI modes

`.env`:

```env
AI_ENABLED=true
AI_MODEL_ID=google/siglip-base-patch16-224
```

For a fast smoke test without downloading a model:

```env
AI_ENABLED=false
```

The application still creates reports and computes deterministic candidate scores from text + category + color + location + time.

## Important product rule

AI results are **candidate matches**, not proof of ownership.

The flow is:

```text
Lost/Found report
       ↓
Multimodal candidate retrieval
       ↓
Metadata + semantic reranking
       ↓
Potential match
       ↓
Private ownership challenge
       ↓
Human/admin review when required
       ↓
Reunification
```

Never expose private verification answers in a public listing.

## 🔄 System Design Flowchart

```mermaid
flowchart TD
    Start([User Registers / Logs In]) --> Submit[Submit Lost or Found Report<br/>Details + Optional Photo]
    Submit --> SaveDB[(Persist Report to PostgreSQL)]
    SaveDB --> AICheck{AI_ENABLED = true?}

    AICheck -->|Yes| Embed[Generate 768-dim Text & Image<br/>Embeddings via SigLIP]
    AICheck -->|No / Model Unavailable| Fallback[Use Token Similarity Fallback]

    Embed --> Retrieve[Retrieve Active Opposite-Type Reports]
    Fallback --> Retrieve

    Retrieve --> Rank["Compute Weighted Candidate Score<br/>Visual 45% · Text 25% · Attr 12% · Loc 10% · Time 8%"]
    Rank --> Threshold{final_score >= 0.52?}

    Threshold -->|No| Wait[Keep Report Active for Future Matches]
    Threshold -->|Yes| StoreMatch[(Save Candidate Match & Explanation)]

    StoreMatch --> Review[User Reviews Candidate Signals]
    Review --> Claim[Submit Private Ownership Detail<br/>POST /api/v1/matches/:id/claims]
    Claim --> Verify[Human / Admin Verification]
    Verify --> Reunite([Item Reunification])
```

## ML workflow

Do not fine-tune the model on day one.

1. Launch the retrieval baseline.
2. Collect real lost/found reports.
3. Record confirmed matches and rejected candidates.
4. Build positive pairs and hard negatives.
5. Split by object/event identity to prevent leakage.
6. Evaluate Recall@1/5/10, precision, false-match rate and false-non-match rate.
7. Fine-tune only after the baseline and dataset are stable.

See `docs/ML_DATASET.md`.

## Security before public deployment

This repo is an engineering foundation, not a claim that a campus deployment is automatically secure.

Before production:
- move uploads to private object storage
- use signed URLs
- enable HTTPS
- rotate JWT secret
- add rate limiting
- add virus/content scanning for uploads
- add audit logging
- add database backups
- add admin role enforcement
- encrypt sensitive verification data
- add abuse reporting and retention policies

## Local startup

1. Make sure Docker Desktop is running.
2. From the project root: `docker compose -f infra/docker-compose.yml up --build`
3. Open `http://localhost:5173`.

The frontend uses a Vite proxy for `/api` and `/uploads`, so local browser requests stay same-origin and do not depend on browser CORS configuration. The backend still has explicit CORS support for direct API access.

If you previously ran an older LostLink build, rebuild the backend and frontend so stale Docker layers cannot be reused:

```powershell
docker compose -f infra/docker-compose.yml down
docker compose -f infra/docker-compose.yml build --no-cache backend frontend
docker compose -f infra/docker-compose.yml up
```

This does **not** delete the PostgreSQL volume. Do not use `down -v` unless you intentionally want to erase the local database.

### Optional demo account

```powershell
docker compose -f infra/docker-compose.yml exec backend python -m app.seed
```

Demo credentials: `demo@lostlink.ai` / `DemoPass123!`

## Database migration recovery

The backend includes an idempotent `0002_repair_schema` migration. It repairs a local
PostgreSQL volume that was previously marked at migration `0001_initial` even though
the application tables were not created. This avoids requiring `docker compose down -v`
and preserves existing PostgreSQL data.

## Local database repair

The backend startup is defensive for local development. After Alembic migrations it runs an idempotent SQLAlchemy `create_all(checkfirst=True)` and verifies that `users`, `reports`, `images`, `matches`, and `claims` exist. This repairs older local volumes that were incorrectly stamped as migrated.

If the stack is already running, use:

```powershell
.\scripts\repair-db.ps1
```

## ✨ Features
- **Multimodal AI Retrieval:** Uses `google/siglip-base-patch16-224` to generate 768-dimensional text and image embeddings stored in PostgreSQL with `pgvector`.
- **Resilient Graceful Fallback:** Product APIs stay online even if `AI_ENABLED=false` or the model fails to load, falling back to deterministic token, category, color, Haversine distance, and time-decay scoring.
- **Explainable Candidate Ranking:** Every match exposes a breakdown across 5 signals (Visual, Text, Attributes, Location, Time) plus human-readable reasons.
- **Privacy-First Ownership Verification:** AI scores are treated strictly as candidate evidence; users submit private verification details via claims without exposing them publicly.
- **Modern Full-Stack Setup:** React 19 + Vite UI with light/dark mode, JWT + Argon2 auth, Alembic migrations, and one-command Docker Compose setup.

## 🌍 Potential Impact
- **Faster Campus & Community Recovery:** Replaces fragmented noticeboards and chat groups with automated multimodal matching.
- **Reduced Fraudulent Claims:** Separating public listings from private ownership challenges protects high-value items from false claims.
- **Production-Minded ML Foundation:** Includes object-level split guidelines (`docs/ML_DATASET.md`) and a Recall@K evaluator (`ai/evaluate_retrieval.py`) to prevent data leakage during future fine-tuning.

## ✅ Project Checklist
- [x] FastAPI backend with JWT authentication & Argon2 password hashing
- [x] PostgreSQL 18 + `pgvector` schema with idempotent Alembic migrations
- [x] Lazy-loaded SigLIP multimodal encoder with deterministic fallback
- [x] 5-signal weighted candidate matching & private claim submission
- [x] React 19 + Vite dashboard with light/dark theme support
- [x] GitHub Actions CI (`ruff`, `pytest`, frontend `vite build`)
- [ ] Renormalize match weights when images or AI are unavailable
- [ ] `pgvector` nearest-neighbor candidate retrieval
- [ ] Admin role enforcement & claim review endpoints
- [ ] Production hardening (private object storage, signed URLs, rate limiting — see `docs/PRODUCTION_CHECKLIST.md`)