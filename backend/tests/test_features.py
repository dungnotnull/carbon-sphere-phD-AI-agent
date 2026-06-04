"""Tests for satellite feature extraction."""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import asyncio


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_ndvi(mock_get_event_loop):
    """Test NDVI feature extraction."""
    mock_geometry = MagicMock()
    mock_result = {"NDVI": 0.65}

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_result.get('NDVI')
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_ndvi
    result = await extract_ndvi(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0.65


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_ndvi_none_result(mock_get_event_loop):
    """Test NDVI extraction when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_ndvi
    result = await extract_ndvi(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0.0


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_lst(mock_get_event_loop):
    """Test LST feature extraction."""
    mock_geometry = MagicMock()
    mock_result = {"LST_Day_1km": 295.5}

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_result.get('LST_Day_1km')
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_lst
    result = await extract_lst(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 295.5


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_lst_none_result(mock_get_event_loop):
    """Test LST extraction when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_lst
    result = await extract_lst(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0.0


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_thermal_anomaly(mock_get_event_loop):
    """Test thermal anomaly (fire) detection count."""
    mock_geometry = MagicMock()
    mock_result = {"max": 5}  # 5 fire detections counted

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_result.get('max')
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_thermal_anomaly
    result = await extract_thermal_anomaly(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 5


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_thermal_anomaly_none_result(mock_get_event_loop):
    """Test thermal anomaly when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_thermal_anomaly
    result = await extract_thermal_anomaly(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_forest_cover(mock_get_event_loop):
    """Test forest cover extraction."""
    mock_geometry = MagicMock()
    mock_result = {"treecover": 75.5}

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_result.get('treecover')
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_forest_cover
    result = await extract_forest_cover(mock_geometry)
    assert result == 75.5


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_forest_cover_none_result(mock_get_event_loop):
    """Test forest cover when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_forest_cover
    result = await extract_forest_cover(mock_geometry)
    assert result == 0.0


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_forest_loss(mock_get_event_loop):
    """Test forest loss extraction with date range filtering."""
    mock_geometry = MagicMock()
    mock_pixels = 150  # 150 pixels of forest loss within the specified date range

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_pixels
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_forest_loss
    result = await extract_forest_loss(mock_geometry, ("2023-01-01", "2023-12-31"))
    # 150 pixels * 0.09 ha/pixel = 13.5 hectares
    assert result == 13.5


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_forest_loss_none_result(mock_get_event_loop):
    """Test forest loss when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_forest_loss
    result = await extract_forest_loss(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0.0


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_precipitation(mock_get_event_loop):
    """Test precipitation extraction."""
    mock_geometry = MagicMock()
    mock_result = {"precipitation": 5.2}

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = mock_result.get('precipitation')
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_precipitation
    result = await extract_precipitation(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 5.2


@pytest.mark.asyncio
@patch('app.satellite.features.asyncio.get_event_loop')
async def test_extract_precipitation_none_result(mock_get_event_loop):
    """Test precipitation when result is None."""
    mock_geometry = MagicMock()

    mock_loop = AsyncMock()
    mock_loop.run_in_executor.return_value = None
    mock_get_event_loop.return_value = mock_loop

    from app.satellite.features import extract_precipitation
    result = await extract_precipitation(mock_geometry, ("2023-01-01", "2023-12-31"))
    assert result == 0.0
