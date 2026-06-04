# backend/tests/test_auth_integration.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
import os

@pytest.mark.integration
def test_full_registration_flow():
    """Test complete registration flow with database."""
    if not os.getenv("SUPABASE_URL"):
        pytest.skip("Requires SUPABASE_URL")

    client = TestClient(app)

    response = client.post("/api/v1/auth/register", json={
        "email": "integration-test@example.com",
        "password": "testpass123"
    })

    assert response.status_code == 200
    data = response.json()["data"]
    assert "api_key" in data
    assert data["api_key"].startswith("cs-")
    assert "user_id" in data

@pytest.mark.integration
def test_login_flow():
    """Test login flow."""
    if not os.getenv("SUPABASE_URL"):
        pytest.skip("Requires SUPABASE_URL")

    client = TestClient(app)

    client.post("/api/v1/auth/register", json={
        "email": "login-test@example.com",
        "password": "testpass123"
    })

    response = client.post("/api/v1/auth/login", json={
        "email": "login-test@example.com",
        "password": "testpass123"
    })

    assert response.status_code == 200
    data = response.json()["data"]
    assert "user_id" in data
    assert "email" in data
