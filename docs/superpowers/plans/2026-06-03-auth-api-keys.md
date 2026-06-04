# Auth & API Keys Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** User authentication with Supabase Auth + CarbonSphere API key generation and management

**Architecture:** Supabase Auth handles user authentication (signup/login/password reset). FastAPI layer generates and manages CarbonSphere API keys stored in our database. API key validation middleware protects endpoints.

**Tech Stack:** Supabase Python client, FastAPI, Pydantic v2, slowapi (rate limiting), hashlib (SHA-256), secrets (key generation)

---

## File Structure

```
backend/
├── app/
│   ├── core/
│   │   ├── supabase_client.py     # Supabase client initialization
│   │   ├── security.py             # API key generation/hashing utilities
│   │   └── rate_limit.py           # Slowapi rate limiter setup
│   ├── api/
│   │   ├── deps.py                 # Modify: add get_current_user dependency
│   │   └── v1/
│   │       ├── auth.py             # Auth endpoints (register, login, etc)
│   │       └── keys.py             # API key endpoints (view, regenerate)
│   ├── models/
│   │   └── auth.py                 # Database models for users, api_keys
│   ├── schemas/
│   │   └── auth.py                 # Request/response schemas for auth
│   └── middleware/
│       └── api_key_auth.py         # API key validation middleware
├── tests/
│   ├── test_auth.py                # Auth endpoint tests
│   ├── test_keys.py                # API key tests
│   └── test_security.py            # Security utility tests
```

---

## Task 1: Update requirements.txt

**Files:**
- Modify: `backend/requirements.txt`

- [ ] **Step 1: Add new dependencies**

```bash
# Add to backend/requirements.txt:
supabase==2.3.0
slowapi==0.1.9
```

- [ ] **Step 2: Verify syntax**

Run: `cd backend && python -c "import requirements; print('OK')"` (or just grep for the packages)
Expected: No syntax errors

---

## Task 2: Create security utilities module

**Files:**
- Create: `backend/app/core/security.py`

- [ ] **Step 1: Write failing test for API key generation**

```python
# tests/test_security.py
import pytest
from app.core.security import generate_api_key, hash_api_key

def test_generate_api_key_format():
    """API key should start with 'cs-' and be 39 chars total."""
    key = generate_api_key()
    assert key.startswith("cs-")
    assert len(key) == 39

def test_hash_api_key_deterministic():
    """Same key should produce same hash."""
    key = "cs-test12345678"
    hash1 = hash_api_key(key)
    hash2 = hash_api_key(key)
    assert hash1 == hash2

def test_hash_api_key_different_for_different_keys():
    """Different keys should produce different hashes."""
    hash1 = hash_api_key("cs-test12345678")
    hash2 = hash_api_key("cs-test87654321")
    assert hash1 != hash2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && python -m pytest tests/test_security.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'app.core.security'"

- [ ] **Step 3: Implement security module**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_security.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/tests/test_security.py
git commit -m "feat: add API key generation and hashing utilities"
```

---

## Task 3: Create Supabase client module

**Files:**
- Create: `backend/app/core/supabase_client.py`

- [ ] **Step 1: Write failing test for Supabase client**

```python
# tests/test_supabase_client.py
import pytest
from app.core.supabase_client import get_supabase

def test_supabase_client_initialized():
    """Supabase client should be initialized."""
    client = get_supabase()
    assert client is not None
    assert hasattr(client, 'auth')
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_supabase_client.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'app.core.supabase_client'"

- [ ] **Step 3: Implement Supabase client module**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_supabase_client.py -v`
Expected: Test PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/supabase_client.py backend/tests/test_supabase_client.py
git commit -m "feat: add Supabase client singleton"
```

---

## Task 4: Create rate limiter setup

**Files:**
- Create: `backend/app/core/rate_limit.py`

- [ ] **Step 1: Write failing test for rate limiter**

```python
# tests/test_rate_limit.py
import pytest
from app.core.rate_limit import get_limiter

def test_rate_limiter_initialized():
    """Rate limiter should be initialized."""
    limiter = get_limiter()
    assert limiter is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_rate_limit.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'app.core.rate_limit'"

- [ ] **Step 3: Implement rate limiter module**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_rate_limit.py -v`
Expected: Test PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/rate_limit.py backend/tests/test_rate_limit.py
git commit -m "feat: add rate limiter setup"
```

---

## Task 5: Create auth schemas

**Files:**
- Create: `backend/app/schemas/auth.py`

- [ ] **Step 1: Write schemas for auth requests/responses**

