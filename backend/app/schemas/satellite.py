"""Pydantic schemas for satellite feature extraction."""

from pydantic import BaseModel, Field
from typing import Literal, Optional
from datetime import datetime


class Coordinates(BaseModel):
    """Coordinates for satellite feature extraction."""
    type: Literal["polygon", "point"]
    polygon: Optional[list[list[float]]] = None
    point: Optional[tuple[float, float]] = None
    buffer_km: Optional[float] = Field(default=10, ge=0.1, le=100)


class DateRange(BaseModel):
    """Date range for time-series extraction."""
    start_date: str
    end_date: str


class SatelliteExtractRequest(BaseModel):
    """Request to extract satellite features."""
    coordinates: Coordinates
    date_range: DateRange
    features: list[Literal[
        "ndvi",
        "lst",
        "thermal_anomaly",
        "forest_cover",
        "forest_loss",
        "precipitation"
    ]]


class SatelliteFeatures(BaseModel):
    """Extracted satellite features."""
    ndvi_mean: Optional[float] = None
    lst_mean: Optional[float] = None
    thermal_anomaly_count: Optional[int] = None
    forest_cover_pct: Optional[float] = None
    forest_loss_ha: Optional[float] = None
    precip_mean: Optional[float] = None
    extracted_at: str


class SatelliteExtractResponse(BaseModel):
    """Response from satellite feature extraction."""
    data: SatelliteFeatures
    meta: dict
    error: Optional[str] = None
