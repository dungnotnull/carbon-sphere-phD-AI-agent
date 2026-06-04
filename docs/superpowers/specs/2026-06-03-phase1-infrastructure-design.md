# Phase 1 Infrastructure Design

**Date:** 2026-06-03
**Status:** Approved
**Author:** CarbonSphere AI

---

## Overview

Establish the foundational infrastructure for CarbonSphere AI: a monorepo with FastAPI backend, local Supabase database, and placeholder frontend. This enables rapid iteration on Phase 1 features (auth, GEE integration, data collectors, RAG, UI) without reworking the project structure.

---

## Architecture

### Docker Compose Layout

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Compose                             │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │   FastAPI    │  │   Supabase   │  │   Nginx          │   │
│  │   Backend    │──│   (local)    │──│   Frontend       │   │
│  │   :8000      │  │   :5432      │  │   :80            │   │
│  └──────────────┘  └──────────────┘  └──────────────────┘   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

**Request flow:** Browser → Nginx (:80) → FastAPI (:8000) → Supabase (:5432)

---

## Directory Structure

```
carbonsphere-ai/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI entrypoint
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py           # YAML config loader
│   │   │   └── logging.py          # Loguru setup
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── deps.py             # Dependencies (auth, DB)
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── common.py           # Base Pydantic models
│   │   └── models/
│   │       └── __init__.py         # Placeholder for Phase 2
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_main.py            # Basic health check test
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   └── README.md                   # Placeholder with setup notes
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-06-03-phase1-infrastructure-design.md
├── docker-compose.yml
├── config.yaml                     # Simple YAML config
├── .env.example                    # Environment template
├── CLAUDE.md                       # Existing (not modified)
├── PROJECT-PROPOSAL.md             # Existing
├── PROJECT-DETAIL.md               # Existing
└── SECOND-KNOWLEDGE-BRAIN.md       # Existing
```

---

## Components

### FastAPI Backend

**Purpose:** REST API server with structured logging, config loading, and base schemas.

**Entry point** (`backend/app/main.py`):
- Health check endpoint
- Root endpoint with API info
- Loguru initialization
- Loads config from `config.yaml`

**Config loader** (`backend/app/core/config.py`):
- Simple YAML parsing (no Pydantic yet — upgrade later)
- Returns dict with defaults if file missing
- Environment variable expansion support

**Logging** (`backend/app/core/logging.py`):
- Loguru with stdout output
- Format: `{time} | {level} | {message}`
- Level: INFO (configurable)

**Schemas** (`backend/app/schemas/common.py`):
- `APIResponse[T]` — Generic response wrapper with data/meta/error
- `HealthResponse` — Health check model

**Dependencies** (`backend/app/api/deps.py`):
- Placeholder for `get_db` dependency (will connect to Supabase)

---

### Docker Compose Services

**supabase:**
- Image: `supabase/ss-db:latest`
- Ports: `5432:5432`
- Environment: `POSTGRES_PASSWORD=postgres`, `POSTGRES_DB=carbonsphere`
- Volume: `supabase_data` for persistence

**backend:**
- Build: `./backend` (Dockerfile)
- Ports: `8000:8000`
- Environment: `DATABASE_URL` (connects to supabase service)
- Depends on: `supabase`
- Volume: `./backend:/app` for hot-reload

**frontend:**
- Image: `nginx:alpine`
- Ports: `80:80`
- Volume: `./frontend:/usr/share/nginx/html` (serves static files)

---

### Configuration

**config.yaml:**
```yaml
inference_mode: auto
server:
  host: 0.0.0.0
  port: 8000
  log_level: INFO
database:
  supabase_url: ${SUPABASE_URL:-http://supabase:5432}
  supabase_key: ${SUPABASE_KEY:-postgres}
rag:
  embedding_model: BAAI/bge-m3
  top_k: 8
```

**.env.example:**
```bash
SUPABASE_URL=http://supabase:5432
SUPABASE_KEY=postgres
# Optional overrides
# INFERENCE_MODE=auto
# LOG_LEVEL=INFO
```

---

### Frontend Placeholder

**frontend/README.md:**
- Instructions for future Next.js setup
- Notes on Tailwind + shadcn/ui
- Status: deferred until UI development

---

## Dependencies

**Backend (requirements.txt):**
```
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
pydantic-settings==2.1.0
pyyaml==6.0.1
loguru==0.7.2
psycopg2-binary==2.9.9
httpx==0.26.0
```

**Backend Dockerfile:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

---

## Testing

**Basic test** (`backend/tests/test_main.py`):
- Health check returns 200
- Root endpoint returns expected structure

**Run with:** `pytest` (will add to requirements.txt)

---

## Success Criteria

Infrastructure is complete when:
- `docker-compose up` starts all three services without errors
- `http://localhost:8000/health` returns `{"status": "healthy", "version": "0.1.0"}`
- `http://localhost:80` serves the frontend placeholder
- Backend logs show Loguru output on startup
- Supabase accepts connections on port 5432

---

## Next Steps

After infrastructure is in place, Phase 1 feature work can begin in any order:
1. User authentication and API key management
2. Google Earth Engine integration
3. Data collectors for registries
4. RAG system
5. Web UI development

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Version:** 1.0
