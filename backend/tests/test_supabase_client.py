# backend/tests/test_supabase_client.py
import pytest
from unittest.mock import patch, MagicMock
from app.core.supabase_client import get_supabase

@pytest.mark.asyncio
async def test_supabase_client_initialized():
    """Supabase client should be initialized."""
    mock_client = MagicMock()
    mock_client.auth = MagicMock()

    with patch('app.core.supabase_client.create_client', return_value=mock_client):
        client = get_supabase()
        assert client is not None
        assert hasattr(client, 'auth')
