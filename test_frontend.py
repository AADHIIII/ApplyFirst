#!/usr/bin/env python3
"""
Test script to verify the frontend interface is working.
"""

import os
import sys
from fastapi.testclient import TestClient
from resume_optimizer.api.main import create_app

def test_frontend():
    """Test that the frontend interface is accessible."""
    
    # Set environment variable for testing
    os.environ['GEMINI_API_KEY'] = 'test_api_key_for_frontend_test'
    
    try:
        # Create the FastAPI app
        app = create_app()
        client = TestClient(app)
        
        print("✓ FastAPI application created successfully")
        
        # Test that static files are mounted
        response = client.get("/")
        assert response.status_code == 200
        print("✓ Frontend index page accessible")
        
        # Test static CSS file
        response = client.get("/static/styles.css")
        assert response.status_code == 200
        assert "text/css" in response.headers.get("content-type", "")
        print("✓ CSS file accessible")
        
        # Test static JS file
        response = client.get("/static/app.js")
        assert response.status_code == 200
        assert "javascript" in response.headers.get("content-type", "")
        print("✓ JavaScript file accessible")
        
        # Test that the HTML contains expected elements
        response = client.get("/")
        html_content = response.text
        
        # Check for key frontend elements
        assert "Resume Optimizer" in html_content
        assert "profile-form" in html_content
        assert "job-description-section" in html_content
        assert "optimization-section" in html_content
        assert "export-section" in html_content
        assert "resume-preview" in html_content
        print("✓ HTML contains all expected sections")
        
        # Test API endpoints are still working
        response = client.get("/health")
        assert response.status_code == 200
        print("✓ API endpoints still accessible")
        
        # Test OpenAPI docs are accessible
        response = client.get("/docs")
        assert response.status_code == 200
        print("✓ API documentation accessible")
        
        print("\n🎉 All frontend tests passed! The web interface is working correctly.")
        return True
        
    except Exception as e:
        print(f"\n❌ Frontend test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # Clean up environment variable
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']

if __name__ == "__main__":
    success = test_frontend()
    sys.exit(0 if success else 1)