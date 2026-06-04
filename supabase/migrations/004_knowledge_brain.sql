# supabase/migrations/004_knowledge_brain.sql
-- Knowledge Brain database schema for Phase 2.5
-- Enables continuous learning from research papers, methodologies, and market intelligence

-- Knowledge sources (crawled origins)
CREATE TABLE IF NOT EXISTS knowledge_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_name TEXT NOT NULL UNIQUE, -- "arxiv", "verra", "carbon_pulse", etc.
    source_type TEXT NOT NULL, -- "research", "methodology", "market", "regulatory"
    source_url TEXT,
    api_endpoint TEXT,
    reliability_score FLOAT DEFAULT 0.7, -- 0-1, updated based on entry quality
    total_entries INT DEFAULT 0,
    last_crawled_at TIMESTAMPTZ,
    crawl_config JSONB DEFAULT '{}', -- Schedule, rate limits, etc.
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Knowledge entries (core knowledge storage)
CREATE TABLE IF NOT EXISTS knowledge_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES knowledge_sources(id) ON DELETE CASCADE,
    category TEXT NOT NULL, -- "methodology", "market", "regulatory", "technical", "satellite"
    subcategory TEXT, -- "REDD+", "EU_ETS", "NDVI", etc.
    title TEXT,
    content TEXT NOT NULL,
    summary TEXT, -- LLM-generated summary
    embedding VECTOR(1024), -- BGE-M3 embedding
    quality_score FLOAT DEFAULT 0.5, -- Bandit-updated quality score (0-1)
    times_retrieved INT DEFAULT 0,
    times_useful INT DEFAULT 0, -- Positive feedback count
    confidence_interval FLOAT DEFAULT 1.0,
    version INT DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}', -- Authors, DOI, keywords, etc.
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ -- TTL for time-sensitive knowledge
);

-- User and system feedback on knowledge entries
CREATE TABLE IF NOT EXISTS knowledge_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id UUID REFERENCES knowledge_entries(id) ON DELETE CASCADE,
    feedback_type TEXT NOT NULL, -- "user_rating", "accuracy_check", "retrieval_hit", "retrieval_miss"
    feedback_value FLOAT NOT NULL, -- -1 to 1 (negative=bad, positive=good)
    user_id UUID, -- NULL for system-generated feedback
    context JSONB DEFAULT '{}', -- Query, output, etc.
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Knowledge version history (for tracking evolution)
CREATE TABLE IF NOT EXISTS knowledge_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id UUID REFERENCES knowledge_entries(id) ON DELETE CASCADE,
    version INT NOT NULL,
    content TEXT NOT NULL,
    quality_score FLOAT,
    change_reason TEXT, -- "source_update", "merge", "correction", "enrichment"
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- LLM usage tracking for budget control
CREATE TABLE IF NOT EXISTS llm_usage_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    task TEXT NOT NULL, -- "knowledge_brain", "agent", "report"
    prompt_tokens INT,
    completion_tokens INT,
    total_tokens INT,
    cost_usd FLOAT,
    latency_ms INT,
    is_fallback BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Crawling schedule and status
CREATE TABLE IF NOT EXISTS knowledge_crawl_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID REFERENCES knowledge_sources(id) ON DELETE CASCADE,
    crawl_type TEXT NOT NULL, -- "scheduled", "manual", "triggered"
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    entries_found INT DEFAULT 0,
    entries_added INT DEFAULT 0,
    entries_skipped INT DEFAULT 0,
    error_message TEXT,
    status TEXT DEFAULT 'running' -- "running", "completed", "failed"
);

-- Indexes for vector similarity search
CREATE INDEX IF NOT EXISTS idx_knowledge_embedding
    ON knowledge_entries USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 200) WHERE is_active = TRUE;

-- Indexes for category and quality filtering
CREATE INDEX IF NOT EXISTS idx_knowledge_category_quality
    ON knowledge_entries (category, quality_score DESC)
    WHERE is_active = TRUE;

-- Indexes for source lookup
CREATE INDEX IF NOT EXISTS idx_knowledge_source ON knowledge_entries (source_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_type ON knowledge_sources (source_type);

-- Indexes for feedback aggregation
CREATE INDEX IF NOT EXISTS idx_feedback_entry ON knowledge_feedback (entry_id, created_at DESC);

-- Indexes for LLM cost tracking
CREATE INDEX IF NOT EXISTS idx_llm_usage_monthly ON llm_usage_log (created_at, task);

-- Indexes for crawl logs
CREATE INDEX IF NOT EXISTS idx_crawl_log_source ON knowledge_crawl_log (source_id, started_at DESC);

-- Comments
COMMENT ON TABLE knowledge_entries IS 'Core knowledge storage for the Knowledge Brain system';
COMMENT ON TABLE knowledge_sources IS 'Registry of all knowledge sources (research, registries, news)';
COMMENT ON TABLE knowledge_feedback IS 'User and system feedback for reinforcement learning';
COMMENT ON TABLE llm_usage_log IS 'LLM usage tracking for budget control and cost monitoring';

-- Enable RLS on knowledge tables
ALTER TABLE knowledge_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_feedback ENABLE ROW LEVEL SECURITY;

-- RLS Policies (basic - can be extended)
CREATE POLICY "Users can view active knowledge"
    ON knowledge_entries FOR SELECT
    USING (is_active = TRUE);

CREATE POLICY "Users can insert feedback"
    ON knowledge_feedback FOR INSERT
    WITH CHECK (true);
