# GEE Integration Design

**Date:** 2026-06-03
**Status:** Approved
**Phase:** Phase 1 Feature

---

## Overview

Google Earth Engine integration for satellite feature extraction. Provides async API to extract NDVI, LST, thermal anomaly, forest cover, forest loss, and precipitation data for given coordinates and date ranges. Results cached in Supabase for 7 days to reduce GEE quota usage.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    GEE Integration                          │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   FastAPI    │    │   GEE        │    │   Supabase   ││
│  │   Endpoint   │────│   Client     │────│   Cache      ││
│  │   /extract   │    │   (async)    │    │   Table      ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
│                             │                   │         │
│                             ▼                   ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   Feature    │    │   Retry      │    │   Hash       ││
│  │   Extractors │    │   Logic      │    │   Key        ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
└─────────────────────────────────────────────────────────────┘
```

**Flow:** Request → Check cache → If miss, call GEE → Store result → Return features

---

## Database Schema

### satellite_cache table

```sql
CREATE TABLE satellite_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    coordinates_hash VARCHAR(64) UNIQUE NOT NULL,
    coordinates JSONB NOT NULL,
    date_start TIMESTAMPTZ NOT NULL,
    date_end TIMESTAMPTZ NOT NULL,
    features JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days'
);

CREATE INDEX idx_satellite_cache_hash ON satellite_cache(coordinates_hash);
CREATE INDEX idx_satellite_cache_expires ON satellite_cache(expires_at);
```

**Cache key:** SHA-256 hash of `coordinates + date_start + date_end + sorted_features`

---

## API Endpoints

### Satellite Extraction

```
POST   /api/v1/satellite/extract
```

**Authentication:** `X-API-Key` header

**Request:**
```json
{
  "coordinates": {
    "type": "point",
    "point": [lat, lon],
    "buffer_km": 10
  },
  "date_range": {
    "start_date": "2023-01-01",
    "end_date": "2023-12-31"
  },
  "features": ["ndvi", "lst", "thermal_anomaly"]
}
```

**Response:**
```json
{
  "data": {
    "ndvi_mean": 0.65,
    "lst_mean": 295.4,
    "thermal_anomaly_count": 3,
    "forest_cover_pct": 78.2,
    "forest_loss_ha": 2.5,
    "precip_mean": 125.3,
    "extracted_at": "2026-06-03T12:00:00Z"
  },
  "meta": {
    "cached": false,
    "gee_calls": 6
  },
  "error": null
}
```

---

## GEE Datasets

| Feature | Dataset | Description | Metric |
|---------|---------|-------------|--------|
| NDVI | MODIS/061/MOD13A1 | Vegetation health | Mean (-1 to 1) |
| LST | MODIS/061/MOD11A1 | Land surface temperature | Mean (Kelvin) |
| Thermal anomaly | FIRMS/VIIRS/Global | Active fire detection | Count |
| Forest cover | Hansen/GFC-2023/v1_11 | Tree canopy cover | Mean (%) |
| Forest loss | Hansen/GFC-2023/v1_11 | Annual deforestation | Sum (ha) |
| Precipitation | UCSB-CHG/CHIRPS/DAILY | Rainfall | Mean (mm/day) |

---

## Component Design

### gee_client.py

```python
import ee
from tenacity import retry, stop_after_attempt, wait_exponential

class GEEClient:
    def __init__(self, service_account_key_path: str):
        self.credentials = ee.ServiceAccountCredentials(
            email=None,
            key_file=service_account_key_path
        )
        ee.InitializeAsync(self.credentials)

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=60)
    )
    async def extract_features(
        self,
        geometry: ee.Geometry,
        date_range: tuple[str, str],
        features: list[str]
    ) -> SatelliteFeatures:
        # Extract each feature in parallel
        results = await asyncio.gather(*[
            self._extract_feature(f, geometry, date_range)
            for f in features
        ])
        return SatelliteFeatures(**dict(zip(features, results)))
```

### features.py

```python
async def extract_ndvi(geometry: ee.Geometry, dates: tuple[str, str]) -> float:
    collection = ee.ImageCollection('MODIS/061/MOD13A1') \
        .filterDate(dates[0], dates[1]) \
        .filterBounds(geometry)
    ndvi = collection.select('NDVI').mean().reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geometry,
        scale=500
    ).getInfo()
    return ndvi.get('NDVI')

async def extract_lst(geometry: ee.Geometry, dates: tuple[str, str]) -> float:
    collection = ee.ImageCollection('MODIS/061/MOD11A1') \
        .filterDate(dates[0], dates[1]) \
        .filterBounds(geometry)
    lst = collection.select('LST_Day').mean().reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geometry,
        scale=1000
    ).getInfo()
    return lst.get('LST_Day')

async def extract_thermal_anomaly(geometry: ee.Geometry, dates: tuple[str, str]) -> int:
    collection = ee.ImageCollection('FIRMS/VIIRS/Global') \
        .filterDate(dates[0], dates[1]) \
        .filterBounds(geometry)
    count = collection.filter(ee.Filter.eq('confidence', 'h')).count() \
        .reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geometry,
            scale=375
        ).getInfo()
    return count.get('confidence')

async def extract_forest_cover(geometry: ee.Geometry) -> float:
    image = ee.Image('Hansen/GFC-2023/v1_11').select('treecover2000')
    cover = image.reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geometry,
        scale=30
    ).getInfo()
    return cover.get('treecover2000')

