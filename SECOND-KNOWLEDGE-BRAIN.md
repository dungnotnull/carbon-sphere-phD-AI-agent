# SECOND-KNOWLEDGE-BRAIN.md

**CarbonSphere AI — Self-Improving Knowledge Brain**
**Version:** 1.0
**Date:** June 3, 2026
**Status:** Architecture Specification

> The Second Knowledge Brain is the system that makes CarbonSphere AI **progressively smarter, more accurate, and more up-to-date over time**. While the primary models (Mode A/B) provide inference capabilities, the Knowledge Brain provides the continuously evolving domain intelligence that feeds those models.

---

## Table of Contents

1. [Purpose & Philosophy](#1-purpose--philosophy)
2. [Knowledge Brain Architecture](#2-knowledge-brain-architecture)
3. [Continuous Learning Loop (Reinforcement-Style)](#3-continuous-learning-loop-reinforcement-style)
4. [Knowledge Sources & Crawling Strategy](#4-knowledge-sources--crawling-strategy)
5. [ML/DL Models for Knowledge Brain](#5-mldl-models-for-knowledge-brain)
6. [External LLM API Integration](#6-external-llm-api-integration)
7. [Database Schema](#7-database-schema)
8. [Metrics & Self-Assessment](#8-metrics--self-assessment)
9. [Implementation Roadmap](#9-implementation-roadmap)

---

## 1. Purpose & Philosophy

### Why a "Second Brain"?

Traditional AI systems are **static after deployment** — they know only what they were trained on. In the carbon credit domain, this is fatal:

- **Methodologies evolve**: Verra and Gold Standard update methodologies quarterly
- **Regulations shift**: EU ETS, CORSIA, Article 6 rules change annually
- **Market dynamics**: New project types (blue carbon, biochar, DACCS) emerge rapidly
- **Research advances**: Satellite MRV techniques, integrity scoring methods, and pricing models are actively researched
- **Greenwashing patterns**: New fraud patterns appear as the market matures

The Knowledge Brain solves this by creating a **living, self-improving knowledge base** that:

1. **Crawls** authoritative sources for new research, methodology updates, and market intelligence
2. **Processes** raw content into structured, embeddable knowledge entries
3. **Ranks** knowledge by relevance, accuracy, and freshness using reinforcement-style feedback
4. **Integrates** new knowledge into the agent's reasoning pipeline
5. **Prunes** outdated or low-quality knowledge to maintain signal-to-noise ratio

### Core Principles

| Principle | Description |
|---|---|
| **Always Learning** | The system improves with every interaction, every crawl cycle, every user feedback signal |
| **Provenance First** | Every knowledge entry traces back to its source — no "hallucinated knowledge" |
| **Quality Over Quantity** | Reinforcement ranking ensures only high-value knowledge persists |
| **Domain Focused** | Crawling is narrowly targeted at carbon markets, climate tech, and MRV — not general knowledge |
| **HuggingFace First** | Prefer pre-trained models from HuggingFace over training from scratch |
| **LLM Augmented** | External LLMs (Claude, GPT, Gemini) augment but don't replace domain models |

---

## 2. Knowledge Brain Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                    KNOWLEDGE BRAIN SYSTEM                           │
│                                                                     │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────────┐    │
│  │   INGESTION   │   │  PROCESSING  │   │     STORAGE          │    │
│  │   PIPELINE    │──▶│  PIPELINE    │──▶│  (pgvector +         │    │
│  │              │   │              │   │   Supabase)           │    │
│  │ • Crawlers   │   │ • Chunking   │   │                      │    │
│  │ • Parsers    │   │ • Embedding  │   │ • knowledge_entries  │    │
│  │ • Schedulers │   │ • Dedup      │   │ • knowledge_sources  │    │
│  │ • Validators │   │ • Classify   │   │ • knowledge_feedback │    │
│  └──────────────┘   └──────────────┘   └──────────┬───────────┘    │
│                                                    │                │
│  ┌──────────────┐   ┌──────────────┐              │                │
│  │   FEEDBACK    │   │  RETRIEVAL   │◀─────────────┘                │
│  │   ENGINE      │──▶│  ENGINE      │                               │
│  │              │   │              │                               │
│  │ • User rating│   │ • Semantic   │                               │
│  │ • Accuracy   │   │   search     │                               │
│  │ • Freshness  │   │ • Re-ranking │                               │
│  │ • Usage freq │   │ • Filtering  │                               │
│  └──────────────┘   └──────────────┘                               │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                   LEARNING LOOP                              │   │
│  │   Crawl → Embed → Store → Retrieve → Use → Evaluate →      │   │
│  │   Feedback → Re-rank → Prune → Repeat                       │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### Module Structure

```
backend/app/knowledge/
├── __init__.py
├── brain.py                 # KnowledgeBrain orchestrator
├── ingestion/
│   ├── __init__.py
│   ├── base_crawler.py      # ABC for all crawlers
│   ├── arxiv_crawler.py     # arXiv paper crawler
│   ├── semantic_scholar.py  # Semantic Scholar API
│   ├── europepmc_crawler.py # Europe PMC crawler
│   ├── registry_crawler.py  # Verra/GS/ICVCM methodology updates
│   ├── market_crawler.py    # Carbon Pulse, Ecosystem Marketplace
│   ├── huggingface_crawler.py # HF model cards & research blogs
│   └── scheduler.py         # APScheduler crawl scheduling
├── processing/
│   ├── __init__.py
│   ├── chunker.py           # Document chunking (512 tokens, 50 overlap)
│   ├── embedder.py          # BGE-M3 embedding pipeline
│   ├── deduplicator.py      # Contrastive dedup via cosine similarity
│   ├── classifier.py        # Domain category classifier
│   └── summarizer.py        # LLM-powered summarization
├── retrieval/
│   ├── __init__.py
│   ├── searcher.py          # Semantic search + filtering
│   ├── reranker.py          # Cross-encoder re-ranking
│   └── context_builder.py   # Assemble retrieval context for agents
├── learning/
│   ├── __init__.py
│   ├── feedback_engine.py   # Collect and process feedback signals
│   ├── bandit_ranker.py     # UCB/Thompson Sampling for ranking
│   ├── pruner.py            # Remove stale/low-quality entries
│   └── metrics.py           # Learning performance tracking
└── llm_gateway/
    ├── __init__.py
    ├── gateway.py           # LiteLLM gateway wrapper
    ├── providers.py         # Provider configuration
    ├── budget.py            # Cost tracking & budget controls
    └── fallback.py          # Fallback chain management
```

### Integration with Existing Architecture

The Knowledge Brain integrates with CarbonSphere's existing components:

```
                    ┌──────────────────┐
                    │   User Query      │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  Orchestrator     │
                    │  Agent            │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
     ┌────────▼────┐  ┌─────▼──────┐  ┌───▼────────────┐
     │ Integrity   │  │ Market     │  │ Knowledge      │
     │ Agent       │  │ Agent      │  │ Brain          │
     └──────┬──────┘  └─────┬──────┘  └───┬────────────┘
            │               │              │
     ┌──────▼──────┐  ┌─────▼──────┐  ┌───▼────────────┐
     │ Mode A/B    │  │ Forecaster │  │ Retrieval      │
     │ Scorer      │  │            │  │ Engine         │
     └──────┬──────┘  └────────────┘  └───┬────────────┘
            │                              │
            └──────────┬───────────────────┘
                       │
              ┌────────▼─────────┐
              │  RAG Context     │
              │  (existing +     │
              │   Knowledge      │
              │   Brain entries) │
              └──────────────────┘
```

**Key integration points:**
- Knowledge Brain entries are merged into RAG retrieval context
- Agents can query the Knowledge Brain directly for domain-specific intelligence
- Feedback from agent outputs flows back to the Knowledge Brain for ranking updates
- External LLM calls for knowledge processing route through the same LiteLLM gateway

---

## 3. Continuous Learning Loop (Reinforcement-Style)

### The Learning Cycle

The Knowledge Brain operates on a continuous improvement loop inspired by reinforcement learning principles:

```
┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
│  CRAWL  │───▶│  EMBED  │───▶│  STORE  │───▶│ RETRIEVE│
│         │    │         │    │         │    │         │
│ Sources │    │ BGE-M3  │    │pgvector │    │ Top-K   │
│ arXiv   │    │ Chunk   │    │ Index   │    │ Rerank  │
│ PMC     │    │ Dedup   │    │ Score   │    │ Filter  │
└─────────┘    └─────────┘    └─────────┘    └────┬────┘
     ▲                                            │
     │                                            ▼
┌────┴────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
│  PRUNE  │◀───│ RE-RANK │◀───│FEEDBACK │◀───│   USE   │
│         │    │         │    │         │    │         │
│ Remove  │    │ Bandit  │    │ User    │    │ Agent   │
│ stale   │    │ UCB/TS  │    │ rating  │    │ output  │
│ entries │    │ update  │    │ Accuracy│    │ Report  │
└─────────┘    └─────────┘    └─────────┘    └─────────┘
```

### Reward Signals

The system collects multiple reward signals to evaluate knowledge quality:

| Signal | Source | Weight | Description |
|---|---|---|---|
| **User Feedback** | Direct rating (👍/👎) on agent outputs | 0.35 | Strongest signal — user explicitly rates usefulness |
| **Prediction Accuracy** | Cross-validation with ground truth data | 0.25 | Integrity scores compared to CCQI/BeZero/Sylvera ratings |
| **Retrieval Hit Rate** | Usage frequency in successful retrievals | 0.20 | Knowledge that gets retrieved and used often is valuable |
| **Citation Freshness** | Age of source material | 0.10 | Newer research from reputable sources scores higher |
| **Cross-Reference Score** | Consistency with other knowledge entries | 0.10 | Knowledge corroborated by multiple sources is more reliable |

### Bandit-Based Knowledge Ranking

Each knowledge entry maintains a **quality score** updated via a Multi-Armed Bandit approach:

```python
class KnowledgeEntry(BaseModel):
    id: str
    content: str
    embedding: list[float]          # BGE-M3 vector (1024-dim)
    source: KnowledgeSource
    category: KnowledgeCategory     # methodology, market, regulatory, technical, satellite
    quality_score: float            # 0.0 – 1.0, updated by bandit
    times_retrieved: int            # exploration count
    times_useful: int               # exploitation count (positive feedback)
    confidence_interval: float      # UCB confidence bound
    created_at: datetime
    last_used_at: datetime | None
    version: int
    provenance: ProvenanceChain     # full source traceability
```

**Ranking Algorithm — Upper Confidence Bound (UCB1):**

```python
import math

def ucb_score(entry: KnowledgeEntry, total_retrievals: int) -> float:
    """
    UCB1 score for knowledge ranking.
    Balances exploitation (known good knowledge) with exploration (new/untested knowledge).
    """
    if entry.times_retrieved == 0:
        return float('inf')  # Always explore unseen entries at least once

    exploitation = entry.times_useful / entry.times_retrieved
    exploration = math.sqrt(2 * math.log(total_retrievals) / entry.times_retrieved)

    # Weight by freshness decay (newer = slightly higher)
    freshness_bonus = freshness_decay(entry.created_at, half_life_days=180)

    return exploitation + exploration + (0.1 * freshness_bonus)
```

**Alternative — Thompson Sampling:**

For production, Thompson Sampling may be preferred as it naturally handles uncertainty:

```python
import numpy as np

def thompson_score(entry: KnowledgeEntry) -> float:
    """
    Thompson Sampling: sample from Beta distribution parameterized by
    successes (useful) and failures (retrieved but not useful).
    """
    alpha = entry.times_useful + 1       # successes + prior
    beta = (entry.times_retrieved - entry.times_useful) + 1  # failures + prior
    return np.random.beta(alpha, beta)
```

### Catastrophic Forgetting Prevention

When the Knowledge Brain updates its internal models (e.g., the domain classifier, the quality predictor), we prevent catastrophic forgetting through:

1. **Elastic Weight Consolidation (EWC)**: Penalizes large changes to parameters important for previously learned tasks
2. **Knowledge Distillation**: New model versions are trained to also reproduce outputs of previous versions on a holdout set
3. **Experience Replay Buffer**: A persistent buffer of representative examples from each knowledge category ensures balanced retraining
4. **On-Policy Self-Distillation (SDFT)**: The current model serves as its own teacher — new knowledge is integrated while the model reproduces its existing behavior on held-out samples

```python
class ContinualLearner:
    """Manages model updates with forgetting prevention."""

    def __init__(self, model, ewc_lambda: float = 0.4):
        self.model = model
        self.ewc_lambda = ewc_lambda
        self.fisher_information: dict[str, torch.Tensor] = {}
        self.previous_params: dict[str, torch.Tensor] = {}
        self.replay_buffer = ExperienceReplayBuffer(max_size=10000)

    def update(self, new_data: Dataset, old_validation: Dataset):
        # 1. Compute Fisher Information from current model
        self._compute_fisher(old_validation)

        # 2. Train on new data with EWC penalty
        for batch in new_data:
            loss = self._task_loss(batch) + self._ewc_penalty()
            loss.backward()
            self.optimizer.step()

        # 3. Self-distillation check
        self._validate_no_regression(old_validation, threshold=0.02)

    def _ewc_penalty(self) -> torch.Tensor:
        penalty = 0
        for name, param in self.model.named_parameters():
            if name in self.fisher_information:
                penalty += (self.fisher_information[name] *
                           (param - self.previous_params[name]) ** 2).sum()
        return self.ewc_lambda * penalty
```

---

## 4. Knowledge Sources & Crawling Strategy

### Source Registry

| Source | Type | URL / API | Crawl Frequency | Priority |
|---|---|---|---|---|
| **arXiv** | Research papers | arxiv.org API | Weekly | High |
| **Semantic Scholar** | Research papers | api.semanticscholar.org | Weekly | High |
| **Europe PMC** | Biomedical/climate papers | europepmc.org REST API | Weekly | Medium |
| **Verra** | Methodology updates | verra.org | Daily (check) | Critical |
| **Gold Standard** | Methodology updates | goldstandard.org | Daily (check) | Critical |
| **ICVCM** | Core Carbon Principles | icvcm.org | Weekly | Critical |
| **Carbon Pulse** | Market intelligence | carbon-pulse.com RSS | Daily | High |
| **Ecosystem Marketplace** | Market reports | ecosystemmarketplace.com | Weekly | Medium |
| **HuggingFace** | Model cards, research blogs | huggingface.co API | Weekly | Medium |
| **UNFCCC** | CDM methodologies | cdm.unfccc.int | Monthly | Medium |
| **EU ETS** | Regulatory updates | ec.europa.eu/clima | Weekly | High |
| **CORSIA** | Aviation carbon rules | icao.int/corsia | Monthly | Medium |

### Crawler Design

All crawlers inherit from `BaseKnowledgeCrawler`:

```python
class BaseKnowledgeCrawler(ABC):
    """Base class for all knowledge source crawlers."""

    source_name: str
    source_type: Literal["research", "methodology", "market", "regulatory", "technical"]
    crawl_schedule: str  # cron expression

    @abstractmethod
    async def crawl(self, since: datetime | None = None) -> list[RawKnowledgeItem]:
        """Fetch new content since last crawl."""
        ...

    @abstractmethod
    async def parse(self, raw: RawKnowledgeItem) -> ParsedKnowledge:
        """Parse raw content into structured knowledge."""
        ...

    async def validate(self, parsed: ParsedKnowledge) -> bool:
        """Validate knowledge entry meets quality thresholds."""
        return (
            len(parsed.content) >= 100 and
            parsed.source_reliability >= 0.5 and
            not await self._is_duplicate(parsed)
        )
```

### arXiv Crawler — Example Implementation

```python
class ArxivCrawler(BaseKnowledgeCrawler):
    """Crawl arXiv for carbon/climate/MRV research papers."""

    source_name = "arxiv"
    source_type = "research"
    crawl_schedule = "0 3 * * 1"  # Every Monday at 3am

    # Target categories
    CATEGORIES = [
        "cs.LG",        # Machine Learning
        "cs.AI",        # Artificial Intelligence
        "eess.SP",      # Signal Processing (satellite)
        "eess.IV",      # Image and Video Processing (remote sensing)
        "q-fin.PM",     # Portfolio Management
        "stat.ML",      # Statistics - Machine Learning
        "physics.ao-ph" # Atmospheric and Oceanic Physics
    ]

    # Search keywords (AND with categories)
    KEYWORDS = [
        "carbon credit", "carbon offset", "carbon market",
        "MRV verification", "satellite monitoring deforestation",
        "REDD+", "carbon sequestration", "nature-based solutions",
        "greenwashing detection", "ESG scoring", "carbon pricing",
        "voluntary carbon market", "compliance carbon market",
        "remote sensing forest", "NDVI vegetation monitoring",
        "land use change detection", "carbon integrity"
    ]

    async def crawl(self, since: datetime | None = None) -> list[RawKnowledgeItem]:
        since = since or (datetime.utcnow() - timedelta(days=7))
        results = []

        async with httpx.AsyncClient() as client:
            for keyword in self.KEYWORDS:
                query = f"all:{keyword} AND submittedDate:[{since:%Y%m%d}* TO *]"
                resp = await client.get(
                    "http://export.arxiv.org/api/query",
                    params={"search_query": query, "max_results": 50, "sortBy": "submittedDate"}
                )
                results.extend(self._parse_atom_feed(resp.text))

        return self._deduplicate(results)
```

### Crawl Scheduling

```yaml
# config.yaml — knowledge brain section
knowledge_brain:
  enabled: true
  crawl_schedules:
    arxiv: "0 3 * * 1"              # Weekly Monday 3am
    semantic_scholar: "0 3 * * 4"    # Weekly Thursday 3am
    europepmc: "0 4 * * 1"           # Weekly Monday 4am
    verra_methodology: "0 2 * * *"   # Daily 2am (check only)
    gold_standard: "0 2 * * *"       # Daily 2am (check only)
    icvcm: "0 5 * * 1"              # Weekly Monday 5am
    carbon_pulse: "0 6 * * *"        # Daily 6am
    huggingface: "0 3 * * 3"         # Weekly Wednesday 3am
    eu_ets: "0 4 * * 2"             # Weekly Tuesday 4am
  max_entries_per_crawl: 100
  dedup_similarity_threshold: 0.92   # cosine similarity for dedup
  min_quality_score: 0.3             # below this, entries are pruned
  pruning_schedule: "0 1 1 * *"      # Monthly 1st day 1am
```

---

## 5. ML/DL Models for Knowledge Brain

### Model Catalog — HuggingFace First

All models are sourced from HuggingFace unless no suitable model exists.

| Purpose | Model | HuggingFace ID | Size | Usage |
|---|---|---|---|---|
| **Knowledge Embedding** | BGE-M3 | `BAAI/bge-m3` | 568M | Primary embedder — multilingual, 1024-dim |
| **Cross-Encoder Reranker** | BGE Reranker v2 M3 | `BAAI/bge-reranker-v2-m3` | 568M | Re-rank retrieval results for precision |
| **Domain Classifier** | ClimateBERT | `climatebert/distilroberta-base-climate-detector` | 82M | Classify knowledge by domain category |
| **Sentiment Analysis** | FinBERT-ESG | `yiyanghkust/finbert-esg` | 110M | Score market sentiment in news articles |
| **Summarization** | BART-large-CNN | `facebook/bart-large-cnn` | 400M | Summarize long papers (fallback if no LLM API) |
| **NER (Named Entities)** | GLiNER | `urchade/gliner_multi-v2.1` | 209M | Extract entities (projects, registries, methods) |
| **Dedup / Similarity** | all-MiniLM-L6-v2 | `sentence-transformers/all-MiniLM-L6-v2` | 22M | Fast deduplication check |
| **Zero-shot Classification** | BART-MNLI | `facebook/bart-large-mnli` | 407M | Flexible topic classification without training |

### When to Train Custom Models

Custom training is warranted **only** when:

1. **No suitable pre-trained model exists** for the specific task
2. **Domain accuracy is insufficient** — pre-trained model accuracy < 80% on carbon-domain validation set
3. **Labeled data is available** — at least 1,000 labeled examples for the target task

**Custom training follows this priority:**

```
1. Fine-tune HuggingFace model with LoRA/QLoRA (preferred)
2. Train classical ML model (LightGBM/XGBoost) on engineered features
3. Train small neural network from scratch (last resort)
```

### Knowledge Quality Predictor

A lightweight model predicts the quality of new knowledge entries before human feedback is available:

```python
# LightGBM model trained on historical feedback data
class KnowledgeQualityPredictor:
    """Predicts quality score for new knowledge entries."""

    FEATURES = [
        "source_reliability",        # 0-1, based on source reputation
        "citation_count",            # number of citations (if paper)
        "recency_days",              # days since publication
        "content_length",            # token count
        "embedding_cluster_density", # how close to existing high-quality entries
        "author_h_index",            # author reputation (if available)
        "keyword_overlap_score",     # overlap with known carbon domain keywords
        "has_methodology_reference", # mentions specific carbon methodology
        "has_quantitative_data",     # contains numbers, tables, statistics
        "language_quality_score"     # grammar/coherence (from small LM)
    ]

    def __init__(self):
        self.model = lgb.Booster(model_file="./checkpoints/knowledge_quality_v1.lgb")

    def predict(self, entry: ParsedKnowledge) -> float:
        features = self._extract_features(entry)
        return float(self.model.predict([features])[0])
```

### Contrastive Learning for Deduplication

To avoid ingesting duplicate or near-duplicate knowledge:

```python
async def is_duplicate(
    new_embedding: list[float],
    existing_embeddings: list[list[float]],
    threshold: float = 0.92
) -> bool:
    """
    Check if new knowledge is a duplicate of existing entries.
    Uses cosine similarity with configurable threshold.
    """
    new_vec = np.array(new_embedding)
    for existing in existing_embeddings:
        similarity = np.dot(new_vec, existing) / (
            np.linalg.norm(new_vec) * np.linalg.norm(existing)
        )
        if similarity >= threshold:
            return True
    return False
```

---

## 6. External LLM API Integration

### Architecture — LiteLLM Centralized Gateway

All external LLM calls in CarbonSphere AI route through a single **LiteLLM gateway**. This applies to both the Knowledge Brain and the existing agent system.

```
┌──────────────────────────────────────────────────────┐
│                  CarbonSphere AI                      │
│                                                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │Knowledge │  │ Agent    │  │ Report           │   │
│  │Brain     │  │ System   │  │ Generator        │   │
│  │Summarize │  │ Reasoning│  │ Narrative         │   │
│  └────┬─────┘  └────┬─────┘  └────────┬─────────┘   │
│       │              │                 │              │
│       └──────────────┼─────────────────┘              │
│                      │                                │
│              ┌───────▼────────┐                       │
│              │   LiteLLM      │                       │
│              │   Gateway      │                       │
│              │                │                       │
│              │ • Routing      │                       │
│              │ • Fallbacks    │                       │
│              │ • Budget       │                       │
│              │ • Logging      │                       │
│              └───────┬────────┘                       │
│                      │                                │
└──────────────────────┼────────────────────────────────┘
                       │
          ┌────────────┼────────────┐
          │            │            │
    ┌─────▼────┐ ┌─────▼────┐ ┌────▼─────┐
    │ Anthropic│ │ OpenAI   │ │ Google   │
    │ Claude   │ │ GPT      │ │ Gemini   │
    └──────────┘ └──────────┘ └──────────┘
```

### Provider Configuration

```yaml
# config.yaml — LLM gateway section
llm_gateway:
  default_provider: anthropic
  default_model: claude-sonnet-4-6

  providers:
    anthropic:
      models:
        - claude-sonnet-4-6
        - claude-opus-4
      api_key_env: ANTHROPIC_API_KEY
      max_tokens: 4096
      temperature: 0.2

    openai:
      models:
        - gpt-4o
        - gpt-4o-mini
      api_key_env: OPENAI_API_KEY
      max_tokens: 4096
      temperature: 0.2

    google:
      models:
        - gemini-2.5-pro
        - gemini-2.5-flash
      api_key_env: GOOGLE_API_KEY
      max_tokens: 4096
      temperature: 0.2

    xai:
      models:
        - grok-3
      api_key_env: XAI_API_KEY
      max_tokens: 4096
      temperature: 0.2

  # Fallback chain: if primary fails, try next
  fallback_chain:
    - anthropic/claude-sonnet-4-6
    - openai/gpt-4o
    - google/gemini-2.5-flash

  # Budget controls
  budget:
    monthly_limit_usd: 50.0          # hard cap
    warning_threshold_pct: 80        # alert at 80% usage
    per_request_max_tokens: 8192     # prevent runaway requests
    knowledge_brain_budget_pct: 30   # 30% of total budget for KB

  # Observability
  logging:
    provider: langfuse              # langfuse | langsmith | local
    log_prompts: true
    log_responses: true
    log_costs: true
```

### LLM Usage in Knowledge Brain

The Knowledge Brain uses external LLMs for **high-value reasoning tasks** that domain models cannot handle:

| Task | When Used | Fallback (No API Key) |
|---|---|---|
| **Paper Summarization** | Summarize new research papers into structured knowledge | BART-large-CNN |
| **Cross-Reference Analysis** | Find connections between disparate knowledge entries | Skip (store without cross-ref) |
| **Quality Assessment** | Evaluate relevance/accuracy of new knowledge | LightGBM quality predictor |
| **Insight Generation** | Generate actionable insights from knowledge trends | Template-based extraction |
| **Methodology Diff** | Compare old vs. new methodology versions | Keyword-based diff |
| **Report Enhancement** | Enrich agent reports with latest knowledge | Template-based report |

### Code — Gateway Wrapper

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
        """
        Send completion request through LiteLLM with fallback chain.
        All LLM calls in CarbonSphere MUST go through this method.
        """
        # Check budget before making call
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
            # Try fallback chain
            return await self._fallback(messages, task, e)

    async def _check_budget(self, task: str):
        """Enforce budget limits before making LLM call."""
        usage = await self._get_monthly_usage()
        limit = settings.llm_gateway.budget.monthly_limit_usd

        if usage >= limit:
            raise BudgetExceededError(f"Monthly LLM budget exceeded: ${usage:.2f} / ${limit:.2f}")

        if task == "knowledge_brain":
            kb_limit = limit * (settings.llm_gateway.budget.knowledge_brain_budget_pct / 100)
            kb_usage = await self._get_kb_usage()
            if kb_usage >= kb_limit:
                raise BudgetExceededError(f"Knowledge Brain budget exceeded: ${kb_usage:.2f} / ${kb_limit:.2f}")

    async def _fallback(self, messages: list[dict], task: str, original_error: Exception) -> str:
        """Try fallback providers in order."""
        for fallback_model in settings.llm_gateway.fallback_chain:
            try:
                response = await acompletion(model=fallback_model, messages=messages)
                await self._log_usage(response, task, fallback=True)
                return response.choices[0].message.content
            except Exception:
                continue
        raise LLMGatewayError(f"All LLM providers failed. Original error: {original_error}")
```

---

## 7. Database Schema

### Knowledge Brain Tables

```sql
-- Core knowledge entries
CREATE TABLE knowledge_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content TEXT NOT NULL,
    summary TEXT,                          -- LLM-generated summary
    embedding VECTOR(1024),               -- BGE-M3 embedding
    source_id UUID REFERENCES knowledge_sources(id),
    category TEXT NOT NULL,               -- methodology, market, regulatory, technical, satellite
    subcategory TEXT,                      -- e.g., "REDD+", "EU_ETS", "NDVI"
    quality_score FLOAT DEFAULT 0.5,      -- bandit-updated quality score
    times_retrieved INT DEFAULT 0,
    times_useful INT DEFAULT 0,
    confidence_interval FLOAT DEFAULT 1.0,
    version INT DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',          -- flexible: authors, DOI, keywords, etc.
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ                -- optional TTL for time-sensitive knowledge
);

-- Knowledge sources (crawled origins)
CREATE TABLE knowledge_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_name TEXT NOT NULL,            -- "arxiv", "verra", "carbon_pulse", etc.
    source_type TEXT NOT NULL,            -- "research", "methodology", "market", "regulatory"
    source_url TEXT,
    reliability_score FLOAT DEFAULT 0.7, -- 0-1, updated based on accuracy of entries from this source
    total_entries INT DEFAULT 0,
    last_crawled_at TIMESTAMPTZ,
    crawl_config JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- User and system feedback on knowledge entries
CREATE TABLE knowledge_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id UUID REFERENCES knowledge_entries(id) ON DELETE CASCADE,
    feedback_type TEXT NOT NULL,          -- "user_rating", "accuracy_check", "retrieval_hit", "retrieval_miss"
    feedback_value FLOAT NOT NULL,        -- -1 to 1 (negative = bad, positive = good)
    user_id UUID REFERENCES users(id),    -- NULL for system-generated feedback
    context JSONB DEFAULT '{}',           -- what was the query, what was the output
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Knowledge version history (for tracking evolution)
CREATE TABLE knowledge_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id UUID REFERENCES knowledge_entries(id) ON DELETE CASCADE,
    version INT NOT NULL,
    content TEXT NOT NULL,
    quality_score FLOAT,
    change_reason TEXT,                   -- "source_update", "merge", "correction", "enrichment"
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- LLM usage tracking for budget control
CREATE TABLE llm_usage_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    task TEXT NOT NULL,                    -- "knowledge_brain", "agent", "report"
    prompt_tokens INT,
    completion_tokens INT,
    total_tokens INT,
    cost_usd FLOAT,
    latency_ms INT,
    is_fallback BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Indexes

```sql
-- Semantic search on knowledge entries
CREATE INDEX idx_knowledge_embedding ON knowledge_entries
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 200);

-- Category + quality filtering
CREATE INDEX idx_knowledge_category_quality ON knowledge_entries (category, quality_score DESC)
    WHERE is_active = TRUE;

-- Source lookup
CREATE INDEX idx_knowledge_source ON knowledge_entries (source_id);

-- Feedback aggregation
CREATE INDEX idx_feedback_entry ON knowledge_feedback (entry_id, created_at DESC);

-- LLM cost tracking
CREATE INDEX idx_llm_usage_monthly ON llm_usage_log (created_at, task);
```

---

## 8. Metrics & Self-Assessment

### Knowledge Health Dashboard

The Knowledge Brain exposes metrics via `/api/v1/knowledge/health`:

```json
{
  "total_entries": 12847,
  "active_entries": 11203,
  "pruned_entries": 1644,
  "avg_quality_score": 0.72,
  "knowledge_freshness": {
    "last_7_days": 234,
    "last_30_days": 1089,
    "last_90_days": 3456,
    "older": 7747
  },
  "category_distribution": {
    "methodology": 3201,
    "market": 2845,
    "regulatory": 1987,
    "technical": 1876,
    "satellite": 1294
  },
  "retrieval_metrics": {
    "avg_hit_rate": 0.78,
    "avg_rerank_improvement": 0.15,
    "avg_retrieval_latency_ms": 45
  },
  "learning_metrics": {
    "quality_score_trend_30d": "+0.03",
    "new_entries_30d": 1089,
    "pruned_entries_30d": 156,
    "user_feedback_count_30d": 342,
    "positive_feedback_rate": 0.81
  },
  "llm_usage": {
    "monthly_cost_usd": 23.45,
    "budget_remaining_usd": 26.55,
    "requests_this_month": 1567,
    "avg_latency_ms": 1230
  },
  "source_health": [
    {"source": "arxiv", "last_crawled": "2026-06-02T03:00:00Z", "status": "healthy", "entries": 2341},
    {"source": "verra", "last_crawled": "2026-06-03T02:00:00Z", "status": "healthy", "entries": 1876}
  ]
}
```

### Self-Assessment Loop

The Knowledge Brain runs a monthly self-assessment:

```python
class KnowledgeSelfAssessment:
    """Monthly automated assessment of Knowledge Brain health."""

    async def run_assessment(self) -> AssessmentReport:
        return AssessmentReport(
            overall_health=await self._compute_health_score(),
            knowledge_gaps=await self._identify_gaps(),
            stale_categories=await self._find_stale_categories(),
            top_performing_sources=await self._rank_sources(),
            recommendations=await self._generate_recommendations(),
        )

    async def _identify_gaps(self) -> list[KnowledgeGap]:
        """Find domain areas where knowledge is thin or outdated."""
        categories = ["methodology", "market", "regulatory", "technical", "satellite"]
        gaps = []

        for category in categories:
            entries = await self._get_entries_by_category(category)
            if len(entries) < 100:
                gaps.append(KnowledgeGap(category=category, reason="insufficient_entries", severity="high"))
            elif self._avg_freshness(entries) > 90:  # avg age > 90 days
                gaps.append(KnowledgeGap(category=category, reason="stale", severity="medium"))
            elif self._avg_quality(entries) < 0.5:
                gaps.append(KnowledgeGap(category=category, reason="low_quality", severity="high"))

        return gaps

    async def _generate_recommendations(self) -> list[str]:
        """Use LLM to generate actionable recommendations based on assessment."""
        # If LLM API available, use it for richer recommendations
        # Otherwise, use rule-based recommendations
        ...
```

### Tracking Improvement Over Time

Key metrics tracked to demonstrate the system is genuinely improving:

| Metric | Measurement | Target |
|---|---|---|
| **Integrity Score Accuracy** | MAE vs. CCQI/BeZero/Sylvera ratings | < 8.0 (improving quarterly) |
| **Retrieval Precision@5** | % of top-5 retrieved entries rated useful | > 0.75 |
| **Knowledge Freshness** | % of active entries updated in last 90 days | > 60% |
| **User Satisfaction** | % positive feedback on agent outputs | > 80% |
| **False Positive Rate** | Greenwashing flags on verified clean projects | < 5% |
| **Response Latency** | p95 end-to-end query response time | < 5s |
| **LLM Cost Efficiency** | Cost per useful agent output | Decreasing monthly |

---

## 9. Implementation Roadmap

### Phase 2.5 — Knowledge Brain Foundation (integrated into main roadmap)

**Month 1 — Core Infrastructure:**
- [ ] Knowledge database schema deployment (Supabase migrations)
- [ ] `BaseKnowledgeCrawler` ABC + arXiv crawler implementation
- [ ] BGE-M3 embedding pipeline integration
- [ ] Basic knowledge storage and retrieval API

**Month 2 — Crawling & Processing:**
- [ ] Semantic Scholar, Europe PMC, registry methodology crawlers
- [ ] Document chunking and deduplication pipeline
- [ ] Cross-encoder re-ranking integration
- [ ] APScheduler-based crawl scheduling

**Month 3 — Learning Loop & LLM Gateway:**
- [ ] UCB1/Thompson Sampling bandit ranker
- [ ] Feedback collection pipeline (user + system signals)
- [ ] LiteLLM gateway setup with budget controls
- [ ] LLM-powered summarization for crawled papers
- [ ] Knowledge health dashboard endpoint
- [ ] Monthly self-assessment automation
- [ ] Pruning pipeline for stale/low-quality entries

**Ongoing — Continuous Improvement:**
- [ ] Monitor and tune bandit parameters
- [ ] Expand crawler sources as new ones become relevant
- [ ] Train knowledge quality predictor when sufficient feedback data exists (>1000 labeled entries)
- [ ] Implement EWC for model updates
- [ ] A/B test Thompson Sampling vs UCB1

---

**This document is the authoritative reference for the Knowledge Brain system. All implementation must follow the patterns, schemas, and architectural decisions described here.**

**Prepared by:** CarbonSphere AI Team
**Date:** June 3, 2026
**Version:** 1.0
