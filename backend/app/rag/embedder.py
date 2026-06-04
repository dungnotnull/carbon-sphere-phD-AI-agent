# backend/app/rag/embedder.py
import asyncio
from typing import List
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import logger
import numpy as np

class Embedder:
    """BGE-M3 embedding model for multilingual document chunking."""

    def __init__(self):
        self.model = None
        self.model_name = settings.get("rag", {}).get("embedding_model", "BAAI/bge-m3")
        self._load_lock = asyncio.Lock()

    async def _load_model(self):
        """Lazy load the embedding model."""
        if self.model is None:
            async with self._load_lock:
                if self.model is None:
                    logger.info(f"Loading embedding model: {self.model_name}")
                    self.model = SentenceTransformer(self.model_name)
                    logger.info("Embedding model loaded successfully")

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of text chunks.

        Args:
            texts: List of text chunks to embed

        Returns:
            List of 1024-dim embedding vectors
        """
        await self._load_model()

        # BGE-M3 works best with instruction-based encoding for retrieval
        instruction = "Represent this document for retrieval:"

        # Prepend instruction to each text
        instructed_texts = [f"{instruction} {text}" for text in texts]

        # Generate embeddings
        embeddings = self.model.encode(
            instructed_texts,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        # Convert to list of floats
        return embeddings.tolist()

    async def embed_query(self, query: str) -> List[float]:
        """Generate embedding for a search query.

        Args:
            query: Search query text

        Returns:
            1024-dim embedding vector
        """
        await self._load_model()

        # Queries use a different instruction
        instruction = "Represent this query for retrieving relevant documents:"
        instructed_query = f"{instruction} {query}"

        embedding = self.model.encode(
            instructed_query,
            normalize_embeddings=True
        )

        return embedding.tolist()

# Global embedder instance
_embedder = None

def get_embedder() -> Embedder:
    """Get or create global embedder instance."""
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
