# Data Collectors Design

**Date:** 2026-06-03
**Status:** Approved
**Phase:** Phase 1 Feature

---

## Overview

Async web scraping system to collect carbon credit project data and credit transactions from Verra, Gold Standard, and ACR registries. Collectors run on scheduled intervals (daily for credits, weekly for projects) and store normalized data in Supabase for the integrity scoring system.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Data Collectors                          │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   Verra      │    │   Gold       │    │   ACR        ││
│  │   Collector  │    │   Standard   │    │   Collector  ││
│  │              │    │   Collector  │    │              ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
│                             │                   │         │
│                             ▼                   ▼         │
│  ┌──────────────────────────────────────────────────────┐│
│  │                  BaseCollector Interface            ││
│  └──────────────────────────────────────────────────────┘│
│                             │                   │         │
│                             ▼                   ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   APScheduler│    │   Supabase   │    │   Projects   ││
│  │   (Daily/    │───▶│   Tables     │───▶│   API       ││
│  │   Weekly)    │    │   Storage    │    │   Endpoint  ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
└─────────────────────────────────────────────────────────────┘
```

**Flow:** APScheduler triggers → Collector fetches → Validates/transforms → Stores in Supabase → Available via API

**Tech Stack:** `httpx` (async HTTP), `APScheduler`, `beautifulsoup4` (HTML parsing), `Pydantic` (validation)

---

## Registry Coverage

| Registry | URL | Data Available | Access Method | Collection Frequency |
|---------|-----|----------------|----------------|----------------------|
| Verra (VCS) | registry.verra.org | Projects, credits, documents | HTML scrape + CSV export | Projects: weekly, Credits: daily |
| Gold Standard | registry.goldstandard.org | Projects, SDG ratings, documents | API (partial) + scrape | Projects: weekly, Credits: daily |
| ACR | acr2.apx.com | Projects, credits, verifications | HTML scrape | Projects: weekly, Credits: daily |

**Future additions:** CAR (americancarbonregistry.org), ART TREES (art.apx.com)

---

## Component Design

### BaseCollector Interface

**File:** `backend/app/collectors/base.py`

```python
from abc import ABC, abstractmethod
from typing import List
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef


