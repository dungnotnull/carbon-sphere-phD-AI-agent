# CLAUDE.md

This file provides guidance to Claude (and other AI coding agents) working on the CarbonSphere AI codebase. Read this file in full before writing any code, creating any file, or making architectural decisions.

> **v0.4 Update:** This file now covers the Knowledge Brain system (`SECOND-KNOWLEDGE-BRAIN.md`), external LLM API integration, and the continuous learning architecture. Read all four specification files (`PROJECT-PROPOSAL.md`, `PROJECT-DETAIL.md`, `SECOND-KNOWLEDGE-BRAIN.md`, and this file) for full context.

---

## Project Overview

CarbonSphere AI is an open-source Multi-Agent AI platform for the global carbon credit market. It combines fine-tuned domain models (GPU mode) and classical ML + LLM BYOK (CPU fallback mode) to deliver project integrity scoring, satellite-enhanced MRV, price forecasting, and automated report generation. The platform features a **Self-Improving Knowledge Brain** that continuously crawls research papers, methodology updates, and market intelligence — ranking and refining knowledge using reinforcement-style learning.

The full specification lives in `PROJECT-PROPOSAL.md`, `PROJECT-DETAIL.md`, and `SECOND-KNOWLEDGE-BRAIN.md`. Always read those files when context is needed about scope, architecture, or feature intent.

---

## Repository Structure

```
carbonsphere-ai/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI entrypoint
│   │   ├── api/                  # Route handlers (v1/)
│   │   ├── agents/               # LangGraph agents
│   │   ├── models/               # Inference: mode_a/ and mode_b/
│   │   ├── features/             # Feature engineering pipeline
│   │   ├── satellite/            # GEE integration
│   │   ├── rag/                  # RAG system (embeddings, retrieval)
│   │   ├── collectors/           # Registry data collectors
│   │   ├── knowledge/            # Knowledge Brain system (NEW v0.4)
│   │   │   ├── brain.py          # KnowledgeBrain orchestrator
│   │   │   ├── ingestion/        # Crawlers (arXiv, S2, PMC, registries)
│   │   │   ├── processing/       # Chunking, embedding, dedup, classify
│   │   │   ├── retrieval/        # Semantic search, reranking
│   │   │   ├── learning/         # Bandit ranking, feedback, pruning
│   │   │   └── llm_gateway/      # LiteLLM gateway, budget, fallbacks
│   │   ├── schemas/              # Pydantic models (shared output schema)
│   │   └── core/                 # Config, auth, utils
│   ├── tests/
│   ├── config.yaml               # Runtime config (inference_mode, llm_gateway, knowledge_brain, etc.)
│   └── requirements.txt
├── frontend/
│   ├── app/                      # Next.js 15 app router
│   ├── components/
│   └── ...
├── notebooks/                    # Exploratory analysis, model training
├── data/                         # Local sample data, schemas
├── docker-compose.yml
├── PROJECT-PROPOSAL.md
├── PROJECT-DETAIL.md
├── SECOND-KNOWLEDGE-BRAIN.md     # Knowledge Brain specification (NEW v0.4)
└── CLAUDE.md                     # This file
```

---

## Core Architectural Rules

### 1. Dual Inference Mode — the most important architectural constraint

All model inference must route through `backend/app/models/resolver.py`. Never call Mode A or Mode B code directly from agents or API handlers.

```python
# CORRECT
from app.models.resolver import get_integrity_scorer
scorer = get_integrity_scorer()
result = scorer.score(project)

# WRONG — never do this
from app.models.mode_a.integrity import GPUIntegrityScorer
scorer = GPUIntegrityScorer()
```

The resolver reads `config.yaml` at startup (or the `INFERENCE_MODE` env var) and returns the correct implementation. Both `GPUIntegrityScorer` and `BYOKIntegrityScorer` implement the same abstract base class `BaseIntegrityScorer`.

**Mode values:** `auto` (default), `gpu`, `byok`

**Auto-detection logic:**
```python
import torch
mode = "gpu" if torch.cuda.is_available() else "byok"
```

### 2. Unified output schema — never break this contract

Every scorer, forecaster, or agent must return data that conforms to the Pydantic schemas in `backend/app/schemas/`. Downstream components (agents, API handlers, frontend) must never check which mode is active — they only consume the schema.

