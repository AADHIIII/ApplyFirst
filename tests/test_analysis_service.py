"""Tests for Analysis service."""

import pytest
import json
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from resume_optimizer.services.analysis import AnalysisService, AnalysisError
from resume_optimizer.services.gemini_client import GeminiClient, QuotaExceededError, GeminiAPIError
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, EducationRequirement, ExperienceRequirement
from resume_optimizer.models.job_description import JobDescription, ParsedSections


class TestAnalysisService:
    """Test cases for AnalysisService."""
    
    @pytest.fixture
    def mock_gemini_client(self):
        """Create a mock Gemini client."""
        client = Mock(spec=GeminiClient)
        client.generate_structured_content = AsyncMock()
        client.health_check = AsyncMock(return_value=True)
        return client
    
    @pytest.fixture
    def analysis_service(self, mock_gemini_client):
        """Create an AnalysisService instance with mocked client."""
        return AnalysisService(mock_gemini_client)
    
    @pytest.fixture
    def sample_job_description(self):
        """Create a sample job description for testing."""
        raw_text = """We are looking for a Senior Python Developer with 5+ years of experience to join our growing team.
        
        Requirements:
        - Bachelor's degree in Computer Science or related field
        - 5+ years of Python development experience
        - Experience with Django, Flask, or FastAPI
        - Knowledge of SQL databases (PostgreSQL, MySQL)
        - Experience with AWS cloud services
        - Strong problem-solving skills
        - Excellent communication abilities
        
        Responsibilities:
        - Design and develop scalable web applications
        - Lead technical discussions and mentor junior developers
        - Collaborate with cross-functional teams
        - Implement best practices for code quality and testing
        
        We offer competitive salary, health benefits, and flexible work arrangements."""
        
        extracted_text = """We are looking for a Senior Python Developer with 5+ years of experience.
        
        Requirements:
        - Bachelor's degree in Computer Science or related field
        - 5+ years of Python development experience
        - Experience with Django, Flask, or FastAPI
        - Knowledge of SQL databases (PostgreSQL, MySQL)
        - Experience with AWS cloud services
        - Strong problem-solving skills
        - Excellent communication abilities
        
        Responsibilities:
        - Design and develop scalable web applications
        - Lead technical discussions and mentor junior developers
        - Collaborate with cross-functional teams
        - Implement best practices for code quality and testing"""
        
        parsed_sections = ParsedSections(
            title="Senior Python Developer",
            company="Tech Corp",
            requirements=[
                "Bachelor's degree in Computer Science or related field",
                "5+ years of Python development experience",
                "Experience with Django, Flask, or FastAPI"
            ],
            responsibilities=[
                "Design and develop scalable web applications",
                "Lead technical discussions and mentor junior developers"
            ],
            qualifications=["5+ years Python experience", "Bachelor's degree"],
            employment_type="full-time",
            experience_level="senior"
        )
        
        return JobDescription(
            title="Senior Python Developer",
            company="Tech Corp",
            raw_text=raw_text,
            extracted_text=extracted_text,
            source_url="https://example.com/job",
            parsed_sections=parsed_sections
        )
    
    @pytest.fixture
    def sample_gemini_response(self):
        """Create a sample Gemini API response."""
        return {
            'text': json.dumps({
                "required_skills": [
                    {
                        "name": "Python",
                        "category": "technical",
                        "proficiency_level": "advanced",
                        "years_required": 5,
                        "is_mandatory": True,
                        "alternatives": ["Java", "C#"]
                    },
                    {
                        "name": "Django",
                        "category": "technical",
                        "proficiency_level": "intermediate",
                        "years_required": 3,
                        "is_mandatory": True,
                        "alternatives": ["Flask", "FastAPI"]
                    }
                ],
                "preferred_education": [
                    {
                        "degree_level": "bachelor",
                        "field_of_study": ["Computer Science", "Software Engineering"],
                        "is_mandatory": True,
                        "alternatives": ["Equivalent experience"],
                        "preferred_institutions": []
                    }
                ],
                "experience_requirements": {
                    "min_years_total": 5,
                    "min_years_relevant": 5,
                    "industry_experience": ["Technology", "Software Development"],
                    "role_types": ["Backend Developer", "Full Stack Developer"],
                    "company_sizes": ["medium", "large"],
                    "leadership_required": True
                },
                "ideal_projects": [
                    {
                        "name": "Web Application Development",
                        "description": "Building scalable web applications using Python frameworks",
                        "technologies": ["Python", "Django", "PostgreSQL", "AWS"],
                        "complexity_level": "complex",
                        "team_size": "3-5 developers",
                        "duration": "3-6 months",
                        "outcomes": ["Scalable architecture", "High performance", "Maintainable code"]
                    }
                ],
                "work_environment": ["hybrid", "collaborative"],
                "personality_traits": ["problem-solving", "leadership", "mentoring"],
                "cultural_fit_indicators": ["team collaboration", "continuous learning"],
                "communication_style": ["clear", "technical", "mentoring"],
                "quantified_outcomes": ["Reduce response time by 50%", "Mentor 2-3 junior developers"],
                "success_metrics": ["Code quality scores", "Project delivery time", "Team satisfaction"],
                "industry_context": "Fast-paced technology company",
                "role_progression": ["Senior Developer", "Tech Lead", "Engineering Manager"],
                "confidence_score": 0.9,
                "analysis_notes": ["Clear requirements in job description", "Well-defined role expectations"]
            }),
            'parsed_data': {
                "required_skills": [
                    {
                        "name": "Python",
                        "category": "technical",
                        "proficiency_level": "advanced",
                        "years_required": 5,
                        "is_mandatory": True,
                        "alternatives": ["Java", "C#"]
                    },
                    {
                        "name": "Django",
                        "category": "technical",
                        "proficiency_level": "intermediate",
                        "years_required": 3,
                        "is_mandatory": True,
                        "alternatives": ["Flask", "FastAPI"]
                    }
                ],
                "preferred_education": [
                    {
                        "degree_level": "bachelor",
                        "field_of_study": ["Computer Science", "Software Engineering"],
                        "is_mandatory": True,
                        "alternatives": ["Equivalent experience"],
                        "preferred_institutions": []
                    }
                ],
                "experience_requirements": {
                    "min_years_total": 5,
                    "min_years_relevant": 5,
                    "industry_experience": ["Technology", "Software Development"],
                    "role_types": ["Backend Developer", "Full Stack Developer"],
                    "company_sizes": ["medium", "large"],
                    "leadership_required": True
                },
                "ideal_projects": [
                    {
                        "name": "Web Application Development",
                        "description": "Building scalable web applications using Python frameworks",
                        "technologies": ["Python", "Django", "PostgreSQL", "AWS"],
                        "complexity_level": "complex",
                        "team_size": "3-5 developers",
                        "duration": "3-6 months",
                        "outcomes": ["Scalable architecture", "High performance", "Maintainable code"]
                    }
                ],
                "work_environment": ["hybrid", "collaborative"],
                "personality_traits": ["problem-solving", "leadership", "mentoring"],
                "cultural_fit_indicators": ["team collaboration", "continuous learning"],
                "communication_style": ["clear", "technical", "mentoring"],
                "quantified_outcomes": ["Reduce response time by 50%", "Mentor 2-3 junior developers"],
                "success_metrics": ["Code quality scores", "Project delivery time", "Team satisfaction"],
                "industry_context": "Fast-paced technology company",
                "role_progression": ["Senior Developer", "Tech Lead", "Engineering Manager"],
                "confidence_score": 0.9,
                "analysis_notes": ["Clear requirements in job description", "Well-defined role expectations"]
            }
        }
    
    @pytest.mark.asyncio
    async def test_analyze_job_description_success(self, analysis_service, mock_gemini_client, 
                                                 sample_job_description, sample_gemini_response):
        """Test successful job description analysis."""
        mock_gemini_client.generate_structured_content.return_value = sample_gemini_response
        
        result = await analysis_service.analyze_job_description(sample_job_description)
        
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) == 2
        assert result.required_skills[0].name == "Python"
        assert result.required_skills[0].proficiency_level == "advanced"
        assert result.experience_requirements.min_years_total == 5
        assert result.confidence_score == 0.9
        
        # Verify the API was called with correct parameters
        mock_gemini_client.generate_structured_content.assert_called_once()
        call_args = mock_gemini_client.generate_structured_content.call_args
        assert call_args[1]['expected_format'] == 'json'
        assert call_args[1]['temperature'] == 0.1
    
    @pytest.mark.asyncio
    async def test_analyze_job_description_caching(self, analysis_service, mock_gemini_client,
                                                 sample_job_description, sample_gemini_response):
        """Test that analysis results are cached."""
        mock_gemini_client.generate_structured_content.return_value = sample_gemini_response
        
        # First call
        result1 = await analysis_service.analyze_job_description(sample_job_description)
        
        # Second call with same job description
        result2 = await analysis_service.analyze_job_description(sample_job_description)
        
        # Should only call API once due to caching
        assert mock_gemini_client.generate_structured_content.call_count == 1
        assert result1.confidence_score == result2.confidence_score
    
    @pytest.mark.asyncio
    async def test_analyze_job_description_quota_exceeded(self, analysis_service, mock_gemini_client,
                                                        sample_job_description):
        """Test fallback when quota is exceeded."""
        mock_gemini_client.generate_structured_content.side_effect = QuotaExceededError("Quota exceeded")
        
        result = await analysis_service.analyze_job_description(sample_job_description)
        
        # Should return fallback analysis
        assert isinstance(result, IdealCandidate)
        assert result.confidence_score == 0.3  # Low confidence for fallback
        assert "fallback" in result.analysis_notes[0].lower()
    
    @pytest.mark.asyncio
    async def test_analyze_job_description_api_error(self, analysis_service, mock_gemini_client,
                                                   sample_job_description):
        """Test handling of general API errors."""
        mock_gemini_client.generate_structured_content.side_effect = GeminiAPIError("API error")
        
        with pytest.raises(AnalysisError, match="Failed to analyze job description"):
            await analysis_service.analyze_job_description(sample_job_description)
    
    @pytest.mark.asyncio
    async def test_fallback_analysis(self, analysis_service, sample_job_description):
        """Test fallback analysis functionality."""
        result = await analysis_service._fallback_analysis(sample_job_description)
        
        assert isinstance(result, IdealCandidate)
        assert result.confidence_score == 0.3
        assert len(result.analysis_notes) > 0
        assert "fallback" in result.analysis_notes[0].lower()
        
        # Should extract some basic skills
        skill_names = [skill.name for skill in result.required_skills]
        assert "Python" in skill_names  # Should find Python in the job description
    
    def test_parse_ideal_candidate_response(self, analysis_service, sample_gemini_response):
        """Test parsing of Gemini API response."""
        data = sample_gemini_response['parsed_data']
        
        result = analysis_service._parse_ideal_candidate_response(data)
        
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) == 2
        assert result.required_skills[0].name == "Python"
        assert len(result.preferred_education) == 1
        assert result.experience_requirements.min_years_total == 5
        assert len(result.ideal_projects) == 1
    
    def test_parse_ideal_candidate_response_invalid_data(self, analysis_service):
        """Test handling of invalid response data."""
        invalid_data = {
            "required_skills": [
                {
                    "name": "Python",
                    "category": "invalid_category",  # Invalid category
                    "proficiency_level": "advanced"
                }
            ]
        }
        
        with pytest.raises(AnalysisError, match="Failed to parse AI response"):
            analysis_service._parse_ideal_candidate_response(invalid_data)
    
    def test_build_analysis_prompt(self, analysis_service, sample_job_description):
        """Test analysis prompt building."""
        prompt = analysis_service._build_analysis_prompt(sample_job_description)
        
        assert sample_job_description.title in prompt
        assert sample_job_description.company in prompt
        assert sample_job_description.extracted_text in prompt
        assert "JSON" in prompt
        assert "required_skills" in prompt
    
    @pytest.mark.asyncio
    async def test_extract_keywords_success(self, analysis_service, mock_gemini_client, sample_job_description):
        """Test successful keyword extraction."""
        mock_response = {
            'parsed_data': ["Python", "Django", "AWS", "PostgreSQL", "Leadership", "Problem Solving"]
        }
        mock_gemini_client.generate_structured_content.return_value = mock_response
        
        result = await analysis_service.extract_keywords(sample_job_description)
        
        assert isinstance(result, list)
        assert "Python" in result
        assert "Django" in result
        assert len(result) <= 20
    
    @pytest.mark.asyncio
    async def test_extract_keywords_fallback(self, analysis_service, mock_gemini_client, sample_job_description):
        """Test keyword extraction fallback."""
        mock_gemini_client.generate_structured_content.side_effect = Exception("API error")
        
        result = await analysis_service.extract_keywords(sample_job_description)
        
        assert isinstance(result, list)
        # Should find some keywords using fallback method
        assert len(result) > 0
    
    def test_extract_keywords_fallback_method(self, analysis_service):
        """Test fallback keyword extraction method."""
        text = "We need a Python developer with Django experience and AWS knowledge"
        
        result = analysis_service._extract_keywords_fallback(text)
        
        assert isinstance(result, list)
        assert "Python" in result
        assert "Django" in result
        assert "Aws" in result
    
    def test_cache_key_generation(self, analysis_service):
        """Test cache key generation."""
        text1 = "Same text"
        text2 = "Same text"
        text3 = "Different text"
        
        key1 = analysis_service._get_cache_key(text1)
        key2 = analysis_service._get_cache_key(text2)
        key3 = analysis_service._get_cache_key(text3)
        
        assert key1 == key2  # Same text should generate same key
        assert key1 != key3  # Different text should generate different key
    
    def test_cache_validity(self, analysis_service):
        """Test cache validity checking."""
        # Recent timestamp should be valid
        recent_time = datetime.now()
        assert analysis_service._is_cache_valid(recent_time)
        
        # Old timestamp should be invalid
        old_time = datetime.now() - timedelta(hours=2)
        assert not analysis_service._is_cache_valid(old_time)
    
    @pytest.mark.asyncio
    async def test_health_check(self, analysis_service, mock_gemini_client):
        """Test health check functionality."""
        mock_gemini_client.health_check.return_value = True
        
        result = await analysis_service.health_check()
        
        assert result is True
        mock_gemini_client.health_check.assert_called_once()
    
    def test_clear_cache(self, analysis_service):
        """Test cache clearing."""
        # Add something to cache
        analysis_service._cache['test_key'] = ('test_value', datetime.now())
        
        assert len(analysis_service._cache) == 1
        
        analysis_service.clear_cache()
        
        assert len(analysis_service._cache) == 0


