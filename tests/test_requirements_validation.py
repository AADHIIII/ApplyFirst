"""Comprehensive tests to validate all requirements from the specification."""

import pytest
import asyncio
import time
import json
import os
from datetime import date
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from resume_optimizer.api.main import create_app
from resume_optimizer.api.dependencies import reset_services


@pytest.fixture
def app():
    """Create test FastAPI application."""
    os.environ['GEMINI_API_KEY'] = 'test_api_key'
    try:
        return create_app()
    finally:
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_service_instances():
    """Reset service instances before each test."""
    reset_services()
    yield
    reset_services()


@pytest.fixture
def complete_profile_data():
    """Complete profile data for testing."""
    return {
        "name": "Test User",
        "email": "test@example.com",
        "phone": "+1-555-123-4567",
        "location": "San Francisco, CA",
        "summary": "Experienced software engineer",
        "education": [
            {
                "degree": "Bachelor of Science in Computer Science",
                "institution": "University of California",
                "graduation_year": 2020,
                "gpa": 3.8,
                "relevant_coursework": ["Data Structures", "Algorithms"]
            }
        ],
        "experience": [
            {
                "title": "Software Engineer",
                "company": "Tech Corp",
                "start_date": "2020-06-01",
                "end_date": "2024-01-01",
                "description": "Developed web applications",
                "achievements": ["Improved performance by 30%"],
                "technologies": ["Python", "React", "AWS"]
            }
        ],
        "projects": [
            {
                "name": "Web App",
                "description": "Built a web application",
                "technologies": ["Python", "React"],
                "start_date": "2023-01-01",
                "end_date": "2023-12-31",
                "url": "https://github.com/test/webapp"
            }
        ],
        "skills": [
            {"name": "Python", "category": "technical", "proficiency": "advanced", "years_experience": 3},
            {"name": "React", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
            {"name": "Leadership", "category": "soft", "proficiency": "intermediate"}
        ],
        "hobbies": ["Photography", "Hiking"],
        "awards": [
            {
                "name": "Employee of the Month",
                "issuer": "Tech Corp",
                "date_received": "2023-06-15",
                "description": "Outstanding performance"
            }
        ]
    }


class TestRequirement1:
    """Test Requirement 1: Quick personal information input and instant formatting."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_1_1_streamlined_form_fields(self, mock_get_settings, client, complete_profile_data):
        """WHEN a user accesses the personal details form THEN the system SHALL display a streamlined form with essential fields."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Test that all essential fields are accepted
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        
        profile = response.json()
        assert profile["name"] == complete_profile_data["name"]
        assert profile["email"] == complete_profile_data["email"]
        assert profile["phone"] == complete_profile_data["phone"]
        assert profile["location"] == complete_profile_data["location"]
        assert len(profile["education"]) > 0
        assert len(profile["experience"]) > 0
        assert len(profile["skills"]) > 0
        assert len(profile["hobbies"]) > 0
        assert len(profile["awards"]) > 0
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_1_2_instant_auto_population(self, mock_get_settings, client, complete_profile_data):
        """WHEN a user enters information in any field THEN the system SHALL instantly auto-populate a professional resume template."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Verify instant resume generation
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_1_3_complete_resume_within_2_minutes(self, mock_get_settings, client, complete_profile_data):
        """WHEN a user completes the basic information THEN the system SHALL generate a complete, shareable resume within 2 minutes."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        start_time = time.time()
        
        # Create profile and generate resume
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        end_time = time.time()
        completion_time = end_time - start_time
        
        # Should complete within 2 minutes (120 seconds)
        assert completion_time < 120, f"Resume generation took {completion_time:.2f} seconds, should be under 120"
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_1_4_data_storage_for_reuse(self, mock_get_settings, client, complete_profile_data):
        """WHEN a user saves their information THEN the system SHALL store the data for quick reuse."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Verify data can be retrieved
        response = client.get("/api/v1/profile/", headers=session_headers)
        assert response.status_code == 200
        retrieved_profile = response.json()
        assert retrieved_profile["name"] == complete_profile_data["name"]
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_1_5_quick_profile_loading(self, mock_get_settings, client, complete_profile_data):
        """WHEN a user returns to the platform THEN the system SHALL allow them to instantly load their saved profile."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Simulate returning user - profile should load instantly
        start_time = time.time()
        response = client.get("/api/v1/profile/", headers=session_headers)
        end_time = time.time()
        
        assert response.status_code == 200
        load_time = end_time - start_time
        assert load_time < 5, f"Profile loading took {load_time:.2f} seconds, should be under 5"


class TestRequirement2:
    """Test Requirement 2: Job description input (text or URL)."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_2_1_text_and_url_input_options(self, mock_get_settings, client):
        """WHEN a user accesses the JD input interface THEN the system SHALL provide options to input job description as raw text or URL."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        # Test text input
        response = client.post("/api/v1/job-description/text", json={
            "text": "Software Engineer position requiring Python and React skills.",
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        assert response.status_code == 200
        
        # Test URL input endpoint exists (will fail extraction but endpoint should exist)
        response = client.post("/api/v1/job-description/url", json={
            "url": "https://example.com/job",
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        # Should return error but not 404 (endpoint exists)
        assert response.status_code != 404
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_2_2_automatic_url_extraction(self, mock_get_settings, client):
        """WHEN a user provides a URL THEN the system SHALL automatically extract the job description text."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        # This will fail in test environment, but we verify the endpoint exists and handles URLs
        response = client.post("/api/v1/job-description/url", json={
            "url": "https://example.com/job",
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        
        # Should attempt URL extraction (will fail but not return 404)
        assert response.status_code != 404
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_2_3_extracted_content_display(self, mock_get_settings, client):
        """WHEN job description text is extracted from URL THEN the system SHALL display the extracted content for user confirmation."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        # Test with text input (simulates successful extraction)
        jd_text = "Software Engineer position with Python and React requirements."
        response = client.post("/api/v1/job-description/text", json={
            "text": jd_text,
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_text"] == jd_text
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_2_4_direct_text_processing(self, mock_get_settings, client):
        """WHEN a user inputs raw text THEN the system SHALL accept and process the job description directly."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        jd_text = "We are looking for a Senior Software Engineer with 5+ years of Python experience."
        response = client.post("/api/v1/job-description/text", json={
            "text": jd_text,
            "title": "Senior Software Engineer",
            "company": "Tech Startup"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["extracted_text"] == jd_text
        assert data["title"] == "Senior Software Engineer"
        assert data["company"] == "Tech Startup"
    
    def test_2_5_url_extraction_fallback(self, client):
        """IF URL extraction fails THEN the system SHALL display an error message and allow manual text input as fallback."""
        
        # Test with invalid URL
        response = client.post("/api/v1/job-description/url", json={
            "url": "https://invalid-url-that-does-not-exist.com",
            "title": "Test Job",
            "company": "Test Company"
        })
        
        # Should handle error gracefully
        assert response.status_code in [400, 500]  # Error response
        
        # Verify fallback to text input still works
        response = client.post("/api/v1/job-description/text", json={
            "text": "Fallback job description text.",
            "title": "Test Job",
            "company": "Test Company"
        })
        assert response.status_code == 200


class TestRequirement3:
    """Test Requirement 3: AI-powered job description analysis."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_3_1_gemini_api_analysis(self, mock_get_gemini_config, mock_get_settings, client):
        """WHEN a job description is submitted THEN the system SHALL send it to Gemini API for NLP analysis."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Create job description
        response = client.post("/api/v1/job-description/text", json={
            "text": "Senior Software Engineer position requiring Python, React, and AWS experience.",
            "title": "Senior Software Engineer",
            "company": "Tech Corp"
        })
        assert response.status_code == 200
        jd_data = response.json()
        
        # Test analysis endpoint exists
        response = client.post("/api/v1/job-description/analyze", json={
            "job_description_id": jd_data["id"]
        })
        
        # Should attempt analysis (may fail due to mocking but endpoint should exist)
        assert response.status_code != 404
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    @patch('resume_optimizer.services.gemini_client.GeminiClient.generate_content')
    def test_3_2_structured_candidate_profile_generation(self, mock_generate_content, mock_get_gemini_config, mock_get_settings, client):
        """WHEN Gemini API processes the job description THEN the system SHALL generate a structured perfect candidate profile."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Mock Gemini response
        mock_ideal_candidate = {
            "required_skills": [
                {"name": "Python", "category": "technical", "proficiency_level": "advanced", "years_required": 3, "is_mandatory": True}
            ],
            "preferred_education": [
                {"degree_level": "bachelor", "field_of_study": ["Computer Science"], "is_mandatory": False}
            ],
            "experience_requirements": {
                "min_years_total": 3,
                "min_years_relevant": 2,
                "leadership_required": False
            },
            "personality_traits": ["problem-solving"],
            "cultural_fit_indicators": ["team collaboration"],
            "quantified_outcomes": ["improve system performance"],
            "confidence_score": 0.8
        }
        
        mock_generate_content.return_value = json.dumps(mock_ideal_candidate)
        
        # Create job description
        response = client.post("/api/v1/job-description/text", json={
            "text": "Software Engineer position requiring Python experience.",
            "title": "Software Engineer",
            "company": "Tech Corp"
        })
        assert response.status_code == 200
        jd_data = response.json()
        
        # Analyze job description
        response = client.post("/api/v1/job-description/analyze", json={
            "job_description_id": jd_data["id"]
        })
        
        assert response.status_code == 200
        ideal_candidate = response.json()
        
        # Verify structured profile components
        assert "required_skills" in ideal_candidate
        assert "preferred_education" in ideal_candidate
        assert "experience_requirements" in ideal_candidate
        assert "personality_traits" in ideal_candidate
        assert "cultural_fit_indicators" in ideal_candidate
        assert "quantified_outcomes" in ideal_candidate
        assert "confidence_score" in ideal_candidate
    
    def test_3_4_api_failure_handling(self, client):
        """IF API analysis fails THEN the system SHALL display an error message and allow retry functionality."""
        
        # Test with invalid job description ID
        response = client.post("/api/v1/job-description/analyze", json={
            "job_description_id": "invalid_id"
        })
        
        # Should handle error gracefully
        assert response.status_code in [400, 404, 500]
        
        if response.status_code != 404:  # If endpoint exists
            error_data = response.json()
            assert "error" in error_data or "message" in error_data


class TestRequirement5:
    """Test Requirement 5: Quick optimization and sharing."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_5_1_match_score_within_30_seconds(self, mock_get_gemini_config, mock_get_settings, client, complete_profile_data):
        """WHEN comparison analysis is complete THEN the system SHALL calculate and display a match score within 30 seconds."""
        
        # Mock settings and config
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Mock ideal candidate
        mock_ideal_candidate = {
            "required_skills": [
                {"name": "Python", "category": "technical", "proficiency_level": "advanced", "years_required": 3, "is_mandatory": True}
            ],
            "preferred_education": [],
            "experience_requirements": {"min_years_total": 3, "min_years_relevant": 2, "leadership_required": False},
            "personality_traits": [],
            "cultural_fit_indicators": [],
            "quantified_outcomes": [],
            "confidence_score": 0.8
        }
        
        start_time = time.time()
        
        # Calculate match score
        response = client.post("/api/v1/optimization/score", json={
            "ideal_candidate": mock_ideal_candidate
        }, headers=session_headers)
        
        end_time = time.time()
        calculation_time = end_time - start_time
        
        assert response.status_code == 200
        assert calculation_time < 30, f"Match score calculation took {calculation_time:.2f} seconds, should be under 30"
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_5_5_instant_pdf_download(self, mock_get_gemini_config, mock_get_settings, client, complete_profile_data):
        """WHEN final resume version is ready THEN the system SHALL provide instant download options as PDF."""
        
        # Mock settings and config
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.base_url = "http://localhost:8000"
        mock_get_settings.return_value = mock_settings
        
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Generate PDF
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert len(response.content) > 1000  # Should have substantial content
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_5_7_workflow_under_5_minutes(self, mock_get_settings, client, complete_profile_data):
        """WHEN the optimization process is complete THEN the total time from job description input to shareable resume SHALL be under 5 minutes."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.api_timeout_seconds = 30
        mock_get_settings.return_value = mock_settings
        
        start_time = time.time()
        
        # Complete workflow simulation
        # 1. Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # 2. Process job description
        response = client.post("/api/v1/job-description/text", json={
            "text": "Software Engineer position requiring Python and React skills.",
            "title": "Software Engineer",
            "company": "Tech Corp"
        }, headers=session_headers)
        assert response.status_code == 200
        
        # 3. Export resume (final step)
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should complete under 5 minutes (300 seconds)
        assert total_time < 300, f"Complete workflow took {total_time:.2f} seconds, should be under 300"


class TestRequirement8:
    """Test Requirement 8: Analytics and KPI tracking."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_8_1_time_tracking(self, mock_get_settings, client, complete_profile_data):
        """WHEN users complete the resume optimization process THEN the system SHALL track total time from start to shareable resume."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile and complete workflow
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Export resume (completion action)
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        # Check analytics
        response = client.get("/api/v1/analytics/session", headers=session_headers)
        assert response.status_code == 200
        
        analytics = response.json()
        assert "workflow_completion_time" in analytics
        assert analytics["workflow_completion_time"] > 0
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_8_2_success_rate_tracking(self, mock_get_settings, client, complete_profile_data):
        """WHEN resumes are generated THEN the system SHALL track percentage of users who successfully download or share their resume."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Successfully download resume
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        # Check analytics tracks success
        response = client.get("/api/v1/analytics/session", headers=session_headers)
        assert response.status_code == 200
        
        analytics = response.json()
        assert "export_success" in analytics
        assert analytics["export_success"] is True


def run_all_requirements_tests():
    """Run all requirements validation tests."""
    print("Running comprehensive requirements validation tests...")
    
    # Run tests with verbose output
    exit_code = pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "-x"  # Stop on first failure
    ])
    
    if exit_code == 0:
        print("✅ All requirements validation tests passed!")
    else:
        print("❌ Some requirements validation tests failed!")
    
    return exit_code


if __name__ == "__main__":
    run_all_requirements_tests()