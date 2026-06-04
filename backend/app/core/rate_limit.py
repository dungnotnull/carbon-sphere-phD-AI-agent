# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request

_limiter: Limiter | None = None

def get_limiter() -> Limiter:
    """Get rate limiter singleton.

    Returns:
        Limiter: Configured rate limiter
    """
    global _limiter
    if _limiter is None:
        _limiter = Limiter(key_func=get_remote_address)
    return _limiter

def get_user_id_from_request(request: Request) -> str:
    """Extract user identifier for rate limiting from request.

    Args:
        request: FastAPI request object

    Returns:
        str: User identifier (email or API key prefix)
    """
    # Try to get from authenticated user first
    if hasattr(request.state, 'user') and request.state.user:
        return request.state.user.get('email', '')

    # Fall back to IP address
    return get_remote_address(request)