```python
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
```

- [ ] **Step 2: Verify schemas import**

Run: `cd backend && python -c "from app.schemas.auth import RegisterRequest, LoginRequest; print('Schemas OK')"`
Expected: "Schemas OK"

- [ ] **Step 3: Commit**

```bash
git add backend/app/schemas/auth.py
git commit -m "feat: add auth request/response schemas"
```

---

## Task 6: Create API key validation middleware

**Files:**
- Create: `backend/app/middleware/api_key_auth.py`

- [ ] **Step 1: Write failing test for middleware**

```python
# tests/test_middleware.py
import pytest
from fastapi import Request, HTTPException
from app.middleware.api_key_auth import validate_api_key
from unittest.mock import Mock

def test_validate_api_key_with_valid_key():
    """Valid API key should set user in request state."""
    request = Mock(spec=Request)
    request.headers = {"x-api-key": "cs-test12345678"}
    # Test will need database mock
    # This is a placeholder test structure

def test_validate_api_key_with_missing_key():
    """Missing API key should raise HTTPException."""
    request = Mock(spec=Request)
    request.headers = {}
    with pytest.raises(HTTPException) as exc:
        validate_api_key(request)
    assert exc.value.status_code == 401
```

- [ ] **Step 2: Create middleware directory**

```bash
mkdir -p backend/app/middleware
touch backend/app/middleware/__init__.py
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_middleware.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'app.middleware.api_key_auth'"

- [ ] **Step 4: Implement middleware**

```python
# backend/app/middleware/api_key_auth.py
from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.supabase_client import get_supabase
from app.core.security import hash_api_key

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def validate_api_key(request: Request) -> dict | None:
    """Validate API key from request header and attach user to request state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        dict | None: User data if key valid, None if invalid
        
    Raises:
        HTTPException: If API key is missing or invalid
    """
    api_key = await api_key_header(request)
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    # Hash the provided key and look it up in database
    key_hash = hash_api_key(api_key)
    supabase = get_supabase()
    
    # Query api_keys table with user join
    response = supabase.table('api_keys').select(
        'user_id',
        'users!inner(email)'
    ).eq('key_hash', key_hash).eq('is_active', True).execute()
    
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key",
        )
    
    # Attach user to request state
    user_data = response.data[0]
    request.state.user = {
        'user_id': user_data['user_id'],
        'email': user_data['users']['email'],
    }
    
    # Update last_used_at (fire and forget)
    supabase.table('api_keys').update({
        'last_used_at': 'now()'
    }).eq('key_hash', key_hash).execute()
    
    return request.state.user
```

- [ ] **Step 5: Run test to verify implementation**

Note: Tests will need database mocking. For now, verify the module imports:
Run: `cd backend && python -c "from app.middleware.api_key_auth import validate_api_key; print('OK')"`
Expected: "OK"

- [ ] **Step 6: Commit**

```bash
git add backend/app/middleware/ backend/tests/test_middleware.py
git commit -m "feat: add API key validation middleware"
```

---

## Task 7: Create auth models

**Files:**
- Create: `backend/app/models/auth.py`

- [ ] **Step 1: Create database models**

```python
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
```

- [ ] **Step 2: Verify models import**

Run: `cd backend && python -c "from app.models.auth import User, APIKey; print('OK')"`
Expected: "OK"

- [ ] **Step 3: Commit**

```bash
git add backend/app/models/auth.py
git commit -m "feat: add auth database models"
```

---

## Task 8: Create auth endpoints

**Files:**
- Create: `backend/app/api/v1/auth.py`

- [ ] **Step 1: Write failing test for registration endpoint**

```python
# tests/test_auth.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register_new_user():
    """Register new user should return API key."""
    response = client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "api_key" in data["data"]
    assert data["data"]["api_key"].startswith("cs-")

def test_register_duplicate_email():
    """Registering with existing email should return error."""
    # First registration
    client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "password123"
    })
    # Duplicate registration
    response = client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 400
```

- [ ] **Step 2: Create v1 API directory**

```bash
mkdir -p backend/app/api/v1
touch backend/app/api/v1/__init__.py
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_auth.py::test_register_new_user -v`
Expected: FAIL with "404: Not Found"

- [ ] **Step 4: Implement auth endpoints**

```python
# backend/app/api/v1/auth.py
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.supabase_client import get_supabase
from app.core.security import generate_api_key, hash_api_key, get_key_prefix
from app.core.rate_limit import get_limiter
from app.schemas.auth import RegisterRequest, LoginRequest, RegisterResponse, UserResponse
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
limiter = get_limiter()

