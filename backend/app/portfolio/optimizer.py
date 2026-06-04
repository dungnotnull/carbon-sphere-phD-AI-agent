# backend/app/portfolio/optimizer.py
"""Portfolio optimization for carbon credit investments."""
from typing import Dict, List, Optional
from pydantic import BaseModel
import numpy as np
from app.core.logging import logger

class PortfolioAsset(BaseModel):
    """Single asset in portfolio."""
    project_id: str
    project_type: str  # ARR, REDD+, etc.
    region: str
    vintage: int
    quantity: int  # Number of credits
    price_per_credit: float
    integrity_score: float
    risk_score: float
    co_benefits: List[str]

class PortfolioOptimization:
    """Optimize carbon credit portfolios using Mean-Variance and ESG constraints."""

    def __init__(self):
        self.risk_free_rate = 0.02  # 2% risk-free rate

    def optimize_portfolio(
        self,
        assets: List[PortfolioAsset],
        budget: float,
        constraints: Optional[Dict] = None
    ) -> Dict:
        """Optimize portfolio allocation using Markowitz Mean-Variance optimization.

        Args:
            assets: Available assets for portfolio
            budget: Total investment budget
            constraints: Portfolio constraints (diversification, ESG, etc.)

        Returns:
            Optimized portfolio allocation
        """
        constraints = constraints or {}

        # Extract asset metrics
        n_assets = len(assets)
        expected_returns = np.array([a.price_per_credit for a in assets])

        # Calculate risk matrix (simplified - would use historical correlation)
        risk_matrix = self._calculate_risk_matrix(assets)

        # Optimize weights
        optimal_weights = self._markowitz_optimization(
            expected_returns,
            risk_matrix,
            budget,
            constraints
        )

        # Build portfolio
        portfolio = self._build_portfolio(assets, optimal_weights, constraints)

        return {
            "portfolio": portfolio,
            "metrics": self._calculate_portfolio_metrics(portfolio),
            "allocation_summary": self._summarize_allocation(portfolio)
        }

    def _calculate_risk_matrix(self, assets: List[PortfolioAsset]) -> np.ndarray:
        """Calculate covariance matrix for assets."""
        # Simplified risk matrix based on project type and region
        n = len(assets)
        matrix = np.zeros((n, n))

        for i in range(n):
            for j in range(n):
                if i == j:
                    # Asset-specific risk
                    matrix[i][j] = assets[i].risk_score ** 2
                else:
                    # Correlation based on project type and region similarity
                    correlation = self._estimate_correlation(assets[i], assets[j])
                    matrix[i][j] = correlation * assets[i].risk_score * assets[j].risk_score

        return matrix

    def _estimate_correlation(self, asset1: PortfolioAsset, asset2: PortfolioAsset) -> float:
        """Estimate correlation between two assets."""
        # Same project type and region = high correlation
        if asset1.project_type == asset2.project_type and asset1.region == asset2.region:
            return 0.8

        # Same project type, different region = medium correlation
        if asset1.project_type == asset2.project_type:
            return 0.4

        # Different project types = low correlation (diversification benefit)
        return 0.1

    def _markowitz_optimization(
        self,
        returns: np.ndarray,
        risk_matrix: np.ndarray,
        budget: float,
        constraints: Dict
    ) -> np.ndarray:
        """Markowitz mean-variance optimization."""
        # Simplified optimization - would use cvxpy or scipy.optimize
        n_assets = len(returns)

        # Equal weight for now (placeholder)
        weights = np.ones(n_assets) / n_assets

        # Apply constraints
        if constraints.get("max_exposure_per_region"):
            weights = self._apply_region_constraint(weights, constraints)

        if constraints.get("min_integrity_score"):
            weights = self._apply_integrity_constraint(weights, constraints)

        # Normalize weights
        weights = weights / weights.sum()

        return weights

    def _apply_region_constraint(self, weights: np.ndarray, constraints: Dict) -> np.ndarray:
        """Apply regional diversification constraint."""
        max_exposure = constraints.get("max_exposure_per_region", 0.3)
        # Simplified: cap any single region exposure
        return np.minimum(weights, max_exposure)

    def _apply_integrity_constraint(self, weights: np.ndarray, constraints: Dict) -> np.ndarray:
        """Apply minimum integrity score constraint."""
        # Would filter out assets below threshold
        return weights

    def _build_portfolio(
        self,
        assets: List[PortfolioAsset],
        weights: np.ndarray,
        constraints: Dict
    ) -> List[Dict]:
        """Build final portfolio allocation."""
        portfolio = []

        for i, (asset, weight) in enumerate(zip(assets, weights)):
            if weight > 0.01:  # Only include assets with >1% allocation
                portfolio.append({
                    "asset": asset.dict(),
                    "weight": round(weight * 100, 2),
                    "allocated_amount": weight * constraints.get("budget", 100000)
                })

        return sorted(portfolio, key=lambda x: x["weight"], reverse=True)

    def _calculate_portfolio_metrics(self, portfolio: List[Dict]) -> Dict:
        """Calculate portfolio-level metrics."""
        if not portfolio:
            return {}

        total_weight = sum(p["weight"] for p in portfolio)
        avg_integrity = sum(p["asset"]["integrity_score"] * p["weight"] for p in portfolio) / total_weight
        avg_risk = sum(p["asset"]["risk_score"] * p["weight"] for p in portfolio) / total_weight

        return {
            "total_assets": len(portfolio),
            "avg_integrity_score": round(avg_integrity, 2),
            "avg_risk_score": round(avg_risk, 2),
            "diversification_score": self._calculate_diversification(portfolio)
        }

    def _calculate_diversification(self, portfolio: List[Dict]) -> float:
        """Calculate portfolio diversification score (0-1)."""
        if not portfolio:
            return 0.0

        # Count unique project types and regions
        project_types = set(p["asset"]["project_type"] for p in portfolio)
        regions = set(p["asset"]["region"] for p in portfolio)

        # Diversification score based on variety
        type_score = min(len(project_types) / 5, 1.0)  # 5+ types = max score
        region_score = min(len(regions) / 5, 1.0)  # 5+ regions = max score

        return (type_score + region_score) / 2

    def _summarize_allocation(self, portfolio: List[Dict]) -> Dict:
        """Summarize portfolio allocation by category."""
        summary = {
            "by_project_type": {},
            "by_region": {},
            "by_vintage": {}
        }

        for position in portfolio:
            asset = position["asset"]
            weight = position["weight"]

            # By project type
            ptype = asset["project_type"]
            summary["by_project_type"][ptype] = summary["by_project_type"].get(ptype, 0) + weight

            # By region
            region = asset["region"]
            summary["by_region"][region] = summary["by_region"].get(region, 0) + weight

            # By vintage
            vintage = asset["vintage"]
            summary["by_vintage"][vintage] = summary["by_vintage"].get(vintage, 0) + weight

        return summary

