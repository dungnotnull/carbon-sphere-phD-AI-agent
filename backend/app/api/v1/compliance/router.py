# backend/app/api/v1/compliance/router.py
"""Compliance checking API for CORSIA and EU ETS."""
from fastapi import APIRouter, HTTPException
from typing import Dict, Optional
from pydantic import BaseModel

from app.compliance.corsia import (
    get_corsia_checker,
    get_euts_checker,
    CORSIAEligibility
)

router = APIRouter()

# Request/Response models
class CORSIAEligibilityRequest(BaseModel):
    program: str
    project_type: str
    vintage: int
    verification_status: str
    issuance_date: Optional[str] = None

class CORSIAEmissionRequest(BaseModel):
    baseline_emissions: float
    actual_emissions: float
    sector_growth_factor: float = 1.02

class EUETSComplianceRequest(BaseModel):
    sector: str
    installation_id: str
    verified_emissions: float
    allowances_surrendered: float
    compliance_year: int

@router.post("/corsia/eligibility", response_model=CORSIAEligibility)
async def check_corsia_eligibility(request: CORSIAEligibilityRequest):
    """Check CORSIA eligibility for carbon credits.

    Verifies if credits meet CORSIA requirements for eligible programs,
    project types, vintage, and verification status.

    Args:
        request: CORSIA eligibility check request

    Returns:
        CORSIA eligibility result with status and reasons
    """
    try:
        checker = get_corsia_checker()

        result = checker.check_eligibility(
            program=request.program,
            project_type=request.project_type,
            vintage=request.vintage,
            verification_status=request.verification_status,
            issuance_date=request.issuance_date
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/corsia/emissions")
async def calculate_corsia_emissions(request: CORSIAEmissionRequest):
    """Calculate CORSIA emission reduction requirement.

    Computes offsetting obligation based on baseline emissions,
    actual emissions, and sector growth factors.

    Args:
        request: Emission calculation request

    Returns:
        Emission reduction requirement and compliance status
    """
    try:
        checker = get_corsia_checker()

        result = checker.calculate_emission_reduction_requirement(
            baseline_emissions=request.baseline_emissions,
            actual_emissions=request.actual_emissions,
            sector_growth_factor=request.sector_growth_factor
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/euts/compliance")
async def check_euts_compliance(request: EUETSComplianceRequest):
    """Check EU ETS compliance status.

    Verifies if installation has surrendered sufficient allowances
    to cover verified emissions for the compliance year.

    Args:
        request: EU ETS compliance check request

    Returns:
        Compliance status and recommendations
    """
    try:
        checker = get_euts_checker()

        result = checker.check_compliance(
            sector=request.sector,
            installation_id=request.installation_id,
            verified_emissions=request.verified_emissions,
            allowances_surrendered=request.allowances_surrendered,
            compliance_year=request.compliance_year
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/corsia/eligible-programs")
async def list_corsia_programs():
    """List CORSIA-eligible programs."""
    checker = get_corsia_checker()
    return {
        "eligible_programs": checker.ELIGIBLE_PROGRAMS,
        "eligible_project_types": checker.ELIGIBLE_PROJECT_TYPES
    }

@router.get("/euts/sectors")
async def list_euts_sectors():
    """List EU ETS covered sectors."""
    checker = get_euts_checker()
    return {
        "covered_sectors": checker.SECTORS
    }
