# Data Collectors Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build async web scraping system to collect carbon credit project data and credit transactions from Verra, Gold Standard, and ACR registries with scheduled collection and database storage.

**Architecture:** Async httpx clients scrape registry websites, BeautifulSoup parses HTML, APScheduler runs daily/weekly collections, data stored in normalized Supabase tables (projects, credits, documents).

**Tech Stack:** httpx, beautifulsoup4, APScheduler, Pydantic, SQLAlchemy, pytest

---

### Task 1: Add Collector Dependencies

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add collector dependencies to requirements.txt**

```txt
# Add to backend/requirements.txt
httpx>=0.27.0
beautifulsoup4>=4.12.0
APScheduler>=3.10.0
lxml>=4.9.0
```

- [ ] **Step 2: Verify dependencies are valid**

Run: `pip install --dry-run httpx beautifulsoup4 APScheduler lxml`
Expected: No errors, packages found

- [ ] **Step 3: Commit**

```bash
git add backend/requirements.txt
git commit -m "deps: add collector scraping dependencies"
```

---

### Task 2: Create Collector Package

**Files:**
- Create: `backend/app/collectors/__init__.py`

- [ ] **Step 1: Write package init**

```python
"""Registry data collectors for carbon credit projects."""

from app.collectors.base import BaseCollector
from app.collectors.scheduler import CollectorScheduler
from app.collectors.verra import VerraCollector
from app.collectors.gold_standard import GoldStandardCollector
from app.collectors.acr import ACRCollector

__all__ = [
    "BaseCollector",
    "CollectorScheduler",
    "VerraCollector",
    "GoldStandardCollector",
    "ACRCollector"
]
```

- [ ] **Step 2: Verify Python syntax**

Run: `python -m py_compile backend/app/collectors/__init__.py`
Expected: No syntax errors

- [ ] **Step 3: Commit**

```bash
git add backend/app/collectors/__init__.py
git commit -m "feat: create collectors package init"
```

---

### Task 3: Create Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/collectors.py`

- [ ] **Step 1: Write schema file**

```python
"""Pydantic schemas for registry data collection."""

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
    transaction_type: str
    quantity: float
    buyer: Optional[str]
    notes: Optional[str]
    raw_data: Optional[dict] = None


class DocumentRef(BaseModel):
    """Document reference."""
    document_type: str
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


class CollectorSyncRequest(BaseModel):
    """Request to trigger collector sync."""
    registry: Optional[str] = None  # None = all registries
    data_type: Literal["projects", "credits"] = "projects"


class CollectorSyncResponse(BaseModel):
    """Response from collector sync."""
    projects_fetched: int
    credits_fetched: int = 0
    duration_seconds: float
    registries_processed: List[str]
```

- [ ] **Step 2: Verify schemas compile**

Run: `python -c "from app.schemas.collectors import ProjectRaw; print('OK')"`
Expected: "OK" printed, no import errors

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/collectors.py
git commit -m "feat: add collector schemas"
```

---

### Task 4: Create BaseCollector Interface

**Files:**
- Create: `backend/app/collectors/base.py`
- Test: `backend/tests/test_collectors/test_base.py`

- [ ] **Step 1: Write test for BaseCollector**

```python
"""Tests for BaseCollector interface."""

import pytest
from app.collectors.base import BaseCollector


def test_basecollector_is_abstract():
    """Test that BaseCollector cannot be instantiated."""
    with pytest.raises(TypeError):
        BaseCollector()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_collectors/test_base.py::test_basecollector_is_abstract -v`
Expected: FAIL with "cannot instantiate abstract class"

- [ ] **Step 3: Implement BaseCollector**

```python
"""Base collector interface for registry data collection."""

from abc import ABC, abstractmethod
from typing import List
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef


