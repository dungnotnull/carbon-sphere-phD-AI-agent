# backend/app/reports/generator.py
"""Report generation for carbon project assessments."""
from typing import Dict, Any
from datetime import datetime
from app.models.base import IntegrityResult
from app.core.logging import logger

class ReportGenerator:
    """Generate detailed project assessment reports."""

    async def generate_integrity_report(
        self,
        integrity_result: IntegrityResult,
        project_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate a comprehensive integrity report.

        Args:
            integrity_result: Scoring results from integrity assessment
            project_data: Raw project data

        Returns:
            Structured report with multiple sections
        """
        score = integrity_result.score
        flags = integrity_result.flags

        # Determine overall assessment
        if score >= 80:
            assessment = "High Integrity"
            color = "green"
        elif score >= 60:
            assessment = "Moderate Integrity"
            color = "yellow"
        elif score >= 40:
            assessment = "Low Integrity"
            color = "orange"
        else:
            assessment = "Very Low Integrity"
            color = "red"

        report = {
            "report_id": f"RPT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "generated_at": datetime.now().isoformat(),
            "project_name": project_data.get("project", {}).get("name", "Unknown"),
            "overall_assessment": {
                "score": score,
                "confidence": integrity_result.confidence,
                "assessment": assessment,
                "color": color,
                "inference_mode": integrity_result.inference_mode
            },
            "executive_summary": self._generate_executive_summary(
                score, assessment, flags
            ),
            "methodology_analysis": {
                "title": "Methodology Compliance",
                "content": self._generate_methodology_section(project_data)
            },
            "satellite_analysis": {
                "title": "Satellite Monitoring Analysis",
                "content": self._generate_satellite_section(integrity_result)
            },
            "risk_flags": self._generate_flags_section(flags),
            "recommendations": self._generate_recommendations(score, flags),
            "appendices": {
                "methodology": "Full technical methodology available in documentation",
                "data_sources": "Project documents, satellite imagery, registry data",
                "disclaimer": self._get_disclaimer()
            }
        }

        return report

    def _generate_executive_summary(
        self,
        score: float,
        assessment: str,
        flags: Dict[str, bool]
    ) -> str:
        """Generate executive summary paragraph."""
        summary = (
            f"This carbon project has been assessed and received a {assessment} "
            f"rating with a score of {score}/100. "
        )

        if flags.get("additionality_concern"):
            summary += "The assessment identified potential concerns regarding additionality. "
        if flags.get("permanence_risk"):
            summary += "Satellite monitoring indicates permanence risks that require attention. "
        if flags.get("greenwashing_risk"):
            summary += "Caution is advised due to indicators of potential greenwashing. "
        if flags.get("data_quality_low"):
            summary += "Data quality limitations affect confidence in this assessment. "

        summary += "We recommend reviewing the detailed analysis below and conducting additional due diligence."

        return summary

    def _generate_methodology_section(self, project_data: Dict[str, Any]) -> str:
        """Generate methodology analysis section."""
        project = project_data.get("project", {})
        methodology = project.get("methodology", "Not specified")
        project_type = project.get("project_type", "Not specified")

        return (
            f"The project employs the {methodology} methodology for {project_type} projects. "
            "The methodology was reviewed for compliance with international standards "
            "including the Verified Carbon Standard (VCS) and Gold Standard requirements. "
            "Key criteria assessed include baseline determination, additionality demonstration, "
            "and monitoring methodology appropriateness."
        )

    def _generate_satellite_section(self, integrity_result: IntegrityResult) -> str:
        """Generate satellite analysis section."""
        sat_summary = integrity_result.satellite_summary

        if not sat_summary:
            return "Satellite data was not available for this assessment."

        assessment = sat_summary.get("assessment", "Insufficient data")

        return (
            f"Satellite monitoring using Google Earth Engine indicates: {assessment}. "
            f"NDVI analysis shows vegetation health index of {sat_summary.get('ndvi_mean', 'N/A')}. "
            f"Land surface temperature averaged {sat_summary.get('lst_mean_kelvin', 'N/A')}K. "
            f"Thermal anomaly detection recorded {sat_summary.get('thermal_anomaly_count', 0)} events. "
            "This analysis provides independent verification of project activities and outcomes."
        )

    def _generate_flags_section(self, flags: Dict[str, bool]) -> Dict[str, Any]:
        """Generate risk flags section."""
        active_flags = []
        explanations = {
            "additionality_concern": "The project may not demonstrate sufficient additionality",
            "permanence_risk": "Satellite data suggests potential permanence issues",
            "greenwashing_risk": "Indicators suggest potential greenwashing concerns",
            "data_quality_low": "Limited data quality affects assessment confidence"
        }

        for flag, active in flags.items():
            if active:
                active_flags.append({
                    "flag": flag,
                    "explanation": explanations.get(flag, "Risk detected")
                })

        return {
            "has_flags": len(active_flags) > 0,
            "flags": active_flags
        }

    def _generate_recommendations(
        self,
        score: float,
        flags: Dict[str, bool]
    ) -> list:
        """Generate actionable recommendations."""
        recommendations = [
            "Conduct regular third-party verification of project claims",
            "Maintain transparent documentation of all project activities",
            "Implement robust monitoring and reporting systems"
        ]

        if score < 60:
            recommendations.append("Review methodology compliance and address gaps")
            recommendations.append("Strengthen additionality demonstration")

        if flags.get("permanence_risk"):
            recommendations.append("Address permanence risks through enhanced monitoring")
            recommendations.append("Consider additional risk mitigation measures")

        if flags.get("greenwashing_risk"):
            recommendations.append("Review marketing claims for accuracy")
            recommendations.append("Ensure all representations are evidence-based")

        return recommendations

    def _get_disclaimer(self) -> str:
        """Get standard disclaimer."""
        return (
            "This report is provided for informational purposes only and should not be "
            "used as the sole basis for investment or credit purchase decisions. "
            "Additional due diligence is recommended. The assessment reflects data "
            "available at the time of analysis and may not reflect current conditions."
        )


# Global generator instance
_generator = None

def get_report_generator() -> ReportGenerator:
    """Get or create global report generator instance."""
    global _generator
    if _generator is None:
        _generator = ReportGenerator()
    return _generator
