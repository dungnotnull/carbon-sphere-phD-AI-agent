# backend/app/models/auth.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class User(BaseModel):
    """User model matching database schema."""
    id: str
    supabase_user_id: str
    email: str
    created_at: datetime
    updated_at: datetime

class APIKey(BaseModel):
    """API key model matching database schema."""
    id: str
    user_id: str
    key_hash: str
    key_prefix: str
    name: Optional[str] = None
    last_used_at: Optional[datetime] = None
    created_at: datetime
    is_active: bool = True
