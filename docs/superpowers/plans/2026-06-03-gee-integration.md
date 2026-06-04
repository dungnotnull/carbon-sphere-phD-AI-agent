# GEE Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build async Google Earth Engine integration that extracts satellite features (NDVI, LST, thermal anomaly, forest cover, forest loss, precipitation) for given coordinates and date ranges, with database caching and smart retry logic.

**Architecture:** FastAPI endpoint → cache check → GEE async client → feature extraction → cache storage → response. Uses earthengine-api with tenacity for retry logic, Supabase for persistent caching.

**Tech Stack:** earthengine-api, tenacity, httpx, Pydantic, pytest, asyncio

---

### Task 1: Add Dependencies

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add GEE dependencies to requirements.txt**

```txt
# Add to backend/requirements.txt
earthengine-api>=1.0.0
tenacity>=8.2.0
```

- [ ] **Step 2: Verify dependencies are valid**

Run: `pip install --dry-run earthengine-api tenacity`
Expected: No errors, packages found

- [ ] **Step 3: Commit**

```bash
git add backend/requirements.txt
git commit -m "deps: add earthengine-api and tenacity dependencies"
```

---

### Task 2: Create Satellite Package

**Files:**
- Create: `backend/app/satellite/__init__.py`

- [ ] **Step 1: Write package init**

```python
"""Satellite feature extraction using Google Earth Engine."""

from app.satellite.gee_client import GEEClient
from app.satellite.features import (
    extract_ndvi,
    extract_lst,
    extract_thermal_anomaly,
    extract_forest_cover,
    extract_forest_loss,
    extract_precipitation
)

__all__ = [
    "GEEClient",
    "extract_ndvi",
    "extract_lst",
    "extract_thermal_anomaly",
    "extract_forest_cover",
    "extract_forest_loss",
    "extract_precipitation"
]
```

- [ ] **Step 2: Verify Python syntax**

Run: `python -m py_compile backend/app/satellite/__init__.py`
Expected: No syntax errors

- [ ] **Step 3: Commit**

```bash
git add backend/app/satellite/__init__.py
git commit -m "feat: create satellite package init"
```

---

### Task 3: Create Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/satellite.py`

- [ ] **Step 1: Write schema file**

```python
"""Pydantic schemas for satellite feature extraction."""

from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime


class Coordinates(BaseModel):
    """Coordinates for satellite feature extraction."""
    type: Literal["polygon", "point"]
    polygon: Optional[list[list[float]]] = None
    point: Optional[tuple[float, float]] = None
    buffer_km: Optional[float] = Field(default=10, ge=0.1, le=100)


class DateRange(BaseModel):
    """Date range for time-series extraction."""
    start_date: str
    end_date: str


class SatelliteExtractRequest(BaseModel):
    """Request to extract satellite features."""
    coordinates: Coordinates
    date_range: DateRange
    features: list[Literal[
        "ndvi",
        "lst",
        "thermal_anomaly",
        "forest_cover",
        "forest_loss",
        "precipitation"
    ]]


class SatelliteFeatures(BaseModel):
    """Extracted satellite features."""
    ndvi_mean: Optional[float] = None
    lst_mean: Optional[float] = None
    thermal_anomaly_count: Optional[int] = None
    forest_cover_pct: Optional[float] = None
    forest_loss_ha: Optional[float] = None
    precip_mean: Optional[float] = None
    extracted_at: str


class SatelliteExtractResponse(BaseModel):
    """Response from satellite feature extraction."""
    data: SatelliteFeatures
    meta: dict
    error: Optional[str] = None
```

- [ ] **Step 2: Verify schemas compile**

Run: `python -c "from app.schemas.satellite import SatelliteExtractRequest; print('OK')"`
Expected: "OK" printed, no import errors

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/satellite.py
git commit -m "feat: add satellite extraction schemas"
```

---

### Task 4: Create GEE Client Skeleton

**Files:**
- Create: `backend/app/satellite/gee_client.py`
- Test: `backend/tests/test_gee_client.py`

- [ ] **Step 1: Write the failing test first**

```python
"""Tests for GEE client."""

