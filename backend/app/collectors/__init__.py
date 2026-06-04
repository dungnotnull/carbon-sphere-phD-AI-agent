"""Registry data collectors."""

from app.collectors.base import BaseCollector
from app.collectors.verra import VerraCollector
from app.collectors.gold_standard import GoldStandardCollector
from app.collectors.acr import ACRCollector
from app.collectors.car import CARCollector

__all__ = [
    "BaseCollector",
    "VerraCollector",
    "GoldStandardCollector",
    "ACRCollector",
    "CARCollector"
]

# Registry factory
def get_collector(registry_id: str) -> BaseCollector:
    """Get collector instance by registry ID."""
    collectors = {
        "verra": VerraCollector(),
        "gold_standard": GoldStandardCollector(),
        "acr": ACRCollector(),
        "car": CARCollector()
    }
    return collectors.get(registry_id)