class BaseCollector(ABC):
    """Abstract base class for registry collectors."""

    @property
    @abstractmethod
    def registry_name(self) -> str:
        """Registry identifier (e.g., 'verra', 'gold_standard')."""
        pass

    @property
    @abstractmethod
    def registry_id(self) -> int:
        """Registry ID in registries table."""
        pass

    @abstractmethod
    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from the registry.

        Returns:
            List of raw project data from registry.
        """
        pass

    @abstractmethod
    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for a specific project.

        Args:
            project_id: Registry-specific project identifier

        Returns:
            List of credit transactions (issuances, retirements, cancellations).
        """
        pass

    @abstractmethod
    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for a specific project.

        Args:
            project_id: Registry-specific project identifier

        Returns:
            List of document references with URLs.
        """
        pass
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_collectors/test_base.py::test_basecollector_is_abstract -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/collectors/base.py backend/tests/test_collectors/test_base.py
git commit -m "feat: add BaseCollector interface"
```

---

### Task 5: Create Verra Collector

**Files:**
- Create: `backend/app/collectors/verra.py`
- Test: `backend/tests/test_collectors/test_verra.py`

- [ ] **Step 1: Write test for Verra project fetching**

```python
"""Tests for Verra collector."""

import pytest
from unittest.mock import AsyncMock, patch
from app.collectors.verra import VerraCollector


@pytest.mark.asyncio
async def test_verra_fetch_projects():
    """Test fetching projects from Verra registry."""
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.return_value = AsyncMock()
        mock_get.return_value.text = """
        <html>
            <table class="project-list">
                <tr>
                    <td class="project-id">ID001</td>
                    <td class="project-name">Forest Project</td>
                    <td class="country">Brazil</td>
                </tr>
            </table>
        """

        collector = VerraCollector()
        projects = await collector.fetch_projects()
        
        assert len(projects) > 0
        assert projects[0].registry_project_id == "ID001"
        assert projects[0].name == "Forest Project"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_collectors/test_verra.py::test_verra_fetch_projects -v`
Expected: FAIL with "cannot import 'VerraCollector'"

- [ ] **Step 3: Implement Verra collector**

```python
"""Verra registry collector."""

import httpx
from bs4 import BeautifulSoup
from typing import List
from app.collectors.base import BaseCollector
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef
from loguru import logger


class VerraCollector(BaseCollector):
    """Collector for Verra (VCS) registry."""

    @property
    def registry_name(self) -> str:
        return "verra"

    @property
    def registry_id(self) -> int:
        return 1

    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from Verra registry."""
        url = "https://registry.verra.org/project-list"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            projects = []
            
            # Parse project listing table
            table = soup.find('table', class_='project-list')
            if not table:
                logger.warning("Verra project table structure changed")
                return []
            
            for row in table.find_all('tr')[1:]:  # Skip header
                cols = row.find_all('td')
                if len(cols) >= 3:
                    projects.append(ProjectRaw(
                        registry_project_id=cols[0].get_text(strip=True),
                        name=cols[1].get_text(strip=True),
                        country=cols[2].get_text(strip=True) if len(cols) > 2 else None,
                        url=cols[0].find('a')['href'] if cols[0].find('a') else None
                    ))
            
            logger.info(f"Fetched {len(projects)} projects from Verra")
            return projects
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Verra HTTP error: {e}")
            raise
        except Exception as e:
            logger.error(f"Verra scrape error: {e}")
            return []

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for a Verra project."""
        # Verra has CSV export for credit data
        url = f"https://registry.verra.org/project/{project_id}/credits"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            credits = []
            
            # Parse credit transactions
            table = soup.find('table', class_='credit-history')
            if table:
                for row in table.find_all('tr')[1:]:
                    cols = row.find_all('td')
                    if len(cols) >= 3:
                        credits.append(CreditRecord(
                            transaction_date=self._parse_date(cols[0].get_text()),
                            transaction_type=cols[1].get_text(strip=True).lower(),
                            quantity=float(cols[2].get_text(strip=True).replace(',', '')),
                            buyer=cols[3].get_text(strip=True) if len(cols) > 3 else None
                        ))
            
            logger.info(f"Fetched {len(credits)} credits for Verra project {project_id}")
            return credits
            
        except Exception as e:
            logger.error(f"Verra credit fetch error: {e}")
            return []

    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for a Verra project."""
        url = f"https://registry.verra.org/project/{project_id}/documents"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            documents = []
            
            # Parse document list
            doc_list = soup.find('div', class_='document-list')
            if doc_list:
                for item in doc_list.find_all('div', class_='document'):
                    link = item.find('a')
                    if link:
                        documents.append(DocumentRef(
                            document_type='Document',
                            title=link.get_text(strip=True),
                            url=link['href']
                        ))
            
            logger.info(f"Fetched {len(documents)} documents for Verra project {project_id}")
            return documents
            
        except Exception as e:
            logger.error(f"Verra document fetch error: {e}")
            return []

    def _parse_date(self, date_str: str) -> date:
        """Parse date string to date object."""
        # Verra dates are typically DD/MM/YYYY or YYYY-MM-DD
        try:
            if '/' in date_str:
                parts = date_str.split('/')
                return date(int(parts[2]), int(parts[0]), int(parts[1]))
            else:
                return date.fromisoformat(date_str)
        except:
            logger.warning(f"Could not parse date: {date_str}")
            return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_collectors/test_verra.py::test_verra_fetch_projects -v`
Expected: PASS

- [ ] **Step 5: Add more tests and commit**

Add tests for `fetch_credits`, `fetch_documents`, error handling.

- [ ] **Step 6: Commit**

```bash
git add backend/app/collectors/verra.py backend/tests/test_collectors/test_verra.py
git commit -m "feat: add Verra collector"
```

---

### Task 6: Create Gold Standard Collector

**Files:**
- Create: `backend/app/collectors/gold_standard.py`
- Test: `backend/tests/test_collectors/test_gold_standard.py`

- [ ] **Step 1: Write tests for Gold Standard collector**

```python
@pytest.mark.asyncio
async def test_gold_standard_fetch_projects():
    """Test fetching projects from Gold Standard."""
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.return_value = AsyncMock()
        mock_get.return_value.json = {
            "data": [
                {
                    "id": "GS123",
                    "name": "Clean Cookstove Project",
                    "country": "Kenya",
                    "methodology": "GS4",
                    "status": "Under Validation"
                }
            ]
        }

        collector = GoldStandardCollector()
        projects = await collector.fetch_projects()
        
        assert len(projects) > 0
        assert projects[0].registry_project_id == "GS123"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_collectors/test_gold_standard.py::test_gold_standard_fetch_projects -v`
Expected: FAIL with "cannot import 'GoldStandardCollector'"

- [ ] **Step 3: Implement Gold Standard collector**

```python
"""Gold Standard registry collector."""

