# backend/app/api/v1/agents.py
"""Agent orchestration API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional, List
from app.agents.orchestrator import get_orchestrator
from app.schemas.common import APIResponse
from app.core.logging import logger

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/orchestrate", response_model=APIResponse[dict])
async def orchestrate_agents(
    user_query: str,
    project_data: Optional[Dict[str, Any]] = None,
    agents: Optional[List[str]] = None
):
    """Orchestrate multi-agent workflow for complex analysis.

    Args:
        user_query: Natural language query describing what to analyze
        project_data: Optional project data for analysis
        agents: Optional list of specific agents to run

    Returns:
        Workflow results from all executed agents
    """
    try:
        orchestrator = get_orchestrator()

        result = await orchestrator.orchestrate(
            user_query=user_query,
            project_data=project_data,
            requested_agents=agents
        )

        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail=f"Agent workflow failed: {result['state'].get('errors', [])}"
            )

        return APIResponse(
            data={
                "agents_executed": result["agents_executed"],
                "integrity_result": result["state"].get("integrity_result"),
                "satellite_analysis": result["state"].get("satellite_analysis"),
                "market_intelligence": result["state"].get("forecast_result"),
                "report": result["state"].get("report_draft"),
                "metadata": result["state"].get("metadata")
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent orchestration error: {e}")
        raise HTTPException(status_code=500, detail=f"Orchestration failed: {str(e)}")


@router.get("/agents", response_model=APIResponse[list])
async def list_available_agents():
    """List all available agents and their capabilities."""
    agents = [
        {
            "name": "integrity",
            "description": "Integrity scoring and risk assessment",
            "timeout": 45,
            "capabilities": ["integrity_score", "risk_flags", "scoring_rationale"]
        },
        {
            "name": "satellite_mrv",
            "description": "Satellite-enhanced MRV analysis",
            "timeout": 60,
            "capabilities": ["ndvi_analysis", "trend_detection", "anomaly_detection"]
        },
        {
            "name": "market",
            "description": "Market intelligence and price forecasting",
            "timeout": 30,
            "capabilities": ["price_forecast", "market_trends", "recommendations"]
        },
        {
            "name": "report",
            "description": "Comprehensive report generation",
            "timeout": 60,
            "capabilities": ["executive_summary", "technical_analysis", "recommendations"]
        }
    ]

    return APIResponse(data=agents)
