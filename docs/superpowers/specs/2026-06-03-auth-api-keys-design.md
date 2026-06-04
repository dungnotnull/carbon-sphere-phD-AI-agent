# Auth & API Keys Design

**Date:** 2026-06-03
**Status:** Approved
**Phase:** Phase 1 Feature

---

## Overview

User authentication and API key management system for CarbonSphere AI. Users register with email/password, receive a CarbonSphere API key for accessing the service, and can regenerate their key if needed. Built on Supabase Auth for password management.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Auth & API Keys                          │
│                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   Supabase   │    │   FastAPI    │    │   API Keys    ││
│  │     Auth     │────│    Auth      │────│    Table      ││
│  │   Service    │    │   Endpoints  │    │               ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
│                             │                   │         │
│                             ▼                   ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐│
│  │   Password   │    │   API Key    │    │   User       ││
│  │   Reset      │    │ Validation   │    │   Profile    ││
│  │   (Email)    │    │  Middleware  │    │   Endpoint   ││
│  └──────────────┘    └──────────────┘    └──────────────┘│
└─────────────────────────────────────────────────────────────┘
```

**Flow:** User signup → Supabase creates user → We generate API key → Stored in api_keys table → User uses API key in requests

---

## Database Schema

### users table
Links to Supabase auth.users, stores user profile data.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supabase_user_id UUID UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

### api_keys table
Stores hashed API keys with user association.

```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    key_prefix VARCHAR(10) NOT NULL,
    name VARCHAR(100),
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE
);
```

**Design decisions:**
- `key_hash`: SHA-256 of API key (never store plaintext)
- `key_prefix`: First 8-10 chars for user identification (e.g., `cs-1234abcd`)
- One active key per user (regenerate = deactivate old, create new)
- `supabase_user_id`: Links to Supabase's auth.users.id

---

## API Endpoints

### Auth Endpoints

```
POST   /api/v1/auth/register          # Email/password signup
POST   /api/v1/auth/login             # Email/password login
POST   /api/v1/auth/logout            # Clear session
POST   /api/v1/auth/reset-password    # Trigger password reset email
POST   /api/v1/auth/confirm-reset     # Confirm reset with token
GET    /api/v1/auth/me                # Get current user info
```

### API Key Endpoints

```
GET    /api/v1/keys                   # View current API key (masked)
POST   /api/v1/keys/regenerate        # Generate new API key
```

### Authentication

All protected endpoints require:
```
X-API-Key: cs-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

### Response Format

**View API key response:**
```json
{
  "data": {
    "key_prefix": "cs-1234abcd",
    "created_at": "2026-06-03T12:00:00Z",
    "last_used_at": "2026-06-03T14:30:00Z"
  },
  "meta": null,
  "error": null
}
```

**Register response (shows API key ONCE):**
```json
{
  "data": {
    "api_key": "cs-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",
    "user_id": "uuid",
    "message": "Save this key - it won't be shown again"
  }
}
```

---

## Supabase Integration

### Python Client Setup

```python
# backend/app/core/supabase_client.py
from supabase import create_client, Client

supabase: Client = create_client(
    supabase_url=settings["database"]["supabase_url"],
    supabase_key=settings["database"]["supabase_key"]
)
```

### Auth Operations

```python
# Sign up
user = supabase.auth.sign_up(email="user@example.com", password="secret")

# Sign in
user = supabase.auth.sign_in_with_password(email="user@example.com", password="secret")

# Password reset
supabase.auth.reset_password_for_email(email="user@example.com")

# Get current user
user = supabase.auth.get_user()
```

### API Key Generation

**Format:** `cs-{random 32 chars}`
**Example:** `cs-a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6`

**Generation:**
```python
import secrets

def generate_api_key() -> str:
    return f"cs-{secrets.token_urlsafe(32)}"

def hash_api_key(key: str) -> str:
    import hashlib
    return hashlib.sha256(key.encode()).hexdigest()
```

---

## Error Handling

### Registration Errors
- Email already exists → 400: "Email already registered"
- Weak password → 400: "Password must be at least 8 characters"
- Supabase error → 500: "Registration failed, please try again"

### Login Errors
- Invalid credentials → 401: "Invalid email or password"
- Supabase error → 500: "Login failed, please try again"

### API Key Errors
- Regenerate rate limited → 429: "Wait 60 seconds between regenerations"
- Invalid API key → 401: "Invalid or expired API key"
- Missing API key → 401: "API key required"

### Password Reset Errors
- Email not found → 200: "If email exists, reset link sent" (don't reveal user existence)
- Reset token expired → 400: "Reset link expired, request new one"

---

## Rate Limiting (Basic)

**Implementation:** In-memory rate limiter using `slowapi`

**Limits:**
- Login attempts: 5 per minute per email
- API key regenerate: 1 per minute per user
- Registration: 3 per hour per IP

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")
async def login():
    ...
```

---

## Security Considerations

### API Key Storage
- Never store plaintext API keys
- SHA-256 hash for comparison
- Show full key ONCE during generation
- Show only prefix (8 chars) thereafter

### Password Storage
- Supabase handles password hashing (bcrypt)
- We never see plaintext passwords after registration

### Key Regeneration
- Old key immediately deactivated (is_active=false)
- New key generated and returned
- Rate limited to prevent abuse

### Password Reset
- Secure token via Supabase
- Token expiration enforced by Supabase
- Email not revealed if doesn't exist

---

## Testing Strategy

### Unit Tests
- Password hashing/verification
- API key generation format validation
- SHA-256 hash comparison

### Integration Tests
- Full registration flow → API key generated
- Login flow → session → access protected endpoint
- API key regeneration → old invalid, new works
- Password reset flow → email triggered → new password works

### Test Doubles
- Mock Supabase responses
- Mock time for rate limiting
- Test database (SQLite or separate Supabase project)

### Security Tests
- Verify plaintext passwords never returned
- Verify API keys compared as hashes
- Verify old key invalidated after regeneration

---

## Dependencies to Add

```txt
# backend/requirements.txt additions
supabase==2.3.0        # Supabase Python client
slowapi==0.1.9          # Rate limiting
```

---

## Files to Create

```
backend/
├── app/
│   ├── core/
│   │   ├── supabase_client.py     # Supabase client setup
│   │   ├── security.py             # API key generation/hashing
│   │   └── rate_limit.py           # Rate limiting setup
│   ├── api/
│   │   ├── deps.py                 # Auth dependencies (get_current_user)
│   │   └── v1/
│   │       └── auth.py             # Auth endpoints
│   ├── models/
│   │   └── auth.py                 # User and API key models
│   └── schemas/
│       └── auth.py                 # Auth request/response schemas
```

---

## Success Criteria

Auth & API Keys is complete when:
- User can register with email/password
- User receives API key on registration
- User can login with email/password
- User can view API key prefix in profile
- User can regenerate API key
- Old API key stops working after regeneration
- User can trigger password reset via email
- Password reset completes successfully
- API key validation middleware protects endpoints
- All tests pass
- Rate limiting enforced on sensitive endpoints

---

**Prepared by:** CarbonSphere AI
**Date:** 2026-06-03
**Estimated effort:** 8–12 hours
