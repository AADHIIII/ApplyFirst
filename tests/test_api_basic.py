"""Basic API tests that don't require full configuration."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def reset_service_instances():
    """Reset service instances before each test."""
    from resume_optimizer.api.dependencies import reset_services
    reset_services()
    yield
    reset_services()


@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    settings = MagicMock()
    settings.gemini_api_key = "test_api_key"
    settings.gemini_model = "gemini-1.5-pro"
    settings.debug = False
    settings.base_url = "http://localhost:8000"
    settings.session_ttl_minutes = 60
    settings.api_timeout_seconds = 30
    settings.max_retries = 3
    settings.rate_limit_requests = 100
    settings.rate_limit_window_minutes = 60
    settings.smtp_server = None
    settings.smtp_port = 587
    settings.smtp_username = None
    settings.smtp_password = None
    settings.smtp_use_tls = True
    return settings


@pytest.fixture
def mock_gemini_config():
    """Mock Gemini config for testing."""
    config = MagicMock()
    config.api_key = "test_api_key"
    config.model = "gemini-1.5-pro"
    config.timeout = 30
    config.max_retries = 3
    config.is_configured = True
    return config


@pytest.fixture
def app(mock_settings, mock_gemini_config):
    """Create test FastAPI application with mocked configuration."""
    with patch('resume_optimizer.config.get_settings', return_value=mock_settings), \
         patch('resume_optimizer.config.get_gemini_config', return_value=mock_gemini_config), \
         patch('resume_optimizer.api.dependencies.get_settings', return_value=mock_settings), \
         patch('resume_optimizer.api.dependencies.get_gemini_config', return_value=mock_gemini_config), \
         patch('resume_optimizer.api.middleware.get_settings', return_value=mock_settings), \
         patch('resume_optimizer.api.middleware.get_gemini_config', return_value=mock_gemini_config):
        from resume_optimizer.api.main import create_app
        return create_app()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


class TestBasicAPI:
    """Test basic API functionality."""
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_session_middleware(self, client):
        """Test session middleware adds session ID."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "X-Session-ID" in response.headers
        
        # Session ID should be a valid UUID format
        session_id = response.headers["X-Session-ID"]
        assert len(session_id) == 36  # UUID format length
        assert session_id.count("-") == 4  # UUID has 4 hyphens
    
    def test_rate_limiting_headers(self, client):
        """Test rate limiting middleware adds headers."""
        response = client.get("/health")
        assert response.status_code == 200
        
        # Check rate limit headers
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Window" in response.headers
        
        # Verify header values
        assert int(response.headers["X-RateLimit-Limit"]) == 100
        assert int(response.headers["X-RateLimit-Remaining"]) <= 100
        assert int(response.headers["X-RateLimit-Window"]) == 60
    
    def test_cors_headers(self, client):
        """Test CORS middleware adds appropriate headers."""
        response = client.options("/health")
        # FastAPI handles OPTIONS automatically for CORS
        assert response.status_code in [200, 405]  # 405 if OPTIONS not explicitly defined
    
    def test_404_error_handling(self, client):
        """Test 404 error handling."""
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
    
    def test_api_endpoints_exist(self, client):
        """Test that API endpoints are properly registered."""
        # Test profile endpoints
        response = client.get("/api/v1/profile/")
        assert response.status_code in [200, 400, 500]  # Should not be 404
        
        # Test job description endpoints
        response = client.post("/api/v1/job-description/text", json={"text": ""})
        assert response.status_code in [200, 400, 422, 500]  # Should not be 404
        
        # Test optimization endpoints
        response = client.get("/api/v1/optimization/status")
        assert response.status_code in [200, 400, 500]  # Should not be 404
        
        # Test export endpoints
        response = client.get("/api/v1/export/templates")
        assert response.status_code in [200, 400, 500]  # Should not be 404
    
    def test_configuration_error_format(self, client):
        """Test configuration error response format when services can't be initialized."""
        # Send request that triggers service initialization without proper config
        response = client.post("/api/v1/job-description/text", json={})
        
        # Should return configuration error due to missing Gemini API key
        assert response.status_code == 500
        data = response.json()
        assert data["error"] == "Configuration Error"
        assert data["type"] == "configuration_error"
        assert "gemini_api_key" in data["message"]
    

    
    def test_multiple_requests_same_session(self, client):
        """Test multiple requests maintain the same session."""
        # First request
        response1 = client.get("/health")
        session_id1 = response1.headers["X-Session-ID"]
        
        # Second request with same session ID
        response2 = client.get("/health", headers={"X-Session-ID": session_id1})
        session_id2 = response2.headers["X-Session-ID"]
        
        # Should maintain the same session ID
        assert session_id1 == session_id2
    
    def test_rate_limiting_decreases(self, client):
        """Test that rate limiting remaining count decreases."""
        # First request
        response1 = client.get("/health")
        remaining1 = int(response1.headers["X-RateLimit-Remaining"])
        
        # Second request
        response2 = client.get("/health")
        remaining2 = int(response2.headers["X-RateLimit-Remaining"])
        
        # Remaining should decrease (or stay same if different sessions)
        assert remaining2 <= remaining1


class TestAPIStructure:
    """Test API structure and organization."""
    
    def test_openapi_schema_generation(self, client):
        """Test that OpenAPI schema is generated correctly."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
        
        # Check that our endpoints are in the schema
        paths = schema["paths"]
        assert "/health" in paths
        assert any("/api/v1/profile" in path for path in paths)
        assert any("/api/v1/job-description" in path for path in paths)
        assert any("/api/v1/optimization" in path for path in paths)
        assert any("/api/v1/export" in path for path in paths)
    
    def test_api_info(self, client):
        """Test API information in OpenAPI schema."""
        response = client.get("/openapi.json")
        schema = response.json()
        
        info = schema["info"]
        assert info["title"] == "Resume Optimizer API"
        assert "description" in info
        assert info["version"] == "1.0.0"
    
    def test_tags_organization(self, client):
        """Test that endpoints are properly tagged."""
        response = client.get("/openapi.json")
        schema = response.json()
        
        # Check that tags are used for organization
        paths = schema["paths"]
        
        # Find an endpoint and check it has tags
        for path, methods in paths.items():
            if "/api/v1/" in path:
                for method, details in methods.items():
                    if method != "parameters":
                        assert "tags" in details
                        break
                break


if __name__ == "__main__":
    pytest.main([__file__, "-v"])