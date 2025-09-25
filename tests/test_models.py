"""Tests for data models."""

import pytest
from datetime import date, timedelta
from pydantic import ValidationError

from resume_optimizer.models.profile import (
    Education, WorkExperience, Project, Skill, Award, ProfileData, Profile
)
from resume_optimizer.models.job_description import (
    ParsedSections, ParsedJobDescription, JobDescription
)
from resume_optimizer.models.analysis import (
    SkillRequirement, EducationRequirement, ExperienceRequirement, 
    ProjectType, IdealCandidate
)
from resume_optimizer.models.optimization import (
    MatchScore, Recommendation, Comparison, OptimizedProfile
)


class TestEducation:
    """Test Education model."""
    
    def test_valid_education(self):
        """Test valid education creation."""
        education = Education(
            degree="Bachelor of Science",
            institution="MIT",
            graduation_year=2020,
            gpa=3.8,
            relevant_coursework=["Data Structures", "Algorithms"]
        )
        assert education.degree == "Bachelor of Science"
        assert education.gpa == 3.8
        assert len(education.relevant_coursework) == 2
    
    def test_invalid_graduation_year(self):
        """Test invalid graduation year validation."""
        with pytest.raises(ValidationError):
            Education(
                degree="Bachelor",
                institution="MIT",
                graduation_year=2050  # Too far in future
            )
    
    def test_invalid_gpa(self):
        """Test invalid GPA validation."""
        with pytest.raises(ValidationError):
            Education(
                degree="Bachelor",
                institution="MIT", 
                graduation_year=2020,
                gpa=5.0  # Invalid GPA
            )


class TestWorkExperience:
    """Test WorkExperience model."""
    
    def test_valid_work_experience(self):
        """Test valid work experience creation."""
        experience = WorkExperience(
            title="Software Engineer",
            company="Google",
            start_date=date(2020, 1, 1),
            end_date=date(2022, 12, 31),
            description="Developed web applications using Python and JavaScript",
            achievements=["Improved performance by 30%"],
            technologies=["Python", "JavaScript", "React"]
        )
        assert experience.title == "Software Engineer"
        assert len(experience.achievements) == 1
        assert len(experience.technologies) == 3
    
    def test_invalid_date_range(self):
        """Test invalid date range validation."""
        with pytest.raises(ValidationError):
            WorkExperience(
                title="Engineer",
                company="Company",
                start_date=date(2022, 1, 1),
                end_date=date(2021, 1, 1),  # End before start
                description="Test description that is long enough"
            )


class TestSkill:
    """Test Skill model."""
    
    def test_valid_skill(self):
        """Test valid skill creation."""
        skill = Skill(
            name="Python",
            category="technical",
            proficiency="advanced",
            years_experience=5
        )
        assert skill.name == "Python"
        assert skill.category == "technical"
        assert skill.proficiency == "advanced"
    
    def test_invalid_category(self):
        """Test invalid category validation."""
        with pytest.raises(ValidationError):
            Skill(
                name="Python",
                category="invalid_category",
                proficiency="advanced"
            )
    
    def test_invalid_proficiency(self):
        """Test invalid proficiency validation."""
        with pytest.raises(ValidationError):
            Skill(
                name="Python", 
                category="technical",
                proficiency="invalid_level"
            )


class TestProfileData:
    """Test ProfileData model."""
    
    def test_valid_profile_data(self):
        """Test valid profile data creation."""
        profile_data = ProfileData(
            name="John Doe",
            email="john@example.com",
            phone="1234567890",
            location="San Francisco, CA",
            education=[
                Education(
                    degree="Bachelor of Science",
                    institution="MIT",
                    graduation_year=2020
                )
            ],
            skills=[
                Skill(
                    name="Python",
                    category="technical", 
                    proficiency="advanced"
                )
            ]
        )
        assert profile_data.name == "John Doe"
        assert len(profile_data.education) == 1
        assert len(profile_data.skills) == 1
    
    def test_invalid_email(self):
        """Test invalid email validation."""
        with pytest.raises(ValidationError):
            ProfileData(
                name="John Doe",
                email="invalid_email",
                phone="1234567890",
                location="San Francisco, CA"
            )
    
    def test_invalid_phone(self):
        """Test invalid phone validation."""
        with pytest.raises(ValidationError):
            ProfileData(
                name="John Doe",
                email="john@example.com",
                phone="123",  # Too short
                location="San Francisco, CA"
            )


