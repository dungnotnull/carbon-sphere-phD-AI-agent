# Phase 1 Infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Establish foundational infrastructure for CarbonSphere AI — monorepo with FastAPI backend, local Supabase database, and placeholder frontend.

**Architecture:** Docker Compose with three services (FastAPI backend, Supabase database, Nginx frontend placeholder). Simple YAML config loader (upgrade to Pydantic later), Loguru logging, base Pydantic schemas.

**Tech Stack:** Python 3.11, FastAPI, Supabase (local Docker), Docker Compose, Loguru, PyYAML, Pydantic v2

---

## File Structure

```
carbonsphere-ai/
├── backend/
│   ├── app/
│   │   ├── __init__.py              # Empty, marks package
│   │   ├── main.py                  # FastAPI app factory
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # YAML config loader
│   │   │   └── logging.py           # Loguru setup
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── deps.py              # Dependency placeholders
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── common.py            # Base response models
│   │   └── models/
│   │       └── __init__.py          # Phase 2 placeholder
│   ├── tests/
│   │   ├── __init__.py
│   │   └── test_main.py             # Health check tests
│   ├── requirements.txt             # Python dependencies
│   └── Dockerfile                   # Backend container
├── frontend/
│   └── README.md                    # Setup instructions placeholder
├── docker-compose.yml               # All services definition
├── config.yaml                      # App configuration
├── .env.example                     # Environment template
└── .env                             # Local env (gitignored)
```

---

## Task 1: Backend directory structure and __init__ files

**Files:**
- Create: `backend/app/__init__.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/tests/__init__.py`

- [ ] **Step 1: Create package markers**

```bash
mkdir -p backend/app/core backend/app/api backend/app/schemas backend/app/models backend/tests
touch backend/app/__init__.py backend/app/core/__init__.py backend/app/api/__init__.py backend/app/schemas/__init__.py backend/app/models/__init__.py backend/tests/__init__.py
```

Run: `ls -la backend/app/`
Expected: List of directories with __init__.py files

- [ ] **Step 2: Verify structure**

Run: `tree backend/ -L 2`
Expected: Directory tree showing app/ with core/, api/, schemas/, models/ subdirectories, and tests/

---

## Task 2: Logging setup (Loguru)

**Files:**
- Create: `backend/app/core/logging.py`

- [ ] **Step 1: Create logging module**

```python
# backend/app/core/logging.py
from loguru import logger
import sys

def setup_logging():
    """Configure Loguru for structured logging."""
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        colorize=True
    )
    logger.info("Logging initialized")
```

- [ ] **Step 2: Verify module imports**

Run: `cd backend && python -c "from app.core.logging import setup_logging; setup_logging(); print('OK')"`
Expected: Log output showing "Logging initialized", then "OK"

---

## Task 3: YAML config loader

**Files:**
- Create: `backend/app/core/config.py`

- [ ] **Step 1: Create config module**

```python
# backend/app/core/config.py
import yaml
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).parent.parent.parent / "config.yaml"

def load_config() -> dict[str, Any]:
    """Load config.yaml or return defaults."""
    default_config = {
        "inference_mode": "auto",
        "server": {"host": "0.0.0.0", "port": 8000, "log_level": "INFO"},
        "database": {
            "supabase_url": "http://supabase:5432",
            "supabase_key": "postgres"
        },
        "rag": {"embedding_model": "BAAI/bge-m3", "top_k": 8}
    }

    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r") as f:
            user_config = yaml.safe_load(f) or {}
            return _merge_configs(default_config, user_config)
    return default_config

def _merge_configs(default: dict, user: dict) -> dict:
    """Deep merge user config over defaults."""
    result = default.copy()
    for key, value in user.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_configs(result[key], value)
        else:
            result[key] = value
    return result

settings = load_config()
```

- [ ] **Step 2: Verify config loads**

Run: `cd backend && python -c "from app.core.config import settings; print('Config loaded:', settings['server']['host'])"`
Expected: "Config loaded: 0.0.0.0" (or default value)

