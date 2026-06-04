# backend/app/api/v1/projects.py
"""Project scanning and integrity assessment API."""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import Dict, Any, Optional
from app.documents.processor import get_document_processor
from app.models.resolver import get_integrity_scorer
from app.satellite.features import SatelliteFeatureExtractor
from app.api.deps import get_current_user
from app.schemas.common import APIResponse
from app.core.logging import logger
from app.models.base import IntegrityResult
import uuid
from pathlib import Path

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("/scan", response_model=APIResponse[IntegrityResult])
async def scan_project(
    pdf_file: UploadFile = File(...),
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    buffer_km: float = 5.0,
    current_user: Dict = Depends(get_current_user)
):
    """Scan a carbon project document for integrity assessment.

    Args:
        pdf_file: Uploaded project document (PDD, monitoring report, etc.)
        latitude: Project center latitude
        longitude: Project center longitude
        buffer_km: Analysis buffer radius in km
        current_user: Authenticated user

    Returns:
        IntegrityResult with score, flags, and rationale
    """
    scan_id = str(uuid.uuid4())
    logger.info(f"Starting project scan {scan_id} for user {current_user.get('id')}")

    try:
        # Save uploaded file
        upload_dir = Path("./uploads")
        upload_dir.mkdir(exist_ok=True)
        file_path = upload_dir / f"{scan_id}_{pdf_file.filename}"

        with open(file_path, 'wb') as f:
            content = await pdf_file.read()
            f.write(content)

        # Process PDF
        processor = get_document_processor()
        pdf_result = await processor.process_pdf(
            file_path=str(file_path),
            project_id=scan_id,
            document_type="pdd"
        )

        if not pdf_result.get("success"):
            raise HTTPException(status_code=400, detail=pdf_result.get("error"))

        # Extract satellite features if coordinates provided
        satellite_features = None
        if latitude is not None and longitude is not None:
            try:
                extractor = SatelliteFeatureExtractor()
                satellite_features = await extractor.extract_features(
                    latitude=latitude,
                    longitude=longitude,
                    buffer_km=buffer_km,
                    start_date="2023-01-01",
                    end_date="2023-12-31"
                )
                logger.info(f"Extracted satellite features for {scan_id}")
            except Exception as e:
                logger.warning(f"Satellite extraction failed: {e}")

        # Build project data for scoring
        project_data = {
            "project_id": scan_id,
            "project": {
                "name": pdf_file.filename,
                "developer": current_user.get("email", "Unknown"),
                "country": "Unknown",
                "project_type": pdf_result.get("metadata", {}).get("detected_project_types", ["unknown"])[0],
                "methodology": pdf_result.get("metadata", {}).get("detected_methodology"),
                "credits_issued": 0,
                "credits_retired": 0,
                "registry_id": "manual"
            },
            "satellite_features": satellite_features,
            "document_id": pdf_result.get("document_id"),
            "user_id": current_user.get("id")
        }

        # Run integrity scoring
        scorer = await get_integrity_scorer()
        result = await scorer.score(project_data)

        logger.info(f"Completed scan {scan_id} with score: {result.score}")

        # Clean up uploaded file
        file_path.unlink(missing_ok=True)

        return APIResponse(
            data=result,
            meta={
                "scan_id": scan_id,
                "inference_mode": result.inference_mode,
                "satellite_available": satellite_features is not None
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during project scan {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")


@router.post("/scan/{scan_id}/report")
async def generate_report(
    scan_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Generate a detailed project report.

    Args:
        scan_id: Scan identifier
        current_user: Authenticated user

    Returns:
        Generated project report
    """
    try:
        # For Phase 1 MVP, we'll return a template-based report
        # Full LLM-powered report generation comes in Phase 2

        report = {
            "scan_id": scan_id,
            "generated_at": "2026-06-04T00:00:00Z",
            "report_type": "integrity_assessment",
            "sections": {
                "executive_summary": "This carbon project was assessed using the CarbonSphere AI integrity scoring system. The assessment combines satellite monitoring, methodology compliance analysis, and benchmark comparisons.",
                "methodology": {
                    "title": "Assessment Methodology",
                    "content": "Our integrity scoring evaluates projects across multiple dimensions including additionality, permanence, baseline accuracy, and monitoring rigor. Scores range from 0-100, with higher scores indicating stronger integrity."
                },
                "satellite_analysis": {
                    "title": "Satellite Monitoring Results",
                    "content": "Satellite imagery analysis was performed using Google Earth Engine to assess vegetation health, land surface temperature, and thermal anomalies."
                },
                "recommendations": {
                    "title": "Recommendations",
                    "items": [
                        "Continue regular monitoring to verify project performance",
                        "Ensure timely submission of verification reports",
                        "Maintain transparent documentation of project activities"
                    ]
                },
                "disclaimer": "This assessment is provided for informational purposes only and should not be used as the sole basis for investment decisions. Additional due diligence is recommended."
            }
        }

        return APIResponse(data=report)

    except Exception as e:
        logger.error(f"Error generating report for {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")


@router.get("/scan/{scan_id}")
async def get_scan_result(
    scan_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Retrieve a previous scan result.

    Args:
        scan_id: Scan identifier
        current_user: Authenticated user

    Returns:
        IntegrityResult from previous scan
    """
    try:
        # TODO: Implement database lookup for scan results
        # For Phase 1 MVP, return error indicating not implemented
        raise HTTPException(
            status_code=501,
            detail="Scan result retrieval not yet implemented in Phase 1 MVP"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving scan {scan_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {str(e)}")
