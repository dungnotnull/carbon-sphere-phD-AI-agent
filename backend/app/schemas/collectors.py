"""Pydantic schemas for registry data collection."""

from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import date, datetime


class ProjectRaw(BaseModel):
    """Raw project data from registry."""
    registry_project_id: str
    name: str
    project_type: Optional[str] = None
    methodology: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    coordinates_lat: Optional[float] = None
    coordinates_lon: Optional[float] = None
    area_hectares: Optional[float] = None
    status: Optional[str] = None
    url: Optional[str] = None


class CreditRecord(BaseModel):
    """Credit transaction record."""
    transaction_date: date
    transaction_type: str
    quantity: float
    buyer: Optional[str] = None
    notes: Optional[str] = None
    raw_data: Optional[dict] = Field(default=None, description="Raw data from registry")


class DocumentRef(BaseModel):
    """Document reference."""
    document_type: str
    title: str
    url: str
    publication_date: Optional[date] = None


class CollectorStatus(BaseModel):
    """Collector status information."""
    registry: str
    last_projects_sync: Optional[datetime] = None
    last_credits_sync: Optional[datetime] = None
    total_projects: int = 0
    total_credits: int = 0


class CollectorSyncRequest(BaseModel):
    """Request to trigger collector sync."""
    registry: Optional[str] = Field(default=None, description="None = all registries")
    data_type: Literal["projects", "credits"] = "projects"


class CollectorSyncResponse(BaseModel):
    """Response from collector sync."""
    projects_fetched: int = 0
    credits_fetched: int = 0
    duration_seconds: float
    registries_processed: List[str] = Field(default_factory=list)