---

## Task 4: Base Pydantic schemas

**Files:**
- Create: `backend/app/schemas/common.py`

- [ ] **Step 1: Create base response models**

```python
# backend/app/schemas/common.py
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Generic, TypeVar, Optional

T = TypeVar("T")

class APIResponse(BaseModel, Generic[T]):
    """Standard API response wrapper."""
    data: T
    meta: Optional[dict] = Field(default=None, description="Optional metadata")
    error: Optional[str] = Field(default=None, description="Error message if any")

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(description="Service health status")
    version: str = Field(description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

- [ ] **Step 2: Verify schemas import**

Run: `cd backend && python -c "from app.schemas.common import APIResponse, HealthResponse; print('Schemas OK')"`
Expected: "Schemas OK"

---

## Task 5: API dependencies placeholder

**Files:**
- Create: `backend/app/api/deps.py`

- [ ] **Step 1: Create dependencies module**

```python
# backend/app/api/deps.py
from typing import AsyncGenerator

# Placeholder for database dependency
# Will be implemented when Supabase client is added
async def get_db() -> AsyncGenerator:
    """Database connection dependency (placeholder)."""
    yield None
```

---

## Task 6: Error handlers

**Files:**
- Create: `backend/app/core/errors.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Create error handler module**

```python
# backend/app/core/errors.py
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from loguru import logger
from app.schemas.common import APIResponse

async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with consistent response format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"data": None, "error": exc.detail, "meta": None}
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    errors = [{"field": ".".join(str(loc) for loc in err["loc"]), "message": err["msg"]}
              for err in exc.errors()]
    logger.warning(f"Validation error: {errors}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"data": None, "error": "Validation failed", "meta": {"errors": errors}}
    )

async def generic_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"data": None, "error": "Internal server error", "meta": None}
    )
```

- [ ] **Step 2: Register error handlers in main.py**

```python
# Add to backend/app/main.py imports:
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.errors import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)

# Add after app = FastAPI(...):
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)
```

---

## Task 7: FastAPI main application

**Files:**
- Create: `backend/app/main.py`

- [ ] **Step 1: Create FastAPI app**

```python
# backend/app/main.py
from fastapi import FastAPI
from app.core.logging import setup_logging
from app.core.config import settings
from app.schemas.common import APIResponse, HealthResponse

setup_logging()

app = FastAPI(
    title="CarbonSphere AI",
    description="Multi-Agent AI platform for carbon credit markets",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="0.1.0")

@app.get("/api/v1/", response_model=APIResponse[dict])
async def root() -> APIResponse[dict]:
    """API root with info."""
    return APIResponse[dict](
        data={"message": "CarbonSphere AI API", "docs": "/docs"},
        meta={"version": "0.1.0"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings["server"]["host"],
        port=settings["server"]["port"],
        reload=True
    )
```

- [ ] **Step 2: Verify app loads**

Run: `cd backend && python -c "from app.main import app; print('App loaded:', app.title)"`
Expected: "App loaded: CarbonSphere AI"

---

## Task 8: Requirements file

**Files:**
- Create: `backend/requirements.txt`

- [ ] **Step 1: Create requirements**

```
fastapi==0.109.0
uvicorn[standard]==0.27.0
pydantic==2.5.3
pydantic-settings==2.1.0
pyyaml==6.0.1
loguru==0.7.2
psycopg2-binary==2.9.9
httpx==0.26.0
pytest==7.4.3
pytest-asyncio==0.23.3
```

- [ ] **Step 2: Verify requirements syntax**

Run: `cd backend && pip install --dry-run -r requirements.txt 2>&1 | head -5`
Expected: No syntax errors, shows package names

---

## Task 9: Backend Dockerfile

**Files:**
- Create: `backend/Dockerfile`

- [ ] **Step 1: Create Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run with hot-reload for development
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

---

## Task 10: Config file (config.yaml)

**Files:**
- Create: `config.yaml`

- [ ] **Step 1: Create config file**