import httpx
from bs4 import BeautifulSoup
from typing import List
from app.collectors.base import BaseCollector
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef
from loguru import logger


class GoldStandardCollector(BaseCollector):
    """Collector for Gold Standard registry."""

    @property
    def registry_name(self) -> str:
        return "gold_standard"

    @property
    def registry_id(self) -> int:
        return 2

    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from Gold Standard registry."""
        url = "https://registry.goldstandard.org/projects"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            projects = []
            
            # Gold Standard uses JSON API for project list
            # Fall back to HTML scraping if API unavailable
            script_tag = soup.find('script', type='application/json')
            if script_tag:
                import json
                data = json.loads(script_tag.string)
                for item in data.get('projects', []):
                    projects.append(ProjectRaw(
                        registry_project_id=item['id'],
                        name=item['name'],
                        project_type=item['type'],
                        methodology=item.get('methodology'),
                        country=item.get('country'),
                        region=item.get('region'),
                        status=item.get('status'),
                        url=item.get('url')
                    ))
            else:
                # Fallback to HTML parsing
                table = soup.find('table', class_='project-list')
                for row in table.find_all('tr')[1:]:
                    cols = row.find_all('td')
                    if len(cols) >= 3:
                        projects.append(ProjectRaw(
                            registry_project_id=cols[0].get_text(strip=True),
                            name=cols[1].get_text(strip=True),
                            country=cols[2].get_text(strip=True)
                        ))
            
            logger.info(f"Fetched {len(projects)} projects from Gold Standard")
            return projects
            
        except Exception as e:
            logger.error(f"Gold Standard scrape error: {e}")
            return []

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for a Gold Standard project."""
        url = f"https://registry.goldstandard.org/api/v1/projects/{project_id}/credits"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                if response.status_code == 404:
                    # API not available, try HTML scraping
                    return await self._scrape_credits_html(project_id)
                response.raise_for_status()
                
            data = response.json()
            credits = []
            for item in data.get('credits', []):
                credits.append(CreditRecord(
                    transaction_date=date.fromisoformat(item['date']),
                    transaction_type=item['type'],
                    quantity=item['quantity'],
                    buyer=item.get('buyer')
                ))
            
            logger.info(f"Fetched {len(credits)} credits for Gold Standard project {project_id}")
            return credits
            
        except Exception as e:
            logger.error(f"Gold Standard credit fetch error: {e}")
            return []

    async def _scrape_credits_html(self, project_id: str) -> List[CreditRecord]:
        """Fallback HTML scraping for credits."""
        url = f"https://registry.goldstandard.org/projects/{project_id}/credits"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=30.0)
            response.raise_for_status()
            
        soup = BeautifulSoup(response.text, 'html.parser')
        credits = []
        
        table = soup.find('table', class_='credit-history')
        if table:
            for row in table.find_all('tr')[1:]:
                cols = row.find_all('td')
                if len(cols) >= 3:
                    credits.append(CreditRecord(
                        transaction_date=self._parse_date(cols[0].get_text()),
                        transaction_type=cols[1].get_text(strip=True).lower(),
                        quantity=float(cols[2].get_text(strip=True).replace(',', '')),
                        buyer=cols[3].get_text(strip=True) if len(cols) > 3 else None
                    ))
        return credits

    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for a Gold Standard project."""
        url = f"https://registry.goldstandard.org/projects/{project_id}/documents"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            documents = []
            
            doc_list = soup.find('div', class_='document-list')
            for item in doc_list.find_all('div', class_='document'):
                link = item.find('a')
                type_span = item.find('span', class_='doc-type')
                if link:
                    documents.append(DocumentRef(
                        document_type=type_span.get_text(strip=True) if type_span else 'Document',
                        title=link.get_text(strip=True),
                        url=link['href']
                    ))
            
            logger.info(f"Fetched {len(documents)} documents for Gold Standard project {project_id}")
            return documents
            
        except Exception as e:
            logger.error(f"Gold Standard document fetch error: {e}")
            return []

    def _parse_date(self, date_str: str) -> date:
        """Parse date string to date object."""
        try:
            return date.fromisoformat(date_str)
        except:
            logger.warning(f"Could not parse date: {date_str}")
            return None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest backend/tests/test_collectors/test_gold_standard.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/collectors/gold_standard.py backend/tests/test_collectors/test_gold_standard.py
git commit -m "feat: add Gold Standard collector"
```

---

### Task 7: Create ACR Collector

**Files:**
- Create: `backend/app/collectors/acr.py`
- Test: `backend/tests/test_collectors/test_acr.py`

- [ ] **Step 1: Write tests for ACR collector**

```python
@pytest.mark.asyncio
async def test_acr_fetch_projects():
    """Test fetching projects from ACR registry."""
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.return_value = AsyncMock()
        mock_get.return_value.text = """
        <html>
            <div id="project-list">
                <div class="project-item" data-id="ACR001">
                    <h3>Reforestation Project</h3>
                    <span class="country">USA</span>
                </div>
            </div>
        </html>
        """

        collector = ACRCollector()
        projects = await collector.fetch_projects()
        
        assert len(projects) > 0
        assert projects[0].registry_project_id == "ACR001"
```

- [ ] **Step 2-8: Implement ACR collector with tests**

```python
"""ACR registry collector."""

import httpx
from bs4 import BeautifulSoup
from typing import List
from app.collectors.base import BaseCollector
from app.schemas.collectors import ProjectRaw, CreditRecord, DocumentRef
from loguru import logger


class ACRCollector(BaseCollector):
    """Collector for ACR registry."""

    @property
    def registry_name(self) -> str:
        return "acr"

    @property
    def registry_id(self) -> int:
        return 3

    async def fetch_projects(self) -> List[ProjectRaw]:
        """Fetch all projects from ACR registry."""
        # ACR uses APX platform - need to navigate multiple pages
        base_url = "https://acr2.apx.com/projects"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(base_url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            projects = []
            
            project_list = soup.find('div', id='project-list')
            if project_list:
                for item in project_list.find_all('div', class_='project-item'):
                    project_id = item.get('data-id') or item.get('id')
                    name_tag = item.find('h3') or item.find('h2')
                    country_tag = item.find('span', class_='country')
                    
                    if project_id and name_tag:
                        projects.append(ProjectRaw(
                            registry_project_id=project_id,
                            name=name_tag.get_text(strip=True),
                            country=country_tag.get_text(strip=True) if country_tag else None,
                            url=f"{base_url}/{project_id}"
                        ))
            
            logger.info(f"Fetched {len(projects)} projects from ACR")
            return projects
            
        except Exception as e:
            logger.error(f"ACR scrape error: {e}")
            return []

    async def fetch_credits(self, project_id: str) -> List[CreditRecord]:
        """Fetch credit history for an ACR project."""
        url = f"https://acr2.apx.com/projects/{project_id}/credits"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            credits = []
            
            table = soup.find('table', class_='credit-history')
            if table:
                for row in table.find_all('tr')[1:]:
                    cols = row.find_all('td')
                    if len(cols) >= 3:
                        credits.append(CreditRecord(
                            transaction_date=self._parse_date(cols[0].get_text()),
                            transaction_type=cols[1].get_text(strip=True).lower(),
                            quantity=float(cols[2].get_text(strip=True).replace(',', '')),
                            buyer=cols[3].get_text(strip=True) if len(cols) > 3 else None
                        ))
            
            logger.info(f"Fetched {len(credits)} credits for ACR project {project_id}")
            return credits
            
        except Exception as e:
            logger.error(f"ACR credit fetch error: {e}")
            return []

    async def fetch_documents(self, project_id: str) -> List[DocumentRef]:
        """Fetch document references for an ACR project."""
        url = f"https://acr2.apx.com/projects/{project_id}/documents"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=30.0)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.text, 'html.parser')
            documents = []
            
            doc_list = soup.find('div', class_='document-list')
            if doc_list:
                for item in doc_list.find_all('a', href=True):
                    documents.append(DocumentRef(
                        document_type='Document',
                        title=item.get_text(strip=True),
                        url=item['href']
                    ))
            
            logger.info(f"Fetched {len(documents)} documents for ACR project {project_id}")
            return documents
            
        except Exception as e:
            logger.error(f"ACR document fetch error: {e}")
            return []

    def _parse_date(self, date_str: str) -> date:
        """Parse date string to date object."""
        try:
            return date.fromisoformat(date_str)
        except:
            logger.warning(f"Could not parse date: {date_str}")
            return None
```

- [ ] **Step 9: Run tests and commit**

Run: `pytest backend/tests/test_collectors/test_acr.py -v`
Expected: All PASS

```bash
git add backend/app/collectors/acr.py backend/tests/test_collectors/test_acr.py
git commit -m "feat: add ACR collector"
```

---

### Task 8: Create Scheduler

**Files:**
- Create: `backend/app/collectors/scheduler.py`
- Test: `backend/tests/test_scheduler.py`

- [ ] **Step 1: Write test for scheduler**

```python
"""Tests for collector scheduler."""

import pytest
from unittest.mock import patch, MagicMock
from app.collectors.scheduler import CollectorScheduler


@pytest.mark.asyncio
async def test_scheduler_initialization():
    """Test scheduler initializes with collectors."""
    scheduler = CollectorScheduler()
    assert len(scheduler.collectors) == 3
    assert "verra" in scheduler.collectors
    assert "gold_standard" in scheduler.collectors
    assert "acr" in scheduler.collectors
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_scheduler.py::test_scheduler_initialization -v`
Expected: FAIL with "cannot import 'CollectorScheduler'"

- [ ] **Step 3: Implement scheduler**

```python
"""Collector scheduler for automated data collection."""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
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
        logger.info("Starting collector scheduler")
        
        # Daily credit collection (2 AM UTC)
        self.scheduler.add_job(
            CronTrigger(hour=2, minute=0),
            self._sync_all_credits,
            id="daily_credits"
        )

        # Weekly project collection (Sundays 3 AM UTC)
        self.scheduler.add_job(
            CronTrigger(day_of_week='sun', hour=3, minute=0),
            self._sync_all_projects,
            id="weekly_projects"
        )

        self.scheduler.start()
        logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        self.scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

    async def _sync_all_credits(self):
        """Sync credit data from all registries."""
        logger.info("Starting daily credit sync")
        for registry_name, collector in self.collectors.items():
            try:
                await self._sync_registry_credits(collector)
            except Exception as e:
                logger.error(f"Credit sync failed for {registry_name}: {e}")

    async def _sync_all_projects(self):
        """Sync project data from all registries."""
        logger.info("Starting weekly project sync")
        for registry_name, collector in self.collectors.items():
            try:
                await self._sync_registry_projects(collector)
            except Exception as e:
                logger.error(f"Project sync failed for {registry_name}: {e}")

    async def _sync_registry_credits(self, collector):
        """Sync credits from a specific registry."""
        try:
            result = await collector.collect_all_projects()
            # Store credits for each project
            for project in result.get('projects', []):
                credits = await collector.fetch_credits(project.registry_project_id)
                await self._store_credits(project, credits)
        except Exception as e:
            logger.error(f"Failed to sync credits for {collector.registry_name}: {e}")

    async def _sync_registry_projects(self, collector):
        """Sync projects from a specific registry."""
        try:
            result = await collector.collect_all_projects()
            await self._store_projects(result.get('projects', []))
        except Exception as e:
            logger.error(f"Failed to sync projects for {collector.registry_name}: {e}")

    async def _store_projects(self, projects: list):
        """Store projects in database."""
        # Implementation will connect to database
        pass

    async def _store_credits(self, project, credits: list):
        """Store credits in database."""
        # Implementation will connect to database
        pass
```

- [ ] **Step 4: Run tests and commit**

Run: `pytest backend/tests/test_scheduler.py -v`
Expected: All PASS

```bash
git add backend/app/collectors/scheduler.py backend/tests/test_scheduler.py
git commit -m "feat: add collector scheduler"
```

---

### Task 9: Create Registry Migration

**Files:**
- Create: `supabase/migrations/003_registries.sql`

- [ ] **Step 1: Write migration file**

```sql
-- Registry lookup table
CREATE TABLE IF NOT EXISTS registries (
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

-- Comment
COMMENT ON TABLE registries IS 'Lookup table for carbon credit registries';
COMMENT ON COLUMN registries.collector_class IS 'Python collector class name';
```

- [ ] **Step 2: Verify SQL syntax**

Run: `psql --syntax-error supabase/migrations/003_registries.sql` (if available)
Or visually inspect for syntax errors
Expected: No syntax errors

- [ ] **Step 3: Commit**

```bash
git add supabase/migrations/003_registries.sql
git commit -m "db: add registries lookup table"
```

---

### Task 10: Create Projects Migration

**Files:**
- Create: `supabase/migrations/004_projects.sql`

- [ ] **Step 1: Write migration file**

```sql
-- Projects table
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    registry_id INTEGER NOT NULL REFERENCES registries(id) ON DELETE RESTRICT,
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

-- Indexes
CREATE INDEX IF NOT EXISTS idx_projects_registry ON projects(registry_id);
CREATE INDEX idx_projects_country ON projects(country);
CREATE INDEX idx_projects_status ON projects(status);

-- Comments
COMMENT ON TABLE projects IS 'Carbon credit projects from registries';
COMMENT ON COLUMN projects.registry_project_id IS 'Project ID from source registry';
COMMENT ON COLUMN projects.status IS 'Project status (Active, Registered, Verified, etc.)';
```

- [ ] **Step 2: Commit**

```bash
git add supabase/migrations/004_projects.sql
git commit -m "db: add projects table"
```

---

### Task 11: Create Credits Migration

**Files:**
- Create: `supabase/migrations/005_credits.sql`

- [ ] **Step 1: Write migration file**

```sql
-- Credits table
CREATE TABLE IF NOT EXISTS credits (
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

-- Indexes
CREATE INDEX IF NOT EXISTS idx_credits_project ON credits(project_id);
CREATE INDEX IF NOT EXISTS idx_credits_date ON credits(transaction_date);

-- Comments
COMMENT ON TABLE credits IS 'Credit transactions (issuances, retirements, cancellations)';
COMMENT ON COLUMN credits.transaction_type IS 'Type of credit transaction';
COMMENT ON COLUMN credits.quantity IS 'Number of credits transacted';
```

- [ ] **Step 2: Commit**

```bash
git add supabase/migrations/005_credits.sql
git commit -m "db: add credits table"
```

---

### Task 12: Create Documents Migration

**Files:**
- Create: `supabase/migrations/006_documents.sql`

- [ ] **Step 1: Write migration file**

```sql
-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    document_type VARCHAR(50) NOT NULL,
    title VARCHAR(500),
    url TEXT,
    publication_date DATE,
    raw_data JSONB
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id);
CREATE INDEX IF NOT EXISTS idx_documents_type ON documents(document_type);

-- Comments
COMMENT ON TABLE documents IS 'Document references (PDD, Monitoring Reports, Validation)';
COMMENT ON COLUMN documents.document_type IS 'Type of document';
```

- [ ] **Step 2: Commit**

```bash
git add supabase/migrations/006_documents.sql
git commit -m "db: add documents table"
```

---

### Task 13: Create Collector API Endpoints

**Files:**
- Create: `backend/app/api/v1/collectors.py`
- Modify: `backend/app/api/v1/__init__.py`

- [ ] **Step 1: Write tests for collector endpoints**

```python
"""Tests for collector API endpoints."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.collectors.scheduler import CollectorScheduler


