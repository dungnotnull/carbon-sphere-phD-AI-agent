"""Cache logic for satellite features."""

import hashlib
import json
from datetime import datetime, timedelta
from typing import Optional
from app.schemas.satellite import SatelliteFeatures
from app.core.supabase_client import get_supabase


def make_cache_key(
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: list[str]
) -> str:
    """Generate cache key from inputs.

    Args:
        coordinates: GeoJSON coordinates dict
        date_start: Start date in ISO format
        date_end: End date in ISO format
        features: List of feature names

    Returns:
        SHA-256 hash of inputs
    """
    payload = json.dumps({
        'coordinates': coordinates,
        'start': date_start,
        'end': date_end,
        'features': sorted(features)
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


async def get_cached(key: str) -> Optional[SatelliteFeatures]:
    """Get cached satellite features if available and not expired.

    Args:
        key: Cache key from make_cache_key()

    Returns:
        SatelliteFeatures if cache hit, None if miss
    """
    try:
        supabase = get_supabase()
        result = supabase.table('satellite_cache') \
            .select('*') \
            .eq('coordinates_hash', key) \
            .gte('expires_at', datetime.now().isoformat()) \
            .execute()

        if result.data:
            return SatelliteFeatures(**result.data[0]['features'])
        return None
    except Exception as e:
        # Log error but don't fail - proceed without cache
        print(f"Cache get error: {e}")
        return None


async def store_cached(
    key: str,
    coordinates: dict,
    date_start: str,
    date_end: str,
    features: SatelliteFeatures
) -> None:
    """Store satellite features in cache.

    Args:
        key: Cache key from make_cache_key()
        coordinates: GeoJSON coordinates dict
        date_start: Start date in ISO format
        date_end: End date in ISO format
        features: SatelliteFeatures to cache
    """
    try:
        supabase = get_supabase()
        supabase.table('satellite_cache').insert({
            'coordinates_hash': key,
            'coordinates': coordinates,
            'date_start': date_start,
            'date_end': date_end,
            'features': features.model_dump(),
            'expires_at': (datetime.now() + timedelta(days=7)).isoformat()
        }).execute()
    except Exception as e:
        # Log error but don't fail - cache is optional
        print(f"Cache store error: {e}")
