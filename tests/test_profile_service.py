"""Unit tests for ProfileService and session management."""

import asyncio
import pytest
from datetime import date, datetime, timedelta
from unittest.mock import patch, MagicMock
import os

from resume_optimizer.services.profile import ProfileService, SessionStore, ResumeTemplate
from resume_optimizer.models.profile import ProfileData, Profile, Education, WorkExperience, Project, Skill, Award


@pytest.fixture(autouse=True)
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {'GEMINI_API_KEY': 'test-api-key'}):
        yield


class TestSessionStore:
    """Test cases for SessionStore."""
    
    def test_session_store_initialization(self):
        """Test SessionStore initialization."""
        store = SessionStore(ttl_minutes=30)
        assert store._ttl_minutes == 30
        assert len(store._store) == 0
    
    def test_set_and_get_data(self):
        """Test storing and retrieving data."""
        store = SessionStore(ttl_minutes=60)
        session_id = "test-session-123"
        test_data = {"name": "John Doe", "email": "john@example.com"}
        
        store.set(session_id, test_data)
        retrieved_data = store.get(session_id)
        
        assert retrieved_data == test_data
    
    def test_get_nonexistent_session(self):
        """Test retrieving non-existent session."""
        store = SessionStore()
        result = store.get("nonexistent-session")
        assert result is None
    
    def test_delete_session(self):
        """Test deleting session data."""
        store = SessionStore()
        session_id = "test-session-456"
        test_data = {"test": "data"}
        
        store.set(session_id, test_data)
        assert store.get(session_id) == test_data
        
        deleted = store.delete(session_id)
        assert deleted is True
        assert store.get(session_id) is None
    
    def test_delete_nonexistent_session(self):
        """Test deleting non-existent session."""
        store = SessionStore()
        deleted = store.delete("nonexistent-session")
        assert deleted is False
    
    def test_extend_ttl(self):
        """Test extending session TTL."""
        store = SessionStore(ttl_minutes=1)
        session_id = "test-session-789"
        test_data = {"test": "data"}
        
        store.set(session_id, test_data)
        extended = store.extend_ttl(session_id)
        
        assert extended is True
        assert store.get(session_id) == test_data
    
    def test_extend_ttl_nonexistent_session(self):
        """Test extending TTL for non-existent session."""
        store = SessionStore()
        extended = store.extend_ttl("nonexistent-session")
        assert extended is False
    
    @patch('resume_optimizer.services.profile.datetime')
    def test_expired_session_cleanup(self, mock_datetime):
        """Test that expired sessions are not retrievable."""
        store = SessionStore(ttl_minutes=1)
        session_id = "test-session-expired"
        test_data = {"test": "data"}
        
        # Set current time
        current_time = datetime(2024, 1, 1, 12, 0, 0)
        mock_datetime.now.return_value = current_time
        
        store.set(session_id, test_data)
        
        # Move time forward past TTL
        expired_time = current_time + timedelta(minutes=2)
        mock_datetime.now.return_value = expired_time
        
        result = store.get(session_id)
        assert result is None
    
    def test_cleanup(self):
        """Test manual cleanup."""
        store = SessionStore()
        session_id = "test-session-cleanup"
        test_data = {"test": "data"}
        
        store.set(session_id, test_data)
        assert store.get(session_id) == test_data
        
        store.cleanup()
        assert store.get(session_id) is None


