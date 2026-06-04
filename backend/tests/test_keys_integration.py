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

    reg_response = client.post("/api/v1/auth/register", json={
        "email": "key-test@example.com",
        "password": "testpass123"
    })

    api_key = reg_response.json()["data"]["api_key"]
    headers = {"X-API-Key": api_key}

    view_response = client.get("/api/v1/keys", headers=headers)
    assert view_response.status_code == 200
    data = view_response.json()["data"]
    assert "key_prefix" in data
    assert "api_key" not in data

    regen_response = client.post("/api/v1/keys/regenerate", headers=headers)
    assert regen_response.status_code == 200
    new_api_key = regen_response.json()["data"]["api_key"]
    assert new_api_key.startswith("cs-")
