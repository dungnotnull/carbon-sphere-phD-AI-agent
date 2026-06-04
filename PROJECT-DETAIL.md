# PROJECT-DETAIL.md

Technical specification for CarbonSphere AI. This document is the authoritative reference for implementation decisions. Read relevant sections before implementing any feature.

---

## Table of Contents

1. [Data Sources & Collection](#1-data-sources--collection)
2. [Satellite Pipeline (GEE)](#2-satellite-pipeline-gee)
3. [RAG System](#3-rag-system)
4. [Phase 2 — Dual Inference Mode](#4-phase-2--dual-inference-mode)
5. [LangGraph Agent Architecture](#5-langgraph-agent-architecture)
6. [Output Schemas](#6-output-schemas)
7. [API Design](#7-api-design)
8. [Database Schema](#8-database-schema)
9. [Frontend Specifications](#9-frontend-specifications)
10. [Config System](#10-config-system)
11. [Knowledge Brain Architecture](#11-knowledge-brain-architecture) *(NEW in v0.4)*
12. [External LLM API Integration](#12-external-llm-api-integration) *(NEW in v0.4)*
13. [ML/DL Model Registry](#13-mldl-model-registry) *(NEW in v0.4)*

---

## 1. Data Sources & Collection

### Carbon Credit Registries

| Registry | URL | Data Available | Access Method |
|---|---|---|---|
| Verra (VCS) | registry.verra.org | Project list, credits issued/retired, documents | Public HTML scrape + CSV export |
| Gold Standard | registry.goldstandard.org | Project list, SDG ratings, documents | Public API (partial) + scrape |
| ACR | acr2.apx.com | Project list, credits, verifications | HTML scrape |
| CAR | americancarbonregistry.org | Project list, credits | HTML scrape |
| ART TREES | art.apx.com | REDD+ projects | HTML scrape |

### Collector Design

Each registry has a dedicated collector class inheriting from `BaseCollector`:

```python
class BaseCollector(ABC):
    async def fetch_projects(self) -> list[ProjectRaw]
    async def fetch_credits(self, project_id: str) -> list[CreditRecord]
    async def fetch_documents(self, project_id: str) -> list[DocumentRef]
```

Collectors run on a schedule via APScheduler (daily for credit data, weekly for project metadata). Raw data stored in Supabase `raw_registry_data` table before transformation.

### News & Market Data

- Carbon price data: Xpansiv CBL public feeds, Ember Carbon Price Tracker
- News: NewsAPI filtered on carbon/climate keywords, RSS feeds from ICVCM, CORSIA, EU ETS
- Academic: Semantic Scholar API for methodology papers

---

## 2. Satellite Pipeline (GEE)

All GEE calls are async, wrapped in `backend/app/satellite/gee_client.py`.

### Features Extracted

| Feature | GEE Dataset | Description |
|---|---|---|
| NDVI | MODIS/061/MOD13A1 | Vegetation health index (–1 to 1) |
| LST | MODIS/061/MOD11A1 | Land surface temperature (Kelvin) |
| Thermal anomaly | FIRMS/VIIRS/Global | Active fire / thermal hotspot detection |
| Forest cover | Hansen/GFC-2023/v1_11 | Tree canopy cover % |
| Forest loss | Hansen/GFC-2023/v1_11 | Annual deforestation (2001–2023) |
| Precipitation | UCSB-CHG/CHIRPS/DAILY | Rainfall mm/day |

### Extraction Workflow

```
Input: project_coordinates (GeoJSON polygon or lat/lon + buffer_km)
       date_range (start_date, end_date)
       features (list of feature names)

Steps:
1. Authenticate GEE with service account key
2. Create ee.Geometry from coordinates
3. For each feature: load dataset, filter by date, reduce to region (mean/sum/mode)
4. Export as numeric dict (for Mode B) or as array (for Mode A Prithvi input)

Output: SatelliteFeatures
  ndvi_mean: float
  ndvi_trend: float          # slope of NDVI time series
  lst_mean: float
  thermal_anomaly_count: int # fire detections in period
  forest_cover_pct: float
  forest_loss_ha: float
  precip_mean: float
```

### Baseline Comparison

For integrity assessment, satellite features are compared against:
1. **Historical baseline**: same polygon, 5–10 years prior to project start
2. **Reference region**: similar ecosystem type, no carbon project, same geography

Deviation scores computed as z-scores relative to reference distribution.

---

## 3. RAG System

### Architecture

```
Documents (PDF, web, registry data)
    ↓ chunking (512 tokens, 50 token overlap)
    ↓ embedding (bge-m3 multilingual)
    ↓ pgvector storage (Supabase)

Query
    ↓ embed query
    ↓ cosine similarity search (top-k=8)
    ↓ re-rank (cross-encoder if available)
    ↓ context assembly
    ↓ LLM generation
```

### Embedding Model

Primary: `BAAI/bge-m3` — multilingual, supports English, Vietnamese, and project documents in other languages.

Fallback (if bge-m3 too slow on CPU): `intfloat/e5-mistral-7b-instruct` via API, or OpenAI `text-embedding-3-small`.

### Document Types Indexed

- Carbon project PDFs (PDD, VVB reports, monitoring reports)
- Methodology documents (VM0007, VM0015, etc.)
- Registry project pages (scraped text)
- ICVCM Core Carbon Principles (CCPs)
- News articles (last 90 days)

### Retrieval for Scoring

When scoring a project, RAG retrieves:
1. Similar projects (by methodology, region, project type) — for baseline comparison
2. Relevant methodology clauses — for additionality and permanence checks
3. Recent news about the project or developer — for reputational flags

---

## 4. Phase 2 — Dual Inference Mode

### Mode Resolver

`backend/app/models/resolver.py` is the single entry point for all model inference.

```python
from app.core.config import settings
from app.models.base import BaseIntegrityScorer, BaseForecaster

def get_integrity_scorer() -> BaseIntegrityScorer:
    mode = _resolve_mode()
    if mode == "gpu":
        from app.models.mode_a.integrity import GPUIntegrityScorer
        return GPUIntegrityScorer()
    else:
        from app.models.mode_b.integrity import BYOKIntegrityScorer
        return BYOKIntegrityScorer()

def _resolve_mode() -> str:
    m = settings.inference_mode
    if m in ("gpu", "byok"):
        return m
    import torch
    return "gpu" if torch.cuda.is_available() else "byok"
```

### Mode A — GPU Fine-tuned Models

**Integrity Scorer:**

Architecture: Prithvi-100M (satellite encoder) + EnvironmentalBERT (text encoder) → fusion layer → regression head (0–100 score) + classification heads (additionality flag, permanence risk, greenwashing flag).

Training data:
- Labeled project dataset: ~2,000 projects with quality ratings from CCQI, BeZero Carbon, Sylvera (where publicly available)
- Satellite time series: GEE-extracted features for each project polygon
- Text: PDD documents chunked and embedded

Fine-tuning approach: LoRA rank=16 on both encoders, full training on fusion + heads. Estimated VRAM: 10–14GB for training, 6–8GB for inference.

Checkpoint naming: `integrity_model_v{major}.{minor}` stored in `./checkpoints/` and mirrored to Hugging Face Hub.

**Forecasting Model:**

Architecture: MOMENT-1-large fine-tuned on carbon price time series (Xpansiv CBL historical data, EU ETS spot prices, CORSIA offsetting demand signals).

Output: price forecast for 7d / 30d / 90d horizon with confidence intervals.

### Mode B — BYOK Fallback

**Feature Engineering Pipeline** (`backend/app/features/`):

```
Input: ProjectRaw + SatelliteFeatures + RAG context

Domain features (numeric):
  - vintage_year, methodology_id (encoded), project_type_id (encoded)
  - registry_id, country_id, region_id
  - credits_issued_total, credits_retired_pct
  - verification_body_id, number_of_verifications
  - developer_track_record (projects_count, avg_quality_score)

Satellite features (numeric, from GEE — available in both modes):
  - ndvi_mean, ndvi_trend, ndvi_vs_baseline_zscore
  - lst_mean, thermal_anomaly_count
  - forest_cover_pct, forest_loss_ha, forest_loss_vs_baseline
  - precip_mean

RAG features (numeric):
  - methodology_compliance_score (0–1, from LLM grading)
  - similar_project_avg_score (from k-NN on embedding space)
  - news_sentiment_score (–1 to 1)

Output: feature vector (dtype float32, ~45 features)
```

**LightGBM Integrity Scorer:**

Model: LightGBM regressor trained to predict integrity score (0–100). Secondary classifiers for flag outputs (additionality, greenwashing, permanence risk).

Training: public labeled data from CCQI and BeZero Carbon public ratings. Model serialized to `./checkpoints/lgbm_integrity_v{version}.pkl`.

SHAP values computed for every prediction and included in the rationale payload.

**LLM BYOK Reasoning Layer:**

After LightGBM produces a numeric score, an LLM prompt generates:
- Narrative rationale (citing SHAP top features)
- Flag explanations
- Recommendations for improvement
- Structured report section

LLM called via LiteLLM using the provider/model from `settings.byok`.

### Unified Output Schema

Both modes produce the same `IntegrityResult`:

```python
class IntegrityResult(BaseModel):
    project_id: str
    score: float                      # 0–100
    confidence: float                 # 0–1
    inference_mode: Literal["gpu", "byok"]
    flags: IntegrityFlags
    rationale: str                    # narrative explanation
    satellite_summary: SatelliteSummary
    feature_importances: dict[str, float] | None  # SHAP (Mode B) or attention (Mode A)
    generated_at: datetime
    model_version: str

class IntegrityFlags(BaseModel):
    additionality_concern: bool
    permanence_risk: bool
    greenwashing_risk: bool
    data_quality_low: bool
```

### UI — Mode Selection

Settings page includes an Inference Mode section:

```
Inference Mode
  [ ] Auto (recommended)   Detects GPU automatically
  [ ] GPU mode             Requires CUDA-capable GPU (≥8GB VRAM)
  [ ] BYOK fallback        CPU only, uses LLM API for reasoning

Current: [GPU mode active ✓]   or   [BYOK fallback active ✓]
```

Active mode badge appears in the app header and on every result card (small pill: "GPU" or "BYOK").

On change: `PATCH /api/v1/settings/inference-mode` → writes `config.yaml` → server reloads resolver → badge updates via SWR revalidation.

---

## 5. LangGraph Agent Architecture

### Agent Graph (Phase 3)

```
User query
    ↓
Orchestrator Agent
    ├── Integrity Agent       (calls integrity scorer, formats findings)
    ├── Satellite MRV Agent   (calls GEE, computes deviation scores)
    ├── Market Agent          (price forecast, portfolio signals)
    ├── Regulatory Agent      (jurisdiction lookup, compliance check)
    └── Report Agent          (assembles final report, calls LLM for prose)
```

### State Schema

```python
class CarbonSphereState(TypedDict):
    user_query: str
    project_id: str | None
    project_data: ProjectRaw | None
    satellite_features: SatelliteFeatures | None
    integrity_result: IntegrityResult | None
    forecast_result: ForecastResult | None
    regulatory_context: list[str]
    rag_context: list[str]
    report_draft: str | None
    active_agents: list[str]
    errors: list[str]
```

### Agent Design Principles

- Each agent node receives the full state and returns a partial state update
- Agents do not call each other — the orchestrator decides routing
- Every agent has a timeout (default 30s) and an error handler that sets `errors` in state
- LLM calls inside agents use structured output (Pydantic) via LiteLLM's `response_format` parameter

---

## 6. Output Schemas

All schemas in `backend/app/schemas/`. Key types:

```python
# Shared across all output types
class SourceAttribution(BaseModel):
    source_type: Literal["registry", "satellite", "rag", "llm", "classical_ml"]
    source_name: str
    retrieved_at: datetime

# Core output types
class IntegrityResult(BaseModel): ...      # see Phase 2 section above
class ForecastResult(BaseModel): ...
class MRVResult(BaseModel): ...
class ProjectReport(BaseModel):
    project_id: str
    generated_at: datetime
    inference_mode: Literal["gpu", "byok"]
    integrity: IntegrityResult
    satellite: SatelliteSummary
    forecast: ForecastResult | None
    regulatory: RegulatoryContext | None
    narrative: str                         # LLM-generated full report
    sources: list[SourceAttribution]
```

---

## 7. API Design

Base path: `/api/v1/`

### Auth
```
POST   /auth/register
POST   /auth/login
POST   /auth/refresh
DELETE /auth/logout
```

### Projects
```
GET    /projects                    # list, filter by registry/type/score
POST   /projects/scan               # upload PDF + coordinates → IntegrityResult
GET    /projects/{id}               # full project detail
GET    /projects/{id}/report        # full ProjectReport
GET    /projects/{id}/satellite     # SatelliteSummary
```

### Settings
```
GET    /settings
PATCH  /settings/inference-mode     # body: { mode: "auto"|"gpu"|"byok" }
PATCH  /settings/byok               # update LLM provider/model/key
```

### Market
```
GET    /market/prices               # current carbon credit prices
GET    /market/forecast             # ForecastResult for VCM/compliance
```

### All responses follow:
```json
{
  "data": { ... },
  "meta": {
    "inference_mode": "gpu",
    "model_version": "integrity_model_v1.2",
    "generated_at": "2026-05-29T10:00:00Z"
  },
  "error": null
}
```

---

## 8. Database Schema

### Core Tables (Supabase / PostgreSQL)

```sql
users (id, email, created_at, settings jsonb)

api_keys (id, user_id, provider, key_encrypted, model, created_at)

projects (
  id, registry_id, registry_project_id,
  name, developer, country, region,
  methodology_id, project_type,
  coordinates geography(POLYGON),
  vintage_start, vintage_end,
  credits_issued, credits_retired,
  status, created_at, updated_at
)

integrity_results (
  id, project_id, user_id,
  score, confidence, inference_mode,
  flags jsonb, rationale text,
  satellite_summary jsonb,
  feature_importances jsonb,
  model_version, generated_at
)

embeddings (
  id, document_id, document_type,
  chunk_index, chunk_text,
  embedding vector(1024),       -- bge-m3 dimension
  metadata jsonb,
  created_at
)

satellite_cache (
  id, project_id,
  features jsonb,
  date_range_start, date_range_end,
  extracted_at
)

market_prices (
  id, market_type, price_usd,
  volume, source, recorded_at
)
```

### Indexes
```sql
CREATE INDEX ON embeddings USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX ON projects USING GIST (coordinates);
CREATE INDEX ON integrity_results (project_id, generated_at DESC);
```

---

## 9. Frontend Specifications

### Pages

```
/                     Landing page + quick scan CTA
/dashboard            Overview: recent scans, market pulse, alerts
/projects             Searchable project list with score badges
/projects/[id]        Project detail: score, satellite map, report
/scan                 Upload PDF + draw polygon on map → trigger scan
/market               Price charts, forecasts
/settings             API keys, inference mode, notification prefs
```

### Key Components

**InferenceBadge** — shown in header and on every result card:
```tsx
<InferenceBadge mode="gpu" />   // renders "GPU" pill in teal
<InferenceBadge mode="byok" />  // renders "BYOK" pill in purple
```

**SatelliteMap** — Leaflet map showing project polygon with NDVI overlay and thermal anomaly markers. Available on project detail page.

**IntegrityScoreCard** — circular score dial (0–100) with flag indicators and SHAP/attention feature importance bar chart below.

**InferenceModeToggle** — in Settings, renders the mode selector described in the Phase 2 section. Calls `PATCH /api/v1/settings/inference-mode` and triggers SWR revalidation of the header badge.

### State Management

- Server state: SWR for all API data
- UI state: Zustand for global app state (active project, scan progress, mode)
- No Redux

---

## 10. Config System

### config.yaml (full schema)

```yaml
inference_mode: auto           # auto | gpu | byok

byok:
  provider: anthropic          # openai | anthropic | google | xai
  model: claude-sonnet-4-6
  temperature: 0.2
  max_tokens: 4096

gpu:
  checkpoint_path: ./checkpoints/integrity_model_v1
  device: cuda                 # cuda | mps | cpu
  batch_size: 8

rag:
  embedding_model: BAAI/bge-m3
  top_k: 8
  rerank: false                # enable cross-encoder reranking

satellite:
  gee_key_path: ./secrets/gee-key.json
  cache_ttl_hours: 24
  default_buffer_km: 5

collectors:
  schedule_cron: "0 2 * * *"  # 2am daily
  registries:
    - verra
    - gold_standard
    - acr
    - car

database:
  supabase_url: ${SUPABASE_URL}
  supabase_key: ${SUPABASE_SERVICE_ROLE_KEY}

server:
  host: 0.0.0.0
  port: 8000
  log_level: INFO
```

### Priority Order

Config values are resolved in this order (highest priority first):
1. Environment variables (e.g. `INFERENCE_MODE=gpu`)
2. `config.yaml`
3. Hardcoded defaults in `app/core/config.py`

The `settings` object (Pydantic `BaseSettings`) handles merging automatically.

---

## 11. Knowledge Brain Architecture

> Full specification: `SECOND-KNOWLEDGE-BRAIN.md`. This section provides the integration-level technical details.

### Knowledge Ingestion Pipeline

All crawlers inherit from `BaseKnowledgeCrawler` and run on APScheduler:

```python
class BaseKnowledgeCrawler(ABC):
    source_name: str
    source_type: Literal["research", "methodology", "market", "regulatory", "technical"]
    crawl_schedule: str  # cron expression

    @abstractmethod
    async def crawl(self, since: datetime | None = None) -> list[RawKnowledgeItem]: ...

    @abstractmethod
    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge: ...

    async def validate(self, parsed: ParsedKnowledge) -> bool:
        return (
            len(parsed.content) >= 100 and
            parsed.source_reliability >= 0.5 and
            not await self._is_duplicate(parsed)
        )
```

**Crawlers implemented:**

| Crawler | Source | Schedule | Content |
|---|---|---|---|
| `ArxivCrawler` | arXiv API | Weekly (Mon 3am) | ML/AI carbon research papers |
| `SemanticScholarCrawler` | Semantic Scholar API | Weekly (Thu 3am) | Cited research papers |
| `EuropePMCCrawler` | Europe PMC API | Weekly (Mon 4am) | Climate/biomedical papers |
| `RegistryCrawler` | Verra/GS/ICVCM | Daily (2am check) | Methodology updates |
| `MarketCrawler` | Carbon Pulse RSS | Daily (6am) | Market intelligence |
| `HuggingFaceCrawler` | HF API | Weekly (Wed 3am) | Model cards, research blogs |

### Knowledge Processing Pipeline

```
Raw Content
    ↓ Parse (extract text, metadata, authors, DOI)
    ↓ Validate (min length, source reliability, not duplicate)
    ↓ Chunk (512 tokens, 50 token overlap — same as RAG)
    ↓ Embed (BAAI/bge-m3 → 1024-dim vector)
    ↓ Classify (climatebert → category assignment)
    ↓ Dedup (cosine similarity ≥ 0.92 → skip)
    ↓ Quality Predict (LightGBM → initial quality score)
    ↓ Store (knowledge_entries table + pgvector index)
```

### Reinforcement-Style Knowledge Ranking

Each knowledge entry maintains a quality score updated via Multi-Armed Bandit:

**UCB1 Ranking:**
```python
def ucb_score(entry: KnowledgeEntry, total_retrievals: int) -> float:
    if entry.times_retrieved == 0:
        return float('inf')  # explore unseen entries
    exploitation = entry.times_useful / entry.times_retrieved
    exploration = math.sqrt(2 * math.log(total_retrievals) / entry.times_retrieved)
    freshness_bonus = freshness_decay(entry.created_at, half_life_days=180)
    return exploitation + exploration + (0.1 * freshness_bonus)
```

**Reward Signals:**

| Signal | Weight | Source |
|---|---|---|
| User feedback (👍/👎) | 0.35 | Direct user rating |
| Prediction accuracy | 0.25 | Cross-validation with ground truth |
| Retrieval hit rate | 0.20 | Usage in successful retrievals |
| Citation freshness | 0.10 | Source publication date |
| Cross-reference consistency | 0.10 | Corroboration by other entries |

### Knowledge Retrieval API

```
GET    /api/v1/knowledge/search         # semantic search with filters
GET    /api/v1/knowledge/health          # health dashboard metrics
GET    /api/v1/knowledge/entry/{id}      # single entry detail
POST   /api/v1/knowledge/feedback        # submit user feedback
GET    /api/v1/knowledge/sources         # list configured sources
POST   /api/v1/knowledge/crawl/trigger   # manually trigger crawl cycle
```

### Integration with RAG System

Knowledge Brain entries are merged into the existing RAG retrieval pipeline:

```python
async def retrieve_context(
    query: str,
    include_knowledge_brain: bool = True,
    top_k: int = 8,
) -> list[RetrievedChunk]:
    # 1. Standard RAG retrieval (project docs, methodology, news)
    rag_results = await rag_searcher.search(query, top_k=top_k)

    # 2. Knowledge Brain retrieval (research papers, market intelligence)
    if include_knowledge_brain:
        kb_results = await knowledge_searcher.search(
            query, top_k=top_k // 2,
            min_quality_score=0.4,
        )
        # Merge and re-rank combined results
        combined = rag_results + kb_results
        return await reranker.rerank(query, combined, top_k=top_k)

    return rag_results
```

---

## 12. External LLM API Integration

### LiteLLM Gateway Architecture

All external LLM calls route through `backend/app/knowledge/llm_gateway/gateway.py`:

```python
from litellm import acompletion
from app.core.config import settings

class LLMGateway:
    """Centralized gateway for all external LLM calls."""

    async def complete(
        self,
        messages: list[dict],
        task: str = "general",
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: type[BaseModel] | None = None,
    ) -> str:
        await self._check_budget(task)
        model = model or settings.llm_gateway.default_model
        provider = self._resolve_provider(model)

        try:
            response = await acompletion(
                model=f"{provider}/{model}",
                messages=messages,
                temperature=temperature or settings.llm_gateway.providers[provider].temperature,
                max_tokens=max_tokens or settings.llm_gateway.providers[provider].max_tokens,
                response_format=response_format,
            )
            await self._log_usage(response, task)
            return response.choices[0].message.content
        except Exception as e:
            return await self._fallback(messages, task, e)
```

### Provider Configuration

```yaml
# config.yaml — llm_gateway section
llm_gateway:
  default_provider: anthropic
  default_model: claude-sonnet-4-6

  providers:
    anthropic:
      models: [claude-sonnet-4-6, claude-opus-4]
      api_key_env: ANTHROPIC_API_KEY
      max_tokens: 4096
      temperature: 0.2
    openai:
      models: [gpt-4o, gpt-4o-mini]
      api_key_env: OPENAI_API_KEY
      max_tokens: 4096
      temperature: 0.2
    google:
      models: [gemini-2.5-pro, gemini-2.5-flash]
      api_key_env: GOOGLE_API_KEY
      max_tokens: 4096
      temperature: 0.2
    xai:
      models: [grok-3]
      api_key_env: XAI_API_KEY
      max_tokens: 4096
      temperature: 0.2

  fallback_chain:
    - anthropic/claude-sonnet-4-6
    - openai/gpt-4o
    - google/gemini-2.5-flash

  budget:
    monthly_limit_usd: 50.0
    warning_threshold_pct: 80
    per_request_max_tokens: 8192
    knowledge_brain_budget_pct: 30

  logging:
    provider: langfuse
    log_prompts: true
    log_responses: true
    log_costs: true
```

### Budget Controls

```python
async def _check_budget(self, task: str):
    usage = await self._get_monthly_usage()
    limit = settings.llm_gateway.budget.monthly_limit_usd

    if usage >= limit:
        raise BudgetExceededError(f"Monthly LLM budget exceeded: ${usage:.2f} / ${limit:.2f}")

    if task == "knowledge_brain":
        kb_limit = limit * (settings.llm_gateway.budget.knowledge_brain_budget_pct / 100)
        kb_usage = await self._get_kb_usage()
        if kb_usage >= kb_limit:
            raise BudgetExceededError(f"KB budget exceeded: ${kb_usage:.2f} / ${kb_limit:.2f}")
```

### Usage Tracking Table

```sql
CREATE TABLE llm_usage_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    task TEXT NOT NULL,           -- "knowledge_brain", "agent", "report"
    prompt_tokens INT,
    completion_tokens INT,
    total_tokens INT,
    cost_usd FLOAT,
    latency_ms INT,
    is_fallback BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### LLM Tasks by Component

| Component | Task | Model Preference | Fallback |
|---|---|---|---|
| Knowledge Brain | Paper summarization | Claude Sonnet 4 | BART-large-CNN |
| Knowledge Brain | Cross-reference analysis | GPT-4o | Skip |
| Knowledge Brain | Quality assessment | Claude Sonnet 4 | LightGBM predictor |
| Integrity Agent | Scoring rationale | User-configured | Template |
| Report Agent | Narrative generation | User-configured | Template |
| Market Agent | Insight generation | User-configured | Rule-based |

---

## 13. ML/DL Model Registry

### HuggingFace Model Catalog

All models are sourced from HuggingFace. Custom training is the **last resort**.

| Purpose | Model ID | Size | Component | Mode |
|---|---|---|---|---|
| Satellite encoding | `ibm-nasa-geospatial/Prithvi-100M` | 100M | Integrity Scorer | A only |
| Text encoding (ESG) | `climatebert/distilroberta-base-climate-detector` | 82M | Integrity Scorer | Both |
| ESG sentiment | `yiyanghkust/finbert-esg` | 110M | Market Agent | Both |
| Time-series forecast | `AutonLab/MOMENT-1-large` | 385M | Forecaster | A only |
| Knowledge embedding | `BAAI/bge-m3` | 568M | RAG + KB | Both |
| Knowledge reranking | `BAAI/bge-reranker-v2-m3` | 568M | RAG + KB | Both |
| NER (entities) | `urchade/gliner_multi-v2.1` | 209M | Knowledge Brain | Both |
| Summarization | `facebook/bart-large-cnn` | 400M | Knowledge Brain | Both |
| Zero-shot classify | `facebook/bart-large-mnli` | 407M | Knowledge Brain | Both |
| Fast dedup | `sentence-transformers/all-MiniLM-L6-v2` | 22M | Knowledge Brain | Both |

### Model Selection Criteria

Before adding any new model, evaluate:

```
1. Does a HuggingFace model already solve this? → Use it
2. Can a classical ML model (LightGBM/XGBoost) solve this with engineered features? → Use it
3. Can an existing model be fine-tuned with LoRA (< 1000 labeled examples)? → Fine-tune it
4. Only if none of the above → Train from scratch (requires justification + >1000 labels)
```

### Training & Fine-tuning Pipeline

```
backend/app/models/
├── training/
│   ├── trainer.py           # Unified training loop (HF Trainer + LoRA)
│   ├── data_prep.py         # Dataset preparation and validation splits
│   ├── evaluation.py        # Metrics computation and model comparison
│   ├── export.py            # Checkpoint export to HF Hub
│   └── ab_test.py           # A/B testing framework for model comparison
├── checkpoints/             # Local model checkpoints
└── registry.py              # Model version registry and metadata
```

### Model Versioning

```python
class ModelVersion(BaseModel):
    model_id: str              # e.g., "integrity_scorer"
    version: str               # e.g., "v1.3"
    model_type: Literal["hf_finetuned", "lgbm", "xgboost", "custom"]
    hf_model_id: str | None    # HuggingFace model ID if applicable
    checkpoint_path: str
    metrics: dict[str, float]  # validation metrics at training time
    training_data_hash: str    # reproducibility
    created_at: datetime
    is_active: bool            # currently deployed version
    ab_test_id: str | None     # if part of an A/B test
```

### A/B Testing Framework

When deploying a new model version, the system supports A/B testing:

```python
class ABTest(BaseModel):
    test_id: str
    model_a: ModelVersion      # incumbent
    model_b: ModelVersion      # challenger
    traffic_split: float       # 0.0–1.0, fraction going to model_b
    start_date: datetime
    end_date: datetime | None
    metrics_to_compare: list[str]  # e.g., ["mae", "user_satisfaction"]
    status: Literal["running", "completed", "cancelled"]
    winner: Literal["a", "b"] | None
```

The resolver routes requests to A or B based on the traffic split, and collects metrics for both. After the test period, the winning model is promoted to active.

### Classical ML Models

| Model | Purpose | Features | Training Data |
|---|---|---|---|
| LightGBM Integrity | Project integrity score (0–100) | 45 domain + satellite + RAG features | CCQI/BeZero public ratings |
| XGBoost Integrity | Ensemble member for integrity | Same as LightGBM | Same |
| LightGBM Knowledge Quality | Predict knowledge entry quality | 10 metadata features | Historical feedback data |
| UCB1 Bandit | Knowledge ranking | Retrieval success/failure counts | Online learning (no batch training) |
| Thompson Sampling Bandit | Knowledge ranking (alternative) | Beta distribution params | Online learning |