class TestResumeTemplate:
    """Test cases for ResumeTemplate."""
    
    def test_generate_base_template_minimal(self):
        """Test generating template with minimal profile data."""
        profile_data = ProfileData(
            name="Jane Doe",
            email="jane@example.com",
            phone="1234567890",
            location="New York, NY"
        )
        
        template = ResumeTemplate.generate_base_template(profile_data)
        
        assert template["personal_info"]["name"] == "Jane Doe"
        assert template["personal_info"]["email"] == "jane@example.com"
        assert template["personal_info"]["phone"] == "1234567890"
        assert template["personal_info"]["location"] == "New York, NY"
        assert len(template["education"]) == 0
        assert len(template["experience"]) == 0
        assert len(template["projects"]) == 0
        assert len(template["awards"]) == 0
    
    def test_generate_base_template_complete(self):
        """Test generating template with complete profile data."""
        education = Education(
            degree="Bachelor of Science in Computer Science",
            institution="MIT",
            graduation_year=2020,
            gpa=3.8,
            relevant_coursework=["Data Structures", "Algorithms"]
        )
        
        experience = WorkExperience(
            title="Software Engineer",
            company="Tech Corp",
            start_date=date(2020, 6, 1),
            end_date=date(2023, 12, 31),
            description="Developed web applications",
            achievements=["Improved performance by 50%"],
            technologies=["Python", "React"]
        )
        
        project = Project(
            name="E-commerce Platform",
            description="Built a full-stack e-commerce platform",
            technologies=["Django", "PostgreSQL"],
            url="https://github.com/user/project",
            achievements=["Handled 1000+ concurrent users"]
        )
        
        skill = Skill(
            name="Python",
            category="technical",
            proficiency="advanced",
            years_experience=3
        )
        
        award = Award(
            name="Employee of the Month",
            issuer="Tech Corp",
            date_received=date(2023, 6, 1),
            description="Outstanding performance"
        )
        
        profile_data = ProfileData(
            name="John Smith",
            email="john@example.com",
            phone="9876543210",
            location="San Francisco, CA",
            education=[education],
            experience=[experience],
            projects=[project],
            skills=[skill],
            hobbies=["Reading", "Hiking"],
            awards=[award],
            summary="Experienced software engineer",
            linkedin_url="https://linkedin.com/in/johnsmith",
            github_url="https://github.com/johnsmith"
        )
        
        template = ResumeTemplate.generate_base_template(profile_data)
        
        # Verify personal info
        assert template["personal_info"]["name"] == "John Smith"
        assert template["personal_info"]["linkedin_url"] == "https://linkedin.com/in/johnsmith"
        assert template["personal_info"]["github_url"] == "https://github.com/johnsmith"
        
        # Verify summary
        assert template["summary"] == "Experienced software engineer"
        
        # Verify education
        assert len(template["education"]) == 1
        assert template["education"][0]["degree"] == "Bachelor of Science in Computer Science"
        assert template["education"][0]["institution"] == "MIT"
        
        # Verify experience
        assert len(template["experience"]) == 1
        assert template["experience"][0]["title"] == "Software Engineer"
        assert template["experience"][0]["company"] == "Tech Corp"
        assert template["experience"][0]["end_date"] == "2023-12-31"
        
        # Verify projects
        assert len(template["projects"]) == 1
        assert template["projects"][0]["name"] == "E-commerce Platform"
        
        # Verify skills
        assert "Python" in template["skills"]["technical"]
        
        # Verify hobbies and awards
        assert template["hobbies"] == ["Reading", "Hiking"]
        assert len(template["awards"]) == 1
    
    def test_generate_default_summary_no_experience(self):
        """Test default summary generation for new graduates."""
        profile_data = ProfileData(
            name="New Graduate",
            email="grad@example.com",
            phone="1111111111",
            location="Boston, MA",
            skills=[
                Skill(name="Java", category="technical", proficiency="intermediate"),
                Skill(name="SQL", category="technical", proficiency="beginner")
            ]
        )
        
        template = ResumeTemplate.generate_base_template(profile_data)
        summary = template["summary"]
        
        assert "Recent graduate" in summary
        assert "Java" in summary
        assert "SQL" in summary
    
    def test_generate_default_summary_with_experience(self):
        """Test default summary generation for experienced professionals."""
        experience = WorkExperience(
            title="Data Analyst",
            company="Analytics Inc",
            start_date=date(2021, 1, 1),
            description="Analyzed data and created reports"
        )
        
        profile_data = ProfileData(
            name="Experienced Pro",
            email="pro@example.com",
            phone="2222222222",
            location="Chicago, IL",
            experience=[experience],
            skills=[
                Skill(name="Python", category="technical", proficiency="advanced"),
                Skill(name="R", category="technical", proficiency="intermediate"),
                Skill(name="Tableau", category="technical", proficiency="advanced")
            ]
        )
        
        template = ResumeTemplate.generate_base_template(profile_data)
        summary = template["summary"]
        
        assert "Data Analyst" in summary
        assert "1 year" in summary
        assert "Python" in summary


