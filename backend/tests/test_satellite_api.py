"""Tests for satellite API endpoints."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.satellite import SatelliteFeatures
from datetime import datetime


@pytest.fixture
def mock_user():
    """Mock authenticated user."""
    return {
        "user_id": "test-user-id",
        "email": "test@example.com"
    }


def create_mock_app_with_auth(mock_user=None):
    """Create app with mocked authentication."""
    from app.middleware.api_key_auth import validate_api_key

    async def mock_validate():
        if mock_user:
            return mock_user
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Invalid API key")

    app.dependency_overrides[validate_api_key] = mock_validate
    return app


def teardown_app():
    """Remove dependency overrides."""
    app.dependency_overrides = {}


@pytest.mark.asyncio
async def test_satellite_extract_cached_hit(mock_user):
    """Test satellite extraction with cache hit."""
    try:
        create_mock_app_with_auth(mock_user)

        # Mock Supabase to return cached data
        mock_supabase = MagicMock()
        mock_result = MagicMock()
        mock_result.data = [{
            'features': {
                'ndvi_mean': 0.65,
                'extracted_at': datetime.now().isoformat()
            }
        }]
        mock_supabase.table.return_value.select.return_value.eq.return_value.gte.return_value.execute.return_value = mock_result

        with patch('app.satellite.cache.get_supabase', return_value=mock_supabase):
            client = TestClient(app)
            response = client.post(
                "/api/v1/satellite/extract",
                json={
                    "coordinates": {
                        "type": "point",
                        "point": [10.0, 20.0],
                        "buffer_km": 10
                    },
                    "date_range": {
                        "start_date": "2023-01-01",
                        "end_date": "2023-12-31"
                    },
                    "features": ["ndvi"]
                },
                headers={"X-API-Key": "test-key"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["data"]["ndvi_mean"] == 0.65
            assert data["meta"]["cached"] is True
            assert data["error"] is None
    finally:
        teardown_app()


@pytest.mark.asyncio
async def test_satellite_extract_cache_miss_no_credentials(mock_user):
    """Test satellite extraction with cache miss and no GEE credentials."""
    try:
        create_mock_app_with_auth(mock_user)

        # Mock Supabase to return no cached data
        mock_supabase = MagicMock()
        mock_result = MagicMock()
        mock_result.data = []  # No cache hit
        mock_supabase.table.return_value.select.return_value.eq.return_value.gte.return_value.execute.return_value = mock_result

        with patch('app.satellite.cache.get_supabase', return_value=mock_supabase), \
             patch('app.api.v1.satellite.settings', {}):  # No GEE config

            client = TestClient(app)
            response = client.post(
                "/api/v1/satellite/extract",
                json={
                    "coordinates": {
                        "type": "point",
                        "point": [10.0, 20.0],
                        "buffer_km": 10
                    },
                    "date_range": {
                        "start_date": "2023-01-01",
                        "end_date": "2023-12-31"
                    },
                    "features": ["ndvi"]
                },
                headers={"X-API-Key": "test-key"}
            )

            # Should return 200 with error message since no GEE credentials
            assert response.status_code == 200
            data = response.json()
            assert data["error"] is not None
            assert "credentials" in data["error"].lower()
            assert data["meta"]["cached"] is False
    finally:
        teardown_app()


@pytest.mark.asyncio
async def test_satellite_extract_invalid_api_key():
    """Test satellite extraction with invalid API key."""
    try:
        create_mock_app_with_auth(None)  # No user = invalid

        client = TestClient(app)
        response = client.post(
            "/api/v1/satellite/extract",
            json={
                "coordinates": {
                    "type": "point",
                    "point": [10.0, 20.0],
                    "buffer_km": 10
                },
                "date_range": {
                    "start_date": "2023-01-01",
                    "end_date": "2023-12-31"
                },
                "features": ["ndvi"]
            },
            headers={"X-API-Key": "invalid-key"}
        )

        assert response.status_code == 401
    finally:
        teardown_app()


@pytest.mark.asyncio
async def test_satellite_extract_missing_api_key():
    """Test satellite extraction without API key."""
    try:
        create_mock_app_with_auth(None)  # No user = invalid

        client = TestClient(app)
        response = client.post(
            "/api/v1/satellite/extract",
            json={
                "coordinates": {
                    "type": "point",
                    "point": [10.0, 20.0],
                    "buffer_km": 10
                },
                "date_range": {
                    "start_date": "2023-01-01",
                    "end_date": "2023-12-31"
                },
                "features": ["ndvi"]
            }
        )

        assert response.status_code == 401
    finally:
        teardown_app()


@pytest.mark.asyncio
async def test_satellite_extract_multiple_features(mock_user):
    """Test satellite extraction with multiple features."""
    try:
        create_mock_app_with_auth(mock_user)

        # Mock Supabase to return cached data
        mock_supabase = MagicMock()
        mock_result = MagicMock()
        mock_result.data = [{
            'features': {
                'ndvi_mean': 0.65,
                'lst_mean': 295.5,
                'extracted_at': datetime.now().isoformat()
            }
        }]
        mock_supabase.table.return_value.select.return_value.eq.return_value.gte.return_value.execute.return_value = mock_result

        with patch('app.satellite.cache.get_supabase', return_value=mock_supabase):
            client = TestClient(app)
            response = client.post(
                "/api/v1/satellite/extract",
                json={
                    "coordinates": {
                        "type": "point",
                        "point": [10.0, 20.0],
                        "buffer_km": 10
                    },
                    "date_range": {
                        "start_date": "2023-01-01",
                        "end_date": "2023-12-31"
                    },
                    "features": ["ndvi", "lst"]
                },
                headers={"X-API-Key": "test-key"}
            )

            assert response.status_code == 200
            data = response.json()
            assert data["data"]["ndvi_mean"] == 0.65
            assert data["data"]["lst_mean"] == 295.5
    finally:
        teardown_app()


@pytest.mark.asyncio
async def test_satellite_extract_gee_error_handling(mock_user):
    """Test satellite extraction with GEE error."""
    try:
        create_mock_app_with_auth(mock_user)

        # Mock Supabase to return no cached data
        mock_supabase = MagicMock()
        mock_result = MagicMock()
        mock_result.data = []  # No cache hit
        mock_supabase.table.return_value.select.return_value.eq.return_value.gte.return_value.execute.return_value = mock_result

        with patch('app.satellite.cache.get_supabase', return_value=mock_supabase), \
             patch('app.satellite.gee_client.GEEClient') as mock_gee_class:

            # Mock GEE authentication error
            from app.satellite.gee_client import GEEAuthenticationError
            mock_client = AsyncMock()
            mock_client.initialize.side_effect = GEEAuthenticationError("GEE authentication failed")
            mock_gee_class.return_value = mock_client

            with patch.dict('app.core.config.settings', {'gee': {'service_account_key_path': '/tmp/test.json'}}):
                client = TestClient(app)
                response = client.post(
                    "/api/v1/satellite/extract",
                    json={
                        "coordinates": {
                            "type": "point",
                            "point": [10.0, 20.0],
                            "buffer_km": 10
                        },
                        "date_range": {
                            "start_date": "2023-01-01",
                            "end_date": "2023-12-31"
                        },
                        "features": ["ndvi"]
                    },
                    headers={"X-API-Key": "test-key"}
                )

                assert response.status_code == 200
                data = response.json()
                assert data["error"] is not None
                assert "GEE" in data["error"] or "authentication" in data["error"].lower()
    finally:
        teardown_app()
