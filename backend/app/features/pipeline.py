# backend/app/features/pipeline.py
"""Feature engineering pipeline for Mode B integrity scoring."""
from typing import Dict, List, Any, Optional
import numpy as np
from datetime import datetime, timedelta
from app.schemas.collectors import ProjectRaw
from app.schemas.satellite import SatelliteFeatures
from app.rag.retrieval import get_retriever
from app.core.logging import logger

class FeatureEngineeringPipeline:
    """Build feature vectors for integrity scoring."""

    def __init__(self):
        self.retriever = get_retriever()
        self.feature_names = [
            # Domain features
            "vintage_year",
            "project_age",
            "credits_issued_total",
            "credits_retired_pct",
            "verification_count",
            "developer_project_count",
            "developer_avg_score",

            # Satellite features
            "ndvi_mean",
            "ndvi_trend",
            "lst_mean",
            "thermal_anomaly_count",
            "forest_cover_pct",
            "forest_loss_ha",

            # RAG features
            "methodology_compliance_score",
            "similar_project_avg_score",
            "news_sentiment_score",

            # Registry features (encoded)
            "registry_verra",
            "registry_gold_standard",
            "registry_acr",
            "registry_car",

            # Project type features (encoded)
            "type_forestation",
            "type_redd",
            "type_afforestation",
            "type_renewables",
            "type_cookstove",

            # Region features (encoded)
            "region_latam",
            "region_africa",
            "region_asia",
            "region_north_america",

            # Methodology age
            "methodology_age_years",
            "methodology_version_major"
        ]

    async def build_features(
        self,
        project: ProjectRaw,
        satellite_features: Optional[SatelliteFeatures] = None,
        developer_info: Optional[Dict[str, Any]] = None
    ) -> np.ndarray:
        """Build feature vector for a project.

        Args:
            project: Raw project data
            satellite_features: Optional satellite data
            developer_info: Optional developer track record

        Returns:
            Feature vector as numpy array (float32)
        """
        features = np.zeros(len(self.feature_names), dtype=np.float32)

        # Domain features
        features[0] = self._extract_vintage_year(project)
        features[1] = self._calculate_project_age(project)
        features[2] = project.credits_issued or 0
        features[3] = self._calculate_retired_pct(project)
        features[4] = developer_info.get("verification_count", 0) if developer_info else 0
        features[5] = developer_info.get("project_count", 0) if developer_info else 0
        features[6] = developer_info.get("avg_score", 0.5) if developer_info else 0.5

        # Satellite features
        if satellite_features:
            features[7] = satellite_features.ndvi_mean or 0
            features[8] = satellite_features.ndvi_trend or 0
            features[9] = satellite_features.lst_mean_kelvin or 298
            features[10] = satellite_features.thermal_anomaly_count or 0
            features[11] = satellite_features.forest_cover_pct or 0
            features[12] = satellite_features.forest_loss_ha or 0

        # RAG features (requires retrieval)
        try:
            rag_features = await self._extract_rag_features(project)
            features[13] = rag_features.get("methodology_compliance", 0.5)
            features[14] = rag_features.get("similar_project_score", 0.5)
            features[15] = rag_features.get("news_sentiment", 0.0)
        except Exception as e:
            logger.warning(f"RAG feature extraction failed: {e}")
            features[13:16] = 0.5  # Default values

        # Registry encoding (one-hot)
        registry_idx = 16
        registry_map = {
            "verra": 0,
            "gold_standard": 1,
            "acr": 2,
            "car": 3
        }
        registry_pos = registry_map.get(project.registry_id, 0)
        features[registry_idx + registry_pos] = 1.0

        # Project type encoding
        type_idx = 20
        type_lower = project.project_type.lower() if project.project_type else ""
        if "forest" in type_lower:
            features[type_idx] = 1.0
        elif "redd" in type_lower:
            features[type_idx + 1] = 1.0
        elif "afforestation" in type_lower:
            features[type_idx + 2] = 1.0
        elif "renewable" in type_lower:
            features[type_idx + 3] = 1.0
        elif "cookstove" in type_lower:
            features[type_idx + 4] = 1.0

        # Region encoding
        region_idx = 25
        if project.country:
            country_lower = project.country.lower()
            if any(c in country_lower for c in ["brazil", "argentina", "mexico", "peru"]):
                features[region_idx] = 1.0
            elif any(c in country_lower for c in ["kenya", "nigeria", "south africa", "ghana"]):
                features[region_idx + 1] = 1.0
            elif any(c in country_lower for c in ["india", "thailand", "vietnam", "indonesia"]):
                features[region_idx + 2] = 1.0
            elif any(c in country_lower for c in ["united states", "canada"]):
                features[region_idx + 3] = 1.0

        # Methodology features
        features[29] = self._calculate_methodology_age(project)
        features[30] = self._extract_methodology_version(project)

        return features

    def _extract_vintage_year(self, project: ProjectRaw) -> float:
        """Extract vintage year (normalized)."""
        if project.vintage_start:
            year = project.vintage_start.year
            # Normalize: 2000 = 0, 2030 = 1
            return max(0.0, min(1.0, (year - 2000) / 30))
        return 0.5  # Default middle value

    def _calculate_project_age(self, project: ProjectRaw) -> float:
        """Calculate project age in years (normalized)."""
        if project.vintage_start:
            age = (datetime.now() - project.vintage_start).days / 365.25
            # Normalize: 0-20 years mapped to 0-1
            return max(0.0, min(1.0, age / 20))
        return 0.0

    def _calculate_retired_pct(self, project: ProjectRaw) -> float:
        """Calculate percentage of credits retired."""
        if project.credits_issued and project.credits_issued > 0:
            return min(1.0, (project.credits_retired or 0) / project.credits_issued)
        return 0.0

    async def _extract_rag_features(self, project: ProjectRaw) -> Dict[str, float]:
        """Extract RAG-based features."""
        features = {}

        # Methodology compliance check
        if project.methodology:
            query = f"methodology requirements {project.methodology} {project.project_type}"
            results = await self.retriever.search(query, document_types=["methodology"], top_k=3)
            if results:
                # Compliance score based on similarity (high similarity = good compliance)
                features["methodology_compliance"] = max(r.similarity for r in results)
            else:
                features["methodology_compliance"] = 0.5
        else:
            features["methodology_compliance"] = 0.3

        # Similar project score
        query = f"{project.project_type} {project.country} integrity score"
        results = await self.retriever.search(query, document_types=["pdd"], top_k=5)
        features["similar_project_score"] = 0.5  # Would need actual scores from RAG

        # News sentiment
        query = f"{project.name} {project.developer} carbon project news"
        results = await self.retriever.search(query, document_types=["news"], top_k=3)
        features["news_sentiment"] = 0.0  # Would require sentiment analysis

        return features

    def _calculate_methodology_age(self, project: ProjectRaw) -> float:
        """Calculate methodology age in years (normalized)."""
        # Placeholder: would need methodology data
        return 0.5

    def _extract_methodology_version(self, project: ProjectRaw) -> float:
        """Extract major version number from methodology ID."""
        if project.methodology_id:
            # Extract version number (e.g., VM0007 v3.0 -> 3)
            import re
            match = re.search(r'v(\d+)', project.methodology_id)
            if match:
                version = int(match.group(1))
                return min(1.0, version / 5)  # Normalize to 0-1
        return 0.5

    def get_feature_names(self) -> List[str]:
        """Get list of feature names."""
        return self.feature_names

# Global pipeline instance
_pipeline = None

def get_feature_pipeline() -> FeatureEngineeringPipeline:
    """Get or create global feature pipeline instance."""
    global _pipeline
    if _pipeline is None:
        _pipeline = FeatureEngineeringPipeline()
    return _pipeline