@pytest.mark.asyncio
async def test_collectors_sync():
    """Test manual sync trigger."""
    with patch('app.collectors.scheduler.CollectorScheduler') as mock_scheduler:
        instance = MagicMock()
        mock_scheduler.return_value = instance
        instance._sync_all_credits = MagicMock()
        instance._sync_all_projects = MagicMock()

        client = TestClient(app)
        response = client.post(
            "/api/v1/collectors/sync",
            json={"registry": "verra", "data_type": "credits"},
            headers={"X-API-Key": "test-key"}
        )

        assert response.status_code == 200
        data = response.json()["data"]
        assert "projects_fetched" in data or "credits_fetched" in data
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_collectors_api.py::test_collectors_sync -v`
Expected: FAIL with "no route found for /api/v1/collectors/sync"

- [ ] **Step 3: Implement collector endpoints**

```python
"""Collector management API endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from app.collectors.scheduler import CollectorScheduler
from app.schemas.collectors import (
    CollectorSyncRequest,
    CollectorSyncResponse,
    CollectorStatus,
    ProjectRaw
)
from app.middleware.api_key_auth import validate_api_key
import asyncio


router = APIRouter()

# Global scheduler instance (would be started at app startup)
_scheduler: Optional[CollectorScheduler] = None


def get_scheduler() -> CollectorScheduler:
    """Get or create scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = CollectorScheduler()
        asyncio.create_task(_scheduler.start())
    return _scheduler


