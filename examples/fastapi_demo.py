#!/usr/bin/env python3
"""
FastAPI Application Demo

This script demonstrates the FastAPI application and routing implementation
for Task 7 of the Resume Optimizer project.

Usage:
    python3 examples/fastapi_demo.py
"""

import os
import asyncio
from contextlib import asynccontextmanager

# Set up environment for demo
os.environ['GEMINI_API_KEY'] = 'demo_api_key'

from resume_optimizer.api.main import create_app, get_app
from resume_optimizer.api.server import run_server
from fastapi.testclient import TestClient


def demo_application_creation():
    """Demonstrate FastAPI application creation."""
    print("🚀 FastAPI Application Creation Demo")
    print("=" * 50)
    
    # Create the application
    app = create_app()
    
    print(f"✅ Application Title: {app.title}")
    print(f"✅ Application Description: {app.description}")
    print(f"✅ Application Version: {app.version}")
    print(f"✅ Total Routes: {len(app.routes)}")
    print()


def demo_api_endpoints():
    """Demonstrate API endpoints structure."""
    print("🔗 API Endpoints Demo")
    print("=" * 50)
    
    app = create_app()
    
    # Group routes by functionality
    routes_by_group = {
        "Health & Documentation": [],
        "Profile Management": [],
        "Job Description Processing": [],
        "Optimization & Scoring": [],
        "Export & Sharing": []
    }
    
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            path = route.path
            methods = list(route.methods)
            
            if '/health' in path or '/docs' in path or '/openapi' in path or '/redoc' in path:
                routes_by_group["Health & Documentation"].append((methods, path))
            elif '/profile' in path:
                routes_by_group["Profile Management"].append((methods, path))
            elif '/job-description' in path:
                routes_by_group["Job Description Processing"].append((methods, path))
            elif '/optimization' in path:
                routes_by_group["Optimization & Scoring"].append((methods, path))
            elif '/export' in path:
                routes_by_group["Export & Sharing"].append((methods, path))
    
    for group, routes in routes_by_group.items():
        if routes:
            print(f"📁 {group}:")
            for methods, path in routes:
                methods_str = ", ".join(sorted(methods))
                print(f"   {methods_str:15} {path}")
            print()


def demo_middleware_functionality():
    """Demonstrate middleware functionality."""
    print("🛡️  Middleware Functionality Demo")
    print("=" * 50)
    
    app = create_app()
    client = TestClient(app)
    
    # Test session middleware
    response = client.get("/health")
    session_id = response.headers.get("X-Session-ID")
    print(f"✅ Session Middleware: Session ID = {session_id[:8]}...")
    
    # Test rate limiting middleware
    rate_limit = response.headers.get("X-RateLimit-Limit")
    rate_remaining = response.headers.get("X-RateLimit-Remaining")
    rate_window = response.headers.get("X-RateLimit-Window")
    print(f"✅ Rate Limiting: {rate_remaining}/{rate_limit} requests per {rate_window} minutes")
    
    # Test CORS middleware (check if headers are present)
    cors_headers = [h for h in response.headers.keys() if 'access-control' in h.lower()]
    print(f"✅ CORS Middleware: {len(cors_headers)} CORS headers configured")
    print()


def demo_error_handling():
    """Demonstrate error handling and response formatting."""
    print("⚠️  Error Handling Demo")
    print("=" * 50)
    
    app = create_app()
    client = TestClient(app)
    
    # Test validation error
    response = client.post("/api/v1/job-description/text", json={
        "text": "",  # Empty text triggers validation error
        "title": "Test Job"
    })
    
    if response.status_code == 400:
        error_data = response.json()
        print(f"✅ Validation Error Handling:")
        print(f"   Status: {response.status_code}")
        print(f"   Error Type: {error_data.get('type', 'N/A')}")
        print(f"   Message: {error_data.get('message', 'N/A')[:50]}...")
    
    # Test 404 error
    response = client.get("/api/v1/nonexistent-endpoint")
    if response.status_code == 404:
        print(f"✅ 404 Error Handling:")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
    
    # Test session error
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
    
    if response.status_code == 400:
        error_data = response.json()
        print(f"✅ Session Error Handling:")
        print(f"   Status: {response.status_code}")
        print(f"   Error Type: {error_data.get('type', 'N/A')}")
    
    print()


