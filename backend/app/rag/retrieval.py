# backend/app/rag/retrieval.py
import asyncio
from typing import List, Dict, Any, Optional
from app.rag.embedder import get_embedder
from app.rag.chunker import DocumentChunker
from app.core.supabase_client import get_supabase
from app.core.logging import logger
from pgvector import Vec

class RetrievalResult:
    """Result from semantic search."""

    def __init__(
        self,
        chunk_id: str,
        chunk_text: str,
        document_id: str,
        document_type: str,
        similarity: float,
        metadata: Dict[str, Any]
    ):
        self.chunk_id = chunk_id
        self.chunk_text = chunk_text
        self.document_id = document_id
        self.document_type = document_type
        self.similarity = similarity
        self.metadata = metadata

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "chunk_text": self.chunk_text,
            "document_id": self.document_id,
            "document_type": self.document_type,
            "similarity": self.similarity,
            "metadata": self.metadata
        }


class RAGRetriever:
    """Retrieval-Augmented Generation search system."""

    def __init__(self, top_k: int = 8, min_similarity: float = 0.5):
        self.top_k = top_k
        self.min_similarity = min_similarity
        self.embedder = get_embedder()
        self.chunker = DocumentChunker()
        self.supabase = None

    async def _get_supabase(self):
        """Get Supabase client (lazy initialization)."""
        if self.supabase is None:
            self.supabase = get_supabase()
        return self.supabase

    async def search(
        self,
        query: str,
        document_types: Optional[List[str]] = None,
        project_id: Optional[str] = None,
        top_k: Optional[int] = None
    ) -> List[RetrievalResult]:
        """Semantic search for relevant document chunks.

        Args:
            query: Search query
            document_types: Filter by document type (pdd, methodology, news, etc.)
            project_id: Filter by project ID
            top_k: Number of results to return (overrides default)

        Returns:
            List of retrieval results ranked by similarity
        """
        k = top_k or self.top_k

        # Embed query
        query_embedding = await self.embedder.embed_query(query)

        # Build query with vector similarity search
        supabase = await self._get_supabase()

        # Build the SQL query for vector search
        sql = """
        SELECT
            e.id as chunk_id,
            e.chunk_text,
            e.document_id,
            d.document_type,
            d.metadata,
            1 - (e.embedding <=> $1::vector) as similarity
        FROM embeddings e
        JOIN documents d ON e.document_id = d.id
        WHERE 1 - (e.embedding <=> $1::vector) >= $2
        """

        params = [query_embedding, self.min_similarity]
        param_idx = 3

        # Add filters
        if document_types:
            placeholders = ",".join([f"${param_idx + i}" for i in range(len(document_types))])
            sql += f" AND d.document_type IN ({placeholders})"
            params.extend(document_types)
            param_idx += len(document_types)

        if project_id:
            sql += f" AND d.project_id = ${param_idx}"
            params.append(project_id)
            param_idx += 1

        sql += f" ORDER BY similarity DESC LIMIT {k}"

        # Execute search
        result = supabase.rpc('execute_sql', {"query": sql, "params": params})

        if result.data:
            return [
                RetrievalResult(
                    chunk_id=row["chunk_id"],
                    chunk_text=row["chunk_text"],
                    document_id=row["document_id"],
                    document_type=row["document_type"],
                    similarity=row["similarity"],
                    metadata=row.get("metadata", {})
                )
                for row in result.data
            ]

        return []

    async def index_document(
        self,
        content: str,
        document_type: str,
        project_id: Optional[str] = None,
        title: Optional[str] = None,
        source_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Add a document to the RAG index.

        Args:
            content: Document text content
            document_type: Type of document (pdd, methodology, news, etc.)
            project_id: Associated project ID (optional)
            title: Document title
            source_url: Source URL
            metadata: Additional metadata

        Returns:
            Document ID
        """
        # Check for duplicates
        content_hash = self.chunker.compute_hash(content)
        supabase = await self._get_supabase()

        existing = supabase.table("documents").select("id").eq("content_hash", content_hash).execute()
        if existing.data:
            logger.info(f"Document already indexed: {existing.data[0]['id']}")
            return existing.data[0]["id"]

        # Create document record
        doc_data = {
            "content_hash": content_hash,
            "document_type": document_type,
            "metadata": metadata or {}
        }

        if project_id:
            doc_data["project_id"] = project_id
        if title:
            doc_data["title"] = title
        if source_url:
            doc_data["source_url"] = source_url

        doc_result = supabase.table("documents").insert(doc_data).select("id").execute()
        document_id = doc_result.data[0]["id"]

        # Chunk and embed
        chunks = self.chunker.chunk_text(content)
        logger.info(f"Created {len(chunks)} chunks for document {document_id}")

        # Generate embeddings in batches
        batch_size = 32
        all_embeddings = []

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            embeddings = await self.embedder.embed_texts(batch)
            all_embeddings.extend(embeddings)

        # Insert embeddings
        embedding_records = [
            {
                "document_id": document_id,
                "chunk_index": i,
                "chunk_text": chunk,
                "embedding": emb
            }
            for i, (chunk, emb) in enumerate(zip(chunks, all_embeddings))
        ]

        # Batch insert embeddings
        for i in range(0, len(embedding_records), 100):
            batch = embedding_records[i:i + 100]
            supabase.table("embeddings").insert(batch).execute()

        logger.info(f"Indexed {len(embedding_records)} chunks for document {document_id}")
        return document_id

# Global retriever instance
_retriever = None

def get_retriever() -> RAGRetriever:
    """Get or create global retriever instance."""
    global _retriever
    if _retriever is None:
        _retriever = RAGRetriever()
    return _retriever