```yaml
# config.yaml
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

---

## Task 11: Environment template

**Files:**
- Create: `.env.example`

- [ ] **Step 1: Create env template**

```bash
# .env.example
# Supabase (local Docker defaults)
SUPABASE_URL=http://supabase:5432
SUPABASE_KEY=postgres

# Optional: Override inference mode
# INFERENCE_MODE=auto

# Optional: Override log level
# LOG_LEVEL=INFO
```

- [ ] **Step 2: Create local .env file**

```bash
cp .env.example .env
```

Run: `cat .env`
Expected: Environment variables populated

---

## Task 12: Frontend placeholder

**Files:**
- Create: `frontend/README.md`

- [ ] **Step 1: Create frontend placeholder**

```markdown
# CarbonSphere AI Frontend

Next.js 15 frontend with Tailwind CSS and shadcn/ui.

## Status

Placeholder — frontend setup deferred until UI development begins in Phase 1.

## Future Setup

When ready to start UI development:

```bash
cd frontend
npx create-next-app@latest . --typescript --tailwind --eslint
npx shadcn-ui@latest init
```

## Current

This directory is currently served as static files by nginx in docker-compose.
```

---

## Task 13: Docker Compose configuration

**Files:**
- Create: `docker-compose.yml`

- [ ] **Step 1: Create docker-compose.yml**

```yaml
# docker-compose.yml
version: '3.8'

services:
  supabase:
    image: supabase/ss-db:latest
    container_name: carbonsphere-db
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: carbonsphere
      POSTGRES_USER: postgres
    ports:
      - "5432:5432"
    volumes:
      - supabase_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: carbonsphere-backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@supabase:5432/carbonsphere
      - SUPABASE_URL=http://supabase:5432
      - SUPABASE_KEY=postgres
    depends_on:
      supabase:
        condition: service_healthy
    volumes:
      - ./backend:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    image: nginx:alpine
    container_name: carbonsphere-frontend
    ports:
      - "80:80"
    volumes:
      - ./frontend:/usr/share/nginx/html:ro
    depends_on:
      - backend

volumes:
  supabase_data:
```

---

## Task 14: Health check test

**Files:**
- Create: `backend/tests/test_main.py`

- [ ] **Step 1: Write health check test**

```python
# backend/tests/test_main.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    """Test health endpoint returns healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "timestamp" in data

def test_root_endpoint():
    """Test API root returns expected structure."""
    response = client.get("/api/v1/")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert data["data"]["message"] == "CarbonSphere AI API"
    assert data["data"]["docs"] == "/docs"
```

- [ ] **Step 2: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_main.py -v`
Expected: Both tests PASS

---

## Task 15: Integration test (Docker Compose smoke test)

**Files:**
- Create: `tests/integration/test_docker_compose.py`

- [ ] **Step 1: Create integration test directory**

```bash
mkdir -p tests/integration
touch tests/integration/__init__.py
```

- [ ] **Step 2: Write Docker Compose smoke test**

```python
# tests/integration/test_docker_compose.py
import pytest
import httpx
import time

@pytest.mark.integration
def test_docker_services_healthy():
    """Test that all Docker services respond."""
    # Give services time to start
    time.sleep(2)

    # Test backend health
    response = httpx.get("http://localhost:8000/health", timeout=10)
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

    # Test API root
    response = httpx.get("http://localhost:8000/api/v1/", timeout=10)
    assert response.status_code == 200

    # Test frontend placeholder
    response = httpx.get("http://localhost:80/", timeout=10)
    assert response.status_code == 200  # nginx serves index or directory listing

@pytest.mark.integration
def test_backend_connects_to_supabase():
    """Test that backend can reach Supabase."""
    time.sleep(2)
    # Will be implemented when Supabase client is added
    pass
```

- [ ] **Step 3: Mark test appropriately**

```bash
# Add pytest.ini to configure markers
cat > pytest.ini << 'EOF'
[pytest]
markers =
    integration: marks tests as integration tests (may require Docker)
EOF
```

---

## Task 16: Verification script