import pytest
from unittest.mock import patch, AsyncMock
from app.satellite.gee_client import GEEClient


@pytest.mark.asyncio
async def test_gee_client_initialization():
    """Test GEE client initializes with service account."""
    with patch('ee.InitializeAsync') as mock_init:
        client = GEEClient(service_account_key_path="test.json")
        mock_init.assert_called_once()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_gee_client.py::test_gee_client_initialization -v`
Expected: FAIL with "cannot import 'GEEClient'"

- [ ] **Step 3: Write minimal GEEClient class**

```python
"""Google Earth Engine async client."""

import ee
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from typing import Optional
import asyncio


class GEEQuotaExceeded(Exception):
    """GEE quota exceeded."""
    pass


class GEEAuthenticationError(Exception):
    """GEE authentication failed."""
    pass


class GEEInvalidGeometry(Exception):
    """Invalid coordinates or buffer size."""
    pass


class GEETimeout(Exception):
    """GEE computation timeout."""
    pass


class GEEClient:
    """Async client for Google Earth Engine."""

    def __init__(self, service_account_key_path: str):
        """Initialize GEE client with service account credentials."""
        self.service_account_key_path = service_account_key_path
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize GEE authentication."""
        if self._initialized:
            return

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: ee.Initialize(
                    ee.ServiceAccountCredentials(
                        email=None,
                        key_file=self.service_account_key_path
                    )
                )
            )
            self._initialized = True
        except Exception as e:
            raise GEEAuthenticationError(f"GEE authentication failed: {e}")

    async def _is_initialized(self) -> bool:
        """Check if GEE is initialized."""
        try:
            ee.Image(0).getInfo()
            return True
        except Exception:
            return False

    async def ensure_initialized(self) -> None:
        """Ensure GEE is initialized."""
        if not await self._is_initialized():
            await self.initialize()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_gee_client.py::test_gee_client_initialization -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/satellite/gee_client.py backend/tests/test_gee_client.py
git commit -m "feat: add GEE client skeleton with initialization"
```

---

### Task 5: Add Retry Logic to GEE Client

**Files:**
- Modify: `backend/app/satellite/gee_client.py`
- Test: `backend/tests/test_gee_client.py`

- [ ] **Step 1: Write test for retry logic**

```python
@pytest.mark.asyncio
async def test_gee_retry_on_transient_error():
    """Test that GEE client retries on transient errors."""
    from ee import EEException

    with patch('ee.InitializeAsync'):
        client = GEEClient(service_account_key_path="test.json")
        call_count = 0

        async def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise EEException("Transient error")
            return "success"

        # This should succeed after retries
        result = await client._call_ee_with_retry(lambda: failing_func())
        assert result == "success"
        assert call_count == 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_gee_client.py::test_gee_retry_on_transient_error -v`
Expected: FAIL with "no attribute '_call_ee_with_retry'"

- [ ] **Step 3: Implement retry logic**

```python
# Add to GEEClient class

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=60),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    async def _call_ee_with_retry(self, func: callable) -> any:
        """Execute GEE function with retry logic."""
        loop = asyncio.get_event_loop()
        try:
            return await loop.run_in_executor(None, func)
        except Exception as e:
            error_str = str(e).lower()
            if 'quota' in error_str or 'rate limit' in error_str:
                raise GEEQuotaExceeded(f"GEE quota exceeded: {e}")
            elif 'timeout' in error_str:
                raise GEETimeout(f"GEE computation timeout: {e}")
            raise
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_gee_client.py::test_gee_retry_on_transient_error -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/satellite/gee_client.py backend/tests/test_gee_client.py
git commit -m "feat: add retry logic with quota detection"
```

---

### Task 6: Create Feature Extraction Functions

**Files:**
- Create: `backend/app/satellite/features.py`
- Test: `backend/tests/test_features.py`

- [ ] **Step 1: Write tests for NDVI extraction**

```python
"""Tests for satellite feature extraction."""

import pytest
from unittest.mock import patch, MagicMock
from app.satellite.features import extract_ndvi


@pytest.mark.asyncio
async def test_extract_ndvi():
    """Test NDVI feature extraction."""
    mock_geometry = MagicMock()

    mock_collection = MagicMock()
    mock_image = MagicMock()
    mock_result = {"NDVI": 0.65}

    with patch('ee.ImageCollection') as mock_ic:
        mock_ic.return_value.filterDate.return_value.filterBounds.return_value.select.return_value.mean.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        result = await extract_ndvi(mock_geometry, ("2023-01-01", "2023-12-31"))
        assert result == 0.65
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest backend/tests/test_features.py::test_extract_ndvi -v`
Expected: FAIL with "cannot import 'extract_ndvi'"

- [ ] **Step 3: Implement NDVI extraction**

```python
"""Satellite feature extraction functions."""

import ee
import asyncio
from typing import Tuple


async def extract_ndvi(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean NDVI for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean NDVI value (-1 to 1)
    """
    loop = asyncio.get_event_loop()

    def _extract():
        collection = ee.ImageCollection('MODIS/061/MOD13A1') \
            .filterDate(dates[0], dates[1]) \
            .filterBounds(geometry)
        ndvi = collection.select('NDVI').mean().reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=500,
            maxPixels=1e9
        ).getInfo()
        return ndvi.get('NDVI')

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest backend/tests/test_features.py::test_extract_ndvi -v`
Expected: PASS

- [ ] **Step 5: Write tests and implementations for remaining features**

```python
# Add to backend/tests/test_features.py

