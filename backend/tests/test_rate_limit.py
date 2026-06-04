# backend/tests/test_rate_limit.py
import pytest
from app.core.rate_limit import get_limiter

def test_rate_limiter_initialized():
    """Rate limiter should be initialized."""
    limiter = get_limiter()
    assert limiter is not None
