"""Tests for GEE client."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import asyncio
import ee
from app.satellite.gee_client import GEEClient, GEEAuthenticationError, GEEQuotaExceeded, GEETimeout


@pytest.mark.asyncio
async def test_gee_client_initialization():
    """Test GEE client initializes with service account."""
    with patch('ee.Initialize') as mock_init, \
         patch('ee.ServiceAccountCredentials') as mock_creds, \
         patch('asyncio.get_event_loop') as mock_loop:

        # Setup mocks
        mock_loop_instance = MagicMock()
        mock_loop.return_value = mock_loop_instance

        # Create a coroutine for run_in_executor
        async def fake_executor():
            return None

        mock_loop_instance.run_in_executor.return_value = asyncio.create_task(fake_executor())

        # Create client
        client = GEEClient(service_account_key_path="test.json")

        # Verify initialization state
        assert client.service_account_key_path == "test.json"
        assert client._initialized is False


@pytest.mark.asyncio
async def test_gee_client_initialize_success():
    """Test successful GEE initialization."""
    with patch('ee.Initialize') as mock_init, \
         patch('ee.ServiceAccountCredentials') as mock_creds, \
         patch('asyncio.get_event_loop') as mock_loop:

        mock_loop_instance = MagicMock()
        mock_loop.return_value = mock_loop_instance

        # Create a coroutine for run_in_executor
        async def fake_executor():
            return None

        mock_loop_instance.run_in_executor.return_value = asyncio.create_task(fake_executor())

        client = GEEClient(service_account_key_path="test.json")
        await client.initialize()

        # Verify the client state changed to initialized
        assert client._initialized is True


@pytest.mark.asyncio
async def test_gee_client_initialize_failure():
    """Test GEE initialization failure raises exception."""
    with patch('ee.Initialize', side_effect=Exception("Auth failed")), \
         patch('ee.ServiceAccountCredentials'), \
         patch('asyncio.get_event_loop') as mock_loop:

        mock_loop_instance = MagicMock()
        mock_loop.return_value = mock_loop_instance

        # Create a failing coroutine for run_in_executor
        async def fake_executor_error():
            raise Exception("Auth failed")

        mock_loop_instance.run_in_executor.return_value = asyncio.create_task(fake_executor_error())

        client = GEEClient(service_account_key_path="test.json")

        with pytest.raises(GEEAuthenticationError, match="GEE authentication failed"):
            await client.initialize()


@pytest.mark.asyncio
async def test_gee_client_ensure_initialized():
    """Test ensure_initialized initializes when not initialized."""
    with patch('ee.Initialize') as mock_init, \
         patch('ee.ServiceAccountCredentials'), \
         patch('asyncio.get_event_loop') as mock_loop, \
         patch.object(GEEClient, '_is_initialized', return_value=False):

        mock_loop_instance = MagicMock()
        mock_loop.return_value = mock_loop_instance

        # Create a coroutine for run_in_executor
        async def fake_executor():
            return None

        mock_loop_instance.run_in_executor.return_value = asyncio.create_task(fake_executor())

        client = GEEClient(service_account_key_path="test.json")
        await client.ensure_initialized()

        assert client._initialized is True


@pytest.mark.asyncio
async def test_gee_client_is_initialized_true():
    """Test _is_initialized returns True when GEE is working."""
    with patch('ee.Image') as mock_image:
        mock_img = MagicMock()
        mock_image.return_value = mock_img
        mock_img.getInfo.return_value = {"test": "data"}

        client = GEEClient(service_account_key_path="test.json")
        result = await client._is_initialized()

        assert result is True


@pytest.mark.asyncio
async def test_gee_client_is_initialized_false():
    """Test _is_initialized returns False when GEE fails."""
    with patch('ee.Image') as mock_image:
        mock_image.side_effect = Exception("Not initialized")

        client = GEEClient(service_account_key_path="test.json")
        result = await client._is_initialized()

        assert result is False


@pytest.mark.asyncio
async def test_gee_retry_on_transient_error():
    """Test that GEE client retries on transient errors."""
    from ee import EEException

    client = GEEClient(service_account_key_path="test.json")
    call_count = 0

    def failing_func():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise EEException("Transient error")
        return "success"

    # This should succeed after retries
    result = await client._call_ee_with_retry(failing_func)
    assert result == "success"
    assert call_count == 3


@pytest.mark.asyncio
async def test_gee_quota_exceeded_detection():
    """Test that quota errors are properly detected and raised."""
    from ee import EEException

    client = GEEClient(service_account_key_path="test.json")

    def quota_exceeded_func():
        raise EEException("Quota exceeded: User rate limit exceeded")

    with pytest.raises(GEEQuotaExceeded, match="GEE quota exceeded"):
        await client._call_ee_with_retry(quota_exceeded_func)


@pytest.mark.asyncio
async def test_gee_timeout_detection():
    """Test that timeout errors are properly detected and raised."""
    from ee import EEException

    client = GEEClient(service_account_key_path="test.json")

    def timeout_func():
        raise EEException("Computation timed out after 300 seconds")

    with pytest.raises(GEETimeout, match="GEE computation timeout"):
        await client._call_ee_with_retry(timeout_func)