class BaseCollector(ABC):
    """Abstract base class for registry collectors."""

    @property
    @abstractmethod
    def registry_name(self) -> str:
        """Registry identifier (e.g., 'verra', 'gold_standard')."""

    @property
    @abstractmethod
    def registry_id(self) -> int:
        """Registry ID in registries table."""

    @abstractmethod
    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from the registry.
        
        Returns:
            List of raw project data from registry.
        """

    @abstractmethod
    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for a specific project.
        
        Args:
            project_id: Registry-specific project identifier
            
        Returns:
            List of credit transactions (issuances, retirements, cancellations).
        """

    @abstractmethod
    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for a specific project.
        
        Args:
            project_id: Registry-specific project identifier
            
        Returns:
            List of document references with URLs.
        """

    async def collect_all_projects(self) -> dict:
        """Collect all projects from registry.
        
        Returns:
            Dict with count and list of projects.
        """
        projects = await self.fetch_projects()
        return {
            "registry": self.registry_name,
            "count": len(projects),
            "projects": projects
        }
```

### Registry Collectors

**Verra Collector** (`backend/app/collectors/verra.py`):
- Extends `BaseCollector`
- Scrapes project listing pages
- Parses CSV export for credit data
- Handles Verra-specific pagination

**Gold Standard Collector** (`backend/app/collectors/gold_standard.py`):
- Extends `BaseCollector`
- Uses Gold Standard API where available
- Falls back to HTML scraping for missing data
- Parses SDG ratings and project details

**ACR Collector** (`backend/app/collectors/acr.py`):
- Extends `BaseCollector`
- Navigates APX exchange platform
- Extracts project and verification data
- Handles ACR-specific data formats

### Scheduler

**File:** `backend/app/collectors/scheduler.py`

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.collectors.verra import VerraCollector
from app.collectors.gold_standard import GoldStandardCollector
from app.collectors.acr import ACRCollector


class CollectorScheduler:
    """Manages scheduled collection from all registries."""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.collectors = {
            "verra": VerraCollector(),
            "gold_standard": GoldStandardCollector(),
            "acr": ACRCollector()
        }

    async def start(self):
        """Start scheduled collection."""
        # Daily credit collection (2 AM UTC)
        self.scheduler.add_job(
            CronTrigger(hour=2, minute=0),
            self._sync_all_credits
        )

        # Weekly project collection (Sundays 3 AM UTC)
        self.scheduler.add_job(
            CronTrigger(day_of_week='sun', hour=3, minute=0),
            self._sync_all_projects
        )

        self.scheduler.start()

    async def _sync_all_credits(self):
        """Sync credit data from all registries."""
        for registry_name, collector in self.collectors.items():
            try:
                await self._sync_registry_credits(collector)
            except Exception as e:
                logger.error(f"Credit sync failed for {registry_name}: {e}")

    async def _sync_all_projects(self):
        """Sync project data from all registries."""
        for registry_name, collector in self.collectors.items():
            try:
                await self._sync_registry_projects(collector)
            except Exception as e:
                logger.error(f"Project sync failed for {registry_name}: {e}")
```

---

## Database Schema

### registries table

```sql
-- Registry lookup table
CREATE TABLE registries (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    url VARCHAR(500) NOT NULL,
    collector_class VARCHAR(100) NOT NULL
);

-- Seed data
INSERT INTO registries (id, name, url, collector_class) VALUES
    (1, 'Verra', 'https://registry.verra.org', 'VerraCollector'),
    (2, 'Gold Standard', 'https://registry.goldstandard.org', 'GoldStandardCollector'),
    (3, 'ACR', 'https://acr2.apx.com', 'ACRCollector');
```

### projects table

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    registry_id INTEGER NOT NULL REFERENCES registries(id),
    registry_project_id VARCHAR(255) NOT NULL,
    name VARCHAR(500) NOT NULL,
    project_type VARCHAR(100),
    methodology VARCHAR(100),
    country VARCHAR(100),
    region VARCHAR(100),
    coordinates_lat FLOAT,
    coordinates_lon FLOAT,
    area_hectares FLOAT,
    status VARCHAR(50),
    first_credit_date DATE,
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(registry_id, registry_project_id)
);

CREATE INDEX idx_projects_registry ON projects(registry_id);
CREATE INDEX idx_projects_country ON projects(country);
CREATE INDEX idx_projects_status ON projects(status);
```

### credits table

```sql
CREATE TABLE credits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    transaction_date DATE NOT NULL,
    transaction_type VARCHAR(20) NOT NULL CHECK (transaction_type IN ('issuance', 'retirement', 'cancellation')),
    quantity FLOAT NOT NULL,
    buyer VARCHAR(255),
    notes TEXT,
    raw_data JSONB,
    UNIQUE(project_id, transaction_date, transaction_type, quantity)
);

CREATE INDEX idx_credits_project ON credits(project_id);
CREATE INDEX idx_credits_date ON credits(transaction_date);
```

### documents table

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    document_type VARCHAR(50) NOT NULL,
    title VARCHAR(500),
    url TEXT,
    publication_date DATE,
    raw_data JSONB
);

CREATE INDEX idx_documents_project ON documents(project_id);
CREATE INDEX idx_documents_type ON documents(document_type);
```

---

## API Endpoints

### Collector Management

```
POST   /api/v1/collectors/sync             # Manual trigger for collection
GET    /api/v1/collectors/status          # Last sync times, record counts
GET    /api/v1/projects                    # List projects with filters
GET    /api/v1/projects/{id}               # Project details
GET    /api/v1/projects/{id}/credits       # Credit history for project
GET    /api/v1/projects/{id}/documents    # Documents for project
```

### Sync Endpoint

**Request:**
```json
POST /api/v1/collectors/sync
{
  "registry": "verra",  // or "all"
  "data_type": "projects"  // or "credits"
}
```

**Response:**
```json
{
  "data": {
    "projects_fetched": 156,
    "credits_fetched": 342,
    "duration_seconds": 45,
    "registries_processed": ["verra", "gold_standard"]
  },
  "meta": null,
  "error": null
}
```

### Project List Endpoint

**Request:**
```
GET /api/v1/projects?registry=verra&country=Brazil&status=Active
```

**Response:**
```json
{
  "data": [
    {
      "id": "uuid",
      "registry": "verra",
      "name": "Amazon Forest Conservation Project",
      "country": "Brazil",
      "status": "Active"
    }
  ],
  "meta": {
    "total": 156,
    "filtered": 42,
    "page": 1,
    "per_page": 50
  },
  "error": null
}
```

---

## Pydantic Schemas

**File:** `backend/app/schemas/collectors.py`

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime


class ProjectRaw(BaseModel):
    """Raw project data from registry."""
    registry_project_id: str
    name: str
    project_type: Optional[str]
    methodology: Optional[str]
    country: Optional[str]
    region: Optional[str]
    coordinates_lat: Optional[float]
    coordinates_lon: Optional[float]
    area_hectares: Optional[float]
    status: Optional[str]
    url: Optional[str]


class CreditRecord(BaseModel):
    """Credit transaction record."""
    transaction_date: date
    transaction_type: str  # 'issuance' | 'retirement' | 'cancellation'
    quantity: float
    buyer: Optional[str]
    notes: Optional[str]
    raw_data: Optional[dict] = None


class DocumentRef(BaseModel):
    """Document reference."""
    document_type: str  # 'PDD', 'Monitoring Report', 'Validation'
    title: str
    url: str
    publication_date: Optional[date] = None


class CollectorStatus(BaseModel):
    """Collector status information."""
    registry: str
    last_projects_sync: Optional[datetime]
    last_credits_sync: Optional[datetime]
    total_projects: int
    total_credits: int
```

---

## Error Handling

### Custom Exceptions

```python
class CollectorRateLimit(HTTPException):
    """Registry rate limiting (429)."""
    status_code = 429
    detail = "Registry rate limit exceeded. Retrying with exponential backoff."


class CollectorUnavailable(HTTPException):
    """Registry down or blocking requests."""
    status_code = 503
    detail = "Registry unavailable. Check registry status or try Cloak Browser."


class CollectorParseError(HTTPException):
    """HTML parsing failed."""
    status_code = 500
    detail = "Failed to parse registry data. Page structure may have changed."
```

### Retry Strategy

**Network errors:** 3 retries with exponential backoff (1s, 2s, 4s)
**Rate limit (429):** 5 retries with longer backoff (60s max)
**Parsing errors:** No retry, log and skip record
**Timeout:** Single retry, then fail

### Fallback Behavior

- If collector fails during scheduled run: log error, continue with next registry
- If all collectors fail: alert monitoring but don't crash
- Partial data is OK — store what we successfully collect

---

## Testing Strategy

### Unit Tests

**File:** `backend/tests/test_collectors/`

- `test_base.py` — Test BaseCollector interface
- `test_verra.py` — Mock Verra HTML responses, test parsing
- `test_gold_standard.py` — Mock Gold Standard API/scraping
- `test_acr.py` — Mock ACR HTML responses, test parsing
- `test_scheduler.py` — Test APScheduler triggers

**Testing approach:**
- Use `httpx.MockResponse` to mock HTTP responses
- Use `BeautifulSoup` to test parsing logic
- Mock HTML samples stored in `tests/fixtures/registry_pages/`
- Test rate limiting and retry logic
- Test data validation and transformation

### Integration Tests

**File:** `backend/tests/test_collectors_integration.py`

- Test against staging/test registry pages (if available)
- Verify database storage of fetched data
- Test scheduler triggers correctly
- Mark with `@pytest.mark.integration` and `@pytest.mark.skipif` for conditional execution

---

## Dependencies

```txt
# backend/requirements.txt additions
httpx>=0.27.0
beautifulsoup4>=4.12.0
APScheduler>=3.10.0
lxml>=4.9.0
```

**Notes:**
- `httpx`: Async HTTP client for all scraping
- `beautifulsoup4`: HTML parsing (primary)
- `lxml`: Fallback HTML parser if needed
- `APScheduler`: Scheduled job execution

---

## Schedule Configuration

**Cron schedules:**
- Credit collection: Daily at 2 AM UTC (`0 2 * * *`)
- Project collection: Weekly on Sunday at 3 AM UTC (`0 3 * * 0`)

**Rate limiting:**
- Between requests: 1-2 second delay
- Between registries: 5 second delay
- Collector-level: 10 requests per minute max

---

## Files to Create

```
backend/
├── app/
│   ├── collectors/
│   │   ├── __init__.py
│   │   ├── base.py                 # BaseCollector ABC
│   │   ├── scheduler.py             # APScheduler setup
│   │   ├── verra.py                # Verra collector
│   │   ├── gold_standard.py         # Gold Standard collector
│   │   └── acr.py                  # ACR collector
│   ├── schemas/
│   │   └── collectors.py            # ProjectRaw, CreditRecord schemas
│   └── api/
│       └── v1/
│           └── collectors.py         # Sync, status, projects endpoints
├── tests/
│   ├── test_collectors/
│   │   ├── test_base.py
│   │   ├── test_verra.py
│   │   ├── test_gold_standard.py
│   │   └── test_acr.py
│   ├── test_fixtures/
│   │   └── registry_pages/         # Sample HTML for testing
│   └── test_scheduler.py
└── supabase/
    └── migrations/
        ├── 003_registries.sql       # Registry lookup table
        ├── 004_projects.sql         # Projects table
        ├── 005_credits.sql          # Credits table
        └── 006_documents.sql       # Documents table
```

---

## Success Criteria

Data Collectors is complete when:
- POST `/api/v1/collectors/sync` successfully fetches data from all 3 registries
- Projects are stored in database with correct schema and foreign keys
- Credits are linked to projects via project_id
- Scheduler runs daily (credits) and weekly (projects) without manual intervention
- All unit tests pass
- Rate limiting prevents blocking by registries
- API endpoints return filtered/paginated project lists
- Integration tests verify end-to-end collection (with test fixtures or staging)
- Last sync times are tracked and reportable via status endpoint

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated effort:** 12–16 hours
