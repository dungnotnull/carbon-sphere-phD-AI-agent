# backend/app/models/resolver.py
"""Dual inference mode resolver - SINGLE ENTRY POINT for all model inference."""
import asyncio
from typing import Dict, Any
from app.core.config import settings
from app.core.logging import logger
from app.models.base import BaseIntegrityScorer, BaseForecaster

# Global instances
_integrity_scorer = None
_forecaster = None
_current_mode = None


def _resolve_mode() -> str:
    """Resolve inference mode from config or auto-detect GPU."""
    config_mode = settings.get("inference_mode", "auto")

    if config_mode in ("gpu", "byok"):
        return config_mode

    # Auto-detect
    try:
        import torch
        if torch.cuda.is_available():
            logger.info("CUDA detected, using GPU mode")
            return "gpu"
    except ImportError:
        pass

    logger.info("No GPU detected, using BYOK mode")
    return "byok"


async def get_integrity_scorer() -> BaseIntegrityScorer:
    """Get integrity scorer for current mode.

    This is the SINGLE ENTRY POINT for integrity scoring.
    Never call Mode A or Mode B scorers directly.
    """
    global _integrity_scorer, _current_mode

    mode = _resolve_mode()

    # Reload if mode changed
    if _current_mode != mode:
        logger.info(f"Switching inference mode to: {mode}")
        _integrity_scorer = None
        _current_mode = mode

    if _integrity_scorer is None:
        if mode == "gpu":
            from app.models.mode_a.integrity import GPUIntegrityScorer
            _integrity_scorer = GPUIntegrityScorer()
            logger.info("Initialized GPU integrity scorer")
        else:
            from app.models.mode_b.integrity import BYOKIntegrityScorer
            _integrity_scorer = BYOKIntegrityScorer()
            logger.info("Initialized BYOK integrity scorer")

    return _integrity_scorer


async def get_forecaster() -> BaseForecaster:
    """Get forecaster for current mode.

    This is the SINGLE ENTRY POINT for price forecasting.
    """
    global _forecaster, _current_mode

    mode = _resolve_mode()

    if _forecaster is None:
        if mode == "gpu":
            from app.models.mode_a.forecasting import GPUForecaster
            _forecaster = GPUForecaster()
        else:
            from app.models.mode_b.forecasting import BYOKForecaster
            _forecaster = BYOKForecaster()

    return _forecaster


def get_current_mode() -> str:
    """Get the current active inference mode."""
    return _current_mode or _resolve_mode()


async def switch_mode(new_mode: str) -> bool:
    """Switch inference mode.

    Args:
        new_mode: "gpu", "byok", or "auto"

    Returns:
        True if successful
    """
    global _integrity_scorer, _forecaster, _current_mode

    if new_mode == "auto":
        new_mode = _resolve_mode()

    if new_mode not in ("gpu", "byok"):
        logger.error(f"Invalid mode: {new_mode}")
        return False

    if new_mode == _current_mode:
        logger.info(f"Already in {new_mode} mode")
        return True

    # Clear instances
    _integrity_scorer = None
    _forecaster = None
    _current_mode = new_mode

    logger.info(f"Switched to {new_mode} mode")
    return True


# Placeholder for Mode A (GPU) - will be implemented in Phase 2
class GPUIntegrityScorer(BaseIntegrityScorer):
    """Placeholder for GPU mode integrity scorer."""

    def __init__(self):
        raise NotImplementedError(
            "GPU mode requires Phase 2 implementation with Prithvi models. "
            "Use BYOK mode or complete Phase 2 GPU model training."
        )

    async def score(self, project_data: Dict[str, Any]):
        raise NotImplementedError("GPU mode not yet implemented")

    @property
    def mode(self) -> str:
        return "gpu"

    @property
    def model_version(self) -> str:
        return "gpu_v1.0"


class GPUForecaster(BaseForecaster):
    """Placeholder for GPU mode forecaster."""

    async def forecast(self, market: str, horizon_days: int):
        raise NotImplementedError("GPU mode not yet implemented")
