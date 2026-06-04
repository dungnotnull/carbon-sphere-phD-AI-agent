"""Integration tests for satellite module (requires real GEE credentials)."""

import pytest
import os
from pathlib import Path
import ee
from app.satellite.gee_client import GEEClient, GEEAuthenticationError
from app.satellite.features import extract_ndvi, extract_lst, extract_thermal_anomaly


def has_gee_credentials() -> bool:
    """Check if GEE service account credentials are available."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    return Path(key_path).exists()


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_gee_authentication_real():
    """Test real GEE authentication with service account."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)

    # Should authenticate successfully
    await client.initialize()
    assert client._initialized is True


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_gee_ensure_initialized_real():
    """Test ensure_initialized with real GEE."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)

    # Should initialize successfully
    await client.ensure_initialized()
    assert client._initialized is True


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_gee_is_initialized_check_real():
    """Test _is_initialized check with real GEE."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)

    # First initialize
    await client.initialize()

    # Then check if initialized
    is_init = await client._is_initialized()
    assert is_init is True


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_extract_ndvi_real():
    """Test real NDVI extraction from GEE."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)
    await client.ensure_initialized()

    # Test with a small region in Amazon rainforest (known for high NDVI)
    point = ee.Geometry.Point([-63.0, -3.5])
    geometry = point.buffer(1000)  # 1km buffer
    dates = ("2023-01-01", "2023-01-31")

    ndvi = await extract_ndvi(geometry, dates)

    # NDVI should be between -1 and 1
    assert -1 <= ndvi <= 1
    # Amazon rainforest should have positive NDVI
    assert ndvi > 0


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_extract_lst_real():
    """Test real LST extraction from GEE."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)
    await client.ensure_initialized()

    # Test with a small region
    point = ee.Geometry.Point([-63.0, -3.5])
    geometry = point.buffer(1000)
    dates = ("2023-01-01", "2023-01-31")

    lst = await extract_lst(geometry, dates)

    # LST should be in reasonable Kelvin range (200-350K)
    assert 200 <= lst <= 350


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_extract_thermal_anomaly_real():
    """Test real thermal anomaly extraction from GEE."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)
    await client.ensure_initialized()

    # Test with a small region
    point = ee.Geometry.Point([-63.0, -3.5])
    geometry = point.buffer(1000)
    dates = ("2023-01-01", "2023-01-31")

    anomaly_count = await extract_thermal_anomaly(geometry, dates)

    # Should return a non-negative integer
    assert isinstance(anomaly_count, int)
    assert anomaly_count >= 0


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_extract_features_multiple_regions_real():
    """Test extracting features from multiple regions."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)
    await client.ensure_initialized()

    # Test two different regions
    regions = [
        (ee.Geometry.Point([-63.0, -3.5]).buffer(1000), "2023-01-01", "2023-01-31"),  # Amazon
        (ee.Geometry.Point([-80.0, 25.0]).buffer(1000), "2023-06-01", "2023-06-30"),  # Florida
    ]

    results = []
    for geometry, start, end in regions:
        ndvi = await extract_ndvi(geometry, (start, end))
        lst = await extract_lst(geometry, (start, end))
        anomaly = await extract_thermal_anomaly(geometry, (start, end))
        results.append({"ndvi": ndvi, "lst": lst, "anomaly": anomaly})

    # All results should be valid
    for result in results:
        assert -1 <= result["ndvi"] <= 1
        assert 200 <= result["lst"] <= 350
        assert result["anomaly"] >= 0


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_gee_invalid_credentials():
    """Test GEE authentication fails with invalid credentials."""
    # Use a non-existent file
    client = GEEClient(service_account_key_path="./non-existent-key.json")

    with pytest.raises(GEEAuthenticationError):
        await client.initialize()


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.skipif(not has_gee_credentials(), reason="GEE credentials not configured")
async def test_extract_ndvi_date_range_edge_cases():
    """Test NDVI extraction with various date ranges."""
    key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH", "./service-account.json")
    client = GEEClient(service_account_key_path=key_path)
    await client.ensure_initialized()

    point = ee.Geometry.Point([-63.0, -3.5])
    geometry = point.buffer(1000)

    # Test single day range
    ndvi_single = await extract_ndvi(geometry, ("2023-01-15", "2023-01-15"))
    assert -1 <= ndvi_single <= 1

    # Test multi-year range
    ndvi_multi_year = await extract_ndvi(geometry, ("2020-01-01", "2023-12-31"))
    assert -1 <= ndvi_multi_year <= 1