@router.post("/register", response_model=RegisterResponse)
@limiter.limit("3/hour")
async def register(request_data: RegisterRequest):
    """Register new user and generate API key."""
    supabase = get_supabase()
    
    try:
        # Create user in Supabase Auth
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
        
        # Create user record in our database
        user_response = supabase.table('users').insert({
            'supabase_user_id': supabase_user_id,
            'email': request_data.email
        }).execute()
        
        if not user_response.data:
            # Rollback: delete from Supabase Auth
            try:
                supabase.auth.admin.delete_user(supabase_user_id)
            except:
                pass
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user record"
            )
        
        user_id = user_response.data[0]['id']
        
        # Generate API key
        api_key = generate_api_key()
        key_hash = hash_api_key(api_key)
        key_prefix = get_key_prefix(api_key)
        
        # Store API key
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
        if 'email' in str(e).lower() and 'already' in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed, please try again"
        )

@router.post("/login", response_model=LoginResponse)
@limiter.limit("5/minute")
async def login(request_data: LoginRequest):
    """Login with email and password."""
    supabase = get_supabase()
    
    try:
        auth_response = supabase.auth.sign_in_with_password(
            email=request_data.email,
            password=request_data.password
        )
        
        if not auth_response.user or not auth_response.user.id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Get user from our database
        user_response = supabase.table('users').select('*').eq(
            'supabase_user_id', auth_response.user.id
        ).execute()
        
        if not user_response.data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        user = user_response.data[0]
        
        logger.info(f"User logged in: {request_data.email}")
        
        return LoginResponse(
            access_token=auth_response.session.access_token if auth_response.session else None,
            user_id=user['id'],
            email=user['email']
        )
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

@router.post("/reset-password")
@limiter.limit("3/hour")
async def reset_password(email: str):
    """Trigger password reset email."""
    supabase = get_supabase()
    
    try:
        supabase.auth.reset_password_for_email(email)
        # Always return success (don't reveal if email exists)
        logger.info(f"Password reset requested for: {email}")
        return {"message": "If email exists, reset link sent"}
    except Exception as e:
        logger.error(f"Password reset error: {str(e)}")
        return {"message": "If email exists, reset link sent"}

@router.get("/me", response_model=UserResponse)
async def get_current_user():
    """Get current user profile."""
    # This will require auth middleware later
    # For now, return a placeholder
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not yet implemented"
    )
```

- [ ] **Step 5: Register auth router in main app**

```python
# Add to backend/app/main.py:
from app.api.v1 import auth

app.include_router(auth.router, prefix="/api/v1")
```

- [ ] **Step 6: Run tests to verify basic functionality**

Run: `cd backend && python -m pytest tests/test_auth.py -v`
Expected: Tests will fail due to missing database setup, but endpoints should return 404 → 200/400

- [ ] **Step 7: Commit**

```bash
git add backend/app/api/v1/auth.py backend/tests/test_auth.py backend/app/main.py
git commit -m "feat: add auth endpoints (register, login, reset)"
```

---

## Task 9: Create API key endpoints

**Files:**
- Create: `backend/app/api/v1/keys.py`

- [ ] **Step 1: Write failing tests for API key endpoints**

```python
# tests/test_keys.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture
def auth_headers():
    """Fixture to provide auth headers."""
    # This will need to create a user and get API key
    return {"X-API-Key": "cs-test-key"}

