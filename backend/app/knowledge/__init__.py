# backend/app/knowledge/__init__.py
"""Knowledge Brain - continuous learning system."""

from app.knowledge.brain import KnowledgeBrain, get_knowledge_brain
from app.knowledge.retrieval.searcher import KnowledgeSearcher, get_knowledge_searcher
from app.knowledge.llm_gateway.gateway import LLMGateway, get_llm_gateway

__all__ = [
    "KnowledgeBrain",
    "get_knowledge_brain",
    "KnowledgeSearcher",
    "get_knowledge_searcher",
    "LLMGateway",
    "get_llm_gateway"
]
