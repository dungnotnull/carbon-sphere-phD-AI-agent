# backend/app/knowledge/processing/__init__.py
"""Knowledge processing module."""

from app.knowledge.processing.chunker import KnowledgeChunker, KnowledgeClassifier
from app.knowledge.learning.deduplicator import (
    KnowledgeDeduplicator,
    get_deduplicator,
    KnowledgeEmbedder,
    get_knowledge_embedder
)

__all__ = [
    "KnowledgeChunker",
    "KnowledgeClassifier",
    "KnowledgeDeduplicator",
    "get_deduplicator",
    "KnowledgeEmbedder",
    "get_knowledge_embedder"
]
