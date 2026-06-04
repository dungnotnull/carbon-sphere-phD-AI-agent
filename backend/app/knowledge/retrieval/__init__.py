# backend/app/knowledge/retrieval/__init__.py
"""Knowledge retrieval module."""

from app.knowledge.retrieval.searcher import KnowledgeSearcher, get_knowledge_searcher

__all__ = [
    "KnowledgeSearcher",
    "get_knowledge_searcher"
]
