# backend/app/compliance/corsia.py
"""CORSIA (Carbon Offsetting and Reduction Scheme for International Aviation) compliance."""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from enum import Enum

class EligibilityStatus(str, Enum):
    """CORSIA eligibility status."""
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"
    PENDING_REVIEW = "pending_review"
    EXPIRED = "expired"

class CORSIAEligibility(BaseModel):
    """CORSIA eligibility result."""
    status: EligibilityStatus
    eligible_emission_units: List[str]
    ineligible_reasons: List[str]
    valid_from: str
    valid_until: Optional[str]

class CORSIAComplianceChecker:
    """Check CORSIA eligibility for carbon credits."""

    # Eligible programs under CORSIA
    ELIGIBLE_PROGRAMS = [
        "American Carbon Registry (ACR)",
        "ART (Architecture for REDD+ Transactions)",
        "Clean Development Mechanism (CDM)",
        "Gold Standard",
        "Verra (VCS)",
        "Climate Action Reserve (CAR)"
    ]

    # Eligible project types
    ELIGIBLE_PROJECT_TYPES = [
        "Afforestation/Reforestation",
        "REDD+ (Reducing Emissions from Deforestation and Forest Degradation)",
        "Bioenergy with Carbon Capture and Storage (BECCS)",
        "Direct Air Carbon Capture and Storage (DACCS)",
        "Soil Carbon",
        " Sustainable Fuel Production"
    ]

    def check_eligibility(
        self,
        program: str,
        project_type: str,
        vintage: int,
        verification_status: str,
        issuance_date: Optional[str] = None
    ) -> CORSIAEligibility:
        """Check if a credit is eligible under CORSIA rules.

        Args:
            program: Registry program name
            project_type: Type of carbon project
            vintage: Credit vintage year
            verification_status: Verification status (verified, pending, etc.)
            issuance_date: Date of credit issuance (ISO format)

        Returns:
            CORSIA eligibility result
        """
        eligible_units = []
        ineligible_reasons = []

        # Check program eligibility
        if program not in self.ELIGIBLE_PROGRAMS:
            ineligible_reasons.append(f"Program '{program}' is not CORSIA-eligible")
        else:
            eligible_units.append(f"Program '{program}' is eligible")

        # Check project type eligibility
        if project_type not in self.ELIGIBLE_PROJECT_TYPES:
            ineligible_reasons.append(f"Project type '{project_type}' is not CORSIA-eligible")
        else:
            eligible_units.append(f"Project type '{project_type}' is eligible")

        # Check vintage eligibility (must be 2016 or later for Phase 1)
        if vintage < 2016:
            ineligible_reasons.append(f"Vintage {vintage} is before CORSIA cutoff (2016)")
        else:
            eligible_units.append(f"Vintage {vintage} meets CORSIA requirements")

        # Check verification status
        if verification_status.lower() != "verified":
            ineligible_reasons.append(f"Credit not verified (status: {verification_status})")
        else:
            eligible_units.append("Credit is verified")

        # Determine overall status
        if not ineligible_reasons:
            status = EligibilityStatus.ELIGIBLE
        elif len(ineligible_reasons) == 1 and "verified" in ineligible_reasons[0].lower():
            status = EligibilityStatus.PENDING_REVIEW
        elif vintage < 2016:
            status = EligibilityStatus.EXPIRED
        else:
            status = EligibilityStatus.NOT_ELIGIBLE

        return CORSIAEligibility(
            status=status,
            eligible_emission_units=eligible_units,
            ineligible_reasons=ineligible_reasons,
            valid_from=f"{vintage}-01-01",
            valid_until=f"{vintage + 10}-12-31" if status == EligibilityStatus.ELIGIBLE else None
        )

    def calculate_emission_reduction_requirement(
        self,
        baseline_emissions: float,
        actual_emissions: float,
        sector_growth_factor: float = 1.02
    ) -> Dict:
        """Calculate CORSIA emission reduction requirement.

        Args:
            baseline_emissions: 2019-2020 average emissions (tonnes CO2)
            actual_emissions: Current year emissions
            sector_growth_factor: Industry growth factor for baseline adjustment

        Returns:
            Emission reduction requirement and offsetting obligation
        """
        # Adjust baseline for sector growth
        adjusted_baseline = baseline_emissions * sector_growth_factor

        # Calculate offsetting obligation
        if actual_emissions > adjusted_baseline:
            offsetting_obligation = actual_emissions - adjusted_baseline
        else:
            offsetting_obligation = 0

        return {
            "baseline_emissions_tonnes": round(baseline_emissions, 2),
            "adjusted_baseline_tonnes": round(adjusted_baseline, 2),
            "actual_emissions_tonnes": round(actual_emissions, 2),
            "offsetting_obligation_tonnes": round(offsetting_obligation, 2),
            "sector_growth_factor": sector_growth_factor,
            "compliance_status": "compliant" if offsetting_obligation == 0 else "non_compliant"
        }

class EUETSComplianceChecker:
    """EU Emissions Trading System (EU ETS) compliance checker."""

    # EU ETS sectors
    SECTORS = [
        "Power Generation",
        "Aviation (intra-EU flights)",
        "Industrial Processes",
        "Maritime Transport (from 2024)"
    ]

    def check_compliance(
        self,
        sector: str,
        installation_id: str,
        verified_emissions: float,
        allowances_surrendered: float,
        compliance_year: int
    ) -> Dict:
        """Check EU ETS compliance status.

        Args:
            sector: Installation sector
            installation_id: Installation identifier
            verified_emissions: Verified emissions for the year (tonnes CO2)
            allowances_surrendered: Allowances surrendered
            compliance_year: Compliance year

        Returns:
            Compliance status and requirements
        """
        # Check if sector is covered
        sector_covered = sector in self.SECTORS

        # Check surrender obligation
        shortfall = verified_emissions - allowances_surrendered

        return {
            "installation_id": installation_id,
            "compliance_year": compliance_year,
            "sector": sector,
            "sector_covered": sector_covered,
            "verified_emissions_tonnes": round(verified_emissions, 2),
            "allowances_surrendered_tonnes": round(allowances_surrendered, 2),
            "shortfall_tonnes": round(shortfall, 2),
            "compliance_status": "compliant" if shortfall <= 0 else "non_compliant",
            "penalty_tonnes": max(0, shortfall * 100),  # EUR 100 per tonne excess emissions
            "recommendations": self._generate_compliance_recommendations(shortfall)
        }

    def _generate_compliance_recommendations(self, shortfall: float) -> List[str]:
        """Generate compliance recommendations."""
        if shortfall <= 0:
            return ["Installation is compliant", "Continue monitoring emissions"]

        recommendations = [
            f"Surrender additional {shortfall:.2f} tonnes of allowances",
            "Purchase allowances from market or use banked allowances",
            "Review emission reduction strategies"
        ]

        return recommendations

# Global instances
_corsia_checker = None
_euts_checker = None

def get_corsia_checker() -> CORSIAComplianceChecker:
    """Get or create global CORSIA checker."""
    global _corsia_checker
    if _corsia_checker is None:
        _corsia_checker = CORSIAComplianceChecker()
    return _corsia_checker

def get_euts_checker() -> EUETSComplianceChecker:
    """Get or create global EU ETS checker."""
    global _euts_checker
    if _euts_checker is None:
        _euts_checker = EUETSComplianceChecker()
    return _euts_checker