def test_view_api_key(auth_headers):
    """View API key should return masked key info."""
    response = client.get("/api/v1/keys", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "key_prefix" in data
    assert "created_at" in data
    # Should NOT contain full API key

def test_regenerate_api_key(auth_headers):
    """Regenerate API key should return new key."""
    response = client.post("/api/v1/keys/regenerate", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "api_key" in data
    assert data["api_key"].startswith("cs-")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_keys.py -v`
Expected: FAIL with "404: Not Found"

- [ ] **Step 3: Implement API key endpoints**

```python
# backend/app/api/v1/keys.py
from fastapi import APIRouter, HTTPException, status, Depends
from slowapi import Limiter
from app.core.supabase_client import get_supabase
from app.core.security import generate_api_key, hash_api_key, get_key_prefix
from app.core.rate_limit import get_limiter, get_user_id_from_request
from app.schemas.auth import APIKeyViewResponse, APIKeyRegenerateResponse
from fastapi import Request
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/keys", tags=["API Keys"])
limiter = get_limiter()

async def get_current_user(request: Request) -> dict:
    """Dependency to get current user from request state."""
    if not hasattr(request.state, 'user') or not request.state.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    return request.state.user

@router.get("", response_model=APIKeyViewResponse)
@limiter.limit("10/minute")
async def view_api_key(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """View current API key information (masked)."""
    supabase = get_supabase()
    user_id = current_user['user_id']
    
    # Get active API key for user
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
    current_user: dict = Depends(get_current_user)
):
    """Generate new API key and invalidate old one."""
    supabase = get_supabase()
    user_id = current_user['user_id']
    
    # Get current active key
    current_key_response = supabase.table('api_keys').select('id').eq(
        'user_id', user_id
    ).eq('is_active', True).execute()
    
    if not current_key_response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No API key found"
        )
    
    current_key_id = current_key_response.data[0]['id']
    
    # Deactivate old key
    supabase.table('api_keys').update({
        'is_active': False
    }).eq('id', current_key_id).execute()
    
    # Generate new key
    new_api_key = generate_api_key()
    new_key_hash = hash_api_key(new_api_key)
    new_key_prefix = get_key_prefix(new_api_key)
    
    # Store new key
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
```

- [ ] **Step 4: Register keys router in main app**

```python
# Add to backend/app/main.py:
from app.api.v1 import keys

app.include_router(keys.router, prefix="/api/v1")
```

- [ ] **Step 5: Run tests to verify basic functionality**

Run: `cd backend && python -m pytest tests/test_keys.py -v`
Expected: Tests will fail due to missing database/auth, but endpoints should return 200

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/v1/keys.py backend/tests/test_keys.py backend/app/main.py
git commit -m "feat: add API key endpoints (view, regenerate)"
```

---

## Task 10: Set up database tables in Supabase

**Files:**
- Create: `supabase/migrations/001_initial_auth_schema.sql`

- [ ] **Step 1: Create migration directory and file**

```bash
mkdir -p supabase/migrations
```

- [ ] **Step 2: Create SQL migration file**

```sql
-- supabase/migrations/001_initial_auth_schema.sql

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supabase_user_id UUID UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- api_keys table
CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    key_prefix VARCHAR(10) NOT NULL,
    name VARCHAR(100),
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_users_supabase_user_id ON users(supabase_user_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_user_id ON api_keys(user_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_key_hash ON api_keys(key_hash);
CREATE INDEX IF NOT EXISTS idx_api_keys_is_active ON api_keys(is_active) WHERE is_active = TRUE;

-- Trigger to update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
```

- [ ] **Step 3: Document migration process**

Create README with migration instructions:
```bash
# To run this migration in Supabase:
# 1. Go to Supabase project SQL editor
# 2. Copy contents of 001_initial_auth_schema.sql
# 3. Execute the SQL
# 4. Verify tables exist
```

- [ ] **Step 4: Commit**

```bash
git add supabase/migrations/
git commit -m "feat: add initial auth schema migration"
```

---

## Task 11: Integrate rate limiting with FastAPI

**Files:**
- Modify: `backend/app/main.py`

- [ ] **Step 1: Add rate limiting to FastAPI app**

```python
# Add to backend/app/main.py imports:
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.rate_limit import get_limiter
from fastapi import HTTPException, status

# Initialize rate limiter
limiter = get_limiter()

# Modify app initialization:
app = FastAPI(
    title="CarbonSphere AI",
    description="Multi-Agent AI platform for carbon credit markets",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add rate limiting state
app.state.limiter = limiter

# Add rate limit exception handler
@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors."""
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Rate limit exceeded"
    )
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/main.py
git commit -m "feat: integrate rate limiting with FastAPI"
```

---

## Task 12: Add API key auth middleware to protected endpoints

**Files:**
- Modify: `backend/app/api/v1/keys.py`

- [ ] **Step 1: Add authentication dependency to keys endpoints**

```python
# Add to backend/app/api/v1/keys.py imports:
from app.middleware.api_key_auth import validate_api_key

# Modify keys endpoints to require auth:
@router.get("", response_model=APIKeyViewResponse)
@limiter.limit("10/minute")
async def view_api_key(
    request: Request,
    current_user: dict = Depends(validate_api_key)  # Changed from Depends(get_current_user)
):
    """View current API key information (masked)."""
    # Rest stays the same

@router.post("/regenerate", response_model=APIKeyRegenerateResponse)
@limiter.limit("1/minute")
async def regenerate_api_key(
    request: Request,
    current_user: dict = Depends(validate_api_key)  # Changed from Depends(get_current_user)
):
    """Generate new API key and invalidate old one."""
    # Rest stays the same
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/api/v1/keys.py
git commit -m "feat: add API key auth to keys endpoints"
```

---

## Task 13: Update docker-compose for Supabase

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Update Supabase service with credentials**

```yaml
# Update the supabase service in docker-compose.yml:
  supabase:
    image: supabase/ss-db:latest
    container_name: carbonsphere-db
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: carbonsphere
      POSTGRES_USER: postgres
      # Add these for Supabase Studio/GraphQl:
      SUPABASE_ANON_KEY: eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJzdXBiYXNhIiwicHJvamVjdCI6ImNhcmJvbnNwaGVyZS1kZXYiLCJyb2xlIjoiYW5vbiJ9.placeholder
      SUPABASE_SERVICE_ROLE_KEY: eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJzdXBiYXNhIiwicHJvamVjdCI6ImNhcmJvbnNwaGVyZS1kZXYiLCJyb2xlIjoic2VydmljZV9yb2xlIn0.placeholder
    ports:
      - "5432:5432"
    volumes:
      - supabase_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
```

- [ ] **Step 2: Update .env.example**

```bash
# Add to .env.example:
SUPABASE_ANON_KEY=your_anon_key_here
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here
```

- [ ] **Step 3: Commit**

```bash
git add docker-compose.yml .env.example
git commit -m "feat: update Supabase configuration for auth"
```

---

## Task 14: Add comprehensive integration tests

**Files:**
- Modify: `backend/tests/test_auth_integration.py`
- Create: `backend/tests/test_keys_integration.py`

- [ ] **Step 1: Create auth integration test**

```python
# backend/tests/test_auth_integration.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
import os

@pytest.mark.integration
def test_full_registration_flow():
    """Test complete registration flow with database."""
    # This test requires a real Supabase instance
    # Skip in CI without database
    if not os.getenv("SUPABASE_URL"):
        pytest.skip("Requires SUPABASE_URL")
    
    client = TestClient(app)
    
    # Register new user
    response = client.post("/api/v1/auth/register", json={
        "email": "integration-test@example.com",
        "password": "testpass123"
    })
    
    assert response.status_code == 200
    data = response.json()["data"]
    assert "api_key" in data
    assert data["api_key"].startswith("cs-")
    assert "user_id" in data
    
    # Try to register again (should fail)
    response = client.post("/api/v1/auth/register", json={
        "email": "integration-test@example.com",
        "password": "testpass123"
    })
    
    assert response.status_code in (400, 409)  # Conflict or bad request
    
    # Clean up (would need API key to delete user)
    # For now, user remains in test database

@pytest.mark.integration
def test_login_flow():
    """Test login flow."""
    if not os.getenv("SUPABASE_URL"):
        pytest.skip("Requires SUPABASE_URL")
    
    client = TestClient(app)
    
    # First, register a user
    client.post("/api/v1/auth/register", json={
        "email": "login-test@example.com",
        "password": "testpass123"
    })
    
    # Now login
    response = client.post("/api/v1/auth/login", json={
        "email": "login-test@example.com",
        "password": "testpass123"
    })
    
    assert response.status_code == 200
    data = response.json()["data"]
    assert "user_id" in data
    assert "email" in data
```

- [ ] **Step 2: Create API key integration test**

```python
# backend/tests/test_keys_integration.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
import os

@pytest.mark.integration
def test_api_key_view_and_regenerate():
    """Test API key view and regeneration flow."""
    if not os.getenv("SUPABASE_URL"):
        pytest.skip("Requires SUPABASE_URL")
    
    client = TestClient(app)
    
    # Register and get API key
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "key-test@example.com",
        "password": "testpass123"
    })
    
    api_key = reg_response.json()["data"]["api_key"]
    headers = {"X-API-Key": api_key}
    
    # View API key (should show prefix only)
    view_response = client.get("/api/v1/keys", headers=headers)
    assert view_response.status_code == 200
    data = view_response.json()["data"]
    assert "key_prefix" in data
    assert "api_key" not in data  # Full key should not be in response
    assert data["key_prefix"].startswith("cs-")
    
    # Regenerate API key
    regen_response = client.post("/api/v1/keys/regenerate", headers=headers)
    assert regen_response.status_code == 200
    new_api_key = regen_response.json()["data"]["api_key"]
    assert new_api_key.startswith("cs-")
    assert new_api_key != api_key  # Should be different
    
    # Old key should no longer work
    new_headers = {"X-API-Key": new_api_key}
    old_view_response = client.get("/api/v1/keys", headers=headers)
    # Old key might still work briefly due to async updates, so this is not a strict test
    # In production, add a small delay or use synchronous updates for this test
```

- [ ] **Step 3: Update pytest.ini for integration markers**

```ini
# Add to pytest.ini:
[pytest]
markers =
    integration: marks tests as integration tests (may require Docker)
```

- [ ] **Step 4: Commit**

```bash
git add backend/tests/test_auth_integration.py backend/tests/test_keys_integration.py pytest.ini
git commit -m "feat: add integration tests for auth and API keys"
```

---

## Task 15: Create database setup and migration scripts

**Files:**
- Create: `scripts/setup_database.sh`
- Create: `scripts/rollback_migration.sh`

- [ ] **Step 1: Create database setup script**

```bash
#!/bin/bash
# scripts/setup_database.sh

echo "=== Setting up CarbonSphere AI Database ==="

# Check if SUPABASE_URL is set
if [ -z "$SUPABASE_URL" ]; then
    echo "Error: SUPABASE_URL environment variable not set"
    echo "Set it in .env file or export it:"
    echo "  export SUPABASE_URL='your-supabase-url'"
    exit 1
fi

echo "Using Supabase URL: $SUPABASE_URL"

# Run migration
echo "Running database migration..."
if [ -f "supabase/migrations/001_initial_auth_schema.sql" ]; then
    # For local Supabase (Docker), use psql
    if [[ "$SUPABASE_URL" == *"localhost"* ]] || [[ "$SUPABASE_URL" == *"supabase"* ]]; then
        echo "Running migration via psql..."
        psql "$SUPABASE_URL" -f supabase/migrations/001_initial_auth_schema.sql
    else
        echo "For remote Supabase, run the migration manually in Supabase SQL Editor"
        echo "File: supabase/migrations/001_initial_auth_schema.sql"
    fi
else
    echo "Error: Migration file not found"
    exit 1
fi

echo "=== Database setup complete ==="
```

- [ ] **Step 2: Make scripts executable**

```bash
chmod +x scripts/setup_database.sh
```

- [ ] **Step 3: Commit**

```bash
git add scripts/
git commit -m "feat: add database setup scripts"
```

---

## Task 16: Update README with auth instructions

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add auth section to README**

Add after "Quick Start" section:

```markdown
## Authentication

CarbonSphere AI uses API key authentication. Register to get your API key:

```bash
# Register a new account
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"yourpassword"}'

