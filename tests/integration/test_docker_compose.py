# tests/integration/test_docker_compose.py
import pytest
import httpx
import time

@pytest.mark.integration
def test_docker_services_healthy():
    """Test that all Docker services respond."""
    # Give services time to start
    time.sleep(2)

    # Test backend health
    response = httpx.get("http://localhost:8000/health", timeout=10)
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

    # Test API root
    response = httpx.get("http://localhost:8000/api/v1/", timeout=10)
    assert response.status_code == 200

    # Test frontend placeholder
    response = httpx.get("http://localhost:80/", timeout=10)
    assert response.status_code == 200  # nginx serves index or directory listing

@pytest.mark.integration
def test_backend_connects_to_supabase():
    """Test that backend can reach Supabase."""
    time.sleep(2)
    # Will be implemented when Supabase client is added
    pass
