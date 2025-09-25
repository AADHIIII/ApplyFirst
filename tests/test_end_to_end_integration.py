"""Comprehensive end-to-end integration tests for the complete Resume Optimizer workflow."""

import pytest
import asyncio
import json
import os
from datetime import date
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from httpx import AsyncClient

from resume_optimizer.api.main import create_app
from resume_optimizer.api.dependencies import reset_services
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Project, Skill, Award
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
from resume_optimizer.services.gemini_client import GeminiClient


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
    """Complete profile data for end-to-end testing."""
    return {
        "name": "Sarah Johnson",
        "email": "sarah.johnson@example.com",
        "phone": "+1-555-987-6543",
        "location": "Seattle, WA",
        "summary": "Experienced full-stack developer with expertise in modern web technologies",
        "linkedin_url": "https://linkedin.com/in/sarahjohnson",
        "github_url": "https://github.com/sarahjohnson",
        "education": [
            {
                "degree": "Master of Science in Computer Science",
                "institution": "University of Washington",
                "graduation_year": 2019,
                "gpa": 3.9,
                "relevant_coursework": ["Advanced Algorithms", "Machine Learning", "Software Architecture"]
            },
            {
                "degree": "Bachelor of Science in Computer Engineering",
                "institution": "University of California, Berkeley",
                "graduation_year": 2017,
                "gpa": 3.7,
                "relevant_coursework": ["Data Structures", "Computer Networks", "Database Systems"]
            }
        ],
        "experience": [
            {
                "title": "Senior Full-Stack Developer",
                "company": "TechFlow Solutions",
                "start_date": "2021-03-01",
                "end_date": "2024-01-15",
                "description": "Led development of enterprise web applications using React and Node.js",
                "achievements": [
                    "Architected and implemented microservices reducing system latency by 45%",
                    "Led cross-functional team of 8 developers and designers",
                    "Established CI/CD pipeline improving deployment frequency by 300%",
                    "Mentored 5 junior developers, with 100% promotion rate"
                ],
                "technologies": ["React", "Node.js", "TypeScript", "AWS", "Docker", "Kubernetes", "PostgreSQL"]
            },
            {
                "title": "Full-Stack Developer",
                "company": "InnovateTech Startup",
                "start_date": "2019-06-01",
                "end_date": "2021-02-28",
                "description": "Developed scalable web applications from concept to production",
                "achievements": [
                    "Built MVP that secured $2M Series A funding",
                    "Implemented real-time features serving 10K+ concurrent users",
                    "Reduced page load times by 60% through optimization"
                ],
                "technologies": ["Python", "Django", "React", "Redis", "PostgreSQL", "AWS"]
            }
        ],
        "projects": [
            {
                "name": "AI-Powered Code Review Assistant",
                "description": "Open-source tool that uses machine learning to provide automated code review suggestions",
                "technologies": ["Python", "TensorFlow", "FastAPI", "React", "Docker"],
                "start_date": "2023-01-01",
                "end_date": "2023-12-31",
                "url": "https://github.com/sarahjohnson/ai-code-reviewer",
                "achievements": ["1000+ GitHub stars", "Featured in TechCrunch", "Used by 50+ companies"]
            },
            {
                "name": "Real-Time Collaboration Platform",
                "description": "Web application enabling real-time document collaboration with video conferencing",
                "technologies": ["Node.js", "Socket.io", "React", "WebRTC", "MongoDB"],
                "start_date": "2022-06-01",
                "end_date": "2022-12-31",
                "url": "https://github.com/sarahjohnson/collab-platform",
                "achievements": ["Supports 100+ concurrent users", "Sub-100ms latency", "99.9% uptime"]
            }
        ],
        "skills": [
            {"name": "Python", "category": "technical", "proficiency": "expert", "years_experience": 6},
            {"name": "JavaScript", "category": "technical", "proficiency": "expert", "years_experience": 5},
            {"name": "React", "category": "technical", "proficiency": "expert", "years_experience": 4},
            {"name": "Node.js", "category": "technical", "proficiency": "advanced", "years_experience": 4},
            {"name": "TypeScript", "category": "technical", "proficiency": "advanced", "years_experience": 3},
            {"name": "AWS", "category": "technical", "proficiency": "advanced", "years_experience": 3},
            {"name": "Docker", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
            {"name": "Kubernetes", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
            {"name": "Leadership", "category": "soft", "proficiency": "advanced"},
            {"name": "Communication", "category": "soft", "proficiency": "expert"},
            {"name": "Problem Solving", "category": "soft", "proficiency": "expert"},
            {"name": "Team Collaboration", "category": "soft", "proficiency": "advanced"},
            {"name": "Spanish", "category": "language", "proficiency": "intermediate"},
            {"name": "AWS Certified Solutions Architect", "category": "certification", "proficiency": "advanced"}
        ],
        "hobbies": ["Rock climbing", "Photography", "Open source contributing", "Mentoring", "Tech blogging"],
        "awards": [
            {
                "name": "Tech Innovation Award 2023",
                "issuer": "TechFlow Solutions",
                "date_received": "2023-12-15",
                "description": "Recognition for outstanding technical innovation and leadership"
            },
            {
                "name": "Best Graduation Project",
                "issuer": "University of Washington",
                "date_received": "2019-06-15",
                "description": "Awarded for exceptional master's thesis on distributed systems"
            }
        ]
    }


@pytest.fixture
def senior_engineer_job_description():
    """Job description for a senior software engineer position."""
    return {
        "text": """
        Senior Software Engineer - Cloud Platform Team
        
        We are seeking an exceptional Senior Software Engineer to join our Cloud Platform team at CloudTech Innovations. 
        This role is perfect for a seasoned developer who thrives in a fast-paced, collaborative environment and is 
        passionate about building scalable, high-performance systems that serve millions of users worldwide.
        
        Key Responsibilities:
        • Design and implement scalable microservices architecture using modern cloud technologies
        • Lead technical initiatives and mentor junior team members
        • Collaborate with product managers and designers to deliver exceptional user experiences
        • Optimize system performance and ensure 99.9% uptime for critical services
        • Participate in code reviews and maintain high code quality standards
        • Drive adoption of best practices in DevOps, testing, and deployment
        
        Required Qualifications:
        • 5+ years of experience in software development with strong proficiency in Python or JavaScript
        • Expert-level knowledge of React and modern frontend frameworks
        • Extensive experience with cloud platforms (AWS, Azure, or GCP)
        • Proficiency with containerization technologies (Docker, Kubernetes)
        • Strong understanding of microservices architecture and distributed systems
        • Experience with CI/CD pipelines and DevOps practices
        • Excellent leadership and communication skills
        • Bachelor's or Master's degree in Computer Science or related field
        
        Preferred Qualifications:
        • Experience with TypeScript and Node.js
        • Knowledge of machine learning and AI technologies
        • Open source contributions and community involvement
        • Experience in startup or high-growth environments
        • AWS certifications (Solutions Architect, Developer, etc.)
        • Experience with real-time systems and WebSocket technologies
        
        What We Offer:
        • Competitive salary and equity package
        • Comprehensive health, dental, and vision insurance
        • Flexible work arrangements and remote-friendly culture
        • Professional development budget and conference attendance
        • Opportunity to work on cutting-edge technology with global impact
        
        Join our team of innovative engineers and help us build the future of cloud computing!
        """,
        "title": "Senior Software Engineer - Cloud Platform",
        "company": "CloudTech Innovations"
    }


class TestCompleteWorkflow:
    """Test the complete end-to-end workflow from profile creation to resume export."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    @patch('resume_optimizer.services.gemini_client.GeminiClient.generate_content')
    def test_complete_user_journey_success_path(
        self, 
        mock_generate_content,
        mock_get_gemini_config, 
        mock_get_settings, 
        client, 
        complete_profile_data, 
        senior_engineer_job_description
    ):
        """Test the complete successful user journey from start to finish."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_settings.base_url = "http://localhost:8000"
        mock_settings.smtp_server = None
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_gemini_config.model = "gemini-1.5-pro"
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Mock Gemini API responses
        mock_ideal_candidate_response = {
            "required_skills": [
                {"name": "Python", "category": "technical", "proficiency_level": "expert", "years_required": 5, "is_mandatory": True},
                {"name": "React", "category": "technical", "proficiency_level": "expert", "years_required": 4, "is_mandatory": True},
                {"name": "AWS", "category": "technical", "proficiency_level": "advanced", "years_required": 3, "is_mandatory": True},
                {"name": "Kubernetes", "category": "technical", "proficiency_level": "advanced", "years_required": 2, "is_mandatory": True},
                {"name": "Leadership", "category": "soft", "proficiency_level": "advanced", "is_mandatory": True}
            ],
            "preferred_education": [
                {"degree_level": "master", "field_of_study": ["Computer Science", "Software Engineering"], "is_mandatory": False}
            ],
            "experience_requirements": {
                "min_years_total": 5,
                "min_years_relevant": 4,
                "leadership_required": True,
                "industry_experience": ["Technology", "Cloud Computing"],
                "role_types": ["Senior Software Engineer", "Tech Lead"]
            },
            "personality_traits": ["innovative", "collaborative", "detail-oriented"],
            "cultural_fit_indicators": ["startup experience", "open source contributions", "continuous learning"],
            "quantified_outcomes": ["improve system performance by 40%", "lead teams of 5+ developers", "maintain 99.9% uptime"],
            "confidence_score": 0.95
        }
        
        mock_generate_content.return_value = json.dumps(mock_ideal_candidate_response)
        
        session_headers = {}
        
        # Step 1: Create user profile
        print("Step 1: Creating user profile...")
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        
        profile_response = response.json()
        assert profile_response["name"] == "Sarah Johnson"
        assert profile_response["email"] == "sarah.johnson@example.com"
        assert "id" in profile_response
        
        # Capture session ID
        session_id = response.headers.get("X-Session-ID")
        assert session_id is not None
        session_headers["X-Session-ID"] = session_id
        
        # Step 2: Verify profile retrieval
        print("Step 2: Verifying profile retrieval...")
        response = client.get("/api/v1/profile/", headers=session_headers)
        assert response.status_code == 200
        retrieved_profile = response.json()
        assert retrieved_profile["name"] == "Sarah Johnson"
        
        # Step 3: Process job description
        print("Step 3: Processing job description...")
        response = client.post(
            "/api/v1/job-description/text", 
            json=senior_engineer_job_description,
            headers=session_headers
        )
        assert response.status_code == 200
        
        jd_response = response.json()
        assert jd_response["title"] == "Senior Software Engineer - Cloud Platform"
        assert jd_response["company"] == "CloudTech Innovations"
        assert "id" in jd_response
        
        # Step 4: Analyze job description to get ideal candidate
        print("Step 4: Analyzing job description...")
        response = client.post(
            "/api/v1/job-description/analyze",
            json={"job_description_id": jd_response["id"]},
            headers=session_headers
        )
        assert response.status_code == 200
        
        ideal_candidate = response.json()
        assert len(ideal_candidate["required_skills"]) > 0
        assert ideal_candidate["confidence_score"] > 0.8
        
        # Step 5: Compare profile to ideal candidate
        print("Step 5: Comparing profile to ideal candidate...")
        response = client.post(
            "/api/v1/optimization/compare",
            json={"ideal_candidate": ideal_candidate},
            headers=session_headers
        )
        assert response.status_code == 200
        
        comparison = response.json()
        assert "matching_skills" in comparison
        assert "missing_skills" in comparison
        assert "skill_gaps" in comparison
        assert "overall_match_percentage" in comparison
        
        # Step 6: Generate optimization recommendations
        print("Step 6: Generating optimization recommendations...")
        response = client.post(
            "/api/v1/optimization/recommendations",
            json={
                "comparison": comparison,
                "ideal_candidate": ideal_candidate
            },
            headers=session_headers
        )
        assert response.status_code == 200
        
        recommendations = response.json()
        assert len(recommendations) <= 5
        assert len(recommendations) > 0
        
        # Verify recommendation structure
        for rec in recommendations:
            assert "priority" in rec
            assert "category" in rec
            assert "description" in rec
            assert "impact_score" in rec
            assert rec["priority"] >= 1
            assert rec["impact_score"] >= 0
        
        # Step 7: Apply optimizations
        print("Step 7: Applying optimizations...")
        response = client.post(
            "/api/v1/optimization/apply",
            json={"recommendations": recommendations[:3]},  # Apply top 3 recommendations
            headers=session_headers
        )
        assert response.status_code == 200
        
        optimized_profile = response.json()
        assert "original_profile" in optimized_profile
        assert "optimized_profile" in optimized_profile
        assert "applied_recommendations" in optimized_profile
        assert "overall_improvement" in optimized_profile
        assert optimized_profile["overall_improvement"] > 0
        
        # Step 8: Calculate final match score
        print("Step 8: Calculating final match score...")
        response = client.post(
            "/api/v1/optimization/score",
            json={"ideal_candidate": ideal_candidate},
            headers=session_headers
        )
        assert response.status_code == 200
        
        match_score = response.json()
        assert "overall_score" in match_score
        assert "skills_score" in match_score
        assert "experience_score" in match_score
        assert "education_score" in match_score
        assert "match_quality" in match_score
        assert 0 <= match_score["overall_score"] <= 100
        
        # Step 9: Export optimized resume as PDF
        print("Step 9: Exporting optimized resume as PDF...")
        response = client.get(
            "/api/v1/export/pdf",
            params={"template": "professional"},
            headers=session_headers
        )
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert len(response.content) > 1000  # PDF should have substantial content
        
        # Step 10: Export as JSON
        print("Step 10: Exporting as JSON...")
        response = client.get("/api/v1/export/json", headers=session_headers)
        assert response.status_code == 200
        
        json_export = response.json()
        assert "profile" in json_export
        assert "optimization_results" in json_export
        assert "match_score" in json_export
        assert "export_metadata" in json_export
        
        # Step 11: Generate shareable link
        print("Step 11: Generating shareable link...")
        response = client.post(
            "/api/v1/export/share",
            json={"template": "professional", "expires_in_hours": 24},
            headers=session_headers
        )
        assert response.status_code == 200
        
        share_response = response.json()
        assert "share_url" in share_response
        assert "expires_at" in share_response
        assert share_response["share_url"].startswith("http")
        
        # Step 12: Check analytics tracking
        print("Step 12: Checking analytics...")
        response = client.get("/api/v1/analytics/session", headers=session_headers)
        assert response.status_code == 200
        
        analytics = response.json()
        assert "session_id" in analytics
        assert "workflow_completion_time" in analytics
        assert "optimization_success" in analytics
        assert analytics["optimization_success"] is True
        
        print("✅ Complete workflow test passed successfully!")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    def test_workflow_performance_requirements(
        self, 
        mock_get_gemini_config, 
        mock_get_settings, 
        client, 
        complete_profile_data, 
        senior_engineer_job_description
    ):
        """Test that the workflow meets performance requirements (under 5 minutes)."""
        import time
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.api_timeout_seconds = 30
        mock_settings.max_retries = 3
        mock_get_settings.return_value = mock_settings
        
        # Mock Gemini config
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        start_time = time.time()
        
        # Simulate the critical path of the workflow
        session_headers = {}
        
        # Create profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers["X-Session-ID"] = response.headers.get("X-Session-ID")
        
        # Process job description
        response = client.post(
            "/api/v1/job-description/text", 
            json=senior_engineer_job_description,
            headers=session_headers
        )
        assert response.status_code == 200
        
        # Export PDF (final step)
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        # Note: This might fail due to missing optimization, but we're testing performance
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should complete basic operations in under 30 seconds (excluding AI processing)
        assert total_time < 30, f"Basic workflow took {total_time:.2f} seconds, should be under 30"
        
        print(f"✅ Performance test passed: {total_time:.2f} seconds")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_error_handling_throughout_workflow(
        self, 
        mock_get_settings, 
        client, 
        complete_profile_data
    ):
        """Test error handling at various points in the workflow."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        session_headers = {}
        
        # Test 1: Try to get profile before creating one
        response = client.get("/api/v1/profile/")
        assert response.status_code == 200
        assert response.json() is None
        
        # Test 2: Try to export without profile
        response = client.get("/api/v1/export/pdf")
        assert response.status_code == 400
        assert "No profile found" in response.json()["message"]
        
        # Test 3: Create profile with invalid data
        invalid_profile = {"name": "", "email": "invalid-email"}
        response = client.post("/api/v1/profile/", json=invalid_profile)
        assert response.status_code == 400
        
        # Test 4: Create valid profile
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_headers["X-Session-ID"] = response.headers.get("X-Session-ID")
        
        # Test 5: Try to process empty job description
        response = client.post(
            "/api/v1/job-description/text",
            json={"text": "", "title": "Test", "company": "Test"},
            headers=session_headers
        )
        assert response.status_code == 400
        
        # Test 6: Try to optimize without job description analysis
        response = client.post(
            "/api/v1/optimization/compare",
            json={"ideal_candidate": {}},
            headers=session_headers
        )
        assert response.status_code == 400
        
        print("✅ Error handling test passed!")
    
    def test_session_management_throughout_workflow(self, client, complete_profile_data):
        """Test session management and isolation throughout the workflow."""
        
        # Create two separate sessions
        response1 = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response1.status_code == 200
        session1_id = response1.headers.get("X-Session-ID")
        
        profile_data_2 = complete_profile_data.copy()
        profile_data_2["name"] = "Different User"
        profile_data_2["email"] = "different@example.com"
        
        response2 = client.post("/api/v1/profile/", json=profile_data_2)
        assert response2.status_code == 200
        session2_id = response2.headers.get("X-Session-ID")
        
        # Verify sessions are different
        assert session1_id != session2_id
        
        # Verify session isolation
        headers1 = {"X-Session-ID": session1_id}
        headers2 = {"X-Session-ID": session2_id}
        
        response1 = client.get("/api/v1/profile/", headers=headers1)
        response2 = client.get("/api/v1/profile/", headers=headers2)
        
        assert response1.json()["name"] == "Sarah Johnson"
        assert response2.json()["name"] == "Different User"
        
        # Test cross-session access (should not work)
        response = client.get("/api/v1/profile/", headers={"X-Session-ID": "invalid-session"})
        assert response.status_code == 200
        assert response.json() is None
        
        print("✅ Session management test passed!")


class TestWorkflowEdgeCases:
    """Test edge cases and boundary conditions in the workflow."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_minimal_profile_workflow(self, mock_get_settings, client):
        """Test workflow with minimal profile data."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        minimal_profile = {
            "name": "Min User",
            "email": "min@example.com",
            "phone": "555-000-0000",
            "location": "City, State"
        }
        
        response = client.post("/api/v1/profile/", json=minimal_profile)
        assert response.status_code == 200
        
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Should still be able to export basic resume
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        print("✅ Minimal profile workflow test passed!")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_large_profile_workflow(self, mock_get_settings, client, complete_profile_data):
        """Test workflow with very large profile data."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Expand profile with many entries
        large_profile = complete_profile_data.copy()
        
        # Add many skills
        for i in range(20):
            large_profile["skills"].append({
                "name": f"Skill {i}",
                "category": "technical",
                "proficiency": "intermediate"
            })
        
        # Add many experiences
        for i in range(10):
            large_profile["experience"].append({
                "title": f"Position {i}",
                "company": f"Company {i}",
                "start_date": "2020-01-01",
                "end_date": "2020-12-31",
                "description": f"Description for position {i}",
                "achievements": [f"Achievement {i}.1", f"Achievement {i}.2"],
                "technologies": [f"Tech {i}.1", f"Tech {i}.2"]
            })
        
        response = client.post("/api/v1/profile/", json=large_profile)
        assert response.status_code == 200
        
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Should handle large profile gracefully
        response = client.get("/api/v1/profile/", headers=session_headers)
        assert response.status_code == 200
        
        profile = response.json()
        assert len(profile["skills"]) >= 20
        assert len(profile["experience"]) >= 10
        
        print("✅ Large profile workflow test passed!")


class TestWorkflowRecovery:
    """Test workflow recovery and resilience."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_workflow_interruption_recovery(self, mock_get_settings, client, complete_profile_data):
        """Test recovery from workflow interruptions."""
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        # Start workflow
        response = client.post("/api/v1/profile/", json=complete_profile_data)
        assert response.status_code == 200
        session_id = response.headers.get("X-Session-ID")
        session_headers = {"X-Session-ID": session_id}
        
        # Simulate interruption - user comes back later
        # Profile should still be accessible
        response = client.get("/api/v1/profile/", headers=session_headers)
        assert response.status_code == 200
        assert response.json()["name"] == "Sarah Johnson"
        
        # Should be able to continue workflow
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        print("✅ Workflow interruption recovery test passed!")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])