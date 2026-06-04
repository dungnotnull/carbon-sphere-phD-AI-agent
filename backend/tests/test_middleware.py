# backend/tests/test_middleware.py
import pytest
from fastapi import HTTPException, Request
from app.middleware.api_key_auth import validate_api_key
from unittest.mock import Mock

async def test_validate_api_key_with_missing_key():
    """Missing API key should raise 401."""
    request = Mock(spec=Request)
    request.headers = {}
    with pytest.raises(HTTPException) as exc:
        await validate_api_key(request)
    assert exc.value.status_code == 401