@router.post("/sync")
async def sync_collectors(
    request: CollectorSyncRequest,
    x_api_key: str = Depends(validate_api_key)
):
    """Manually trigger collection from registries."""
    import time
    
    scheduler = get_scheduler()
    start_time = time.time()
    
    if request.registry and request.registry != "all":
        # Sync single registry
        collector = scheduler.collectors.get(request.registry)
        if not collector:
            raise HTTPException(status_code=404, detail=f"Unknown registry: {request.registry}")
        
        if request.data_type == "projects":
            result = await collector.collect_all_projects()
            projects_fetched = len(result.get('projects', []))
            return CollectorSyncResponse(
                projects_fetched=projects_fetched,
                credits_fetched=0,
                duration_seconds=time.time() - start_time,
                registries_processed=[request.registry]
            )
        else:  # credits
            projects_fetched = 0
            credits_fetched = 0
            result = await collector.collect_all_projects()
            for project in result.get('projects', []):
                credits = await collector.fetch_credits(project.registry_project_id)
                credits_fetched += len(credits)
            return CollectorSyncResponse(
                projects_fetched=projects_fetched,
                credits_fetched=credits_fetched,
                duration_seconds=time.time() - start_time,
                registries_processed=[request.registry]
            )
    else:
        # Sync all registries
        registries_processed = []
        total_projects = 0
        total_credits = 0
        
        for registry_name, collector in scheduler.collectors.items():
            try:
                result = await collector.collect_all_projects()
                total_projects += len(result.get('projects', []))
                
                # Also fetch credits for all projects
                for project in result.get('projects', []):
                    credits = await collector.fetch_credits(project.registry_project_id)
                    total_credits += len(credits)
                    
                registries_processed.append(registry_name)
            except Exception as e:
                print(f"Failed to sync {registry_name}: {e}")
        
        return CollectorSyncResponse(
            projects_fetched=total_projects,
            credits_fetched=total_credits,
            duration_seconds=time.time() - start_time,
            registries_processed=registries_processed
        )


