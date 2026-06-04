-- RAG System: Embeddings and Documents
-- Enables semantic search for project integrity assessment

-- Enable pgvector extension for vector similarity search
CREATE EXTENSION IF NOT EXISTS vector;

-- Documents table (source material for RAG)
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID, -- NULL for methodology docs, reference docs
    registry_id VARCHAR(50),
    document_type TEXT NOT NULL, -- 'pdd', 'vvb_report', 'methodology', 'news', 'reference'
    title TEXT,
    source_url TEXT,
    file_path TEXT,
    content_hash VARCHAR(64) UNIQUE, -- SHA-256 for deduplication
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Embeddings table (chunked document embeddings)
CREATE TABLE IF NOT EXISTS embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding vector(1024), -- BAAI/bge-m3 dimension
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for vector similarity search
CREATE INDEX IF NOT EXISTS idx_embeddings_vector
    ON embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Indexes for document lookups
CREATE INDEX IF NOT EXISTS idx_documents_project_id ON documents(project_id);
CREATE INDEX IF NOT EXISTS idx_documents_type ON documents(document_type);
CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(content_hash);
CREATE INDEX IF NOT EXISTS idx_embeddings_document_id ON embeddings(document_id);

-- Comments
COMMENT ON TABLE documents IS 'Source documents for RAG system (PDDs, methodology docs, news, etc.)';
COMMENT ON TABLE embeddings IS 'Chunked document embeddings with BAAI/bge-m3 vectors';
COMMENT ON COLUMN embeddings.embedding IS '1024-dim vector from BAAI/bge-m3 multilingual embedding model';