async def extract_forest_loss(geometry: ee.Geometry, dates: tuple[str, str]) -> float:
    image = ee.Image('Hansen/GFC-2023/v1_11').select('lossyear')
    loss = image.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=geometry,
        scale=30
    ).getInfo()
    return loss.get('lossyear') * 0.09  # Convert pixels to ha

async def extract_precipitation(geometry: ee.Geometry, dates: tuple[str, str]) -> float:
    collection = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
        .filterDate(dates[0], dates[1]) \
        .filterBounds(geometry)
    precip = collection.select('precipitation').mean().reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geometry,
        scale=5566
    ).getInfo()
    return precip.get('precipitation')
```

### cache.py

```python
import hashlib
import json
from datetime import datetime, timedelta

def make_cache_key(
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: list[str]
) -> str:
    payload = json.dumps({
        'coordinates': coordinates,
        'start': date_start,
        'end': date_end,
        'features': sorted(features)
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()

async def get_cached(key: str) -> SatelliteFeatures | None:
    row = await supabase.table('satellite_cache') \
        .select('*') \
        .eq('coordinates_hash', key) \
        .gt('expires_at', datetime.now().isoformat()) \
        .execute()
    if row.data:
        return SatelliteFeatures(**row.data[0]['features'])
    return None

async def store_cached(
    key: str,
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: SatelliteFeatures
):
    await supabase.table('satellite_cache').insert({
        'coordinates_hash': key,
        'coordinates': coordinates,
        'date_start': date_start,
        'date_end': date_end,
        'features': features.model_dump(),
        'expires_at': (datetime.now() + timedelta(days=7)).isoformat()
    }).execute()
```

---

## Pydantic Schemas

```python
from pydantic import BaseModel
from typing import Literal, Optional
from datetime import datetime

class Coordinates(BaseModel):
    type: Literal["polygon", "point"]
    polygon: Optional[list[list[float]]] = None
    point: Optional[tuple[float, float]] = None
    buffer_km: Optional[float] = 10

class DateRange(BaseModel):
    start_date: str
    end_date: str

class SatelliteExtractRequest(BaseModel):
    coordinates: Coordinates
    date_range: DateRange
    features: list[Literal["ndvi", "lst", "thermal_anomaly",
                          "forest_cover", "forest_loss", "precipitation"]]

class SatelliteFeatures(BaseModel):
    ndvi_mean: Optional[float] = None
    lst_mean: Optional[float] = None
    thermal_anomaly_count: Optional[int] = None
    forest_cover_pct: Optional[float] = None
    forest_loss_ha: Optional[float] = None
    precip_mean: Optional[float] = None
    extracted_at: str

class SatelliteExtractResponse(BaseModel):
    data: SatelliteFeatures
    meta: dict
    error: Optional[str] = None
```

---

## Error Handling

### Error Types

```python
class GEEQuotaExceeded(HTTPException):
    status_code = 429
    detail = "GEE quota exceeded. Please retry later."

class GEEAuthenticationError(HTTPException):
    status_code = 401
    detail = "GEE authentication failed. Check service account key."

class GEEInvalidGeometry(HTTPException):
    status_code = 400
    detail = "Invalid coordinates or buffer size."

class GEETimeout(HTTPException):
    status_code = 504
    detail = "GEE computation timed out."
```

### Retry Strategy

- **Quota errors (429):** Exponential backoff up to 60s
- **Transient errors:** 1s → 2s → 4s → 8s
- **Max attempts:** 5
- **After max:** Raise appropriate HTTPException

---

## Environment Variables

```bash
# Required for GEE authentication
GEE_SERVICE_ACCOUNT_KEY_PATH=./service-account.json
```

---

## Testing Strategy

### Unit Tests

- Mock `ee` module, test feature extraction logic
- Verify cache key consistency
- Test retry logic with simulated failures

### Integration Tests

- Use small test geometry (1km x 1km)
- Call real GEE API with valid service account
- Verify returned feature values are reasonable
- Test cache hit/miss flow

### Test Configuration

```python
# tests/conftest.py
@pytest.fixture
def mock_ee():
    with patch('ee.InitializeAsync'):
        with patch('ee.ServiceAccountCredentials'):
            yield
```

---

## Dependencies

```txt
# backend/requirements.txt additions
earthengine-api>=1.0.0
tenacity>=8.2.0
```

---

## Files to Create

```
backend/
├── app/
│   ├── satellite/
│   │   ├── __init__.py
│   │   ├── gee_client.py
│   │   ├── features.py
│   │   └── cache.py
│   ├── schemas/
│   │   └── satellite.py
│   └── api/
│       └── v1/
│           └── satellite.py
├── tests/
│   ├── test_gee_client.py
│   ├── test_features.py
│   └── test_satellite_cache.py
└── supabase/
    └── migrations/
        └── 002_satellite_cache.sql
```

---

## Success Criteria

GEE Integration is complete when:
- POST `/api/v1/satellite/extract` returns valid SatelliteFeatures for real coordinates
- Cache hit returns same data without GEE call
- All 6 features extract successfully
- Quota errors return 429 with clear message
- Cache expires after 7 days
- All tests pass

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated effort:** 10–14 hours