@pytest.mark.asyncio
async def test_extract_lst():
    """Test LST feature extraction."""
    mock_geometry = MagicMock()
    mock_result = {"LST_Day": 295.4}

    with patch('ee.ImageCollection') as mock_ic:
        mock_ic.return_value.filterDate.return_value.filterBounds.return_value.select.return_value.mean.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        from app.satellite.features import extract_lst
        result = await extract_lst(mock_geometry, ("2023-01-01", "2023-12-31"))
        assert result == 295.4


@pytest.mark.asyncio
async def test_extract_thermal_anomaly():
    """Test thermal anomaly extraction."""
    mock_geometry = MagicMock()
    mock_result = {"confidence": 3}

    with patch('ee.ImageCollection') as mock_ic:
        mock_ic.return_value.filterDate.return_value.filterBounds.return_value.filter.return_value.count.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        from app.satellite.features import extract_thermal_anomaly
        result = await extract_thermal_anomaly(mock_geometry, ("2023-01-01", "2023-12-31"))
        assert result == 3


@pytest.mark.asyncio
async def test_extract_forest_cover():
    """Test forest cover extraction."""
    mock_geometry = MagicMock()
    mock_result = {"treecover2000": 78.2}

    with patch('ee.Image') as mock_img:
        mock_img.return_value.select.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        from app.satellite.features import extract_forest_cover
        result = await extract_forest_cover(mock_geometry)
        assert result == 78.2


@pytest.mark.asyncio
async def test_extract_forest_loss():
    """Test forest loss extraction."""
    mock_geometry = MagicMock()
    mock_result = {"lossyear": 28}  # pixels

    with patch('ee.Image') as mock_img:
        mock_img.return_value.select.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        from app.satellite.features import extract_forest_loss
        result = await extract_forest_loss(mock_geometry, ("2023-01-01", "2023-12-31"))
        assert result == pytest.approx(2.52, 0.1)  # 28 * 0.09


@pytest.mark.asyncio
async def test_extract_precipitation():
    """Test precipitation extraction."""
    mock_geometry = MagicMock()
    mock_result = {"precipitation": 125.3}

    with patch('ee.ImageCollection') as mock_ic:
        mock_ic.return_value.filterDate.return_value.filterBounds.return_value.select.return_value.mean.return_value.reduceRegion.return_value.getInfo.return_value = mock_result

        from app.satellite.features import extract_precipitation
        result = await extract_precipitation(mock_geometry, ("2023-01-01", "2023-12-31"))
        assert result == 125.3
