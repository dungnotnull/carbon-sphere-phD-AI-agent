# backend/app/api/v1/knowledge/router.py
"""Knowledge Brain API endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Optional
from pydantic import BaseModel

from app.knowledge.brain import get_knowledge_brain

router = APIRouter()

# Request/Response models
class SearchRequest(BaseModel):
    query: str
    top_k: int = 10
    min_quality_score: float = 0.3
    category: Optional[str] = None
    time_window_days: Optional[int] = None

class IngestRequest(BaseModel):
    source_type: str  # arxiv, registry, market
    source_config: Optional[Dict] = None

class FeedbackRequest(BaseModel):
    entry_id: str
    feedback_type: str  # user_feedback, prediction_accuracy, retrieval_hit_rate, etc.
    feedback_value: float  # -1 to 1
    context: Optional[Dict] = None

class SearchResult(BaseModel):
    id: str
    title: str
    content: str
    category: str
    quality_score: float
    bandit_score: float
    times_retrieved: int
    times_useful: int
    created_at: str

class IngestResult(BaseModel):
    source: str
    queried: int
    stored: int
    timestamp: str

class FeedbackResult(BaseModel):
    entry_id: str
    previous_quality: float
    new_quality: float
    feedback_type: str
    weight: float

@router.post("/search", response_model=List[SearchResult])
async def search_knowledge(request: SearchRequest):
    """Search knowledge base with semantic search and bandit ranking.

    Args:
        request: Search request with query, filters, and ranking params

    Returns:
        Ranked list of knowledge entries
    """
    try:
        brain = get_knowledge_brain()

        results = await brain.search(
            query=request.query,
            top_k=request.top_k,
            min_quality_score=request.min_quality_score
        )

        return [
            SearchResult(
                id=r.get('id', ''),
                title=r.get('title', ''),
                content=r.get('content', ''),
                category=r.get('category', 'general'),
                quality_score=r.get('quality_score', 0.0),
                bandit_score=r.get('bandit_score', 0.0),
                times_retrieved=r.get('times_retrieved', 0),
                times_useful=r.get('times_useful', 0),
                created_at=r.get('created_at', '')
            )
            for r in results
        ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ingest", response_model=IngestResult)
async def ingest_knowledge(request: IngestRequest):
    """Manually trigger knowledge ingestion from external sources.

    Args:
        request: Ingestion request with source type and config

    Returns:
        Ingestion statistics
    """
    try:
        brain = get_knowledge_brain()

        result = await brain.ingest_source(
            source_type=request.source_type,
            source_config=request.source_config
        )

        return IngestResult(**result)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/feedback", response_model=FeedbackResult)
async def submit_feedback(request: FeedbackRequest):
    """Submit feedback signal for continuous learning.

    Args:
        request: Feedback request with entry ID, type, and value

    Returns:
        Updated quality metrics
    """
    try:
        brain = get_knowledge_brain()

        result = await brain.submit_feedback(
            entry_id=request.entry_id,
            feedback_type=request.feedback_type,
            feedback_value=request.feedback_value,
            context=request.context
        )

        return FeedbackResult(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_knowledge_stats():
    """Get Knowledge Brain system statistics.

    Returns:
        System statistics including LLM usage, entry counts, and learning config
    """
    try:
        brain = get_knowledge_brain()
        stats = await brain.get_stats()
        return stats

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/start")
async def start_knowledge_brain():
    """Start the Knowledge Brain system.

    Returns:
        Startup confirmation
    """
    try:
        brain = get_knowledge_brain()
        await brain.start()
        return {"status": "started", "message": "Knowledge Brain started successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/stop")
async def stop_knowledge_brain():
    """Stop the Knowledge Brain system.

    Returns:
        Shutdown confirmation
    """
    try:
        brain = get_knowledge_brain()
        await brain.stop()
        return {"status": "stopped", "message": "Knowledge Brain stopped"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
