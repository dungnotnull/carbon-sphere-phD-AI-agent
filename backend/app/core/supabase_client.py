# backend/app/core/supabase_client.py
from supabase import create_client, Client
from app.core.config import settings

_supabase_client: Client | None = None

def get_supabase() -> Client:
    """Get Supabase client singleton.

    Returns:
        Client: Initialized Supabase client
    """
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(
            supabase_url=settings["database"]["supabase_url"],
            supabase_key=settings["database"]["supabase_key"]
        )
    return _supabase_client