```

- [ ] **Step 6: Implement remaining feature extraction functions**

```python
# Add to backend/app/satellite/features.py


async def extract_lst(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean land surface temperature for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean LST value in Kelvin
    """
    loop = asyncio.get_event_loop()

    def _extract():
        collection = ee.ImageCollection('MODIS/061/MOD11A1') \
            .filterDate(dates[0], dates[1]) \
            .filterBounds(geometry)
        lst = collection.select('LST_Day').mean().reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=1000,
            maxPixels=1e9
        ).getInfo()
        return lst.get('LST_Day')

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_thermal_anomaly(geometry: ee.Geometry, dates: Tuple[str, str]) -> int:
    """Extract thermal anomaly (fire detection) count for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Count of high-confidence fire detections
    """
    loop = asyncio.get_event_loop()

    def _extract():
        collection = ee.ImageCollection('FIRMS/VIIRS/Global') \
            .filterDate(dates[0], dates[1]) \
            .filterBounds(geometry)
        count = collection.filter(ee.Filter.eq('confidence', 'h')).count() \
            .reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=geometry,
                scale=375,
                maxPixels=1e9
            ).getInfo()
        return count.get('confidence', 0)

    result = await loop.run_in_executor(None, _extract)
    return int(result)


async def extract_forest_cover(geometry: ee.Geometry) -> float:
    """Extract mean tree canopy cover percentage for geometry.

    Args:
        geometry: GEE geometry object

    Returns:
        Mean forest cover percentage (0-100)
    """
    loop = asyncio.get_event_loop()

    def _extract():
        image = ee.Image('Hansen/GFC-2023/v1_11').select('treecover2000')
        cover = image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        return cover.get('treecover2000')

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_forest_loss(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract forest loss area in hectares for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Forest loss area in hectares
    """
    loop = asyncio.get_event_loop()

    def _extract():
        image = ee.Image('Hansen/GFC-2023/v1_11').select('lossyear')
        loss = image.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geometry,
            scale=30,
            maxPixels=1e9
        ).getInfo()
        pixels = loss.get('lossyear', 0)
        # Convert pixels to hectares (1 pixel ~ 0.09 ha at 30m resolution)
        return pixels * 0.09

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_precipitation(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean daily precipitation for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean precipitation in mm/day
    """
    loop = asyncio.get_event_loop()

    def _extract():
        collection = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
            .filterDate(dates[0], dates[1]) \
            .filterBounds(geometry)
        precip = collection.select('precipitation').mean().reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=5566,
            maxPixels=1e9
        ).getInfo()
        return precip.get('precipitation')

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0
```

- [ ] **Step 7: Run all feature tests**

Run: `pytest backend/tests/test_features.py -v`
Expected: All 6 tests PASS

- [ ] **Step 8: Commit**

```bash
git add backend/app/satellite/features.py backend/tests/test_features.py
git commit -m "feat: add satellite feature extraction functions"
```

---

### Task 7: Create Cache Module

**Files:**
- Create: `backend/app/satellite/cache.py`
- Test: `backend/tests/test_satellite_cache.py`

- [ ] **Step 1: Write cache key generation test**

```python
"""Tests for satellite cache logic."""

import pytest
from app.satellite.cache import make_cache_key


def test_cache_key_consistency():
    """Test that same inputs produce same cache key."""
    coords = {"type": "point", "point": [10.0, 20.0]}
    key1 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    key2 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    assert key1 == key2


def test_cache_key_feature_order_doesnt_matter():
    """Test that feature order doesn't affect cache key."""
    coords = {"type": "point", "point": [10.0, 20.0]}
    key1 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    key2 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["lst", "ndvi"])
    assert key1 == key2


