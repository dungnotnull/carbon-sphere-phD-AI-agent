"""Tests for satellite cache logic."""

import pytest
from app.satellite.cache import make_cache_key


def test_cache_key_consistency():
    """Test that same inputs produce same cache key."""
    coords = {"type": "point", "point": [10.0, 20.0]}
    key1 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    key2 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    assert key1 == key2


def test_cache_key_feature_order_doesnt_matter():
    """Test that feature order doesn't affect cache key."""
    coords = {"type": "point", "point": [10.0, 20.0]}
    key1 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["ndvi", "lst"])
    key2 = make_cache_key(coords, "2023-01-01", "2023-12-31", ["lst", "ndvi"])
    assert key1 == key2


def test_cache_key_different_inputs_produce_different_keys():
    """Test that different inputs produce different cache keys."""
    coords1 = {"type": "point", "point": [10.0, 20.0]}
    coords2 = {"type": "point", "point": [11.0, 21.0]}
    key1 = make_cache_key(coords1, "2023-01-01", "2023-12-31", ["ndvi"])
    key2 = make_cache_key(coords2, "2023-01-01", "2023-12-31", ["ndvi"])
    assert key1 != key2
