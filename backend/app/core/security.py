# backend/app/core/security.py
import secrets
import hashlib

def generate_api_key() -> str:
    """Generate a CarbonSphere API key.

    Returns:
        str: API key in format 'cs-{32 random chars}'
    """
    random_part = secrets.token_urlsafe(32)[:32]
    return f"cs-{random_part}"

def hash_api_key(api_key: str) -> str:
    """Hash API key using SHA-256.

    Args:
        api_key: The plaintext API key

    Returns:
        str: Hexadecimal SHA-256 hash
    """
    return hashlib.sha256(api_key.encode()).hexdigest()

def get_key_prefix(api_key: str, length: int = 10) -> str:
    """Extract prefix from API key for display.

    Args:
        api_key: The plaintext API key
        length: Number of characters to extract (default 10)

    Returns:
        str: Key prefix for identification (e.g., 'cs-1234abcd')
    """
    return api_key[:length]
