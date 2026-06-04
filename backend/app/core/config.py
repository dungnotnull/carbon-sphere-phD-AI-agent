# backend/app/core/config.py
import yaml
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).parent.parent.parent / "config.yaml"

def load_config() -> dict[str, Any]:
    """Load config.yaml or return defaults."""
    default_config = {
        "inference_mode": "auto",
        "server": {"host": "0.0.0.0", "port": 8000, "log_level": "INFO"},
        "database": {
            "supabase_url": "http://supabase:5432",
            "supabase_key": "postgres"
        },
        "rag": {"embedding_model": "BAAI/bge-m3", "top_k": 8},
        "gee": {
            "service_account_key_path": "./service-account.json",
            "cache_ttl_days": 7,
            "max_retries": 5,
            "retry_max_wait_seconds": 60
        }
    }

    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r") as f:
            user_config = yaml.safe_load(f) or {}
            return _merge_configs(default_config, user_config)
    return default_config

def _merge_configs(default: dict, user: dict) -> dict:
    """Deep merge user config over defaults."""
    result = default.copy()
    for key, value in user.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_configs(result[key], value)
        else:
            result[key] = value
    return result

settings = load_config()
