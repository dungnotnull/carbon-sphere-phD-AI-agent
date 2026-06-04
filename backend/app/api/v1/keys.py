# backend/app/api/v1/keys.py
from fastapi import APIRouter, HTTPException, status, Depends
from slowapi import Limiter
from app.core.supabase_client import get_supabase
from app.core.security import generate_api_key, hash_api_key, get_key_prefix
from app.core.rate_limit import get_limiter
from app.schemas.auth import APIKeyViewResponse, APIKeyRegenerateResponse
from app.middleware.api_key_auth import validate_api_key
from fastapi import Request
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/keys", tags=["API Keys"])
limiter = get_limiter()

@router.get("", response_model=APIKeyViewResponse)
@limiter.limit("10/minute")
async def view_api_key(
    request: Request,
    current_user: dict = Depends(validate_api_key)
):
    """View current API key information (masked)."""
    supabase = get_supabase()
    user_id = current_user['user_id']

    response = supabase.table('api_keys').select('*').eq(
        'user_id', user_id
    ).eq('is_active', True).execute()

    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API key found"
        )

    key_data = response.data[0]

    return APIKeyViewResponse(
        key_prefix=key_data['key_prefix'],
        created_at=key_data['created_at'],
        last_used_at=key_data.get('last_used_at')
    )

@router.post("/regenerate", response_model=APIKeyRegenerateResponse)
@limiter.limit("1/minute")
async def regenerate_api_key(
    request: Request,
    current_user: dict = Depends(validate_api_key)
):
    """Generate new API key and invalidate old one."""
    supabase = get_supabase()
    user_id = current_user['user_id']

    current_key_response = supabase.table('api_keys').select('id').eq(
        'user_id', user_id
    ).eq('is_active', True).execute()

    if not current_key_response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API key found"
        )

    current_key_id = current_key_response.data[0]['id']

    supabase.table('api_keys').update({
        'is_active': False
    }).eq('id', current_key_id).execute()

    new_api_key = generate_api_key()
    new_key_hash = hash_api_key(new_api_key)
    new_key_prefix = get_key_prefix(new_api_key)

    supabase.table('api_keys').insert({
        'user_id': user_id,
        'key_hash': new_key_hash,
        'key_prefix': new_key_prefix,
        'name': 'Regenerated Key'
    }).execute()

    logger.info(f"API key regenerated for user: {user_id}")

    return APIKeyRegenerateResponse(
        api_key=new_api_key,
        message="Save this key - it won't be shown again"
    )
