# backend/app/agents/orchestrator.py
"""LangGraph multi-agent orchestrator for CarbonSphere AI."""
from typing import TypedDict, Dict, List, Optional, Literal
from langgraph.graph import StateGraph, END

class AgentState(TypedDict):
    """Shared state for all agents."""
    project_id: str
    project_data: Dict
    analysis_results: Dict
    satellite_data: Optional[Dict]
    market_data: Optional[Dict]
    regulatory_context: Optional[Dict]
    recommendations: List[Dict]
    confidence: float
    current_agent: str

class MultiAgentOrchestrator:
    """Orchestrates multiple specialized agents for comprehensive analysis."""

    def __init__(self):
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph agent workflow."""
        workflow = StateGraph(AgentState)

        # Add nodes for each agent
        workflow.add_node("integrity_agent", self._integrity_agent)
        workflow.add_node("satellite_agent", self._satellite_agent)
        workflow.add_node("market_agent", self._market_agent)
        workflow.add_node("regulatory_agent", self._regulatory_agent)
        workflow.add_node("synthesizer_agent", self._synthesizer_agent)

        # Define execution flow
        workflow.set_entry_point("integrity_agent")
        workflow.add_edge("integrity_agent", "satellite_agent")
        workflow.add_edge("satellite_agent", "market_agent")
        workflow.add_edge("market_agent", "regulatory_agent")
        workflow.add_edge("regulatory_agent", "synthesizer_agent")
        workflow.add_edge("synthesizer_agent", END)

        return workflow.compile()

    async def _integrity_agent(self, state: AgentState) -> AgentState:
        """Integrity Scoring Agent - evaluates project quality and risk."""
        from app.models.resolver import get_integrity_scorer

        state["current_agent"] = "integrity_agent"

        scorer = await get_integrity_scorer()
        result = scorer.score(state["project_data"])

        state["analysis_results"]["integrity"] = result
        state["confidence"] = result.get("confidence", 0.5)

        return state

    async def _satellite_agent(self, state: AgentState) -> AgentState:
        """Satellite Monitoring Agent - analyzes geospatial data."""
        from app.satellite.gee_client import get_gee_client

        state["current_agent"] = "satellite_agent"

        gee_client = get_gee_client()

        # Get satellite metrics
        project_coords = state["project_data"].get("coordinates", {})
        satellite_data = await gee_client.compute_ndvi(
            project_coords.get("latitude", 0),
            project_coords.get("longitude", 0),
            state["project_data"].get("start_date", "2024-01-01"),
            state["project_data"].get("end_date", "2024-12-31")
        )

        state["satellite_data"] = satellite_data

        # Add satellite-based flags to analysis
        if satellite_data.get("average", 0) < 0.3:
            state["analysis_results"]["satellite_flags"] = ["LOW_VEGETATION_COVER"]

        return state

    async def _market_agent(self, state: AgentState) -> AgentState:
        """Market Intelligence Agent - analyzes pricing and market trends."""
        from app.models.resolver import get_forecaster

        state["current_agent"] = "market_agent"

        forecaster = await get_forecaster()
        market_data = state["project_data"].get("market_context", {})

        forecast = forecaster.forecast(
            project_type=market_data.get("project_type", "ARR"),
            region=market_data.get("region", "global"),
            horizon=market_data.get("horizon", 12)
        )

        state["market_data"] = forecast

        # Add market-based recommendations
        if forecast.get("price", 0) < 10:
            state["recommendations"].append({
                "type": "market",
                "priority": "high",
                "message": "Current market prices are low - consider delaying credit issuance"
            })

        return state

    async def _regulatory_agent(self, state: AgentState) -> AgentState:
        """Regulatory Compliance Agent - checks regulatory requirements."""
        from app.knowledge.brain import get_knowledge_brain

        state["current_agent"] = "regulatory_agent"

        brain = get_knowledge_brain()

        # Search for relevant regulatory knowledge
        project_type = state["project_data"].get("project_type", "ARR")
        regulatory_results = await brain.search(
            query=f"{project_type} regulatory requirements compliance",
            top_k=3,
            min_quality_score=0.5
        )

        state["regulatory_context"] = {
            "applicable_standards": ["ISO 14064", "Verra Standards"],
            "knowledge_references": [r["id"] for r in regulatory_results],
            "compliance_status": "pending_review"
        }

        return state

    async def _synthesizer_agent(self, state: AgentState) -> AgentState:
        """Synthesizer Agent - combines all analysis into final report."""
        state["current_agent"] = "synthesizer_agent"

        # Synthesize findings from all agents
        synthesis = {
            "overall_score": state["analysis_results"]["integrity"].get("score", 50),
            "confidence": state["confidence"],
            "key_findings": [
                f"Integrity Score: {state['analysis_results']['integrity'].get('score', 0)}/100",
                f"Satellite Analysis: {'Healthy' if state['satellite_data'].get('average', 0) > 0.5 else 'Degraded'} vegetation",
                f"Market Outlook: {state['market_data'].get('trend', 'stable')}",
            ],
            "recommendations": state["recommendations"],
            "regulatory_notes": state["regulatory_context"]
        }

        state["analysis_results"]["synthesis"] = synthesis

        return state

    async def analyze(self, project_data: Dict) -> Dict:
        """Run full multi-agent analysis on a project.

        Args:
            project_data: Project information including coordinates, type, and context

        Returns:
            Comprehensive analysis from all agents
        """
        initial_state: AgentState = {
            "project_id": project_data.get("project_id", ""),
            "project_data": project_data,
            "analysis_results": {},
            "satellite_data": None,
            "market_data": None,
            "regulatory_context": None,
            "recommendations": [],
            "confidence": 0.0,
            "current_agent": ""
        }

        final_state = await self.graph.ainvoke(initial_state)

        return final_state["analysis_results"]

# Global orchestrator instance
_orchestrator = None

def get_orchestrator() -> MultiAgentOrchestrator:
    """Get or create global orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = MultiAgentOrchestrator()
    return _orchestrator
