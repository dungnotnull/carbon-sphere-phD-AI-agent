# backend/app/schemas/auth.py
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class RegisterRequest(BaseModel):
    """Request model for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")

class LoginRequest(BaseModel):
    """Request model for user login."""
    email: EmailStr
    password: str

class RegisterResponse(BaseModel):
    """Response model for successful registration."""
    api_key: str = Field(..., description="API key - save this, won't be shown again")
    user_id: str = Field(..., description="User ID")
    message: str = "Save this key - it won't be shown again"

class LoginResponse(BaseModel):
    """Response model for successful login."""
    access_token: str | None = None  # Supabase session token
    user_id: str
    email: str

class UserResponse(BaseModel):
    """Response model for user profile."""
    user_id: str
    email: str
    created_at: datetime

class APIKeyViewResponse(BaseModel):
    """Response model for viewing API key (masked)."""
    key_prefix: str = Field(..., description="First 10 chars of API key")
    created_at: datetime
    last_used_at: datetime | None = None

class APIKeyRegenerateResponse(BaseModel):
    """Response model for API key regeneration."""
    api_key: str = Field(..., description="New API key - save this")
    message: str = "Save this key - it won't be shown again"
