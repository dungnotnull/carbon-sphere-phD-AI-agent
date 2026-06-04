# CarbonSphere AI - Backend

FastAPI backend for the CarbonSphere AI platform. Provides project integrity scoring, satellite-enhanced MRV, price forecasting, and automated report generation using dual inference modes (GPU fine-tuned models and CPU fallback with BYOK LLMs).

## Features

- **Dual Inference Mode**
  - GPU Mode: Fine-tuned Prithvi models for project integrity scoring
  - BYOK Mode: Bring-your-own-key LLMs (Claude, GPT, Gemini, Grok) with classical ML
  - Auto-detection based on CUDA availability

- **Satellite-Enhanced MRV**
  - Google Earth Engine integration for NDVI, LST, and thermal anomaly detection
  - Smart caching with configurable TTL to minimize API costs
  - Support for arbitrary geometries and date ranges

- **RAG System**
  - Embedding-based retrieval using BAAI/bge-m3
  - Supabase vector storage with pgvector
  - Configurable top-k retrieval

- **Registry Data Collectors**
  - Verra, Gold Standard, ACR registry integration
  - Automated project data ingestion

- **Knowledge Brain** (v0.4)
  - Continuous research crawling (arXiv, Semantic Scholar, registries)
  - Reinforcement-style knowledge ranking with bandits
  - LLM gateway with budget controls and fallback chains

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Google Cloud project (for satellite features)

### Installation

1. **Clone and install dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Start services**
   ```bash
   docker-compose up -d
   ```

4. **Run the server**
   ```bash
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Configuration

### config.yaml

```yaml
inference_mode: auto  # auto | gpu | byok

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

gee:
  service_account_key_path: ${GEE_SERVICE_ACCOUNT_KEY_PATH:-./service-account.json}
  cache_ttl_days: 7
  max_retries: 5
  retry_max_wait_seconds: 60
```

## Google Earth Engine (GEE) Setup

Satellite features require Google Earth Engine service account credentials.

### 1. Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Earth Engine API for your project:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Earth Engine API"
   - Click "Enable"

### 2. Create a Service Account

1. Go to "IAM & Admin" > "Service Accounts"
2. Click "Create Service Account"
3. Give it a name (e.g., `carbon-satellite-service`)
4. Grant the following roles:
   - "Compute Viewer" (for basic GEE access)
5. Click "Done"

### 3. Register with Earth Engine

1. Go to [Google Earth Engine](https://earthengine.google.com/)
2. Navigate to "User Settings" > "Registration"
3. Register your Cloud project with Earth Engine
4. Wait for approval (usually instant for non-commercial use)

### 4. Create and Download Key

1. In Google Cloud Console, select your service account
2. Go to "Keys" tab
3. Click "Add Key" > "Create new key"
4. Select "JSON" format
5. Download and save as `service-account.json`
6. **IMPORTANT**: Never commit this file to git! Add to `.gitignore`

### 5. Configure Backend

Add to your `.env` file:

```bash
GEE_SERVICE_ACCOUNT_KEY_PATH=./service-account.json
```

Or update `config.yaml`:

```yaml
gee:
  service_account_key_path: ./service-account.json
```

### Usage Example

Extract satellite features for a carbon project:

```bash
curl -X POST http://localhost:8000/api/v1/satellite/extract \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": -3.5,
    "longitude": -63.0,
    "buffer_km": 5.0,
    "start_date": "2023-01-01",
    "end_date": "2023-12-31"
  }'
```

Response:

```json
{
  "features": {
    "ndvi_mean": 0.72,
    "lst_mean_kelvin": 299.5,
    "thermal_anomaly_count": 0
  },
  "metadata": {
    "geometry": {"type": "Point", "coordinates": [-63.0, -3.5]},
    "date_range": ["2023-01-01", "2023-12-31"],
    "extraction_date": "2024-01-15T10:30:00"
  }
}
```

## Satellite Features

The satellite module provides three key indicators:

| Feature | Description | Range | Use Case |
|---------|-------------|-------|----------|
| **NDVI** | Normalized Difference Vegetation Index | -1 to 1 | Vegetation health, biomass estimation |
| **LST** | Land Surface Temperature | 200-350K | Heat stress detection, microclimate monitoring |
| **Thermal Anomaly** | Fire/hotspot detection count | 0+ | Risk monitoring, deforestation alerts |

## Caching

Satellite features are cached in Supabase to minimize GEE API calls and costs:

- **Cache key**: Hash of geometry + date range
- **TTL**: Configurable (default: 7 days)
- **Storage**: `satellite_cache` table in Supabase

Cache behavior:
- First request: Fetch from GEE, store in cache
- Subsequent requests: Return from cache if not expired
- Expired cache: Refetch from GEE, update cache

## API Endpoints

### Satellite

- `POST /api/v1/satellite/extract` - Extract features for a location
- `GET /api/v1/satellite/health` - Check GEE service health

### Project Integrity

- `POST /api/v1/integrity/score` - Score project integrity
- `POST /api/v1/integrity/report` - Generate full project report

## Testing

Run unit tests:

```bash
pytest tests/ -v
```

Run integration tests (requires real credentials):

```bash
# Only run tests that skip when credentials missing
pytest tests/ -v -m integration
```

Run specific test:

```bash
pytest tests/test_satellite_integration.py::test_extract_ndvi_real -v
```

## Development

### Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI entrypoint
│   ├── api/                 # Route handlers
│   ├── agents/              # LangGraph agents
│   ├── satellite/           # GEE integration
│   ├── rag/                 # RAG system
│   ├── knowledge/           # Knowledge Brain
│   ├── schemas/             # Pydantic models
│   └── core/                # Config, auth
├── tests/
├── config.yaml
└── requirements.txt
```

### Adding New Features

1. Create Pydantic schema in `app/schemas/`
2. Add route handler in `app/api/`
3. Implement business logic in appropriate module
4. Add unit tests in `tests/`
5. Update this README

## Troubleshooting

### GEE Authentication Errors

**Error**: `GEE authentication failed`

**Solutions**:
- Verify service account file path is correct
- Check service account has Earth Engine API enabled
- Ensure Cloud project is registered with Earth Engine
- Check file permissions on service account JSON

### GEE Quota Errors

**Error**: `GEE quota exceeded`

**Solutions**:
- Reduce query frequency (cache TTL in config.yaml)
- Use smaller geometries or date ranges
- Contact Google for quota increase

### Import Errors

**Error**: `No module named 'ee'`

**Solution**:
```bash
pip install earthengine-api
```

## License

MIT License - see LICENSE file for details

## Contributing

Contributions welcome! Please see `CONTRIBUTE.md` for guidelines.
