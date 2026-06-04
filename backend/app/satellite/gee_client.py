"""Google Earth Engine async client."""

import ee
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from typing import Optional
import asyncio
from loguru import logger


class GEEQuotaExceeded(Exception):
    """GEE quota exceeded."""
    pass


class GEEAuthenticationError(Exception):
    """GEE authentication failed."""
    pass


class GEEInvalidGeometry(Exception):
    """Invalid coordinates or buffer size."""
    pass


class GEETimeout(Exception):
    """GEE computation timeout."""
    pass


class GEEClient:
    """Async client for Google Earth Engine."""

    def __init__(self, service_account_key_path: str):
        """Initialize GEE client with service account credentials."""
        self.service_account_key_path = service_account_key_path
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize GEE authentication."""
        if self._initialized:
            return

        try:
            logger.debug(f"Initializing GEE with service account: {self.service_account_key_path}")
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: ee.Initialize(
                    ee.ServiceAccountCredentials(
                        email=None,
                        key_file=self.service_account_key_path
                    )
                )
            )
            self._initialized = True
            logger.info("GEE initialization successful")
        except ee.EEException as e:
            logger.error(f"GEE authentication failed (EEException): {e}")
            raise GEEAuthenticationError(f"GEE authentication failed: {e}")
        except OSError as e:
            logger.error(f"GEE service account file not found: {e}")
            raise GEEAuthenticationError(f"Service account file error: {e}")
        except Exception as e:
            logger.error(f"GEE authentication failed (unexpected): {e}")
            raise GEEAuthenticationError(f"GEE authentication failed: {e}")

    async def _is_initialized(self) -> bool:
        """Check if GEE is initialized."""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: ee.Image(0).getInfo())
            logger.debug("GEE initialization check: already initialized")
            return True
        except ee.EEException:
            logger.debug("GEE initialization check: not initialized (EEException)")
            return False
        except Exception:
            logger.debug("GEE initialization check: not initialized (unexpected error)")
            return False

    async def ensure_initialized(self) -> None:
        """Ensure GEE is initialized."""
        if not await self._is_initialized():
            await self.initialize()

    async def _call_ee_with_retry(self, func: callable) -> any:
        """Execute GEE function with retry logic."""

        @retry(
            stop=stop_after_attempt(5),
            wait=wait_exponential(multiplier=1, min=1, max=60),
            retry=retry_if_exception_type(Exception),
            reraise=True,
            before_sleep=lambda retry_state: logger.debug(f"Retry {retry_state.attempt_number}/5 after error: {retry_state.outcome.exception()}")
        )
        def retry_wrapper():
            """Wrapper with retry logic."""
            return func()

        loop = asyncio.get_event_loop()
        try:
            return await loop.run_in_executor(None, retry_wrapper)
        except Exception as e:
            # With reraise=True, the original exception is raised directly
            error_str = str(e).lower()
            if 'quota' in error_str or 'rate limit' in error_str:
                raise GEEQuotaExceeded(f"GEE quota exceeded: {e}") from e
            elif 'timeout' in error_str or 'timed out' in error_str:
                raise GEETimeout(f"GEE computation timeout: {e}") from e
            raise