class TestJobDescription:
    """Test JobDescription model."""
    
    def test_valid_job_description(self):
        """Test valid job description creation."""
        parsed_sections = ParsedSections(
            title="Software Engineer",
            company="Google",
            requirements=["Python", "JavaScript"],
            responsibilities=["Develop applications"]
        )
        
        jd = JobDescription(
            title="Software Engineer",
            company="Google",
            raw_text="This is a software engineer position requiring Python and JavaScript skills.",
            extracted_text="Software engineer position requiring Python and JavaScript skills.",
            parsed_sections=parsed_sections
        )
        
        assert jd.title == "Software Engineer"
        assert jd.company == "Google"
        assert len(jd.parsed_sections.requirements) == 2
    
    def test_extracted_text_validation(self):
        """Test extracted text length validation."""
        parsed_sections = ParsedSections()
        
        with pytest.raises(ValidationError):
            JobDescription(
                title="Engineer",
                company="Company",
                raw_text="This is a reasonable length job description with enough content.",
                extracted_text="Short",  # Too short compared to raw text
                parsed_sections=parsed_sections
            )


class TestSkillRequirement:
    """Test SkillRequirement model."""
    
    def test_valid_skill_requirement(self):
        """Test valid skill requirement creation."""
        skill_req = SkillRequirement(
            name="Python",
            category="technical",
            proficiency_level="advanced",
            years_required=3,
            is_mandatory=True
        )
        assert skill_req.name == "Python"
        assert skill_req.years_required == 3
        assert skill_req.is_mandatory is True
    
    def test_invalid_years_required(self):
        """Test invalid years required validation."""
        with pytest.raises(ValidationError):
            SkillRequirement(
                name="Python",
                category="technical",
                proficiency_level="advanced",
                years_required=25  # Too many years
            )


class TestMatchScore:
    """Test MatchScore model."""
    
    def test_valid_match_score(self):
        """Test valid match score creation."""
        match_score = MatchScore(
            overall_score=85.0,
            skills_score=90.0,
            education_score=80.0,
            experience_score=85.0,
            projects_score=85.0,
            points_earned=85.0
        )
        assert match_score.overall_score == 85.0
        assert match_score.grade_letter == "B"
        assert match_score.match_quality == "Excellent Match"
    
    def test_invalid_score_range(self):
        """Test invalid score range validation."""
        with pytest.raises(ValidationError):
            MatchScore(
                overall_score=150.0,  # Invalid score > 100
                skills_score=90.0,
                education_score=80.0,
                experience_score=85.0,
                projects_score=85.0,
                points_earned=85.0
            )


class TestRecommendation:
    """Test Recommendation model."""
    
    def test_valid_recommendation(self):
        """Test valid recommendation creation."""
        recommendation = Recommendation(
            category="skills",
            priority=1,
            action="add",
            description="Add more Python experience to your skills section",
            impact_score=8.5,
            reasoning="Python is mentioned 5 times in the job description",
            section_target="skills"
        )
        assert recommendation.category == "skills"
        assert recommendation.is_high_priority is True
        assert recommendation.is_high_impact is True
    
    def test_invalid_priority(self):
        """Test invalid priority validation."""
        with pytest.raises(ValidationError):
            Recommendation(
                category="skills",
                priority=10,  # Invalid priority > 5
                action="add",
                description="Add more Python experience",
                impact_score=8.5,
                reasoning="Test reasoning",
                section_target="skills"
            )


class TestModelSerialization:
    """Test model serialization and deserialization."""
    
    def test_profile_serialization(self):
        """Test profile JSON serialization."""
        profile_data = ProfileData(
            name="John Doe",
            email="john@example.com", 
            phone="1234567890",
            location="San Francisco, CA"
        )
        
        # Test serialization
        json_data = profile_data.model_dump()
        assert json_data["name"] == "John Doe"
        assert json_data["email"] == "john@example.com"
        
        # Test deserialization
        restored_profile = ProfileData(**json_data)
        assert restored_profile.name == profile_data.name
        assert restored_profile.email == profile_data.email
    
    def test_job_description_serialization(self):
        """Test job description JSON serialization."""
        parsed_sections = ParsedSections(
            title="Engineer",
            requirements=["Python", "JavaScript"]
        )
        
        jd = JobDescription(
            title="Software Engineer",
            company="Google",
            raw_text="This is a software engineer position requiring Python and JavaScript skills.",
            extracted_text="Software engineer position requiring Python and JavaScript skills.",
            parsed_sections=parsed_sections
        )
        
        # Test serialization
        json_data = jd.model_dump()
        assert json_data["title"] == "Software Engineer"
        
        # Test deserialization
        restored_jd = JobDescription(**json_data)
        assert restored_jd.title == jd.title
        assert restored_jd.company == jd.company