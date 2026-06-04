# backend/app/models/base.py
"""Base classes for all model implementations."""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel

class IntegrityResult(BaseModel):
    """Output from integrity scoring (same schema for both modes)."""
    project_id: str
    score: float                      # 0-100
    confidence: float                 # 0-1
    inference_mode: str               # "gpu" or "byok"
    flags: Dict[str, bool]            # additionality, permanence, greenwashing, data_quality
    rationale: str                    # narrative explanation
    satellite_summary: Optional[Dict[str, Any]] = None
    feature_importances: Optional[Dict[str, float]] = None
    generated_at: str
    model_version: str

class BaseIntegrityScorer(ABC):
    """Abstract base class for integrity scorers."""

    @abstractmethod
    async def score(self, project_data: Dict[str, Any]) -> IntegrityResult:
        """Score project integrity.

        Args:
            project_data: Project data including documents and coordinates

        Returns:
            IntegrityResult with score, confidence, and flags
        """
        pass

    @property
    @abstractmethod
    def mode(self) -> str:
        """Return mode identifier: 'gpu' or 'byok'."""
        pass

    @property
    @abstractmethod
    def model_version(self) -> str:
        """Return model version string."""
        pass

class BaseForecaster(ABC):
    """Abstract base class for price forecasters."""

    @abstractmethod
    async def forecast(
        self,
        market: str,
        horizon_days: int
    ) -> Dict[str, Any]:
        """Generate price forecast.

        Args:
            market: Market identifier (e.g., "VCM", "EU_ETS")
            horizon_days: Forecast horizon in days

        Returns:
            Forecast with price, volume, confidence intervals
        """
        pass