Key schemas:
- `IntegrityResult` — score (0–100), confidence, rationale, satellite_summary, flags
- `ForecastResult` — price, volume, horizon, confidence_interval
- `ProjectReport` — full structured report with all sub-results

### 3. Config is the single source of truth

All runtime configuration lives in `config.yaml`. The frontend Settings UI writes back to this file (or to a `settings` row in Supabase if multi-user). Never hardcode model paths, API endpoints, or mode values in application code — always read from `app.core.config`.

```python
from app.core.config import settings
mode = settings.inference_mode
```

### 4. GEE satellite features are available in both modes

Google Earth Engine runs cloud-side. NDVI, LST, and thermal anomaly scores are always available regardless of inference mode. The difference between modes is only in how these features are consumed:
- Mode A: passed as tensor inputs to Prithvi fine-tuned model
- Mode B: passed as numeric features to LightGBM/XGBoost

Never gate GEE calls behind a mode check.

### 5. Knowledge Brain — always access through the retrieval API

Never query `knowledge_entries` directly from agents or API handlers. Always use the Knowledge Brain retrieval API:

```python
# CORRECT
from app.knowledge.retrieval.searcher import KnowledgeSearcher
searcher = KnowledgeSearcher()
results = await searcher.search(query, top_k=5, min_quality_score=0.4)

# WRONG — never query the table directly
from app.core.database import supabase
results = supabase.table('knowledge_entries').select('*').execute()
```

The retrieval API handles ranking (UCB1/Thompson Sampling), quality filtering, re-ranking (cross-encoder), and feedback tracking. Bypassing it breaks the learning loop.

### 6. External LLM calls — always route through LLMGateway

All external LLM API calls (Claude, GPT, Gemini, Grok) must go through the centralized `LLMGateway`. This applies to both agent LLM calls and Knowledge Brain LLM calls.

```python
# CORRECT
from app.knowledge.llm_gateway.gateway import LLMGateway
gateway = LLMGateway()
response = await gateway.complete(messages=messages, task="knowledge_brain")

# WRONG — never call LiteLLM directly
from litellm import acompletion
response = await acompletion(model="claude-sonnet-4-6", messages=messages)

# WRONG — never call provider SDKs directly (same as existing Rule)
from anthropic import Anthropic
client = Anthropic()
```

The gateway handles budget enforcement, fallback chains, usage logging (Langfuse), and provider routing. Bypassing it breaks cost tracking and may exceed budget limits.

---

## Development Conventions

### Python (backend)

- Python 3.11+
- Type hints on all function signatures
- Pydantic v2 for all data models
- `async`/`await` throughout FastAPI handlers — no blocking I/O in route handlers
- Use `httpx.AsyncClient` for external HTTP calls, never `requests`
- All LLM calls go through LiteLLM — never call OpenAI / Anthropic SDKs directly
- Use `loguru` for logging, not the stdlib `logging` module
- Tests in `pytest` with `pytest-asyncio` for async tests

### Knowledge Brain modules

- All crawlers must inherit from `BaseKnowledgeCrawler` in `backend/app/knowledge/ingestion/base_crawler.py`
- Use `httpx.AsyncClient` for all crawling — never `requests`
- All knowledge entries must have a `ProvenanceChain` — no knowledge without traceable source
- Quality scores use Multi-Armed Bandit (UCB1 or Thompson Sampling) — never hardcode quality values
- Deduplication threshold is configurable in `config.yaml` (`knowledge_brain.dedup_similarity_threshold`)
- Knowledge Brain tests must mock external crawl targets — never make real API calls to arXiv/Semantic Scholar in tests
- LLM calls within Knowledge Brain use `task="knowledge_brain"` for budget tracking

### LangGraph agents

- Each agent lives in its own file under `backend/app/agents/`
- Agent state is a typed `TypedDict` — no untyped dicts in graph nodes
- Keep nodes small and single-purpose; compose complexity at the graph level
- All LLM calls inside agents use LiteLLM with the provider/model from `settings.byok`

### Frontend (Next.js 15)