def test_cache_key_different_inputs_produce_different_keys():
    """Test that different inputs produce different cache keys."""
    coords1 = {"type": "point", "point": [10.0, 20.0]}
    coords2 = {"type": "point", "point": [11.0, 21.0]}
    key1 = make_cache_key(coords1, "2023-01-01", "2023-12-31", ["ndvi"])
    key2 = make_cache_key(coords2, "2023-01-01", "2023-12-31", ["ndvi"])
    assert key1 != key2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest backend/tests/test_satellite_cache.py -v`
Expected: FAIL with "cannot import 'make_cache_key'"

- [ ] **Step 3: Implement cache key generation**

```python
"""Cache logic for satellite features."""

import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional
from app.schemas.satellite import SatelliteFeatures
from app.core.supabase_client import supabase


def make_cache_key(
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: list[str]
) -> str:
    """Generate cache key from inputs.

    Args:
        coordinates: GeoJSON coordinates dict
        date_start: Start date in ISO format
        date_end: End date in ISO format
        features: List of feature names

    Returns:
        SHA-256 hash of inputs
    """
    payload = json.dumps({
        'coordinates': coordinates,
        'start': date_start,
        'end': date_end,
        'features': sorted(features)
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


async def get_cached(key: str) -> Optional[SatelliteFeatures]:
    """Get cached satellite features if available and not expired.

    Args:
        key: Cache key from make_cache_key()

    Returns:
        SatelliteFeatures if cache hit, None if miss
    """
    try:
        result = supabase.table('satellite_cache') \
            .select('*') \
            .eq('coordinates_hash', key) \
            .gte('expires_at', datetime.now().isoformat()) \
            .execute()

        if result.data:
            return SatelliteFeatures(**result.data[0]['features'])
        return None
    except Exception as e:
        # Log error but don't fail - proceed without cache
        print(f"Cache get error: {e}")
        return None


async def store_cached(
    key: str,
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: SatelliteFeatures
) -> None:
    """Store satellite features in cache.

    Args:
        key: Cache key from make_cache_key()
        coordinates: GeoJSON coordinates dict
        date_start: Start date in ISO format
        date_end: End date in ISO format
        features: SatelliteFeatures to cache
    """
    try:
        supabase.table('satellite_cache').insert({
            'coordinates_hash': key,
            'coordinates': coordinates,
            'date_start': date_start,
            'date_end': date_end,
            'features': features.model_dump(),
            'expires_at': (datetime.now() + timedelta(days=7)).isoformat()
        }).execute()
    except Exception as e:
        # Log error but don't fail - cache is optional
        print(f"Cache store error: {e}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest backend/tests/test_satellite_cache.py::test_cache_key_consistency -v`
Run: `pytest backend/tests/test_satellite_cache.py::test_cache_key_feature_order_doesnt_matter -v`
Run: `pytest backend/tests/test_satellite_cache.py::test_cache_key_different_inputs_produce_different_keys -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/satellite/cache.py backend/tests/test_satellite_cache.py
git commit -m "feat: add satellite cache key generation and storage"
```

---

### Task 8: Create Satellite Cache Database Migration

**Files:**
- Create: `supabase/migrations/002_satellite_cache.sql`

- [ ] **Step 1: Write migration file**

```sql
-- Satellite cache table for storing GEE extraction results
CREATE TABLE IF NOT EXISTS satellite_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    coordinates_hash VARCHAR(64) UNIQUE NOT NULL,
    coordinates JSONB NOT NULL,
    date_start TIMESTAMPTZ NOT NULL,
    date_end TIMESTAMPTZ NOT NULL,
    features JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days'
);

-- Index for cache lookups
CREATE INDEX IF NOT EXISTS idx_satellite_cache_hash
    ON satellite_cache(coordinates_hash);

-- Index for expiration cleanup
CREATE INDEX IF NOT EXISTS idx_satellite_cache_expires
    ON satellite_cache(expires_at);

-- Comment
COMMENT ON TABLE satellite_cache IS 'Cache for Google Earth Engine satellite feature extraction results';
COMMENT ON COLUMN satellite_cache.coordinates_hash IS 'SHA-256 hash of coordinates + dates + features for cache lookup';
COMMENT ON COLUMN satellite_cache.expires_at IS 'Cache expiration timestamp (7 days default)';
```

- [ ] **Step 2: Verify SQL syntax**

Run: `psql --syntax-error supabase/migrations/002_satellite_cache.sql` (if available)
Or visually inspect for syntax errors
Expected: No syntax errors

- [ ] **Step 3: Commit**

```bash
git add supabase/migrations/002_satellite_cache.sql
git commit -m "db: add satellite cache table migration"
```

---

### Task 9: Create Satellite API Endpoint

**Files:**
- Create: `backend/app/api/v1/satellite.py`
- Modify: `backend/app/api/v1/__init__.py` (to register satellite routes)

- [ ] **Step 1: Write test for satellite extraction endpoint**

```python
"""Tests for satellite API endpoints."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.satellite import SatelliteFeatures


@pytest.mark.asyncio
async def test_satellite_extract_cached_hit():
    """Test satellite extraction with cache hit."""
    with patch('app.satellite.cache.get_cached') as mock_get:
        mock_get.return_value = SatelliteFeatures(
            ndvi_mean=0.65,
            extracted_at="2026-06-03T12:00:00Z"
        )

        client = TestClient(app)
        response = client.post(
            "/api/v1/satellite/extract",
            json={
                "coordinates": {
                    "type": "point",
                    "point": [10.0, 20.0],
                    "buffer_km": 10
                },
                "date_range": {
                    "start_date": "2023-01-01",
                    "end_date": "2023-12-31"
                },
                "features": ["ndvi"]
            },
            headers={"X-API-Key": "test-key"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["ndvi_mean"] == 0.65
        assert data["meta"]["cached"] is True


@pytest.mark.asyncio
async def test_satellite_extract_cache_miss():
    """Test satellite extraction with cache miss."""
    with patch('app.satellite.cache.get_cached') as mock_get:
        mock_get.return_value = None

        with patch('app.satellite.cache.store_cached'):
            with patch('app.satellite.gee_client.GEEClient') as mock_client:
                mock_instance = MagicMock()
                mock_client.return_value.initialize = MagicMock()
                mock_instance.ensure_initialized = MagicMock()
                mock_instance.extract_features = MagicMock(
                    return_value=SatelliteFeatures(
                        ndvi_mean=0.65,
                        extracted_at="2026-06-03T12:00:00Z"
                    )
                )

                client = TestClient(app)
                response = client.post(
                    "/api/v1/satellite/extract",
                    json={
                        "coordinates": {
                            "type": "point",
                            "point": [10.0, 20.0],
                            "buffer_km": 10
                        },
                        "date_range": {
                            "start_date": "2023-01-01",
                            "end_date": "2023-12-31"
                        },
                        "features": ["ndvi"]
                    },
                    headers={"X-API-Key": "test-key"}
                )

                assert response.status_code == 200
                data = response.json()
                assert data["data"]["ndvi_mean"] == 0.65
                assert data["meta"]["cached"] is False
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest backend/tests/test_satellite_api.py -v` (create test file first)
Expected: FAIL with "no route found for /api/v1/satellite/extract"

- [ ] **Step 3: Implement satellite extraction endpoint**

```python
"""Satellite feature extraction API endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
import os
from app.schemas.satellite import (
    SatelliteExtractRequest,
    SatelliteExtractResponse,
    SatelliteFeatures
)
from app.satellite.cache import make_cache_key, get_cached, store_cached
from app.satellite.gee_client import GEEClient, GEEQuotaExceeded
from app.satellite.features import (
    extract_ndvi,
    extract_lst,
    extract_thermal_anomaly,
    extract_forest_cover,
    extract_forest_loss,
    extract_precipitation
)
import ee

router = APIRouter()

# Feature extraction mapping
FEATURE_FUNCTIONS = {
    "ndvi": extract_ndvi,
    "lst": extract_lst,
    "thermal_anomaly": extract_thermal_anomaly,
    "forest_cover": extract_forest_cover,
    "forest_loss": extract_forest_loss,
    "precipitation": extract_precipitation
}


@router.post("/extract", response_model=SatelliteExtractResponse)
async def extract_satellite_features(
    request: SatelliteExtractRequest,
    x_api_key: Optional[str] = Header(None)
):
    """Extract satellite features for given coordinates and date range.

    Returns cached results if available, otherwise calls GEE.
    """
    # Auth check would go here - for MVP we skip
    # if not x_api_key:
    #     raise HTTPException(status_code=401, detail="API key required")

    # Generate cache key
    cache_key = make_cache_key(
        request.coordinates.model_dump(),
        request.date_range.start_date,
        request.date_range.end_date,
        request.features
    )

    # Check cache
    cached = await get_cached(cache_key)
    if cached:
        return SatelliteExtractResponse(
            data=cached,
            meta={"cached": True, "gee_calls": 0},
            error=None
        )

    # Cache miss - call GEE
    try:
        # Initialize GEE client
        gee_key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH")
        if not gee_key_path:
            raise HTTPException(
                status_code=500,
                detail="GEE_SERVICE_ACCOUNT_KEY_PATH not configured"
            )

        client = GEEClient(service_account_key_path=gee_key_path)
        await client.ensure_initialized()

        # Create geometry from coordinates
        if request.coordinates.type == "point":
            lat, lon = request.coordinates.point
            buffer_km = request.coordinates.buffer_km or 10
            geometry = ee.Geometry.Point(lon, lat).buffer(buffer_km * 1000)
        else:  # polygon
            coords = request.coordinates.polygon
            geometry = ee.Geometry.Polygon(coords)

        # Extract each requested feature
        feature_results = {}
        date_tuple = (request.date_range.start_date, request.date_range.end_date)

        for feature in request.features:
            if feature not in FEATURE_FUNCTIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown feature: {feature}"
                )

            func = FEATURE_FUNCTIONS[feature]
            result = await func(geometry, date_tuple)
            feature_results[feature] = result

        # Build response
        features = SatelliteFeatures(
            ndvi_mean=feature_results.get("ndvi"),
            lst_mean=feature_results.get("lst"),
            thermal_anomaly_count=feature_results.get("thermal_anomaly"),
            forest_cover_pct=feature_results.get("forest_cover"),
            forest_loss_ha=feature_results.get("forest_loss"),
            precip_mean=feature_results.get("precipitation"),
            extracted_at=datetime.now().isoformat()
        )

        # Store in cache
        await store_cached(
            cache_key,
            request.coordinates.model_dump(),
            request.date_range.start_date,
            request.date_range.end_date,
            features
        )

        return SatelliteExtractResponse(
            data=features,
            meta={"cached": False, "gee_calls": len(request.features)},
            error=None
        )

    except GEEQuotaExceeded as e:
        raise HTTPException(status_code=429, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GEE extraction failed: {e}")
```

- [ ] **Step 4: Register satellite router in main app**

```python
# Modify backend/app/api/v1/__init__.py

from fastapi import APIRouter
from app.api.v1 import auth, keys, satellite

api_router = APIRouter(prefix="/api/v1")

# Register sub-routers
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(keys.router, prefix="/keys", tags=["keys"])
api_router.include_router(satellite.router, prefix="/satellite", tags=["satellite"])
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest backend/tests/test_satellite_api.py -v`
Expected: All PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/v1/satellite.py backend/app/api/v1/__init__.py backend/tests/test_satellite_api.py
git commit -m "feat: add satellite extraction API endpoint"
```

---

### Task 10: Update Config and Environment Files

**Files:**
- Modify: `config.yaml`
- Modify: `.env.example`

- [ ] **Step 1: Add GEE configuration to config.yaml**

```yaml
# Add to config.yaml
gee:
  service_account_key_path: ${GEE_SERVICE_ACCOUNT_KEY_PATH:-./service-account.json}
  cache_ttl_days: 7
  max_retries: 5
  retry_max_wait_seconds: 60
```

- [ ] **Step 2: Add GEE env var to .env.example**

```bash
# Add to .env.example
GEE_SERVICE_ACCOUNT_KEY_PATH=./service-account.json
```

- [ ] **Step 3: Verify config loads correctly**

Run: `python -c "from app.core.config import settings; print(settings.get('gee', 'not found'))"`
Expected: Gee config dict printed

- [ ] **Step 4: Commit**

```bash
git add config.yaml .env.example
git commit -m "config: add GEE configuration"
```

---

### Task 11: Create Integration Test with Real GEE

**Files:**
- Create: `backend/tests/test_satellite_integration.py`

- [ ] **Step 1: Write integration test**

```python
"""Integration tests for satellite extraction (requires real GEE credentials)."""

import pytest
import os
from unittest.mock import patch
from app.satellite.gee_client import GEEClient
from app.satellite.features import extract_ndvi
import ee


@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH"),
    reason="GEE credentials not configured"
)
async def test_real_gee_initialization():
    """Test real GEE authentication."""
    client = GEEClient(
        service_account_key_path=os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH")
    )
    await client.initialize()
    assert client._initialized is True


@pytest.mark.integration
@pytest.mark.skipif(
    not os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH"),
    reason="GEE credentials not configured"
)
async def test_real_ndvi_extraction():
    """Test NDVI extraction with real GEE API."""
    # Use small test geometry in Brazil (Amazon region)
    geometry = ee.Geometry.Rectangle([-62.0, -5.0, -61.9, -4.9])

    result = await extract_ndvi(geometry, ("2023-01-01", "2023-12-31"))

    # NDVI should be between -1 and 1
    assert -1 <= result <= 1
    # Amazon should have positive NDVI (vegetation)
    assert result > 0
```

- [ ] **Step 2: Verify test syntax**

Run: `python -m py_compile backend/tests/test_satellite_integration.py`
Expected: No syntax errors

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_satellite_integration.py
git commit -m "test: add GEE integration test (opt-in with credentials)"
```

---

### Task 12: Update README with GEE Setup Instructions

**Files:**
- Modify: `README.md` (if exists) or create `backend/README.md`

- [ ] **Step 1: Add GEE setup section to README**

```markdown
# Google Earth Engine Integration

## Setup

1. Create a Google Cloud Project
2. Enable Earth Engine API
3. Create a service account with Earth Engine access
4. Download service account JSON key
5. Set `GEE_SERVICE_ACCOUNT_KEY_PATH` environment variable

## Usage

```bash
# Extract satellite features for a point
curl -X POST http://localhost:8000/api/v1/satellite/extract \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{
    "coordinates": {
      "type": "point",
      "point": [-5.0, 62.0],
      "buffer_km": 10
    },
    "date_range": {
      "start_date": "2023-01-01",
      "end_date": "2023-12-31"
    },
    "features": ["ndvi", "lst"]
  }'
```

## Features

- `ndvi`: Vegetation health index (-1 to 1)
- `lst`: Land surface temperature (Kelvin)
- `thermal_anomaly`: Fire detection count
- `forest_cover`: Tree canopy cover percentage
- `forest_loss`: Deforestation area (hectares)
- `precipitation: Mean rainfall (mm/day)

## Cache

Results are cached for 7 days to reduce GEE quota usage.
```

- [ ] **Step 2: Verify README renders correctly**

Run: View in markdown preview or check for syntax errors

- [ ] **Step 3: Commit**

```bash
git add backend/README.md
git commit -m "docs: add GEE integration setup instructions"
```

---

## Success Criteria

GEE Integration is complete when:
1. All 12 tasks are completed
2. All tests pass (unit + integration, if configured)
3. POST `/api/v1/satellite/extract` returns valid SatelliteFeatures
4. Cache hit/miss logic works correctly
5. Database migration applied successfully
6. README has complete setup instructions

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated effort:** 10–14 hours
