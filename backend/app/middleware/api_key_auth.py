# backend/app/middleware/api_key_auth.py
from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader
from app.core.supabase_client import get_supabase
from app.core.security import hash_api_key

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def validate_api_key(request: Request) -> dict | None:
    """Validate API key from request header and attach user to request state."""
    api_key = await api_key_header(request)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
        )

    key_hash = hash_api_key(api_key)
    supabase = get_supabase()

    response = supabase.table('api_keys').select(
        'user_id',
        'users!inner(email)'
    ).eq('key_hash', key_hash).eq('is_active', True).execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key",
        )

    user_data = response.data[0]
    request.state.user = {
        'user_id': user_data['user_id'],
        'email': user_data['users']['email'],
    }

    supabase.table('api_keys').update({
        'last_used_at': 'now()'
    }).eq('key_hash', key_hash).execute()

    return request.state.user
