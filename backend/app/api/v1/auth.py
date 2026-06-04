# backend/app/api/v1/auth.py
from fastapi import APIRouter, HTTPException, status, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.supabase_client import get_supabase
from app.core.security import generate_api_key, hash_api_key, get_key_prefix
from app.core.rate_limit import get_limiter
from app.schemas.auth import RegisterRequest, LoginRequest, RegisterResponse, LoginResponse
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
limiter = get_limiter()

@router.post("/register", response_model=RegisterResponse)
@limiter.limit("3/hour")
async def register(request_data: RegisterRequest, request: Request):
    """Register new user and generate API key."""
    supabase = get_supabase()

    try:
        auth_response = supabase.auth.sign_up(
            email=request_data.email,
            password=request_data.password
        )

        if not auth_response.user or not auth_response.user.id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Registration failed"
            )

        supabase_user_id = auth_response.user.id

        user_response = supabase.table('users').insert({
            'supabase_user_id': supabase_user_id,
            'email': request_data.email
        }).execute()

        if not user_response.data:
            try:
                supabase.auth.admin.delete_user(supabase_user_id)
            except:
                pass
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user record"
            )

        user_id = user_response.data[0]['id']

        api_key = generate_api_key()
        key_hash = hash_api_key(api_key)
        key_prefix = get_key_prefix(api_key)

        supabase.table('api_keys').insert({
            'user_id': user_id,
            'key_hash': key_hash,
            'key_prefix': key_prefix,
            'name': 'Default Key'
        }).execute()

        logger.info(f"User registered: {request_data.email}")

        return RegisterResponse(
            api_key=api_key,
            user_id=user_id,
            message="Save this key - it won't be shown again"
        )

    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        if 'email' in str(e).lower() and ('already' in str(e).lower() or 'exists' in str(e).lower()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed, please try again"
        )