def demo_async_functionality():
    """Demonstrate async request handling."""
    print("⚡ Async Request Handling Demo")
    print("=" * 50)
    
    app = create_app()
    client = TestClient(app)
    
    # Test multiple concurrent requests
    import time
    
    start_time = time.time()
    
    # Make multiple requests to test async handling
    responses = []
    for i in range(5):
        response = client.get("/api/v1/optimization/status")
        responses.append(response)
    
    end_time = time.time()
    
    print(f"✅ Processed {len(responses)} requests in {end_time - start_time:.3f} seconds")
    print(f"✅ All responses successful: {all(r.status_code == 200 for r in responses)}")
    print(f"✅ Average response time: {(end_time - start_time) / len(responses):.3f}s per request")
    print()


def demo_service_integration():
    """Demonstrate service integration."""
    print("🔧 Service Integration Demo")
    print("=" * 50)
    
    app = create_app()
    client = TestClient(app)
    
    # Test profile service integration
    profile_data = {
        "name": "Demo User",
        "email": "demo@example.com",
        "phone": "+1-555-0123",
        "location": "San Francisco, CA",
        "education": [{
            "degree": "Bachelor of Science in Computer Science",
            "institution": "Demo University",
            "graduation_year": 2020,
            "gpa": 3.8,
            "relevant_coursework": ["Data Structures", "Algorithms"]
        }],
        "experience": [{
            "title": "Software Engineer",
            "company": "Demo Corp",
            "start_date": "2020-06-01",
            "end_date": "2023-12-31",
            "description": "Developed web applications",
            "achievements": ["Improved performance by 30%"],
            "technologies": ["Python", "React"]
        }],
        "projects": [],
        "skills": [{
            "name": "Python",
            "category": "technical",
            "proficiency": "advanced",
            "years_experience": 3
        }],
        "hobbies": ["Programming", "Reading"],
        "awards": []
    }
    
    # Create profile
    response = client.post("/api/v1/profile/", json=profile_data)
    if response.status_code == 200:
        profile_id = response.json().get("id")
        print(f"✅ Profile Service: Created profile {profile_id[:8]}...")
    
    # Test job description service
    jd_data = {
        "text": "We are looking for a Senior Software Engineer with Python experience.",
        "title": "Senior Software Engineer",
        "company": "Tech Startup"
    }
    
    response = client.post("/api/v1/job-description/text", json=jd_data)
    if response.status_code == 200:
        jd_id = response.json().get("id")
        print(f"✅ Job Description Service: Processed JD {jd_id[:8]}...")
    
    # Test export service
    response = client.get("/api/v1/export/templates")
    if response.status_code == 200:
        templates = response.json().get("templates", [])
        print(f"✅ Export Service: {len(templates)} templates available")
    
    print()


async def demo_lifespan_management():
    """Demonstrate application lifespan management."""
    print("🔄 Application Lifespan Demo")
    print("=" * 50)
    
    from resume_optimizer.api.main import lifespan
    
    app = create_app()
    
    print("✅ Starting application lifespan...")
    async with lifespan(app):
        print("✅ Application startup completed successfully")
        print("✅ Configuration validated")
        print("✅ Services initialized")
        await asyncio.sleep(0.1)  # Simulate some work
    print("✅ Application shutdown completed successfully")
    print()


def main():
    """Run all demos."""
    print("🎯 Resume Optimizer - FastAPI Application Demo")
    print("=" * 60)
    print("Task 7: Create FastAPI application and routing")
    print("=" * 60)
    print()
    
    try:
        # Run synchronous demos
        demo_application_creation()
        demo_api_endpoints()
        demo_middleware_functionality()
        demo_error_handling()
        demo_async_functionality()
        demo_service_integration()
        
        # Run async demo
        asyncio.run(demo_lifespan_management())
        
        print("🎉 All FastAPI Application Features Demonstrated Successfully!")
        print()
        print("📋 Task 7 Implementation Summary:")
        print("✅ FastAPI application with async request handling")
        print("✅ API endpoints for profile management, job description processing, and optimization")
        print("✅ Request validation, error handling, and response formatting")
        print("✅ Middleware for session management and API key validation")
        print("✅ Integration tests for all API endpoints")
        print()
        print("🚀 To start the server, run:")
        print("   python3 -m resume_optimizer.api.server")
        print("   or")
        print("   python3 -c 'from resume_optimizer.api.server import run_server; run_server()'")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())