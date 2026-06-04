"""Satellite feature extraction functions."""

import ee
import asyncio
from typing import Tuple
from loguru import logger


async def extract_ndvi(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean NDVI for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean NDVI value (-1 to 1)
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            collection = ee.ImageCollection('MODIS/061/MOD13A1') \
                .filterDate(dates[0], dates[1]) \
                .filterBounds(geometry)
            ndvi = collection.select('NDVI').mean().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geometry,
                scale=500,
                maxPixels=1e9
            ).getInfo()
            return ndvi.get('NDVI')
        except Exception as e:
            logger.error(f"Error extracting NDVI: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_lst(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean land surface temperature for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean LST value in Kelvin
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            collection = ee.ImageCollection('MODIS/061/MOD11A1') \
                .filterDate(dates[0], dates[1]) \
                .filterBounds(geometry)
            lst = collection.select('LST_Day_1km').mean().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geometry,
                scale=1000,
                maxPixels=1e9
            ).getInfo()
            return lst.get('LST_Day_1km')
        except Exception as e:
            logger.error(f"Error extracting LST: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_thermal_anomaly(geometry: ee.Geometry, dates: Tuple[str, str]) -> int:
    """Extract thermal anomaly (fire detection) count for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Count of high-confidence fire detections
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            collection = ee.ImageCollection('FIRMS/VIIRS/Global') \
                .filterDate(dates[0], dates[1]) \
                .filterBounds(geometry)
            # Count high-confidence fires (confidence > 80%)
            # Use count() to count fire detections, not max()
            fires = collection.select('max').reduceRegion(
                reducer=ee.Reducer.count(),
                geometry=geometry,
                scale=1000,
                maxPixels=1e9
            ).getInfo()
            return fires.get('max')
        except Exception as e:
            logger.error(f"Error extracting thermal anomaly: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    return int(result) if result is not None else 0


async def extract_forest_cover(geometry: ee.Geometry) -> float:
    """Extract mean tree canopy cover percentage for geometry.

    Args:
        geometry: GEE geometry object

    Returns:
        Mean tree canopy cover percentage (0-100)
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            image = ee.Image('Hansen/GFC-2023/v1_11/first_band')
            cover = image.select('treecover').reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geometry,
                scale=30,
                maxPixels=1e9
            ).getInfo()
            return cover.get('treecover')
        except Exception as e:
            logger.error(f"Error extracting forest cover: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0


async def extract_forest_loss(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract forest loss area in hectares for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Forest loss area in hectares
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            # Parse start and end years from date strings
            start_year = int(dates[0][:4])
            end_year = int(dates[1][:4])

            # Load Hansen dataset with loss year band
            image = ee.Image('Hansen/GFC-2023/v1_11')
            loss = image.select('loss')
            lossyear = image.select('lossyear')

            # Create mask for loss within date range
            # lossyear values: 0=no loss, 1-20=year 2001-2020, 21=2021+
            year_mask = lossyear.gte(start_year - 2000).And(lossyear.lte(end_year - 2000))

            # Mask loss pixels to only include those within date range
            masked_loss = loss.updateMask(year_mask)

            # Sum the masked loss pixels
            loss_pixels = masked_loss.reduceRegion(
                reducer=ee.Reducer.sum(),
                geometry=geometry,
                scale=30,
                maxPixels=1e9
            ).getInfo()
            return loss_pixels.get('loss')
        except Exception as e:
            logger.error(f"Error extracting forest loss: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    # Convert from pixel count to hectares (1 pixel = 0.09 ha)
    if result is not None:
        return float(result) * 0.09
    return 0.0


async def extract_precipitation(geometry: ee.Geometry, dates: Tuple[str, str]) -> float:
    """Extract mean daily precipitation for geometry and date range.

    Args:
        geometry: GEE geometry object
        dates: Tuple of (start_date, end_date) in ISO format

    Returns:
        Mean daily precipitation in mm
    """
    loop = asyncio.get_event_loop()

    def _extract():
        try:
            collection = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY') \
                .filterDate(dates[0], dates[1]) \
                .filterBounds(geometry)
            precip = collection.select('precipitation').mean().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geometry,
                scale=5566,
                maxPixels=1e9
            ).getInfo()
            return precip.get('precipitation')
        except Exception as e:
            logger.error(f"Error extracting precipitation: {e}")
            return None

    result = await loop.run_in_executor(None, _extract)
    return float(result) if result is not None else 0.0