- App router only — no pages router
- Server components by default; use `"use client"` only when necessary
- Tailwind CSS + shadcn/ui for all UI — no custom CSS unless absolutely required
- API calls from client use SWR; server components fetch directly
- The Inference Mode toggle in Settings must immediately update `config.yaml` (via a `PATCH /api/v1/settings/inference-mode` endpoint) and re-render the active mode badge

### Supabase

- Use the Supabase Python client (backend) and `@supabase/supabase-js` (frontend)
- Row-level security enabled on all user-facing tables
- Never store LLM API keys in the database — only in `config.yaml` or environment variables
- Vector embeddings stored in the `embeddings` table using `pgvector`

---

## Environment Variables

```bash
# Required
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
GEE_SERVICE_ACCOUNT_KEY_PATH=   # path to GEE JSON key file

# LLM (at least one required for BYOK mode)
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_API_KEY=
XAI_API_KEY=

# Inference mode override (overrides config.yaml)
INFERENCE_MODE=auto              # auto | gpu | byok

# Optional
GPU_CHECKPOINT_PATH=./checkpoints/integrity_model_v1
LOG_LEVEL=INFO
```

---

## Current Development Phase

**Active phase: Phase 1 — Foundation & MVP Core**

Focus exclusively on what is in scope for Phase 1 unless explicitly told otherwise:
- FastAPI project scaffold
- Supabase auth and API key management
- GEE integration (NDVI, LST, thermal anomaly)
- Registry data collectors (Verra, Gold Standard, ACR)
- RAG system (embedding pipeline + retrieval)
- Project Integrity Scanner MVP (PDF upload + coordinates → score + report)
- Basic Next.js UI

Do not build Phase 2 model infrastructure (fine-tuning pipelines, LightGBM training, mode resolver) or Phase 2.5 Knowledge Brain infrastructure until Phase 1 MVP is complete and working end-to-end.

**Upcoming: Phase 2.5 — Knowledge Brain Foundation** (after Phase 2)

The Knowledge Brain (see `SECOND-KNOWLEDGE-BRAIN.md`) introduces automated research crawling, reinforcement-style knowledge ranking, and external LLM integration. Do not begin Knowledge Brain implementation until Phase 2 dual inference mode is working.

---

## What NOT to Do

- Do not use `requests` — use `httpx.AsyncClient`
- Do not call LLM provider SDKs directly — always use LiteLLM via `LLMGateway`
- Do not call LiteLLM directly — always use `LLMGateway` (it wraps LiteLLM with budget controls and logging)
- Do not hardcode model names, API URLs, or credentials in application code
- Do not build UI components without shadcn/ui — check the component library first
- Do not create new Pydantic schemas for output data — extend the existing ones in `schemas/`
- Do not write synchronous database queries in async route handlers
- Do not commit secrets or API keys to the repository
- Do not skip type hints — untyped code will be rejected in review
- Do not add new dependencies without checking if an existing one in `requirements.txt` already covers the need
- Do not query `knowledge_entries` table directly — always use `KnowledgeSearcher` (see Rule 5)
- Do not hardcode knowledge quality scores — they must be computed by the bandit ranker
- Do not crawl external sources outside the Knowledge Brain pipeline — all crawling goes through `BaseKnowledgeCrawler`
- Do not train models from scratch when a HuggingFace pre-trained model exists — check the Model Registry first (see `PROJECT-DETAIL.md` Section 13)
- Do not bypass LLM budget controls — every LLM call must specify a `task` parameter for cost tracking

---

## Testing Expectations

- Every new module should have a corresponding test file in `backend/tests/`
- Mock GEE and LLM calls in tests — never make real API calls in the test suite
- Use `pytest-mock` or `unittest.mock` for mocking
- Integration tests (marked `@pytest.mark.integration`) are allowed to call real Supabase in a test project, but must be opt-in

---

## Asking for Clarification

If a task is ambiguous — especially around scope, which phase it belongs to, or whether it conflicts with the dual-mode constraint or Knowledge Brain architecture — pause and ask before writing code. A wrong architectural decision is much more expensive to fix than a 2-minute clarification.

Always check `PROJECT-DETAIL.md` for detailed specs before implementing any feature from Phase 2 onward. For Knowledge Brain features, also check `SECOND-KNOWLEDGE-BRAIN.md`.
