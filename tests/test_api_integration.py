"""Integration tests for the Resume Optimizer API."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from httpx import AsyncClient

from resume_optimizer.api.main import create_app
from resume_optimizer.api.dependencies import reset_services
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Project, Skill, Award
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
from resume_optimizer.models.optimization import OptimizedProfile


@pytest.fixture
def app():
    """Create test FastAPI application."""
    import os
    # Set environment variable for testing
    os.environ['GEMINI_API_KEY'] = 'test_api_key'
    try:
        return create_app()
    finally:
        # Clean up
        if 'GEMINI_API_KEY' in os.environ:
            del os.environ['GEMINI_API_KEY']


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
async def async_client(app):
    """Create async test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def reset_service_instances():
    """Reset service instances before each test."""
    reset_services()
    yield
    reset_services()


@pytest.fixture
def sample_profile_data():
    """Sample profile data for testing."""
    return {
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-0123456",
        "location": "San Francisco, CA",
        "education": [
            {
                "degree": "Bachelor of Science in Computer Science",
                "institution": "University of California, Berkeley",
                "graduation_year": 2020,
                "gpa": 3.8,
                "relevant_coursework": ["Data Structures", "Algorithms", "Software Engineering"]
            }
        ],
        "experience": [
            {
                "title": "Software Engineer",
                "company": "Tech Corp",
                "start_date": "2020-06-01",
                "end_date": "2023-12-31",
                "description": "Developed web applications using Python and React",
                "achievements": ["Improved system performance by 30%", "Led team of 3 developers"],
                "technologies": ["Python", "React", "PostgreSQL"]
            }
        ],
        "projects": [
            {
                "name": "E-commerce Platform",
                "description": "Built a full-stack e-commerce platform",
                "technologies": ["Python", "Django", "React", "PostgreSQL"],
                "start_date": "2023-01-01",
                "end_date": "2023-06-01",
                "url": "https://github.com/johndoe/ecommerce"
            }
        ],
        "skills": [
            {"name": "Python", "category": "technical", "proficiency": "advanced", "years_experience": 3},
            {"name": "React", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
            {"name": "Leadership", "category": "soft", "proficiency": "intermediate"}
        ],
        "hobbies": ["Photography", "Hiking", "Open Source Contributing"],
        "awards": [
            {
                "name": "Dean's List 2019",
                "issuer": "University of California, Berkeley",
                "date_received": "2019-12-15",
                "description": "Academic excellence recognition"
            },
            {
                "name": "Best Hackathon Project 2020",
                "issuer": "TechCrunch Disrupt",
                "date_received": "2020-09-15",
                "description": "First place in hackathon competition"
            }
        ]
    }


@pytest.fixture
def sample_job_description():
    """Sample job description for testing."""
    return JobDescription(
        id="jd_123",
        title="Senior Software Engineer",
        company="Tech Startup",
        raw_text="We are looking for a Senior Software Engineer with extensive experience in Python and React development. The ideal candidate will have strong leadership skills and the ability to work in a fast-paced startup environment. This role requires someone who can design scalable architectures and mentor junior developers.",  # Fixed: Made longer than 50 characters
        extracted_text="We are looking for a Senior Software Engineer with extensive experience in Python and React development. The ideal candidate will have strong leadership skills and the ability to work in a fast-paced startup environment. This role requires someone who can design scalable architectures and mentor junior developers.",
        source_url="https://example.com/job",
        parsed_sections=ParsedSections(
            requirements=["5+ years Python experience", "React expertise", "Leadership skills"],
            responsibilities=["Lead development team", "Design architecture", "Code review"],
            qualifications=["Bachelor's degree", "5+ years experience"],
            benefits=["Health insurance", "401k", "Remote work"]
        ),
        created_at="2024-01-01T00:00:00Z"
    )


@pytest.fixture
def sample_ideal_candidate():
    """Sample ideal candidate for testing."""
    return IdealCandidate(
        required_skills=[
            SkillRequirement(name="Python", proficiency_level="advanced", years_required=5, category="technical"),  # Fixed: Use proficiency_level
            SkillRequirement(name="React", proficiency_level="advanced", years_required=3, category="technical"),
            SkillRequirement(name="Leadership", proficiency_level="intermediate", years_required=2, category="soft")
        ],
        preferred_education=[],  # Fixed: Use empty list for now since EducationRequirement is complex
        experience_requirements=ExperienceRequirement(  # Fixed: Use proper ExperienceRequirement object
            min_years_total=5,
            min_years_relevant=3,
            industry_experience=["Technology", "Software Development"],
            role_types=["Software Engineer", "Senior Developer"],
            leadership_required=True
        ),
        ideal_projects=[],  # Fixed: Use empty list for now since ProjectType is complex
        personality_traits=["Team player", "Problem solver", "Detail-oriented"],
        cultural_fit_indicators=["Remote work experience", "Startup experience"],
        quantified_outcomes=["Improved performance by X%", "Led team of Y developers"]
    )


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data


class TestProfileEndpoints:
    """Test profile management endpoints."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_create_profile(self, mock_get_settings, client, sample_profile_data):
        """Test profile creation."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        response = client.post("/api/v1/profile/", json=sample_profile_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == sample_profile_data["name"]
        assert data["email"] == sample_profile_data["email"]
        assert "id" in data
        assert "created_at" in data
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_get_profile_not_found(self, mock_get_settings, client):
        """Test getting non-existent profile."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        response = client.get("/api/v1/profile/")
        assert response.status_code == 200
        assert response.json() is None
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_update_profile_not_found(self, mock_get_settings, client, sample_profile_data):
        """Test updating non-existent profile."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        response = client.put("/api/v1/profile/", json=sample_profile_data)
        assert response.status_code == 400
        assert "No profile found for session" in response.json()["message"]
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_profile_workflow(self, mock_get_settings, client, sample_profile_data):
        """Test complete profile workflow: create, get, update, delete."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Create profile
        response = client.post("/api/v1/profile/", json=sample_profile_data)
        assert response.status_code == 200
        profile_data = response.json()
        session_id = response.headers.get("X-Session-ID")
        
        # Get profile (use same session)
        headers = {"X-Session-ID": session_id} if session_id else {}
        response = client.get("/api/v1/profile/", headers=headers)
        assert response.status_code == 200
        retrieved_profile = response.json()
        assert retrieved_profile is not None
        assert retrieved_profile["id"] == profile_data["id"]
        
        # Update profile
        updated_data = sample_profile_data.copy()
        updated_data["name"] = "Jane Doe"
        response = client.put("/api/v1/profile/", json=updated_data, headers=headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Jane Doe"
        
        # Delete profile
        response = client.delete("/api/v1/profile/", headers=headers)
        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"]
        
        # Verify deletion
        response = client.get("/api/v1/profile/", headers=headers)
        assert response.status_code == 200
        assert response.json() is None


class TestJobDescriptionEndpoints:
    """Test job description processing endpoints."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_process_text_job_description(self, mock_get_settings, client):
        """Test processing job description from text."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        jd_text = "We are looking for a Senior Software Engineer with Python and React experience."
        
        response = client.post("/api/v1/job-description/text", json={
            "text": jd_text,
            "title": "Senior Software Engineer",
            "company": "Tech Corp"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Senior Software Engineer"
        assert data["company"] == "Tech Corp"
        assert data["extracted_text"] == jd_text
        assert "id" in data
    
    def test_process_text_job_description_empty(self, client):
        """Test processing empty job description text."""
        response = client.post("/api/v1/job-description/text", json={
            "text": "",
            "title": "Test Job",
            "company": "Test Company"
        })
        
        assert response.status_code == 400
        assert "cannot be empty" in response.json()["message"]
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.services.job_description.JobDescriptionService.process_url_input')
    def test_process_url_job_description(self, mock_process_url, mock_get_settings, client, sample_job_description):
        """Test processing job description from URL."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        # Mock URL processing
        mock_process_url.return_value = sample_job_description
        
        response = client.post("/api/v1/job-description/url", json={
            "url": "https://example.com/job",
            "title": "Senior Software Engineer",
            "company": "Tech Corp"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == sample_job_description.title
        assert data["company"] == sample_job_description.company


class TestOptimizationEndpoints:
    """Test optimization and scoring endpoints."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_optimization_status_no_profile(self, mock_get_gemini_config, mock_get_settings, client):
        """Test optimization status with no profile."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        response = client.get("/api/v1/optimization/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["has_profile"] is False
        assert data["ready_for_optimization"] is False
        assert "session_id" in data
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_compare_profile_no_profile(self, mock_get_gemini_config, mock_get_settings, client, sample_ideal_candidate):
        """Test profile comparison with no profile."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        response = client.post("/api/v1/optimization/compare", json={
            "ideal_candidate": sample_ideal_candidate.model_dump()
        })
        
        assert response.status_code == 400
        assert "No profile found for session" in response.json()["message"]


class TestExportEndpoints:
    """Test export and sharing endpoints."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_export_pdf_no_profile(self, mock_get_settings, client):
        """Test PDF export with no profile."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.base_url = "http://localhost:8000"
        mock_settings.smtp_server = None
        mock_get_settings.return_value = mock_settings
        
        response = client.get("/api/v1/export/pdf")
        assert response.status_code == 400
        assert "No profile found for session" in response.json()["message"]
    
    def test_get_available_templates(self, client):
        """Test getting available resume templates."""
        response = client.get("/api/v1/export/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        templates = data["templates"]
        assert len(templates) > 0
        
        # Check template structure
        for template in templates:
            assert "name" in template
            assert "display_name" in template
            assert "description" in template


class TestMiddleware:
    """Test custom middleware functionality."""
    
    def test_session_middleware(self, client):
        """Test session middleware adds session ID."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "X-Session-ID" in response.headers
    
    def test_rate_limiting_headers(self, client):
        """Test rate limiting middleware adds headers."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Window" in response.headers


class TestErrorHandling:
    """Test error handling and exception responses."""
    
    def test_validation_error_format(self, client):
        """Test validation error response format."""
        response = client.post("/api/v1/job-description/text", json={
            "text": "",  # Empty text should trigger validation error
            "title": "Test Job"
        })
        
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Validation Error"
        assert data["type"] == "validation_error"
        assert "message" in data
    
    def test_session_error_format(self, client, sample_profile_data):
        """Test session error response format."""
        response = client.put("/api/v1/profile/", json=sample_profile_data)
        
        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "Session Error"
        assert data["type"] == "session_error"
        assert "message" in data
    
    def test_404_error_format(self, client):
        """Test 404 error response format."""
        response = client.get("/api/v1/nonexistent")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data


@pytest.mark.asyncio
class TestAsyncEndpoints:
    """Test async endpoint functionality."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_async_profile_creation(self, mock_get_settings, client, sample_profile_data):
        """Test async profile creation using sync client."""
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        response = client.post("/api/v1/profile/", json=sample_profile_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == sample_profile_data["name"]
        assert "id" in data