# backend/app/models/mode_b/integrity.py
"""Mode B (BYOK) integrity scorer using LightGBM."""
import asyncio
from typing import Dict, Any, Optional
import numpy as np
from datetime import datetime
import lightgbm as lgb
from app.models.base import BaseIntegrityScorer, IntegrityResult
from app.features.pipeline import get_feature_pipeline
from app.satellite.features import SatelliteFeatures
from app.core.config import settings
from app.core.logging import logger
import shap
import os

class BYOKIntegrityScorer(BaseIntegrityScorer):
    """LightGBM-based integrity scorer for CPU BYOK mode."""

    def __init__(self):
        self.pipeline = get_feature_pipeline()
        self.model = None
        self.explainer = None
        self.model_path = "./checkpoints/lgbm_integrity_v1.pkl"
        self._load_lock = asyncio.Lock()

    async def _load_model(self):
        """Lazy load the LightGBM model."""
        if self.model is None:
            async with self._load_lock:
                if self.model is None:
                    try:
                        if os.path.exists(self.model_path):
                            self.model = lgb.Booster(model_file=self.model_path)
                            logger.info(f"Loaded LightGBM model from {self.model_path}")
                        else:
                            logger.warning(f"Model not found at {self.model_path}, using default model")
                            # Create a simple default model for demo
                            self.model = self._create_default_model()
                    except Exception as e:
                        logger.error(f"Error loading model: {e}")
                        self.model = self._create_default_model()

                    # Initialize SHAP explainer
                    try:
                        self.explainer = shap.TreeExplainer(self.model)
                    except Exception as e:
                        logger.warning(f"Could not initialize SHAP explainer: {e}")

    def _create_default_model(self) -> lgb.Booster:
        """Create a default model for demonstration."""
        # This would be trained on real data in production
        # For now, create a simple model that returns moderate scores
        logger.warning("Using default untrained model")
        # Create a minimal model file
        train_data = lgb.Dataset(np.random.rand(10, 31), label=np.random.rand(10) * 100)
        params = {
            'objective': 'regression',
            'metric': 'mse',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.9
        }
        model = lgb.train(params, train_data, num_boost_round=10)
        return model

    async def score(self, project_data: Dict[str, Any]) -> IntegrityResult:
        """Score project integrity using LightGBM.

        Args:
            project_data: Dictionary containing project info, satellite data, etc.

        Returns:
            IntegrityResult with score and explanations
        """
        await self._load_model()

        # Extract project data
        from app.schemas.collectors import ProjectRaw

        project = ProjectRaw(**project_data.get("project", {}))
        satellite = project_data.get("satellite_features")
        developer_info = project_data.get("developer_info", {})

        # Build feature vector
        features = await self.pipeline.build_features(
            project=project,
            satellite_features=satellite,
            developer_info=developer_info
        )

        # Reshape for single prediction
        features_2d = features.reshape(1, -1)

        # Predict score
        raw_score = self.model.predict(features_2d)[0]
        score = max(0.0, min(100.0, raw_score))

        # Calculate confidence (based on feature consistency)
        confidence = self._calculate_confidence(features)

        # Generate flags
        flags = self._generate_flags(features, score)

        # Calculate feature importances
        feature_importances = self._get_feature_importances(features) if self.explainer else None

        # Generate rationale
        rationale = self._generate_rationale(score, flags, feature_importances)

        # Satellite summary
        satellite_summary = self._create_satellite_summary(satellite)

        return IntegrityResult(
            project_id=project_data.get("project_id", "unknown"),
            score=round(score, 1),
            confidence=round(confidence, 2),
            inference_mode="byok",
            flags=flags,
            rationale=rationale,
            satellite_summary=satellite_summary,
            feature_importances=feature_importances,
            generated_at=datetime.utcnow().isoformat(),
            model_version=self.model_version
        )

    def _calculate_confidence(self, features: np.ndarray) -> float:
        """Calculate prediction confidence based on feature completeness."""
        # Check for missing/zero features
        feature_completeness = 1.0 - (np.sum(features == 0) / len(features))
        return max(0.3, min(0.95, feature_completeness))

    def _generate_flags(self, features: np.ndarray, score: float) -> Dict[str, bool]:
        """Generate integrity flags based on features and score."""
        flags = {
            "additionality_concern": False,
            "permanence_risk": False,
            "greenwashing_risk": False,
            "data_quality_low": False
        }

        # Additionality concern: low vintage or high credits without retirement
        if features[0] < 0.3 and features[3] < 0.1:  # Old vintage, low retirement
            flags["additionality_concern"] = True

        # Permanence risk: forest loss or thermal anomalies
        if features[12] > 10 or features[10] > 5:  # Forest loss or thermal anomalies
            flags["permanence_risk"] = True

        # Greenwashing risk: low score with high issuance
        if score < 50 and features[2] > 10000:  # Low score but high credits
            flags["greenwashing_risk"] = True

        # Data quality: low feature completeness
        if np.sum(features == 0) > 10:
            flags["data_quality_low"] = True

        return flags

    def _get_feature_importances(self, features: np.ndarray) -> Dict[str, float]:
        """Calculate SHAP feature importances."""
        try:
            shap_values = self.explainer.shap_values(features.reshape(1, -1))[0]
            feature_names = self.pipeline.get_feature_names()

            # Get absolute SHAP values for ranking
            importances = {name: float(abs(val)) for name, val in zip(feature_names, shap_values)}

            # Normalize to sum to 1
            total = sum(importances.values())
            if total > 0:
                importances = {k: v/total for k, v in importances.items()}

            # Return top 10 features
            sorted_features = sorted(importances.items(), key=lambda x: x[1], reverse=True)[:10]
            return dict(sorted_features)
        except Exception as e:
            logger.error(f"Error calculating SHAP values: {e}")
            return {}

    def _generate_rationale(
        self,
        score: float,
        flags: Dict[str, bool],
        importances: Optional[Dict[str, float]]
    ) -> str:
        """Generate narrative rationale for the score."""
        if score >= 80:
            quality = "high integrity"
        elif score >= 60:
            quality = "moderate integrity"
        elif score >= 40:
            quality = "low integrity"
        else:
            quality = "very low integrity"

        rationale = f"This project demonstrates {quality} (score: {score}/100). "

        # Add key factors
        if importances:
            top_factors = list(importances.keys())[:3]
            rationale += f"Key factors: {', '.join(top_factors)}. "

        # Add flag explanations
        flag_explanations = []
        if flags["additionality_concern"]:
            flag_explanations.append("additionality concerns due to vintage and credit retirement patterns")
        if flags["permanence_risk"]:
            flag_explanations.append("permanence risk indicated by satellite monitoring")
        if flags["greenwashing_risk"]:
            flag_explanations.append("potential greenwashing risk given low score and high issuance")

        if flag_explanations:
            rationale += f"Flags raised: {'; '.join(flag_explanations)}."

        return rationale

    def _create_satellite_summary(self, satellite: Optional[SatelliteFeatures]) -> Optional[Dict[str, Any]]:
        """Create satellite data summary."""
        if not satellite:
            return None

        return {
            "ndvi_mean": satellite.ndvi_mean,
            "ndvi_trend": satellite.ndvi_trend,
            "lst_mean_kelvin": satellite.lst_mean_kelvin,
            "thermal_anomaly_count": satellite.thermal_anomaly_count,
            "forest_cover_pct": satellite.forest_cover_pct,
            "forest_loss_ha": satellite.forest_loss_ha,
            "assessment": self._assess_satellite_health(satellite)
        }

    def _assess_satellite_health(self, satellite: SatelliteFeatures) -> str:
        """Assess ecosystem health from satellite indicators."""
        if satellite.ndvi_mean and satellite.ndvi_mean > 0.6:
            return "healthy vegetation"
        elif satellite.forest_loss_ha and satellite.forest_loss_ha > 10:
            return "significant forest loss detected"
        elif satellite.thermal_anomaly_count and satellite.thermal_anomaly_count > 0:
            return "thermal anomalies present"
        else:
            return "insufficient satellite data"

    @property
    def mode(self) -> str:
        return "byok"

    @property
    def model_version(self) -> str:
        return "lgbm_v1.0"
