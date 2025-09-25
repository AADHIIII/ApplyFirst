"""Integration tests for ProfileService end-to-end functionality."""

import asyncio
import pytest
from datetime import date
from unittest.mock import patch
import os

from resume_optimizer.services.profile import ProfileService
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill


@pytest.fixture(autouse=True)
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {'GEMINI_API_KEY': 'test-api-key'}):
        yield


@pytest.mark.asyncio
async def test_complete_profile_workflow():
    """Test complete profile workflow from creation to resume generation."""
    # Initialize service
    service = ProfileService()
    
    # Create comprehensive profile data
    profile_data = ProfileData(
        name="John Doe",
        email="john.doe@example.com",
        phone="555-123-4567",
        location="San Francisco, CA",
        summary="Experienced software engineer with passion for innovation",
        linkedin_url="https://linkedin.com/in/johndoe",
        github_url="https://github.com/johndoe",
        education=[
            Education(
                degree="Bachelor of Science in Computer Science",
                institution="Stanford University",
                graduation_year=2020,
                gpa=3.8,
                relevant_coursework=["Data Structures", "Algorithms", "Machine Learning"]
            )
        ],
        experience=[
            WorkExperience(
                title="Senior Software Engineer",
                company="Tech Corp",
                start_date=date(2021, 1, 1),
                end_date=date(2023, 12, 31),
                description="Led development of scalable web applications",
                achievements=[
                    "Improved system performance by 40%",
                    "Led team of 5 engineers",
                    "Implemented CI/CD pipeline"
                ],
                technologies=["Python", "React", "AWS", "Docker"]
            ),
            WorkExperience(
                title="Software Engineer",
                company="Startup Inc",
                start_date=date(2020, 6, 1),
                end_date=date(2020, 12, 31),
                description="Developed full-stack applications",
                achievements=["Built MVP from scratch"],
                technologies=["JavaScript", "Node.js", "MongoDB"]
            )
        ],
        skills=[
            Skill(name="Python", category="technical", proficiency="expert", years_experience=5),
            Skill(name="React", category="technical", proficiency="advanced", years_experience=3),
            Skill(name="Leadership", category="soft", proficiency="advanced"),
            Skill(name="Spanish", category="language", proficiency="intermediate"),
            Skill(name="AWS Certified", category="certification", proficiency="advanced")
        ],
        hobbies=["Rock climbing", "Photography", "Open source contributing"],
        awards=[
            {
                "name": "Employee of the Year",
                "issuer": "Tech Corp",
                "date_received": date(2023, 12, 1),
                "description": "Outstanding performance and leadership"
            }
        ]
    )
    
    # Step 1: Create profile
    profile = await service.create_profile(profile_data)
    assert profile is not None
    assert profile.session_id is not None
    assert profile.profile_data.name == "John Doe"
    
    session_id = profile.session_id
    
    # Step 2: Retrieve profile
    retrieved_profile = await service.get_profile(session_id)
    assert retrieved_profile is not None
    assert retrieved_profile.session_id == session_id
    assert retrieved_profile.profile_data.email == "john.doe@example.com"
    
    # Step 3: Update profile
    updates = {
        "location": "New York, NY",
        "summary": "Updated summary with new location"
    }
    updated_profile = await service.update_profile(session_id, updates)
    assert updated_profile is not None
    assert updated_profile.profile_data.location == "New York, NY"
    assert updated_profile.profile_data.summary == "Updated summary with new location"
    # Verify other fields remain unchanged
    assert updated_profile.profile_data.name == "John Doe"
    assert updated_profile.profile_data.email == "john.doe@example.com"
    
    # Step 4: Generate base resume
    resume = await service.generate_base_resume(session_id)
    assert resume is not None
    
    # Verify resume structure
    assert "personal_info" in resume
    assert "education" in resume
    assert "experience" in resume
    assert "skills" in resume
    assert "projects" in resume
    assert "hobbies" in resume
    assert "awards" in resume
    
    # Verify personal info
    personal_info = resume["personal_info"]
    assert personal_info["name"] == "John Doe"
    assert personal_info["email"] == "john.doe@example.com"
    assert personal_info["location"] == "New York, NY"  # Updated location
    assert personal_info["linkedin_url"] == "https://linkedin.com/in/johndoe"
    assert personal_info["github_url"] == "https://github.com/johndoe"
    
    # Verify education
    assert len(resume["education"]) == 1
    education = resume["education"][0]
    assert education["degree"] == "Bachelor of Science in Computer Science"
    assert education["institution"] == "Stanford University"
    assert education["graduation_year"] == 2020
    assert education["gpa"] == 3.8
    
    # Verify experience
    assert len(resume["experience"]) == 2
    senior_role = resume["experience"][0]
    assert senior_role["title"] == "Senior Software Engineer"
    assert senior_role["company"] == "Tech Corp"
    assert senior_role["end_date"] == "2023-12-31"
    assert len(senior_role["achievements"]) == 3
    assert "Python" in senior_role["technologies"]
    
    # Verify skills categorization
    skills = resume["skills"]
    assert "Python" in skills["technical"]
    assert "React" in skills["technical"]
    assert "Leadership" in skills["soft"]
    assert "Spanish" in skills["languages"]
    assert "AWS Certified" in skills["certifications"]
    
    # Verify hobbies and awards
    assert "Rock climbing" in resume["hobbies"]
    assert len(resume["awards"]) == 1
    assert resume["awards"][0]["name"] == "Employee of the Year"
    
    # Step 5: Extend session
    extended = await service.extend_session(session_id)
    assert extended is True
    
    # Verify profile still accessible after extension
    final_profile = await service.get_profile(session_id)
    assert final_profile is not None
    
    # Step 6: Cleanup
    deleted = await service.delete_profile(session_id)
    assert deleted is True
    
    # Verify profile is gone
    deleted_profile = await service.get_profile(session_id)
    assert deleted_profile is None
    
    # Cleanup service
    service.cleanup()