@router.get("/status")
async def get_collector_status(
    x_api_key: str = Depends(validate_api_key)
):
    """Get last sync times and record counts."""
    scheduler = get_scheduler()
    
    status = []
    for registry_name, collector in scheduler.collectors.items():
        # Would read from database for actual sync times
        status.append(CollectorStatus(
            registry=registry_name,
            last_projects_sync=None,  # TODO: Read from DB
            last_credits_sync=None,  # TODO: Read from DB
            total_projects=0,  # TODO: Read from DB
            total_credits=0  # TODO: Read from DB
        ))
    
    return {"data": status}


@router.get("/projects")
async def list_projects(
    registry: Optional[str] = None,
    country: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    per_page: int = 50,
    x_api_key: str = Depends(validate_api_key)
):
    """List projects with filters and pagination."""
    # TODO: Query from database with filters
    return {"data": [], "meta": {"total": 0, "page": page, "per_page": per_page}}
```

- [ ] **Step 4: Register router and commit**

Modify `backend/app/api/v1/__init__.py`:
```python
from app.api.v1 import auth, keys, satellite, collectors
```

Add:
```python
api_router.include_router(collectors.router, prefix="/collectors", tags=["collectors"])
```

- [ ] **Step 5: Run tests and commit**

Run: `pytest backend/tests/test_collectors_api.py -v`
Expected: All PASS

```bash
git add backend/app/api/v1/collectors.py backend/app/api/v1/__init__.py backend/tests/test_collectors_api.py
git commit -m "feat: add collector API endpoints"
```

---

## Success Criteria

Data Collectors is complete when:
1. All 13 tasks completed
2. All tests pass (unit + integration)
3. POST `/api/v1/collectors/sync` successfully fetches data from all 3 registries
4. Projects are stored in database with correct schema
5. Credits are linked to projects with proper foreign keys
6. Scheduler runs daily (credits) and weekly (projects) without manual intervention
7. Rate limiting prevents blocking by registries
8. API endpoints return filtered/paginated project lists
9. All 4 database migrations applied successfully

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated effort:** 12–16 hours
