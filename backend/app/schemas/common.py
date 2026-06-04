# backend/app/schemas/common.py
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Generic, TypeVar, Optional

T = TypeVar("T")

class APIResponse(BaseModel, Generic[T]):
    """Standard API response wrapper."""
    data: T
    meta: Optional[dict] = Field(default=None, description="Optional metadata")
    error: Optional[str] = Field(default=None, description="Error message if any")

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(description="Service health status")
    version: str = Field(description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
