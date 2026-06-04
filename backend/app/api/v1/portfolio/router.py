# backend/app/api/v1/portfolio/router.py
"""Portfolio optimization and scenario analysis API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import Dict, List, Optional
from pydantic import BaseModel

from app.portfolio.optimizer import (
    PortfolioAsset,
    get_portfolio_optimizer,
    get_scenario_modeler
)

router = APIRouter()

# Request/Response models
class PortfolioOptimizationRequest(BaseModel):
    assets: List[PortfolioAsset]
    budget: float
    constraints: Optional[Dict] = None

class ScenarioAnalysisRequest(BaseModel):
    portfolio: List[Dict]
    scenario: str = "baseline"

@router.post("/optimize")
async def optimize_portfolio(request: PortfolioOptimizationRequest):
    """Optimize carbon credit portfolio allocation.

    Uses Markowitz Mean-Variance optimization with ESG constraints
    to maximize risk-adjusted returns while meeting diversification requirements.

    Args:
        request: Portfolio optimization request

    Returns:
        Optimized portfolio allocation
    """
    try:
        optimizer = get_portfolio_optimizer()

        result = optimizer.optimize_portfolio(
            assets=request.assets,
            budget=request.budget,
            constraints=request.constraints or {}
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/scenarios")
async def run_scenario_analysis(request: ScenarioAnalysisRequest):
    """Run scenario analysis on portfolio.

    Models portfolio performance under different market scenarios:
    - baseline: Current market conditions
    - bull_case: Price increases, strong demand
    - bear_case: Price declines, weak demand
    - regulatory_shock: Policy changes affecting market
    - tech_breakthrough: New methodologies increase supply

    Args:
        request: Scenario analysis request

    Returns:
        Scenario impact analysis
    """
    try:
        modeler = get_scenario_modeler()

        result = modeler.run_scenario_analysis(
            portfolio=request.portfolio,
            scenario=request.scenario
        )

        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/scenarios")
async def list_scenarios():
    """List available market scenarios."""
    modeler = get_scenario_modeler()
    return {
        "scenarios": list(modeler.scenarios.keys()),
        "descriptions": {
            "baseline": "Current market conditions",
            "bull_case": "Strong demand, price appreciation",
            "bear_case": "Weak demand, price decline",
            "regulatory_shock": "Policy changes affect market",
            "tech_breakthrough": "New methodologies increase supply"
        }
    }
