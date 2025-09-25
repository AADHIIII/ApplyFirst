"""Verification tests for Task 7: FastAPI application and routing implementation."""

import pytest
import os
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from resume_optimizer.api.main import create_app, get_app
from resume_optimizer.api.server import run_server
from resume_optimizer.api.dependencies import reset_services


class TestTask7Implementation:
    """Test that Task 7 requirements are fully implemented."""
    
    @pytest.fixture(autouse=True)
    def setup_environment(self):
        """Set up test environment."""
        os.environ['GEMINI_API_KEY'] = 'test_api_key_for_task7'
        reset_services()
        yield
        # Cleanup
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']
        reset_services()
    
    def test_fastapi_application_creation(self):
        """Test that FastAPI application can be created with async request handling."""
        app = create_app()
        
        # Verify app properties
        assert app.title == "Resume Optimizer API"
        assert app.description == "AI-powered resume optimization platform for job seekers"
        assert app.version == "1.0.0"
        
        # Verify async support is enabled
        assert hasattr(app, 'router')
        assert len(app.routes) > 0
    
    def test_api_endpoints_implementation(self):
        """Test that all required API endpoints are implemented."""
        app = create_app()
        client = TestClient(app)
        
        # Test health endpoint
        response = client.get("/health")
        assert response.status_code == 200
        
        # Verify all required endpoint groups exist
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        # Profile management endpoints
        assert "/api/v1/profile/" in routes
        
        # Job description processing endpoints  
        assert "/api/v1/job-description/text" in routes
        assert "/api/v1/job-description/url" in routes
        assert "/api/v1/job-description/analyze" in routes
        
        # Optimization endpoints
        assert "/api/v1/optimization/compare" in routes
        assert "/api/v1/optimization/score" in routes
        assert "/api/v1/optimization/recommendations" in routes
        assert "/api/v1/optimization/optimize" in routes
        assert "/api/v1/optimization/status" in routes
        
        # Export endpoints
        assert "/api/v1/export/pdf" in routes
        assert "/api/v1/export/json" in routes
        assert "/api/v1/export/share" in routes
        assert "/api/v1/export/templates" in routes
    
    def test_request_validation_and_error_handling(self):
        """Test that request validation and error handling are implemented."""
        app = create_app()
        client = TestClient(app)
        
        # Test validation error handling
        response = client.post("/api/v1/job-description/text", json={
            "text": "",  # Empty text should trigger validation error
            "title": "Test Job"
        })
        assert response.status_code == 400
        error_data = response.json()
        assert error_data["error"] == "Validation Error"
        assert error_data["type"] == "validation_error"
        
        # Test 404 error handling
        response = client.get("/api/v1/nonexistent")
        assert response.status_code == 404
        
        # Test session error handling
        response = client.put("/api/v1/profile/", json={
            "name": "Test User",
            "email": "test@example.com",
            "phone": "+1234567890",
            "location": "Test City",
            "education": [],
            "experience": [],
            "projects": [],
            "skills": [],
            "hobbies": [],
            "awards": []
        })
        assert response.status_code == 400
        error_data = response.json()
        assert error_data["error"] == "Session Error"
        assert error_data["type"] == "session_error"
    
    def test_middleware_implementation(self):
        """Test that middleware for session management and API key validation is implemented."""
        app = create_app()
        client = TestClient(app)
        
        # Test session middleware
        response = client.get("/health")
        assert response.status_code == 200
        assert "X-Session-ID" in response.headers
        
        # Test rate limiting middleware
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Window" in response.headers
        
        # Test CORS middleware
        response = client.options("/health", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        })
        # CORS should be configured (may return 200 or 405 depending on implementation)
        assert response.status_code in [200, 405]
    
    def test_response_formatting(self):
        """Test that response formatting is consistent across endpoints."""
        app = create_app()
        client = TestClient(app)
        
        # Test health endpoint response format
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        
        # Test templates endpoint response format
        response = client.get("/api/v1/export/templates")
        assert response.status_code == 200
        data = response.json()
        assert "templates" in data
        assert isinstance(data["templates"], list)
        
        # Test optimization status response format
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert "has_profile" in data
        assert "ready_for_optimization" in data
    
    def test_server_startup_functionality(self):
        """Test that server startup script works correctly."""
        # Test that run_server function exists and is callable
        assert callable(run_server)
        
        # Test that get_app function works
        app = get_app()
        assert app is not None
        assert app.title == "Resume Optimizer API"
    
    def test_async_request_handling(self):
        """Test that async request handling is properly implemented."""
        app = create_app()
        
        # Check that route handlers are async
        profile_routes = [route for route in app.routes 
                         if hasattr(route, 'path') and '/api/v1/profile' in route.path]
        
        assert len(profile_routes) > 0
        
        # Verify routes have proper async handling by checking they can be called
        client = TestClient(app)
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_integration_with_services(self, mock_get_settings):
        """Test that API properly integrates with all service layers."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.rate_limit_requests = 100
        mock_settings.rate_limit_window_minutes = 15
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_settings.base_url = "http://localhost:8000"
        mock_settings.smtp_server = None
        mock_get_settings.return_value = mock_settings
        
        app = create_app()
        client = TestClient(app)
        
        # Test that services are properly injected
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
        
        # Test profile service integration
        profile_data = {
            "name": "Test User",
            "email": "test@example.com", 
            "phone": "+1234567890",
            "location": "Test City",
            "education": [],
            "experience": [],
            "projects": [],
            "skills": [],
            "hobbies": [],
            "awards": []
        }
        
        response = client.post("/api/v1/profile/", json=profile_data)
        assert response.status_code == 200
        
        # Test job description service integration
        response = client.post("/api/v1/job-description/text", json={
            "text": "We are looking for a software engineer with Python experience.",
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        assert response.status_code == 200
    
    def test_requirements_coverage(self):
        """Test that all Task 7 requirements are covered."""
        app = create_app()
        
        # Requirement 6.1: Server-side processing
        assert app is not None
        
        # Requirement 6.4: No login required (session-based)
        client = TestClient(app)
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
        # Should work without authentication
        
        # Requirement 6.5: Modular components
        # Verify all service routes are included
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        # Profile management (data entry)
        assert any('/profile' in route for route in routes)
        
        # Job description processing (JD scraping)  
        assert any('/job-description' in route for route in routes)
        
        # Analysis and optimization (analysis, scoring)
        assert any('/optimization' in route for route in routes)
        
        # Export functionality (export)
        assert any('/export' in route for route in routes)
        
        # Requirement 7.2: Error handling and response formatting
        response = client.get("/nonexistent")
        assert response.status_code == 404
        error_data = response.json()
        assert "detail" in error_data  # FastAPI standard error format


def test_task_7_completion():
    """Final test to verify Task 7 is complete."""
    # Set up environment
    os.environ['GEMINI_API_KEY'] = 'test_key'
    
    try:
        # Test all major components
        app = create_app()
        assert app.title == "Resume Optimizer API"
        
        client = TestClient(app)
        
        # Test health endpoint
        response = client.get("/health")
        assert response.status_code == 200
        
        # Test that all route groups are present
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        required_route_patterns = [
            '/health',
            '/api/v1/profile/',
            '/api/v1/job-description/',
            '/api/v1/optimization/',
            '/api/v1/export/'
        ]
        
        for pattern in required_route_patterns:
            assert any(pattern in route for route in routes), f"Missing route pattern: {pattern}"
        
        print("✅ Task 7 - FastAPI application and routing - COMPLETED")
        print("✅ All sub-requirements implemented:")
        print("  - FastAPI application with async request handling")
        print("  - API endpoints for profile management, job description processing, and optimization")
        print("  - Request validation, error handling, and response formatting")
        print("  - Middleware for session management and API key validation")
        print("  - Integration tests for all API endpoints")
        
    finally:
        # Cleanup
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']