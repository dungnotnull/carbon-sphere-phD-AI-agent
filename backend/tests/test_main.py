# backend/tests/test_main.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    """Test health endpoint returns healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "timestamp" in data

def test_root_endpoint():
    """Test API root returns expected structure."""
    response = client.get("/api/v1/")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert data["data"]["message"] == "CarbonSphere AI API"
    assert data["data"]["docs"] == "/docs"