class TestProfileService:
    """Test cases for ProfileService."""
    
    @pytest.fixture
    def profile_service(self):
        """Create a ProfileService instance for testing."""
        return ProfileService()
    
    @pytest.fixture
    def sample_profile_data(self):
        """Create sample profile data for testing."""
        return ProfileData(
            name="Test User",
            email="test@example.com",
            phone="5555555555",
            location="Test City, TC",
            education=[
                Education(
                    degree="Bachelor of Science",
                    institution="Test University",
                    graduation_year=2022
                )
            ],
            skills=[
                Skill(name="Python", category="technical", proficiency="advanced")
            ]
        )
    
    @pytest.mark.asyncio
    async def test_create_profile(self, profile_service, sample_profile_data):
        """Test creating a new profile."""
        profile = await profile_service.create_profile(sample_profile_data)
        
        assert profile.session_id is not None
        assert profile.profile_data.name == "Test User"
        assert profile.profile_data.email == "test@example.com"
        assert profile.created_at == date.today()
        assert profile.updated_at == date.today()
    
    @pytest.mark.asyncio
    async def test_create_profile_with_session_id(self, profile_service, sample_profile_data):
        """Test creating a profile with specific session ID."""
        session_id = "custom-session-123"
        profile = await profile_service.create_profile(sample_profile_data, session_id)
        
        assert profile.session_id == session_id
        assert profile.profile_data.name == "Test User"
    
    @pytest.mark.asyncio
    async def test_get_profile(self, profile_service, sample_profile_data):
        """Test retrieving a profile."""
        # Create profile
        created_profile = await profile_service.create_profile(sample_profile_data)
        session_id = created_profile.session_id
        
        # Retrieve profile
        retrieved_profile = await profile_service.get_profile(session_id)
        
        assert retrieved_profile is not None
        assert retrieved_profile.session_id == session_id
        assert retrieved_profile.profile_data.name == "Test User"
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_profile(self, profile_service):
        """Test retrieving non-existent profile."""
        profile = await profile_service.get_profile("nonexistent-session")
        assert profile is None
    
    @pytest.mark.asyncio
    async def test_update_profile(self, profile_service, sample_profile_data):
        """Test updating a profile."""
        # Create profile
        created_profile = await profile_service.create_profile(sample_profile_data)
        session_id = created_profile.session_id
        
        # Update profile
        updates = {
            "name": "Updated Name",
            "location": "Updated City, UC"
        }
        updated_profile = await profile_service.update_profile(session_id, updates)
        
        assert updated_profile is not None
        assert updated_profile.profile_data.name == "Updated Name"
        assert updated_profile.profile_data.location == "Updated City, UC"
        assert updated_profile.profile_data.email == "test@example.com"  # Unchanged
    
    @pytest.mark.asyncio
    async def test_update_nonexistent_profile(self, profile_service):
        """Test updating non-existent profile."""
        updates = {"name": "New Name"}
        result = await profile_service.update_profile("nonexistent-session", updates)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_delete_profile(self, profile_service, sample_profile_data):
        """Test deleting a profile."""
        # Create profile
        created_profile = await profile_service.create_profile(sample_profile_data)
        session_id = created_profile.session_id
        
        # Verify profile exists
        profile = await profile_service.get_profile(session_id)
        assert profile is not None
        
        # Delete profile
        deleted = await profile_service.delete_profile(session_id)
        assert deleted is True
        
        # Verify profile is gone
        profile = await profile_service.get_profile(session_id)
        assert profile is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_profile(self, profile_service):
        """Test deleting non-existent profile."""
        deleted = await profile_service.delete_profile("nonexistent-session")
        assert deleted is False
    
    @pytest.mark.asyncio
    async def test_extend_session(self, profile_service, sample_profile_data):
        """Test extending session TTL."""
        # Create profile
        created_profile = await profile_service.create_profile(sample_profile_data)
        session_id = created_profile.session_id
        
        # Extend session
        extended = await profile_service.extend_session(session_id)
        assert extended is True
        
        # Verify profile still exists
        profile = await profile_service.get_profile(session_id)
        assert profile is not None
    
    @pytest.mark.asyncio
    async def test_extend_nonexistent_session(self, profile_service):
        """Test extending non-existent session."""
        extended = await profile_service.extend_session("nonexistent-session")
        assert extended is False
    
    @pytest.mark.asyncio
    async def test_generate_base_resume(self, profile_service, sample_profile_data):
        """Test generating base resume template."""
        # Create profile
        created_profile = await profile_service.create_profile(sample_profile_data)
        session_id = created_profile.session_id
        
        # Generate resume
        resume = await profile_service.generate_base_resume(session_id)
        
        assert resume is not None
        assert resume["personal_info"]["name"] == "Test User"
        assert resume["personal_info"]["email"] == "test@example.com"
        assert len(resume["education"]) == 1
        assert "Python" in resume["skills"]["technical"]
    
    @pytest.mark.asyncio
    async def test_generate_base_resume_nonexistent_profile(self, profile_service):
        """Test generating resume for non-existent profile."""
        resume = await profile_service.generate_base_resume("nonexistent-session")
        assert resume is None
    
    @pytest.mark.asyncio
    async def test_validate_profile_data(self, profile_service):
        """Test profile data validation."""
        valid_data = {
            "name": "Valid User",
            "email": "valid@example.com",
            "phone": "1234567890",
            "location": "Valid City, VC"
        }
        
        validated = await profile_service.validate_profile_data(valid_data)
        assert isinstance(validated, ProfileData)
        assert validated.name == "Valid User"
    
    @pytest.mark.asyncio
    async def test_validate_invalid_profile_data(self, profile_service):
        """Test validation with invalid profile data."""
        invalid_data = {
            "name": "",  # Invalid: empty name
            "email": "invalid-email",  # Invalid: not a valid email
            "phone": "123",  # Invalid: too short
            "location": ""  # Invalid: empty location
        }
        
        with pytest.raises(Exception):  # Should raise validation error
            await profile_service.validate_profile_data(invalid_data)
    
    def test_cleanup(self, profile_service):
        """Test service cleanup."""
        # This should not raise any exceptions
        profile_service.cleanup()


if __name__ == "__main__":
    pytest.main([__file__])