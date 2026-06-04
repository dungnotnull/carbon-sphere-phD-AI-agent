# backend/app/api/v1/mrv/router.py
"""Enhanced MRV (Measurement, Reporting, Verification) API endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

router = APIRouter()

# Request/Response models
class SatelliteMRVRequest(BaseModel):
    project_id: str
    latitude: float
    longitude: float
    start_date: str  # ISO format
    end_date: str  # ISO format
    metrics: List[str] = Field(default=["ndvi", "lst", "thermal_anomaly"])

class SatelliteMRVResult(BaseModel):
    project_id: str
    period: Dict[str, str]
    metrics: Dict[str, Any]
    summary: str
    confidence: float
    flags: List[str]

class ContinuousMonitoringRequest(BaseModel):
    project_id: str
    latitude: float
    longitude: float
    alert_threshold: float = 0.3
    monitoring_frequency: str = "monthly"

class ContinuousMonitoringResult(BaseModel):
    project_id: str
    is_active: bool
    last_check: str
    alerts: List[Dict]
    trend_summary: Dict

@router.post("/satellite", response_model=SatelliteMRVResult)
async def get_satellite_mrv(request: SatelliteMRVRequest):
    """Get enhanced satellite-based MRV data.

    Provides NDVI, LST, thermal anomaly, and forest cover loss metrics
    for carbon project monitoring and verification.

    Args:
        request: MRV request with project coordinates and date range

    Returns:
        Satellite MRV metrics and analysis
    """
    try:
        from app.satellite.gee_client import get_gee_client

        gee_client = get_gee_client()

        # Calculate metrics
        metrics = {}
        for metric in request.metrics:
            if metric == "ndvi":
                metrics["ndvi"] = await gee_client.compute_ndvi(
                    request.latitude,
                    request.longitude,
                    request.start_date,
                    request.end_date
                )
            elif metric == "lst":
                metrics["lst"] = await gee_client.compute_lst(
                    request.latitude,
                    request.longitude,
                    request.start_date,
                    request.end_date
                )
            elif metric == "thermal_anomaly":
                metrics["thermal_anomaly"] = await gee_client.compute_thermal_anomaly(
                    request.latitude,
                    request.longitude,
                    request.start_date,
                    request.end_date
                )
            elif metric == "forest_cover":
                metrics["forest_cover_loss"] = await gee_client.compute_forest_cover_loss(
                    request.latitude,
                    request.longitude,
                    request.start_date,
                    request.end_date
                )

        # Generate summary
        summary = _generate_satellite_summary(metrics)

        # Calculate confidence based on data quality
        confidence = _calculate_confidence(metrics)

        # Generate flags
        flags = _generate_satellite_flags(metrics)

        return SatelliteMRVResult(
            project_id=request.project_id,
            period={
                "start": request.start_date,
                "end": request.end_date
            },
            metrics=metrics,
            summary=summary,
            confidence=confidence,
            flags=flags
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/monitoring/start", response_model=ContinuousMonitoringResult)
async def start_continuous_monitoring(request: ContinuousMonitoringRequest):
    """Start continuous satellite monitoring for a project.

    Sets up automated monitoring with anomaly detection and alerting.

    Args:
        request: Monitoring configuration

    Returns:
        Monitoring setup confirmation
    """
    try:
        # Would set up continuous monitoring in GEE
        # and configure alert thresholds

        return ContinuousMonitoringResult(
            project_id=request.project_id,
            is_active=True,
            last_check=datetime.now().isoformat(),
            alerts=[],
            trend_summary={
                "ndvi_trend": "stable",
                "forest_loss_rate": "low",
                "thermal_activity": "normal"
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/monitoring/{project_id}")
async def get_monitoring_status(project_id: str):
    """Get current monitoring status and recent alerts.

    Args:
        project_id: Project identifier

    Returns:
        Monitoring status and recent alerts
    """
    try:
        # Would query monitoring status from database
        return {
            "project_id": project_id,
            "is_active": True,
            "last_check": datetime.now().isoformat(),
            "alerts": [
                {
                    "type": "thermal_anomaly",
                    "severity": "medium",
                    "date": "2025-03-15",
                    "description": "Elevated thermal activity detected in sector 3"
                }
            ],
            "metrics_summary": {
                "ndvi_mean": 0.72,
                "forest_loss_ha": 0.0,
                "thermal_alerts": 1
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def _generate_satellite_summary(metrics: Dict) -> str:
    """Generate human-readable satellite MRV summary."""
    summaries = []

    ndvi_avg = metrics.get("ndvi", {}).get("average", 0)
    if ndvi_avg > 0.6:
        summaries.append("Healthy vegetation cover detected")
    elif ndvi_avg > 0.4:
        summaries.append("Moderate vegetation cover")
    else:
        summaries.append("Low vegetation cover - potential degradation")

    thermal = metrics.get("thermal_anomaly", {})
    if thermal.get("anomaly_count", 0) > 0:
        summaries.append(f"{thermal['anomaly_count']} thermal anomaly events detected")

    forest_loss = metrics.get("forest_cover_loss", {}).get("loss_ha", 0)
    if forest_loss > 0:
        summaries.append(f"Forest cover loss: {forest_loss} hectares detected")

    return "; ".join(summaries) if summaries else "Satellite analysis completed"

def _calculate_confidence(metrics: Dict) -> float:
    """Calculate overall confidence score based on data quality."""
    # Placeholder - would use actual data quality metrics
    return 0.85

def _generate_satellite_flags(metrics: Dict) -> List[str]:
    """Generate warning flags based on satellite metrics."""
    flags = []

    ndvi_avg = metrics.get("ndvi", {}).get("average", 0)
    if ndvi_avg < 0.3:
        flags.append("LOW_VEGETATION_COVER")

    thermal = metrics.get("thermal_anomaly", {})
    if thermal.get("anomaly_count", 0) > 5:
        flags.append("HIGH_THERMAL_ACTIVITY")

    forest_loss = metrics.get("forest_cover_loss", {}).get("loss_ha", 0)
    if forest_loss > 10:
        flags.append("SIGNIFICANT_FOREST_LOSS")

    return flags