@pytest.mark.asyncio
async def test_profile_validation_workflow():
    """Test profile validation during the workflow."""
    service = ProfileService()
    
    # Test valid profile data validation
    valid_data = {
        "name": "Test User",
        "email": "test@example.com",
        "phone": "555-012-3456",
        "location": "Test City, TC"
    }
    
    validated = await service.validate_profile_data(valid_data)
    assert validated.name == "Test User"
    assert validated.email == "test@example.com"
    
    # Test invalid profile data validation
    invalid_data = {
        "name": "",  # Invalid: empty name
        "email": "not-an-email",  # Invalid: not a valid email
        "phone": "123",  # Invalid: too short
        "location": ""  # Invalid: empty location
    }
    
    with pytest.raises(Exception):  # Should raise validation error
        await service.validate_profile_data(invalid_data)
    
    service.cleanup()


@pytest.mark.asyncio
async def test_concurrent_sessions():
    """Test handling multiple concurrent sessions."""
    service = ProfileService()
    
    # Create multiple profiles concurrently
    profile_data_1 = ProfileData(
        name="User One",
        email="user1@example.com",
        phone="555-000-1111",
        location="City One"
    )
    
    profile_data_2 = ProfileData(
        name="User Two",
        email="user2@example.com",
        phone="555-000-2222",
        location="City Two"
    )
    
    # Create profiles concurrently
    profile1, profile2 = await asyncio.gather(
        service.create_profile(profile_data_1),
        service.create_profile(profile_data_2)
    )
    
    assert profile1.session_id != profile2.session_id
    assert profile1.profile_data.name == "User One"
    assert profile2.profile_data.name == "User Two"
    
    # Retrieve profiles concurrently
    retrieved1, retrieved2 = await asyncio.gather(
        service.get_profile(profile1.session_id),
        service.get_profile(profile2.session_id)
    )
    
    assert retrieved1.profile_data.email == "user1@example.com"
    assert retrieved2.profile_data.email == "user2@example.com"
    
    # Generate resumes concurrently
    resume1, resume2 = await asyncio.gather(
        service.generate_base_resume(profile1.session_id),
        service.generate_base_resume(profile2.session_id)
    )
    
    assert resume1["personal_info"]["name"] == "User One"
    assert resume2["personal_info"]["name"] == "User Two"
    
    # Cleanup
    await asyncio.gather(
        service.delete_profile(profile1.session_id),
        service.delete_profile(profile2.session_id)
    )
    
    service.cleanup()


if __name__ == "__main__":
    pytest.main([__file__])