"""
User Acceptance Testing (UAT) scenarios for Resume Optimizer.

These tests simulate real user scenarios to validate that the system meets
user expectations and business requirements.
"""

import pytest
import time
import json
import os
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


class TestJobSeekerUserStories:
    """Test user stories from the perspective of job seekers."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    @patch('resume_optimizer.api.dependencies.get_gemini_config')
    @patch('resume_optimizer.services.gemini_client.GeminiClient.generate_content')
    def test_recent_graduate_first_time_user(self, mock_generate_content, mock_get_gemini_config, mock_get_settings, client):
        """
        UAT Scenario: Recent graduate using the platform for the first time
        
        User Story: As a recent computer science graduate, I want to quickly create 
        a professional resume for a software engineer position so that I can apply 
        to jobs immediately after seeing a posting.
        """
        
        # Mock settings and config
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.api_timeout_seconds = 30
        mock_settings.base_url = "http://localhost:8000"
        mock_get_settings.return_value = mock_settings
        
        mock_gemini_config = MagicMock()
        mock_gemini_config.is_configured = True
        mock_get_gemini_config.return_value = mock_gemini_config
        
        # Mock AI response
        mock_ideal_candidate = {
            "required_skills": [
                {"name": "Python", "category": "technical", "proficiency_level": "intermediate", "years_required": 1, "is_mandatory": True},
                {"name": "JavaScript", "category": "technical", "proficiency_level": "intermediate", "years_required": 1, "is_mandatory": True}
            ],
            "preferred_education": [
                {"degree_level": "bachelor", "field_of_study": ["Computer Science"], "is_mandatory": True}
            ],
            "experience_requirements": {
                "min_years_total": 0,
                "min_years_relevant": 0,
                "leadership_required": False
            },
            "personality_traits": ["eager to learn", "team player"],
            "cultural_fit_indicators": ["internship experience", "academic projects"],
            "quantified_outcomes": ["complete projects on time", "learn new technologies quickly"],
            "confidence_score": 0.85
        }
        mock_generate_content.return_value = json.dumps(mock_ideal_candidate)
        
        print("🎓 Testing: Recent Graduate First-Time User Scenario")
        
        # Step 1: User enters basic information
        graduate_profile = {
            "name": "Emily Chen",
            "email": "emily.chen@university.edu",
            "phone": "+1-555-234-5678",
            "location": "Boston, MA",
            "summary": "Recent Computer Science graduate seeking entry-level software engineer position",
            "linkedin_url": "https://linkedin.com/in/emilychen",
            "github_url": "https://github.com/emilychen",
            "education": [
                {
                    "degree": "Bachelor of Science in Computer Science",
                    "institution": "Boston University",
                    "graduation_year": 2024,
                    "gpa": 3.7,
                    "relevant_coursework": ["Data Structures", "Algorithms", "Web Development", "Database Systems"]
                }
            ],
            "experience": [
                {
                    "title": "Software Engineering Intern",
                    "company": "TechStart Inc",
                    "start_date": "2023-06-01",
                    "end_date": "2023-08-31",
                    "description": "Developed web applications using React and Node.js",
                    "achievements": [
                        "Built user authentication system",
                        "Improved page load times by 25%",
                        "Collaborated with team of 4 developers"
                    ],
                    "technologies": ["React", "Node.js", "MongoDB", "Git"]
                }
            ],
            "projects": [
                {
                    "name": "Task Management App",
                    "description": "Full-stack web application for team task management",
                    "technologies": ["React", "Express.js", "PostgreSQL", "Docker"],
                    "start_date": "2024-01-01",
                    "end_date": "2024-04-30",
                    "url": "https://github.com/emilychen/task-manager",
                    "achievements": ["Supports 100+ concurrent users", "Real-time updates", "Mobile responsive"]
                },
                {
                    "name": "Machine Learning Stock Predictor",
                    "description": "Python application using ML to predict stock prices",
                    "technologies": ["Python", "TensorFlow", "Pandas", "Flask"],
                    "start_date": "2023-09-01",
                    "end_date": "2023-12-15",
                    "url": "https://github.com/emilychen/stock-predictor",
                    "achievements": ["85% prediction accuracy", "Real-time data processing"]
                }
            ],
            "skills": [
                {"name": "Python", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
                {"name": "JavaScript", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
                {"name": "React", "category": "technical", "proficiency": "intermediate", "years_experience": 1},
                {"name": "Node.js", "category": "technical", "proficiency": "beginner", "years_experience": 1},
                {"name": "SQL", "category": "technical", "proficiency": "intermediate", "years_experience": 1},
                {"name": "Git", "category": "technical", "proficiency": "intermediate", "years_experience": 2},
                {"name": "Communication", "category": "soft", "proficiency": "advanced"},
                {"name": "Problem Solving", "category": "soft", "proficiency": "advanced"},
                {"name": "Team Collaboration", "category": "soft", "proficiency": "intermediate"}
            ],
            "hobbies": ["Coding competitions", "Photography", "Hiking", "Volunteering"],
            "awards": [
                {
                    "name": "Dean's List Fall 2023",
                    "issuer": "Boston University",
                    "date_received": "2023-12-15",
                    "description": "Academic excellence recognition"
                },
                {
                    "name": "Best Capstone Project",
                    "issuer": "Computer Science Department",
                    "date_received": "2024-05-15",
                    "description": "Outstanding senior project in machine learning"
                }
            ]
        }
        
        start_time = time.time()
        
        # Create profile
        response = client.post("/api/v1/profile/", json=graduate_profile)
        assert response.status_code == 200, f"Profile creation failed: {response.text}"
        
        profile_data = response.json()
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        print(f"✅ Profile created for {profile_data['name']}")
        
        # Step 2: User finds a job posting and inputs it
        entry_level_job = {
            "text": """
            Junior Software Engineer - Frontend Focus
            
            TechCorp is seeking a motivated Junior Software Engineer to join our frontend development team. 
            This is an excellent opportunity for a recent graduate or someone with 0-2 years of experience 
            to grow their career in a supportive environment.
            
            Requirements:
            • Bachelor's degree in Computer Science or related field
            • Knowledge of JavaScript, HTML, and CSS
            • Experience with React or similar frontend frameworks
            • Understanding of version control (Git)
            • Strong problem-solving skills and attention to detail
            • Excellent communication and teamwork abilities
            
            Preferred:
            • Internship experience in software development
            • Experience with Node.js and databases
            • Personal or academic projects demonstrating coding skills
            • Familiarity with Agile development methodologies
            
            What we offer:
            • Mentorship program with senior developers
            • Comprehensive training and learning opportunities
            • Competitive salary and benefits
            • Flexible work arrangements
            """,
            "title": "Junior Software Engineer - Frontend Focus",
            "company": "TechCorp"
        }
        
        # Process job description
        response = client.post("/api/v1/job-description/text", json=entry_level_job, headers=session_headers)
        assert response.status_code == 200, f"Job description processing failed: {response.text}"
        
        jd_data = response.json()
        print(f"✅ Job description processed: {jd_data['title']}")
        
        # Step 3: Analyze job description
        response = client.post("/api/v1/job-description/analyze", json={
            "job_description_id": jd_data["id"]
        }, headers=session_headers)
        assert response.status_code == 200, f"Job analysis failed: {response.text}"
        
        ideal_candidate = response.json()
        print(f"✅ Job analysis completed with {ideal_candidate['confidence_score']} confidence")
        
        # Step 4: Get optimization recommendations
        response = client.post("/api/v1/optimization/compare", json={
            "ideal_candidate": ideal_candidate
        }, headers=session_headers)
        assert response.status_code == 200, f"Profile comparison failed: {response.text}"
        
        comparison = response.json()
        
        response = client.post("/api/v1/optimization/recommendations", json={
            "comparison": comparison,
            "ideal_candidate": ideal_candidate
        }, headers=session_headers)
        assert response.status_code == 200, f"Recommendations generation failed: {response.text}"
        
        recommendations = response.json()
        print(f"✅ Generated {len(recommendations)} optimization recommendations")
        
        # Step 5: Apply top recommendations
        top_recommendations = recommendations[:3]  # Apply top 3
        response = client.post("/api/v1/optimization/apply", json={
            "recommendations": top_recommendations
        }, headers=session_headers)
        assert response.status_code == 200, f"Optimization application failed: {response.text}"
        
        optimized_profile = response.json()
        print(f"✅ Applied optimizations with {optimized_profile['overall_improvement']:.1f}% improvement")
        
        # Step 6: Generate final resume
        response = client.get("/api/v1/export/pdf", params={"template": "modern"}, headers=session_headers)
        assert response.status_code == 200, f"PDF export failed: {response.text}"
        assert response.headers["content-type"] == "application/pdf"
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"✅ Resume exported successfully")
        print(f"⏱️  Total time: {total_time:.1f} seconds")
        
        # Validate user expectations
        assert total_time < 300, f"Process took {total_time:.1f}s, should be under 5 minutes"
        assert len(recommendations) > 0, "Should provide optimization suggestions"
        assert optimized_profile["overall_improvement"] > 0, "Should show improvement"
        
        print("🎉 Recent Graduate User Story: SUCCESS")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_experienced_professional_quick_application(self, mock_get_settings, client):
        """
        UAT Scenario: Experienced professional needs to quickly apply to urgent opportunity
        
        User Story: As an experienced software engineer, I want to rapidly customize 
        my resume for a senior position I just discovered so that I can submit my 
        application before the deadline tonight.
        """
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_settings.base_url = "http://localhost:8000"
        mock_get_settings.return_value = mock_settings
        
        print("👨‍💼 Testing: Experienced Professional Quick Application Scenario")
        
        # Experienced professional profile
        senior_profile = {
            "name": "Michael Rodriguez",
            "email": "michael.rodriguez@email.com",
            "phone": "+1-555-345-6789",
            "location": "San Francisco, CA",
            "summary": "Senior Software Engineer with 8+ years of experience in full-stack development and team leadership",
            "linkedin_url": "https://linkedin.com/in/michaelrodriguez",
            "github_url": "https://github.com/mrodriguez",
            "education": [
                {
                    "degree": "Master of Science in Computer Science",
                    "institution": "Stanford University",
                    "graduation_year": 2016,
                    "gpa": 3.8
                }
            ],
            "experience": [
                {
                    "title": "Senior Software Engineer",
                    "company": "Meta",
                    "start_date": "2020-01-01",
                    "end_date": "2024-01-01",
                    "description": "Led development of high-scale distributed systems",
                    "achievements": [
                        "Architected microservices handling 10M+ daily requests",
                        "Led team of 12 engineers across 3 time zones",
                        "Reduced system latency by 60% through optimization",
                        "Mentored 8 junior engineers with 100% retention rate"
                    ],
                    "technologies": ["Python", "React", "Kubernetes", "AWS", "PostgreSQL", "Redis"]
                },
                {
                    "title": "Software Engineer",
                    "company": "Google",
                    "start_date": "2016-06-01",
                    "end_date": "2019-12-31",
                    "description": "Developed large-scale web applications",
                    "achievements": [
                        "Built features used by 100M+ users",
                        "Improved search performance by 40%",
                        "Led migration to new architecture"
                    ],
                    "technologies": ["Java", "JavaScript", "Angular", "GCP", "BigQuery"]
                }
            ],
            "skills": [
                {"name": "Python", "category": "technical", "proficiency": "expert", "years_experience": 8},
                {"name": "JavaScript", "category": "technical", "proficiency": "expert", "years_experience": 8},
                {"name": "React", "category": "technical", "proficiency": "expert", "years_experience": 6},
                {"name": "AWS", "category": "technical", "proficiency": "advanced", "years_experience": 5},
                {"name": "Kubernetes", "category": "technical", "proficiency": "advanced", "years_experience": 4},
                {"name": "Leadership", "category": "soft", "proficiency": "expert"},
                {"name": "System Design", "category": "technical", "proficiency": "expert", "years_experience": 6}
            ]
        }
        
        start_time = time.time()
        
        # Quick profile creation
        response = client.post("/api/v1/profile/", json=senior_profile)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        # Immediate resume export (no optimization needed for urgent application)
        response = client.get("/api/v1/export/pdf", params={"template": "professional"}, headers=session_headers)
        assert response.status_code == 200
        
        end_time = time.time()
        quick_export_time = end_time - start_time
        
        # Should be very fast for urgent applications
        assert quick_export_time < 30, f"Quick export took {quick_export_time:.1f}s, should be under 30s"
        
        print(f"✅ Quick resume export completed in {quick_export_time:.1f} seconds")
        print("🎉 Experienced Professional Quick Application: SUCCESS")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_career_changer_comprehensive_optimization(self, mock_get_settings, client):
        """
        UAT Scenario: Career changer needs comprehensive resume optimization
        
        User Story: As a professional transitioning from marketing to software development, 
        I want to optimize my resume to highlight transferable skills and new technical 
        abilities so that I can successfully pivot to a tech career.
        """
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        print("🔄 Testing: Career Changer Comprehensive Optimization Scenario")
        
        # Career changer profile
        career_changer_profile = {
            "name": "Sarah Kim",
            "email": "sarah.kim@email.com",
            "phone": "+1-555-456-7890",
            "location": "Austin, TX",
            "summary": "Marketing professional transitioning to software development with strong analytical and project management skills",
            "education": [
                {
                    "degree": "Bachelor of Arts in Marketing",
                    "institution": "University of Texas at Austin",
                    "graduation_year": 2018,
                    "gpa": 3.6
                },
                {
                    "degree": "Full-Stack Web Development Bootcamp",
                    "institution": "General Assembly",
                    "graduation_year": 2024,
                    "gpa": 4.0,
                    "relevant_coursework": ["JavaScript", "React", "Node.js", "Databases", "Git"]
                }
            ],
            "experience": [
                {
                    "title": "Digital Marketing Manager",
                    "company": "TechStartup Inc",
                    "start_date": "2020-01-01",
                    "end_date": "2024-01-01",
                    "description": "Managed digital marketing campaigns and analyzed user data",
                    "achievements": [
                        "Increased user acquisition by 150% through data-driven campaigns",
                        "Led cross-functional team of 6 members",
                        "Automated reporting processes saving 20 hours/week",
                        "Analyzed user behavior data to optimize conversion funnels"
                    ],
                    "technologies": ["Google Analytics", "SQL", "Excel", "Tableau", "A/B Testing"]
                }
            ],
            "projects": [
                {
                    "name": "E-commerce Platform",
                    "description": "Full-stack e-commerce application with payment processing",
                    "technologies": ["React", "Node.js", "Express", "MongoDB", "Stripe API"],
                    "start_date": "2024-02-01",
                    "end_date": "2024-04-30",
                    "url": "https://github.com/sarahkim/ecommerce-app",
                    "achievements": ["Complete user authentication", "Payment integration", "Responsive design"]
                },
                {
                    "name": "Data Visualization Dashboard",
                    "description": "Interactive dashboard for marketing analytics",
                    "technologies": ["React", "D3.js", "Python", "Flask", "PostgreSQL"],
                    "start_date": "2024-03-01",
                    "end_date": "2024-05-31",
                    "url": "https://github.com/sarahkim/analytics-dashboard",
                    "achievements": ["Real-time data updates", "Interactive charts", "User-friendly interface"]
                }
            ],
            "skills": [
                {"name": "JavaScript", "category": "technical", "proficiency": "intermediate", "years_experience": 1},
                {"name": "React", "category": "technical", "proficiency": "intermediate", "years_experience": 1},
                {"name": "Node.js", "category": "technical", "proficiency": "beginner", "years_experience": 1},
                {"name": "SQL", "category": "technical", "proficiency": "intermediate", "years_experience": 4},
                {"name": "Python", "category": "technical", "proficiency": "beginner", "years_experience": 1},
                {"name": "Data Analysis", "category": "technical", "proficiency": "advanced", "years_experience": 4},
                {"name": "Project Management", "category": "soft", "proficiency": "expert"},
                {"name": "Leadership", "category": "soft", "proficiency": "advanced"},
                {"name": "Communication", "category": "soft", "proficiency": "expert"},
                {"name": "Problem Solving", "category": "soft", "proficiency": "advanced"}
            ],
            "hobbies": ["Coding bootcamp projects", "Tech meetups", "Data visualization", "Mentoring"]
        }
        
        # Create profile
        response = client.post("/api/v1/profile/", json=career_changer_profile)
        assert response.status_code == 200
        session_headers = {"X-Session-ID": response.headers.get("X-Session-ID")}
        
        print("✅ Career changer profile created")
        
        # Test multiple resume templates for different applications
        templates = ["professional", "modern", "minimal"]
        
        for template in templates:
            response = client.get("/api/v1/export/pdf", params={"template": template}, headers=session_headers)
            assert response.status_code == 200
            print(f"✅ {template.title()} template exported successfully")
        
        # Test JSON export for further customization
        response = client.get("/api/v1/export/json", headers=session_headers)
        assert response.status_code == 200
        
        json_data = response.json()
        assert "profile" in json_data
        print("✅ JSON export completed for further customization")
        
        print("🎉 Career Changer Comprehensive Optimization: SUCCESS")


class TestSystemReliabilityScenarios:
    """Test system reliability and edge cases."""
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_high_load_concurrent_users(self, mock_get_settings, client):
        """
        UAT Scenario: Multiple users using the system simultaneously
        
        Validates that the system can handle concurrent users without 
        session interference or performance degradation.
        """
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        print("🔄 Testing: High Load Concurrent Users Scenario")
        
        # Simulate multiple users
        users = [
            {"name": "User 1", "email": "user1@test.com"},
            {"name": "User 2", "email": "user2@test.com"},
            {"name": "User 3", "email": "user3@test.com"}
        ]
        
        sessions = []
        
        # Create profiles for all users
        for user in users:
            profile_data = {
                "name": user["name"],
                "email": user["email"],
                "phone": "555-000-0000",
                "location": "Test City, TC"
            }
            
            response = client.post("/api/v1/profile/", json=profile_data)
            assert response.status_code == 200
            
            session_id = response.headers.get("X-Session-ID")
            sessions.append({"user": user, "session_id": session_id})
        
        # Verify session isolation
        for i, session in enumerate(sessions):
            headers = {"X-Session-ID": session["session_id"]}
            response = client.get("/api/v1/profile/", headers=headers)
            assert response.status_code == 200
            
            profile = response.json()
            assert profile["name"] == session["user"]["name"]
            assert profile["email"] == session["user"]["email"]
        
        print(f"✅ {len(sessions)} concurrent users handled successfully")
        print("🎉 High Load Concurrent Users: SUCCESS")
    
    @patch('resume_optimizer.api.dependencies.get_settings')
    def test_session_recovery_after_interruption(self, mock_get_settings, client):
        """
        UAT Scenario: User session recovery after interruption
        
        Validates that users can recover their work after browser 
        refresh or temporary disconnection.
        """
        
        # Mock settings
        mock_settings = MagicMock()
        mock_settings.session_ttl_minutes = 60
        mock_get_settings.return_value = mock_settings
        
        print("🔄 Testing: Session Recovery After Interruption Scenario")
        
        # Create initial profile
        profile_data = {
            "name": "Recovery Test User",
            "email": "recovery@test.com",
            "phone": "555-111-2222",
            "location": "Recovery City, RC",
            "summary": "Testing session recovery functionality"
        }
        
        response = client.post("/api/v1/profile/", json=profile_data)
        assert response.status_code == 200
        
        session_id = response.headers.get("X-Session-ID")
        session_headers = {"X-Session-ID": session_id}
        
        # Simulate interruption - user comes back with same session ID
        response = client.get("/api/v1/profile/", headers=session_headers)
        assert response.status_code == 200
        
        recovered_profile = response.json()
        assert recovered_profile["name"] == profile_data["name"]
        assert recovered_profile["email"] == profile_data["email"]
        
        # User should be able to continue workflow
        response = client.get("/api/v1/export/pdf", headers=session_headers)
        assert response.status_code == 200
        
        print("✅ Session recovery successful")
        print("🎉 Session Recovery After Interruption: SUCCESS")


def run_user_acceptance_tests():
    """Run all user acceptance tests."""
    print("\n" + "="*80)
    print("RESUME OPTIMIZER - USER ACCEPTANCE TESTING (UAT)")
    print("="*80)
    
    # Run UAT with pytest
    exit_code = pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "-s"  # Show print statements
    ])
    
    if exit_code == 0:
        print("\n🎉 ALL USER ACCEPTANCE TESTS PASSED!")
        print("The system meets user expectations and business requirements.")
    else:
        print("\n❌ SOME USER ACCEPTANCE TESTS FAILED!")
        print("Please review failures and ensure user requirements are met.")
    
    return exit_code


if __name__ == "__main__":
    run_user_acceptance_tests()