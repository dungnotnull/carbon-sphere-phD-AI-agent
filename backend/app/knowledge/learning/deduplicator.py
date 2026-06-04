# backend/app/knowledge/processing/deduplicator.py
"""Deduplication system for Knowledge Brain entries."""
import numpy as np
from typing import List
from app.core.logging import logger

class KnowledgeDeduplicator:
    """Detect duplicate knowledge entries using contrastive similarity."""

    def __init__(self, similarity_threshold: float = 0.92):
        self.similarity_threshold = similarity_threshold

    async def is_duplicate(self, content: str, existing_embeddings: List = None) -> bool:
        """Check if content is duplicate of existing entries.

        Args:
            content: New content to check
            existing_embeddings: List of existing embeddings to compare

        Returns:
            True if duplicate detected
        """
        if not existing_embeddings or len(existing_embeddings) == 0:
            return False

        # Embed new content (would use embedder)
        new_embedding = await self._embed_content(content)

        # Check similarity with existing
        for existing in existing_embeddings:
            similarity = self._cosine_similarity(new_embedding, existing)
            if similarity >= self.similarity_threshold:
                logger.info(f"Duplicate detected: {similarity:.3f}")
                return True

        return False

    async def _embed_content(self, content: str) -> List[float]:
        """Embed content for comparison."""
        # Would use BGE-M3 embedder
        # For now, return dummy vector
        return np.random.rand(1024).tolist()

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between vectors."""
        v1 = np.array(vec1)
        v2 = np.array(vec2)

        dot_product = np.dot(v1, v2)
        norm = np.linalg.norm(v1) * np.linalg.norm(v2)

        if norm == 0:
            return 0.0

        return dot_product / norm

class KnowledgeEmbedder:
    """BGE-M3 embedder for knowledge entries."""

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        self.model_name = model_name
        self.model = None
        self._load_lock = None

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for knowledge texts.

        Args:
            texts: List of text chunks

        Returns:
            List of 1024-dim embedding vectors
        """
        await self._load_model()

        # Would use sentence-transformers
        embeddings = []
        for text in texts:
            # Placeholder - would use actual BGE-M3
            embedding = np.random.rand(1024).tolist()
            embeddings.append(embedding)

        return embeddings

    async def _load_model(self):
        """Lazy load the embedding model."""
        # Would load BGE-M3 from HuggingFace
        pass

# Global instances
_deduplicator = None
_embedder = None

def get_deduplicator() -> KnowledgeDeduplicator:
    """Get or create global deduplicator."""
    global _deduplicator
    if _deduplicator is None:
        _deduplicator = KnowledgeDeduplicator()
    return _deduplicator

def get_knowledge_embedder() -> KnowledgeEmbedder:
    """Get or create global knowledge embedder."""
    global _embedder
    if _embedder is None:
        _embedder = KnowledgeEmbedder()
    return _embedder