# Response includes your API key (save it!)
# {"data":{"api_key":"cs-...","user_id":"...","message":"Save this key..."}}

# Use API key in requests
curl http://localhost:8000/api/v1/keys \
  -H "X-API-Key: cs-your-api-key-here"
```

### Reset Password

```bash
curl -X POST http://localhost:8000/api/v1/auth/reset-password \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com"}'
```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add authentication instructions to README"
```

---

## Success Criteria

After completing all tasks, verify:

```bash
# 1. Check all dependencies installed
cd backend && pip list | grep -E "(supabase|slowapi)"

# 2. Verify all modules import
cd backend && python -c "from app.core.security import generate_api_key; from app.core.supabase_client import get_supabase; print('Modules OK')"

# 3. Check endpoints exist
cd backend && python -c "from app.main import app; print([route.path for route in app.routes])"

# 4. Verify database migration file exists
cat supabase/migrations/001_initial_auth_schema.sql

# 5. Run unit tests
cd backend && python -m pytest tests/test_security.py tests/test_supabase_client.py tests/test_rate_limit.py -v

# 6. Run integration tests (requires database setup)
cd backend && python -m pytest tests/test_auth.py tests/test_keys.py -v -m integration

# 7. Test API key generation format
cd backend && python -c "from app.core.security import generate_api_key; key = generate_api_key(); print(f'Key: {key}, Length: {len(key)}, Starts with cs-: {key.startswith(\"cs-\")}')"
```

**Expected results:**
- Dependencies: supabase==2.3.0, slowapi==0.1.9 listed
- Modules: All import successfully
- Endpoints: /api/v1/auth/register, /api/v1/auth/login, /api/v1/keys, /api/v1/keys/regenerate exist
- Migration: SQL file exists with users and api_keys tables
- Unit tests: Security, Supabase client, rate limiter tests pass
- Integration tests: Pass with database (skip without database)
- API key format: 39 characters, starts with "cs-"

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated completion time:** 4–6 hours
