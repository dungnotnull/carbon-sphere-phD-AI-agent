"""Models package - dual inference mode."""

from app.models.resolver import get_integrity_scorer, get_forecaster, get_current_mode, switch_mode
from app.models.base import BaseIntegrityScorer, BaseForecaster, IntegrityResult

__all__ = [
    "get_integrity_scorer",
    "get_forecaster",
    "get_current_mode",
    "switch_mode",
    "BaseIntegrityScorer",
    "BaseForecaster",
    "IntegrityResult"
]
