"""Comprehensive API tests for the Resume Optimizer platform."""

import pytest
import os
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from resume_optimizer.api.main import create_app


@pytest.fixture(scope="module")
def app():
    """Create test FastAPI application with proper configuration."""
    # Set environment variable for testing
    os.environ['GEMINI_API_KEY'] = 'test_api_key_for_comprehensive_tests'
    try:
        return create_app()
    finally:
        # Clean up
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']


@pytest.fixture(scope="module")
def client(app):
    """Create test client."""
    return TestClient(app)


class TestAPIComprehensive:
    """Comprehensive API functionality tests."""
    
    def test_application_startup(self, app):
        """Test that the application starts up correctly."""
        assert app is not None
        assert app.title == "Resume Optimizer API"
        assert app.version == "1.0.0"
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_openapi_schema(self, client):
        """Test OpenAPI schema generation."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
        
        # Verify API info
        info = schema["info"]
        assert info["title"] == "Resume Optimizer API"
        assert info["version"] == "1.0.0"
    
    def test_all_endpoints_registered(self, client):
        """Test that all expected endpoints are registered."""
        response = client.get("/openapi.json")
        schema = response.json()
        paths = list(schema["paths"].keys())
        
        # Expected endpoint patterns
        expected_endpoints = [
            "/health",
            "/api/v1/profile/",
            "/api/v1/profile/resume-template",
            "/api/v1/job-description/text",
            "/api/v1/job-description/url", 
            "/api/v1/job-description/analyze",
            "/api/v1/job-description/extract-preview",
            "/api/v1/optimization/compare",
            "/api/v1/optimization/score",
            "/api/v1/optimization/recommendations",
            "/api/v1/optimization/optimize",
            "/api/v1/optimization/status",
            "/api/v1/export/pdf",
            "/api/v1/export/pdf/optimized",
            "/api/v1/export/json",
            "/api/v1/export/share",
            "/api/v1/export/share-link",
            "/api/v1/export/templates"
        ]
        
        for endpoint in expected_endpoints:
            assert endpoint in paths, f"Missing endpoint: {endpoint}"
    
    def test_middleware_functionality(self, client):
        """Test that middleware is working correctly."""
        response = client.get("/health")
        
        # Check session middleware
        assert "X-Session-ID" in response.headers
        session_id = response.headers["X-Session-ID"]
        assert len(session_id) == 36  # UUID format
        
        # Check rate limiting middleware
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Window" in response.headers
    
    def test_cors_configuration(self, client):
        """Test CORS configuration."""
        # Test preflight request
        response = client.options("/health", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        })
        # FastAPI handles CORS automatically
        assert response.status_code in [200, 405]  # 405 if OPTIONS not explicitly defined
    
    def test_error_handling_structure(self, client):
        """Test error handling and response structure."""
        # Test 404 error
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
    
    def test_profile_endpoints_structure(self, client):
        """Test profile endpoints return proper error structure."""
        # Test GET profile (should return None for new session)
        response = client.get("/api/v1/profile/")
        assert response.status_code == 200
        assert response.json() is None
        
        # Test DELETE profile (should return session error)
        response = client.delete("/api/v1/profile/")
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Session Error"
        assert data["type"] == "session_error"
    
    def test_job_description_endpoints_structure(self, client):
        """Test job description endpoints return proper error structure."""
        # Test empty text input (should return validation error)
        response = client.post("/api/v1/job-description/text", json={
            "text": "",
            "title": "Test Job",
            "company": "Test Company"
        })
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Validation Error"
        assert data["type"] == "validation_error"
    
    def test_optimization_endpoints_structure(self, client):
        """Test optimization endpoints return proper error structure."""
        # Test optimization status
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "session_id" in data
        assert "has_profile" in data
        assert "ready_for_optimization" in data
        assert data["has_profile"] is False
    
    def test_export_endpoints_structure(self, client):
        """Test export endpoints return proper error structure."""
        # Test PDF export without profile
        response = client.get("/api/v1/export/pdf")
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Session Error"
        assert data["type"] == "session_error"
        
        # Test templates endpoint
        response = client.get("/api/v1/export/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        templates = data["templates"]
        assert len(templates) > 0
        
        # Verify template structure
        for template in templates:
            assert "name" in template
            assert "display_name" in template
            assert "description" in template
    
    def test_api_documentation_endpoints(self, client):
        """Test API documentation endpoints."""
        # Test docs endpoint (should redirect or return HTML)
        response = client.get("/docs")
        assert response.status_code in [200, 307]  # 307 for redirect
        
        # Test redoc endpoint
        response = client.get("/redoc")
        assert response.status_code in [200, 307]  # 307 for redirect
    
    def test_session_persistence(self, client):
        """Test session persistence across requests."""
        # First request
        response1 = client.get("/health")
        session_id1 = response1.headers["X-Session-ID"]
        
        # Second request with same session ID
        response2 = client.get("/health", headers={"X-Session-ID": session_id1})
        session_id2 = response2.headers["X-Session-ID"]
        
        # Should maintain the same session ID
        assert session_id1 == session_id2
    
    def test_rate_limiting_headers(self, client):
        """Test rate limiting headers are present and valid."""
        response = client.get("/health")
        
        limit = int(response.headers["X-RateLimit-Limit"])
        remaining = int(response.headers["X-RateLimit-Remaining"])
        window = int(response.headers["X-RateLimit-Window"])
        
        assert limit > 0
        assert remaining >= 0
        assert remaining <= limit
        assert window > 0
    
    def test_endpoint_tags_organization(self, client):
        """Test that endpoints are properly tagged for organization."""
        response = client.get("/openapi.json")
        schema = response.json()
        
        # Check that endpoints have proper tags
        paths = schema["paths"]
        
        # Profile endpoints should have "Profile" tag
        profile_path = "/api/v1/profile/"
        if profile_path in paths:
            for method, details in paths[profile_path].items():
                if method != "parameters":
                    assert "tags" in details
                    assert "Profile" in details["tags"]
        
        # Job description endpoints should have "Job Description" tag
        jd_path = "/api/v1/job-description/text"
        if jd_path in paths:
            for method, details in paths[jd_path].items():
                if method != "parameters":
                    assert "tags" in details
                    assert "Job Description" in details["tags"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])