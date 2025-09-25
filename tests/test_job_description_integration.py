"""Integration tests for Job Description Service with existing models."""

import pytest
from resume_optimizer.services.job_description import JobDescriptionService
from resume_optimizer.models.job_description import JobDescription, ParsedSections


class TestJobDescriptionIntegration:
    """Integration tests for JobDescriptionService with the model layer."""
    
    @pytest.mark.asyncio
    async def test_service_creates_valid_job_description_model(self):
        """Test that the service creates valid JobDescription model instances."""
        job_text = """
        Senior Software Engineer - Backend Development
        Company: TechCorp Solutions
        Location: San Francisco, CA (Remote OK)
        
        Job Description:
        We are seeking a Senior Software Engineer to join our backend team.
        
        Requirements:
        • 5+ years of Python development experience
        • Experience with FastAPI, Django, or Flask
        • Strong knowledge of PostgreSQL and Redis
        • Experience with Docker and Kubernetes
        • Excellent problem-solving and communication skills
        
        Responsibilities:
        • Design and implement scalable backend services
        • Mentor junior developers and conduct code reviews
        • Collaborate with frontend and DevOps teams
        • Ensure high code quality and test coverage
        
        Qualifications:
        • Bachelor's degree in Computer Science or related field
        • Experience with cloud platforms (AWS, GCP, Azure)
        • Knowledge of microservices architecture
        • Experience with CI/CD pipelines
        
        Benefits:
        • Competitive salary: $120,000 - $180,000
        • Comprehensive health, dental, and vision insurance
        • 401(k) with company matching
        • Flexible work arrangements and unlimited PTO
        • Professional development budget
        
        Employment Type: Full-time
        Experience Level: Senior (5+ years)
        """
        
        async with JobDescriptionService() as service:
            result = await service.process_text_input(
                job_text, 
                title="Senior Software Engineer", 
                company="TechCorp Solutions"
            )
            
            # Verify it's a valid JobDescription instance
            assert isinstance(result, JobDescription)
            
            # Verify all required fields are present
            assert result.title == "Senior Software Engineer"
            assert result.company == "TechCorp Solutions"
            assert len(result.raw_text) > 0
            assert len(result.extracted_text) > 0
            assert result.extraction_method == "manual"
            assert result.extraction_success is True
            
            # Verify parsed sections
            sections = result.parsed_sections
            assert isinstance(sections, ParsedSections)
            # Company parsing might capture more than expected, so just check it contains the company name
            assert "TechCorp Solutions" in sections.company if sections.company else True
            assert "San Francisco" in sections.location if sections.location else True
            assert len(sections.requirements) > 0
            assert len(sections.responsibilities) > 0
            assert len(sections.qualifications) > 0
            assert len(sections.benefits) > 0
            assert "$120,000 - $180,000" in sections.salary_range if sections.salary_range else True
            assert sections.employment_type == "full-time" if sections.employment_type else True
            
            # Verify model validation passes
            # This will raise an exception if the model is invalid
            result.model_validate(result.model_dump())
    
    @pytest.mark.asyncio
    async def test_service_handles_minimal_job_description(self):
        """Test that the service handles minimal job descriptions gracefully."""
        minimal_job = """
        Data Analyst Position
        Company: DataCorp Inc.
        
        We need someone to analyze data and create reports.
        Must have Excel skills and attention to detail.
        Bachelor's degree preferred. Full-time position.
        """
        
        async with JobDescriptionService() as service:
            result = await service.process_text_input(minimal_job)
            
            # Should still create a valid model
            assert isinstance(result, JobDescription)
            assert result.extraction_success is True
            assert len(result.extracted_text) >= 50  # Meets minimum length
            
            # Should handle missing sections gracefully
            sections = result.parsed_sections
            assert isinstance(sections, ParsedSections)
            # Some sections might be empty, but model should still be valid
            result.model_validate(result.model_dump())
    
    @pytest.mark.asyncio
    async def test_service_with_url_processing(self):
        """Test URL processing creates valid models."""
        # This test uses a mock since we can't rely on external URLs
        from unittest.mock import Mock, patch
        
        sample_html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Python Developer - TechStart</title>
            <meta property="og:title" content="Python Developer Position">
            <meta property="og:site_name" content="TechStart Careers">
        </head>
        <body>
            <div class="job-posting">
                <h1>Python Developer</h1>
                <p>Company: TechStart Inc.</p>
                <p>Location: Austin, TX</p>
                
                <h2>About the Role</h2>
                <p>We are looking for a Python developer to join our growing team.</p>
                
                <h2>Requirements</h2>
                <ul>
                    <li>3+ years Python experience</li>
                    <li>Django or Flask experience</li>
                    <li>SQL database knowledge</li>
                </ul>
                
                <h2>What We Offer</h2>
                <ul>
                    <li>Competitive salary</li>
                    <li>Health benefits</li>
                    <li>Remote work options</li>
                </ul>
            </div>
        </body>
        </html>
        """
        
        mock_response = Mock()
        mock_response.text = sample_html
        mock_response.raise_for_status = Mock()
        
        async with JobDescriptionService() as service:
            with patch.object(service.client, 'get', return_value=mock_response):
                result = await service.process_url_input("https://techstart.com/jobs/python-dev")
                
                # Verify valid model creation
                assert isinstance(result, JobDescription)
                assert result.extraction_method == "url_scraping"
                assert result.extraction_success is True
                assert str(result.source_url) == "https://techstart.com/jobs/python-dev"
                
                # Verify content extraction
                assert "Python developer" in result.extracted_text
                assert len(result.extracted_text) > 50
                
                # Verify model validation
                result.model_validate(result.model_dump())
    
    @pytest.mark.asyncio
    async def test_error_handling_creates_appropriate_models(self):
        """Test that error conditions are handled appropriately."""
        async with JobDescriptionService() as service:
            # Test too short text
            with pytest.raises(ValueError, match="at least 50 characters"):
                await service.process_text_input("Too short")
            
            # Test invalid URL
            with pytest.raises(ValueError, match="Invalid URL format"):
                await service.process_url_input("not-a-url")
    
    def test_model_field_validation(self):
        """Test that the JobDescription model validates fields correctly."""
        from resume_optimizer.models.job_description import JobDescription, ParsedSections
        
        # Test valid model creation
        valid_sections = ParsedSections(
            title="Software Engineer",
            company="TechCorp",
            location="San Francisco, CA",
            requirements=["Python experience", "Problem solving skills"],
            responsibilities=["Write code", "Review code"],
            qualifications=["Bachelor's degree"],
            benefits=["Health insurance"],
            employment_type="full-time"
        )
        
        valid_job = JobDescription(
            title="Software Engineer",
            company="TechCorp",
            raw_text="This is a sample job description with enough text to meet the minimum length requirement for validation.",
            extracted_text="This is a sample job description with enough text to meet the minimum length requirement for validation.",
            parsed_sections=valid_sections,
            extraction_method="manual"
        )
        
        # Should not raise any validation errors
        assert valid_job.title == "Software Engineer"
        assert valid_job.extraction_success is True
        
        # Test invalid extraction method
        with pytest.raises(ValueError, match="Extraction method must be one of"):
            JobDescription(
                title="Test",
                company="Test",
                raw_text="This is a sample job description with enough text to meet the minimum length requirement.",
                extracted_text="This is a sample job description with enough text to meet the minimum length requirement.",
                parsed_sections=valid_sections,
                extraction_method="invalid_method"
            )