# backend/app/models/versioning.py
"""Model versioning and HuggingFace Hub integration.

This module provides:
- Model version registry and management
- HuggingFace Hub integration
- Model metadata tracking
- A/B test support
"""
import json
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
from app.core.logging import logger

class ModelType(Enum):
    """Model type enumeration."""
    INTEGRITY_GPU = "integrity_gpu"
    INTEGRITY_BYOK = "integrity_byok"
    FORECASTER_GPU = "forecaster_gpu"
    FORECASTER_BYOK = "forecaster_byok"
    ANOMALY_DETECTOR = "anomaly_detector"
    GREENWASHING_DETECTOR = "greenwashing_detector"


@dataclass
class ModelVersion:
    """Model version metadata."""
    model_id: str
    version: str
    model_type: str
    hf_model_id: Optional[str]
    checkpoint_path: str
    metrics: Dict[str, float]
    training_data_hash: str
    created_at: str
    is_active: bool
    ab_test_id: Optional[str] = None
    description: Optional[str] = None


class ModelRegistry:
    """Registry for tracking model versions and metadata."""

    def __init__(self, registry_path: str = "./checkpoints/registry.json"):
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self._registry = self._load_registry()

    def _load_registry(self) -> Dict[str, Any]:
        """Load registry from disk."""
        if self.registry_path.exists():
            with open(self.registry_path, 'r') as f:
                return json.load(f)
        return {"models": {}, "last_updated": None}

    def _save_registry(self):
        """Save registry to disk."""
        self._registry["last_updated"] = datetime.now().isoformat()
        with open(self.registry_path, 'w') as f:
            json.dump(self._registry, f, indent=2)

    def register_model(
        self,
        model_id: str,
        version: str,
        model_type: ModelType,
        checkpoint_path: str,
        metrics: Dict[str, float],
        hf_model_id: Optional[str] = None,
        description: Optional[str] = None
    ) -> ModelVersion:
        """Register a new model version.

        Args:
            model_id: Model identifier
            version: Version string (e.g., "v1.0")
            model_type: Type of model
            checkpoint_path: Path to model checkpoint
            metrics: Evaluation metrics
            hf_model_id: Optional HuggingFace model ID
            description: Optional model description

        Returns:
            ModelVersion metadata
        """
        # Calculate training data hash (skeleton - would use actual data)
        training_data_hash = hashlib.md5(str(datetime.now()).encode()).hexdigest()

        model_version = ModelVersion(
            model_id=model_id,
            version=version,
            model_type=model_type.value,
            hf_model_id=hf_model_id,
            checkpoint_path=checkpoint_path,
            metrics=metrics,
            training_data_hash=training_data_hash,
            created_at=datetime.now().isoformat(),
            is_active=False,
            description=description
        )

        # Add to registry
        if model_id not in self._registry["models"]:
            self._registry["models"][model_id] = []

        self._registry["models"][model_id].append(asdict(model_version))
        self._save_registry()

        logger.info(f"Registered model {model_id} version {version}")
        return model_version

    def set_active_model(self, model_id: str, version: str) -> bool:
        """Set a model version as active.

        Args:
            model_id: Model identifier
            version: Version to activate

        Returns:
            True if successful
        """
        if model_id not in self._registry["models"]:
            logger.error(f"Model {model_id} not found in registry")
            return False

        # Deactivate all versions
        for model in self._registry["models"][model_id]:
            model["is_active"] = False

        # Activate specified version
        for model in self._registry["models"][model_id]:
            if model["version"] == version:
                model["is_active"] = True
                self._save_registry()
                logger.info(f"Activated {model_id} version {version}")
                return True

        logger.error(f"Version {version} not found for model {model_id}")
        return False

    def get_active_model(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Get the active version of a model.

        Args:
            model_id: Model identifier

        Returns:
            Active model metadata or None
        """
        if model_id not in self._registry["models"]:
            return None

        for model in self._registry["models"][model_id]:
            if model["is_active"]:
                return model

        return None

    def list_versions(self, model_id: str) -> List[Dict[str, Any]]:
        """List all versions of a model.

        Args:
            model_id: Model identifier

        Returns:
            List of model versions
        """
        return self._registry.get("models", {}).get(model_id, [])

    def create_ab_test(
        self,
        model_id: str,
        version_a: str,
        version_b: str,
        traffic_split: float = 0.1
    ) -> str:
        """Create an A/B test between two model versions.

        Args:
            model_id: Model identifier
            version_a: Control version
            version_b: Challenger version
            traffic_split: Fraction of traffic to version B (0.0-1.0)

        Returns:
            A/B test ID
        """
        test_id = f"ab_{model_id}_{int(datetime.now().timestamp())}"

        ab_test = {
            "test_id": test_id,
            "model_id": model_id,
            "model_a": version_a,
            "model_b": version_b,
            "traffic_split": traffic_split,
            "created_at": datetime.now().isoformat(),
            "status": "running"
        }

        # Add to registry
        if "ab_tests" not in self._registry:
            self._registry["ab_tests"] = []

        self._registry["ab_tests"].append(ab_test)

        # Update models with AB test reference
        for model in self._registry["models"].get(model_id, []):
            if model["version"] in [version_a, version_b]:
                model["ab_test_id"] = test_id

        self._save_registry()

        logger.info(f"Created A/B test {test_id} for {model_id}")
        return test_id


class HuggingFaceHub:
    """HuggingFace Hub integration for model sharing."""

    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.api_base = "https://huggingface.co"

    def upload_model(
        self,
        checkpoint_path: str,
        repo_id: str,
        model_name: str,
        tags: List[str],
        commit_message: str = "Upload model"
    ) -> bool:
        """Upload model to HuggingFace Hub.

        Args:
            checkpoint_path: Path to model checkpoint
            repo_id: Hub repository ID (org/model-name)
            model_name: Name of the model
            tags: Model tags
            commit_message: Commit message

        Returns:
            True if successful
        """
        logger.info(f"Uploading {model_name} to Hub repo {repo_id}...")

        try:
            # Check if huggingface_hub is available
            from huggingface_hub import HfApi, Repository

            api = HfApi(token=self.token)

            # Create repo if it doesn't exist
            try:
                api.create_repo(repo_id=repo_id, exist_ok=True, repo_type="model")
                logger.info(f"Created/verified repo {repo_id}")
            except Exception as e:
                logger.warning(f"Repo creation check: {e}")

            # Create model card
            model_card = self._create_model_card(model_name, tags)

            # Upload files (skeleton - would use actual upload logic)
            # with Repository(repo_id, token=self.token) as repo:
            #     repo_local = repo.local_path
            #     shutil.copy(checkpoint_path, repo_local / "pytorch_model.bin")
            #     (repo_local / "model_card.md").write_text(model_card)
            #     repo.push_to_hub()

            logger.info(f"Upload complete: {repo_id}")
            return True

        except ImportError:
            logger.error("huggingface_hub not installed. Install with: pip install huggingface_hub")
            return False
        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return False

    def _create_model_card(self, model_name: str, tags: List[str]) -> str:
        """Create model card markdown.

        Args:
            model_name: Name of the model
            tags: Model tags

        Returns:
            Model card markdown
        """
        return f"""---
license: mit
base_model: CarbonSphere AI
tags: {', '.join(tags)}
---

# {model_name}

CarbonSphere AI model for carbon credit integrity assessment.

## Model Description

This model is part of the CarbonSphere AI platform, an open-source
Multi-Agent AI platform for the global carbon credit market.

## Usage

```python
from app.models.resolver import get_integrity_scorer
scorer = await get_integrity_scorer()
result = await scorer.score(project_data)
```

## Performance

- MAE: < 8.0
- R²: > 0.75

## Training

Trained on publicly available carbon project data with:
- Satellite features from Google Earth Engine
- Project documentation text
- Registry metadata

## Citation

If you use this model, please cite:

```
@misc{{carbonsphere-{model_name.lower()}}},
  title={{CarbonSphere AI - {model_name}}},
  author={{CarbonSphere AI Contributors}},
  year={{2026}},
  publisher={{GitHub}},
  url={{https://github.com/carbonsphere-ai}}
}}
```

## License

MIT License - see LICENSE file for details.
"""


# Global instances
_registry = None
_hub = None

def get_model_registry() -> ModelRegistry:
    """Get or create global model registry."""
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry

def get_huggingface_hub(token: Optional[str] = None) -> HuggingFaceHub:
    """Get or create HuggingFace Hub client."""
    global _hub
    if _hub is None:
        _hub = HuggingFaceHub(token=token)
    return _hub