class ScenarioModeler:
    """Model carbon market scenarios and stress testing."""

    def __init__(self):
        self.scenarios = {
            "baseline": {"price_change": 0.0, "demand_change": 0.0},
            "bull_case": {"price_change": 0.5, "demand_change": 0.3},
            "bear_case": {"price_change": -0.4, "demand_change": -0.2},
            "regulatory_shock": {"price_change": -0.3, "demand_change": -0.4},
            "tech_breakthrough": {"price_change": 0.2, "demand_change": 0.5}
        }

    def run_scenario_analysis(
        self,
        portfolio: List[Dict],
        scenario: str = "baseline"
    ) -> Dict:
        """Run scenario analysis on portfolio.

        Args:
            portfolio: Current portfolio allocation
            scenario: Scenario name to model

        Returns:
            Scenario impact analysis
        """
        if scenario not in self.scenarios:
            raise ValueError(f"Unknown scenario: {scenario}")

        scenario_params = self.scenarios[scenario]

        # Calculate scenario impact
        total_value = sum(p["allocated_amount"] for p in portfolio)
        scenario_value = total_value * (1 + scenario_params["price_change"])

        return {
            "scenario": scenario,
            "parameters": scenario_params,
            "portfolio_value_current": round(total_value, 2),
            "portfolio_value_scenario": round(scenario_value, 2),
            "absolute_change": round(scenario_value - total_value, 2),
            "percent_change": round(scenario_params["price_change"] * 100, 2),
            "recommendations": self._generate_scenario_recommendations(scenario)
        }

    def _generate_scenario_recommendations(self, scenario: str) -> List[str]:
        """Generate recommendations based on scenario."""
        recommendations = {
            "baseline": ["Maintain current allocation", "Monitor market conditions"],
            "bull_case": ["Consider increasing exposure to high-growth regions", "Rebalance to capture upside"],
            "bear_case": ["Increase cash position", "Focus on high-quality assets only"],
            "regulatory_shock": ["Reduce exposure to affected regions", "Diversify across standards"],
            "tech_breakthrough": ["Increase allocation to tech-enabled projects", "Monitor emerging methodologies"]
        }

        return recommendations.get(scenario, [])

# Global instances
_optimizer = None
_modeler = None

def get_portfolio_optimizer() -> PortfolioOptimization:
    """Get or create global portfolio optimizer."""
    global _optimizer
    if _optimizer is None:
        _optimizer = PortfolioOptimization()
    return _optimizer

def get_scenario_modeler() -> ScenarioModeler:
    """Get or create global scenario modeler."""
    global _modeler
    if _modeler is None:
        _modeler = ScenarioModeler()
    return _modeler