**Files:**
- Create: `scripts/verify_infrastructure.sh`

- [ ] **Step 1: Create verification script**

```bash
#!/bin/bash
# scripts/verify_infrastructure.sh

echo "=== CarbonSphere AI Infrastructure Verification ==="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running"
    exit 1
fi
echo "✓ Docker is running"

# Check if services are up
if ! docker ps | grep -q carbonsphere-backend; then
    echo "❌ Backend container not running"
    echo "Run: docker-compose up -d"
    exit 1
fi
echo "✓ Backend container running"

if ! docker ps | grep -q carbonsphere-db; then
    echo "❌ Database container not running"
    exit 1
fi
echo "✓ Database container running"

# Test health endpoint
HEALTH_RESPONSE=$(curl -s http://localhost:8000/health)
if echo "$HEALTH_RESPONSE" | grep -q "healthy"; then
    echo "✓ Health check responding"
else
    echo "❌ Health check failed"
    echo "Response: $HEALTH_RESPONSE"
    exit 1
fi

# Test API root
API_RESPONSE=$(curl -s http://localhost:8000/api/v1/)
if echo "$API_RESPONSE" | grep -q "CarbonSphere AI API"; then
    echo "✓ API root responding"
else
    echo "❌ API root check failed"
    exit 1
fi

# Test frontend
FRONTEND_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:80/)
if [ "$FRONTEND_RESPONSE" = "200" ]; then
    echo "✓ Frontend responding"
else
    echo "❌ Frontend check failed (HTTP $FRONTEND_RESPONSE)"
    exit 1
fi

echo ""
echo "=== All checks passed! ==="
echo "Infrastructure is ready for development."
```

- [ ] **Step 2: Make script executable**

```bash
chmod +x scripts/verify_infrastructure.sh
mkdir -p scripts
```

---

## Task 17: README update

**Files:**
- Modify: `README.md` (create if not exists)

- [ ] **Step 1: Create project README**

```markdown
# CarbonSphere AI

Multi-Agent AI platform for the global carbon credit market.

## Quick Start

```bash
# Start all services
docker-compose up -d

# Verify infrastructure
./scripts/verify_infrastructure.sh

# View API docs
open http://localhost:8000/docs
```

## Services

| Service | URL | Description |
|---------|-----|-------------|
| Backend API | http://localhost:8000 | FastAPI with health check |
| Database | localhost:5432 | Supabase (PostgreSQL + pgvector) |
| Frontend | http://localhost:80 | Nginx (placeholder) |

## Development

- Backend: `cd backend && uvicorn app.main:app --reload`
- Tests: `cd backend && pytest`

## Project Structure

- `backend/` — FastAPI application
- `frontend/` — Next.js UI (placeholder)
- `docs/` — Specifications and plans
- `config.yaml` — Application configuration

## Status

**Phase 1 Foundation:** Complete infrastructure ready for feature development.

See `PROJECT-PROPOSAL.md` for full roadmap.
```

---

## Success Criteria

After completing all tasks, verify:

```bash
# 1. Start services
docker-compose up -d

# 2. Wait 10 seconds for containers to initialize
sleep 10

# 3. Check all containers are running
docker ps | grep carbonsphere

# 4. Test health endpoint
curl http://localhost:8000/health

# 5. Test API root
curl http://localhost:8000/api/v1/

# 6. Test frontend
curl -I http://localhost:80/

# 7. Run backend tests
cd backend && pytest tests/ -v

# 8. Run verification script
./scripts/verify_infrastructure.sh
```

**Expected results:**
- All three containers (carbonsphere-backend, carbonsphere-db, carbonsphere-frontend) are running
- Health endpoint returns `{"status": "healthy", "version": "0.1.0", "timestamp": "..."}`
- API root returns `{"data": {"message": "CarbonSphere AI API", "docs": "/docs"}, "meta": {"version": "0.1.0"}, "error": null}`
- Frontend returns HTTP 200
- All pytest tests pass
- Verification script reports all checks passed

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated completion time:** 45–60 minutes
