"""Satellite feature extraction API endpoints."""

import ee
from fastapi import APIRouter, HTTPException, status, Depends
from typing import Optional
from loguru import logger
from datetime import datetime
from app.middleware.api_key_auth import validate_api_key

from app.schemas.satellite import (
    SatelliteExtractRequest,
    SatelliteExtractResponse,
    SatelliteFeatures
)
from app.satellite.cache import make_cache_key, get_cached, store_cached
from app.satellite.gee_client import (
    GEEClient,
    GEEAuthenticationError,
    GEEQuotaExceeded,
    GEEInvalidGeometry,
    GEETimeout
)
from app.satellite.features import (
    extract_ndvi,
    extract_lst,
    extract_thermal_anomaly,
    extract_forest_cover,
    extract_forest_loss,
    extract_precipitation
)
from app.core.config import settings


router = APIRouter(prefix="/satellite", tags=["satellite"])


def create_geometry(coordinates: dict) -> ee.Geometry:
    """Create GEE geometry from coordinates.

    Args:
        coordinates: GeoJSON coordinates dict

    Returns:
        ee.Geometry object
    """
    if coordinates["type"] == "point":
        point = coordinates["point"]
        buffer_km = coordinates.get("buffer_km", 10)
        # Create point and buffer
        geom = ee.Geometry.Point(point[0], point[1]).buffer(buffer_km * 1000)
        return geom
    elif coordinates["type"] == "polygon":
        coords = coordinates["polygon"]
        return ee.Geometry.Polygon(coords)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported geometry type: {coordinates['type']}"
        )


async def extract_features(
    gee_client: GEEClient,
    geometry: ee.Geometry,
    dates: tuple[str, str],
    feature_list: list[str]
) -> SatelliteFeatures:
    """Extract requested features from GEE.

    Args:
        gee_client: Initialized GEE client
        geometry: GEE geometry
        dates: Tuple of (start_date, end_date)
        feature_list: List of feature names to extract

    Returns:
        SatelliteFeatures with extracted values
    """
    features = SatelliteFeatures(extracted_at=datetime.now().isoformat())

    for feature_name in feature_list:
        try:
            if feature_name == "ndvi":
                features.ndvi_mean = await extract_ndvi(geometry, dates)
            elif feature_name == "lst":
                features.lst_mean = await extract_lst(geometry, dates)
            elif feature_name == "thermal_anomaly":
                features.thermal_anomaly_count = await extract_thermal_anomaly(geometry, dates)
            elif feature_name == "forest_cover":
                features.forest_cover_pct = await extract_forest_cover(geometry)
            elif feature_name == "forest_loss":
                features.forest_loss_ha = await extract_forest_loss(geometry, dates)
            elif feature_name == "precipitation":
                features.precip_mean = await extract_precipitation(geometry, dates)
            else:
                logger.warning(f"Unknown feature requested: {feature_name}")
        except Exception as e:
            logger.error(f"Error extracting {feature_name}: {e}")
            # Continue with other features even if one fails

    return features


@router.post("/extract", response_model=SatelliteExtractResponse)
async def extract_satellite_features(
    request: SatelliteExtractRequest,
    current_user: dict = Depends(validate_api_key)
) -> SatelliteExtractResponse:
    """Extract satellite features for given coordinates and date range.

    This endpoint validates the API key, checks cache, and extracts features
    from Google Earth Engine if not cached.

    Args:
        request: SatelliteExtractRequest with coordinates, date range, and features
        current_user: Authenticated user from API key

    Returns:
        SatelliteExtractResponse with extracted features and metadata
    """
    error_msg = None
    gee_calls = 0

    # Generate cache key
    cache_key = make_cache_key(
        request.coordinates.model_dump(),
        request.date_range.start_date,
        request.date_range.end_date,
        request.features
    )

    # Check cache first
    cached = await get_cached(cache_key)
    if cached:
        logger.info(f"Cache hit for key: {cache_key[:8]}...")
        return SatelliteExtractResponse(
            data=cached,
            meta={
                "cached": True,
                "gee_calls": 0
            },
            error=None
        )

    # Cache miss - extract from GEE
    logger.info(f"Cache miss for key: {cache_key[:8]}... Extracting from GEE")

    # Get GEE credentials path from config or env
    gee_key_path = settings.get("gee", {}).get("service_account_key_path")
    if not gee_key_path:
        # Try environment variable
        import os
        gee_key_path = os.getenv("GEE_SERVICE_ACCOUNT_KEY_PATH")

    if not gee_key_path:
        error_msg = "GEE credentials not configured"
        logger.error(error_msg)
        return SatelliteExtractResponse(
            data=SatelliteFeatures(extracted_at=datetime.now().isoformat()),
            meta={"cached": False, "gee_calls": 0},
            error=error_msg
        )

    try:
        # Initialize GEE client
        gee_client = GEEClient(service_account_key_path=gee_key_path)
        await gee_client.initialize()

        # Create geometry from coordinates
        geometry = create_geometry(request.coordinates.model_dump())

        # Extract features
        dates = (request.date_range.start_date, request.date_range.end_date)
        features = await extract_features(
            gee_client,
            geometry,
            dates,
            request.features
        )
        gee_calls = len(request.features)

        # Store in cache (fire and forget - don't fail if cache fails)
        await store_cached(
            cache_key,
            request.coordinates.model_dump(),
            request.date_range.start_date,
            request.date_range.end_date,
            features
        )

        return SatelliteExtractResponse(
            data=features,
            meta={
                "cached": False,
                "gee_calls": gee_calls
            },
            error=None
        )

    except GEEAuthenticationError as e:
        error_msg = f"GEE authentication failed: {str(e)}"
        logger.error(error_msg)
    except GEEQuotaExceeded as e:
        error_msg = f"GEE quota exceeded: {str(e)}"
        logger.error(error_msg)
    except GEEInvalidGeometry as e:
        error_msg = f"Invalid geometry: {str(e)}"
        logger.error(error_msg)
    except GEETimeout as e:
        error_msg = f"GEE computation timeout: {str(e)}"
        logger.error(error_msg)
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"Unexpected error during feature extraction: {str(e)}"
        logger.error(error_msg)

    # Return error with empty features
    return SatelliteExtractResponse(
        data=SatelliteFeatures(extracted_at=datetime.now().isoformat()),
        meta={"cached": False, "gee_calls": gee_calls},
        error=error_msg
    )