class TestAnalysisServiceIntegration:
    """Integration tests for AnalysisService."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_real_analysis(self):
        """Test analysis with real Gemini API (requires API key)."""
        import os
        from resume_optimizer.config import get_gemini_config
        
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            pytest.skip("GEMINI_API_KEY not set")
        
        # Create real service
        analysis_service = AnalysisService()
        
        # Sample job description
        job_description = JobDescription(
            title="Python Developer",
            company="Test Company",
            raw_text="Python developer position",
            extracted_text="""
            We are seeking a Python Developer with 3+ years of experience.
            
            Requirements:
            - Bachelor's degree in Computer Science
            - 3+ years Python experience
            - Experience with Django or Flask
            - Knowledge of databases (PostgreSQL, MySQL)
            - Strong problem-solving skills
            
            Responsibilities:
            - Develop web applications
            - Write clean, maintainable code
            - Collaborate with team members
            """,
            source_url=None
        )
        
        # Perform analysis
        result = await analysis_service.analyze_job_description(job_description)
        
        # Verify result structure
        assert isinstance(result, IdealCandidate)
        assert len(result.required_skills) > 0
        assert result.confidence_score > 0
        
        # Should find Python as a required skill
        skill_names = [skill.name.lower() for skill in result.required_skills]
        assert any('python' in name for name in skill_names)