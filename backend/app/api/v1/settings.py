# backend/app/api/v1/settings.py
"""Settings and configuration API."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Literal
from app.schemas.common import APIResponse
from app.core.config import settings
from app.models.resolver import switch_mode, get_current_mode
from app.core.logging import logger

router = APIRouter(prefix="/settings", tags=["settings"])


class InferenceModeUpdate(BaseModel):
    """Request body for updating inference mode."""
    mode: Literal["auto", "gpu", "byok"]


@router.get("/", response_model=APIResponse[dict])
async def get_settings():
    """Get current system settings."""
    return APIResponse(data={
        "inference_mode": get_current_mode(),
        "server": settings.get("server", {}),
        "rag": settings.get("rag", {}),
        "gee": settings.get("gee", {})
    })


@router.patch("/inference-mode", response_model=APIResponse[dict])
async def update_inference_mode(update: InferenceModeUpdate):
    """Update the inference mode.

    Args:
        update: Request with new mode

    Returns:
        Updated settings
    """
    try:
        success = await switch_mode(update.mode)

        if not success:
            raise HTTPException(status_code=400, detail=f"Invalid mode: {update.mode}")

        logger.info(f"Inference mode switched to: {update.mode}")

        return APIResponse(data={
            "inference_mode": get_current_mode(),
            "message": f"Successfully switched to {get_current_mode()} mode"
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error switching inference mode: {e}")
        raise HTTPException(status_code=500, detail=f"Mode switch failed: {str(e)}")
