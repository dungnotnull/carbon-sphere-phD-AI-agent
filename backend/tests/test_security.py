# backend/tests/test_security.py
import pytest
from app.core.security import generate_api_key, hash_api_key

def test_generate_api_key_format():
    """API key should start with 'cs-' and be 35 chars total."""
    key = generate_api_key()
    assert key.startswith("cs-")
    assert len(key) == 35

def test_hash_api_key_deterministic():
    """Same key should produce same hash."""
    key = "cs-test12345678"
    hash1 = hash_api_key(key)
    hash2 = hash_api_key(key)
    assert hash1 == hash2

def test_hash_api_key_different_for_different_keys():
    """Different keys should produce different hashes."""
    hash1 = hash_api_key("cs-test12345678")
    hash2 = hash_api_key("cs-test87654321")
    assert hash1 != hash2
