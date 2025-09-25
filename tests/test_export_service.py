"""Tests for the export service."""

import pytest
from datetime import date, datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import json
from io import BytesIO

from resume_optimizer.services.export import ExportService, ShareableLink, TemplateLoader
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Project, Skill, Award
from resume_optimizer.models.optimization import OptimizedProfile, MatchScore, Recommendation
from resume_optimizer.models.analysis import IdealCandidate


@pytest.fixture
def sample_profile_data():
    """Create sample profile data for testing."""
    return ProfileData(
        name="John Doe",
        email="john.doe@example.com",
        phone="555-123-4567",
        location="San Francisco, CA",
        summary="Experienced software engineer with 5+ years in full-stack development.",
        linkedin_url="https://linkedin.com/in/johndoe",
        github_url="https://github.com/johndoe",
        education=[
            Education(
                degree="Bachelor of Science in Computer Science",
                institution="University of California, Berkeley",
                graduation_year=2019,
                gpa=3.8,
                relevant_coursework=["Data Structures", "Algorithms", "Software Engineering"]
            )
        ],
        experience=[
            WorkExperience(
                title="Senior Software Engineer",
                company="Tech Corp",
                start_date=date(2021, 1, 1),
                end_date=None,
                description="Lead development of web applications using React and Node.js.",
                achievements=[
                    "Improved application performance by 40%",
                    "Led team of 5 developers"
                ],
                technologies=["React", "Node.js", "PostgreSQL"]
            ),
            WorkExperience(
                title="Software Engineer",
                company="StartupXYZ",
                start_date=date(2019, 6, 1),
                end_date=date(2020, 12, 31),
                description="Developed full-stack web applications.",
                achievements=["Built user authentication system"],
                technologies=["Python", "Django", "MySQL"]
            )
        ],
        projects=[
            Project(
                name="E-commerce Platform",
                description="Built a full-featured e-commerce platform with payment integration.",
                technologies=["React", "Node.js", "Stripe API"],
                url="https://github.com/johndoe/ecommerce",
                start_date=date(2020, 1, 1),
                end_date=date(2020, 6, 1),
                achievements=["Processed over $100k in transactions"]
            )
        ],
        skills=[
            Skill(name="Python", category="technical", proficiency="expert", years_experience=5),
            Skill(name="JavaScript", category="technical", proficiency="advanced", years_experience=4),
            Skill(name="Leadership", category="soft", proficiency="intermediate", years_experience=2)
        ],
        awards=[
            Award(
                name="Employee of the Month",
                issuer="Tech Corp",
                date_received=date(2022, 3, 1),
                description="Recognized for outstanding performance"
            )
        ],
        hobbies=["Photography", "Hiking", "Chess"]
    )


@pytest.fixture
def sample_match_score():
    """Create sample match score for testing."""
    return MatchScore(
        overall_score=85.0,
        skills_score=90.0,
        education_score=80.0,
        experience_score=85.0,
        projects_score=80.0,
        points_earned=85.0,
        breakdown={
            "technical_skills": 90.0,
            "soft_skills": 75.0,
            "experience_match": 85.0
        }
    )


@pytest.fixture
def sample_recommendations():
    """Create sample recommendations for testing."""
    return [
        Recommendation(
            category="skills",
            priority=1,
            action="add",
            description="Add machine learning skills to match job requirements",
            specific_text="Machine Learning, TensorFlow, PyTorch",
            impact_score=8.5,
            reasoning="Job requires ML expertise",
            section_target="skills",
            difficulty="moderate"
        ),
        Recommendation(
            category="experience",
            priority=2,
            action="emphasize",
            description="Highlight leadership experience more prominently",
            impact_score=7.0,
            reasoning="Job values leadership skills",
            section_target="experience",
            difficulty="easy"
        )
    ]


@pytest.fixture
def sample_optimized_profile(sample_profile_data, sample_match_score, sample_recommendations):
    """Create sample optimized profile for testing."""
    # Create a slightly modified profile for "after" optimization
    optimized_data = sample_profile_data.model_copy()
    optimized_data.summary = "Experienced software engineer and team leader with 5+ years in full-stack development and machine learning."
    
    # Create improved match score
    improved_score = sample_match_score.model_copy()
    improved_score.overall_score = 92.0
    improved_score.skills_score = 95.0
    
    return OptimizedProfile(
        original_profile=sample_profile_data,
        optimized_profile=optimized_data,
        applied_recommendations=sample_recommendations,
        match_score_before=sample_match_score,
        match_score_after=improved_score,
        improvement_summary={
            "overall": 7.0,
            "skills": 5.0,
            "experience": 2.0
        },
        optimization_timestamp=datetime.now().isoformat(),
        optimization_notes=["Applied ML skills", "Enhanced leadership emphasis"]
    )


class TestTemplateLoader:
    """Test the template loader functionality."""
    
    def test_template_loader_initialization(self):
        """Test template loader creates all required templates."""
        loader = TemplateLoader()
        
        assert 'professional' in loader.templates
        assert 'modern' in loader.templates
        assert 'minimal' in loader.templates
    
    def test_get_source_valid_template(self):
        """Test getting source for valid template."""
        loader = TemplateLoader()
        
        source, uptodate, _ = loader.get_source(None, 'professional')
        
        assert source is not None
        assert isinstance(source, str)
        assert len(source) > 0
        assert uptodate is None
    
    def test_get_source_invalid_template(self):
        """Test getting source for invalid template raises error."""
        loader = TemplateLoader()
        
        with pytest.raises(FileNotFoundError):
            loader.get_source(None, 'nonexistent')
    
    def test_professional_template_content(self):
        """Test professional template contains expected elements."""
        loader = TemplateLoader()
        template = loader.templates['professional']
        
        assert '{{ profile.name }}' in template
        assert '{{ profile.email }}' in template
        assert 'experience' in template.lower()
        assert 'skills' in template.lower()
        assert 'education' in template.lower()


class TestShareableLink:
    """Test the shareable link functionality."""
    
    def test_create_link(self):
        """Test creating a shareable link."""
        shareable = ShareableLink()
        resume_data = {"name": "John Doe", "email": "john@example.com"}
        
        link_id = shareable.create_link(resume_data, expiry_hours=24)
        
        assert isinstance(link_id, str)
        assert len(link_id) > 0
        assert link_id in shareable._links
        
        link_data = shareable._links[link_id]
        assert link_data['data'] == resume_data
        assert link_data['access_count'] == 0
        assert isinstance(link_data['created_at'], datetime)
        assert isinstance(link_data['expires_at'], datetime)
    
    def test_get_resume_data_valid_link(self):
        """Test retrieving data from valid link."""
        shareable = ShareableLink()
        resume_data = {"name": "John Doe", "email": "john@example.com"}
        
        link_id = shareable.create_link(resume_data, expiry_hours=24)
        retrieved_data = shareable.get_resume_data(link_id)
        
        assert retrieved_data == resume_data
        assert shareable._links[link_id]['access_count'] == 1
    
    def test_get_resume_data_invalid_link(self):
        """Test retrieving data from invalid link returns None."""
        shareable = ShareableLink()
        
        result = shareable.get_resume_data("nonexistent-link")
        
        assert result is None
    
    def test_get_resume_data_expired_link(self):
        """Test retrieving data from expired link returns None."""
        shareable = ShareableLink()
        resume_data = {"name": "John Doe"}
        
        # Create link with very short expiry
        link_id = shareable.create_link(resume_data, expiry_hours=0)
        
        # Manually set expiry to past
        shareable._links[link_id]['expires_at'] = datetime.now() - timedelta(hours=1)
        
        result = shareable.get_resume_data(link_id)
        
        assert result is None
        assert link_id not in shareable._links  # Should be cleaned up
    
    def test_cleanup_expired_links(self):
        """Test cleanup of expired links."""
        shareable = ShareableLink()
        
        # Create valid and expired links
        valid_data = {"name": "Valid User"}
        expired_data = {"name": "Expired User"}
        
        valid_link = shareable.create_link(valid_data, expiry_hours=24)
        expired_link = shareable.create_link(expired_data, expiry_hours=0)
        
        # Manually expire one link
        shareable._links[expired_link]['expires_at'] = datetime.now() - timedelta(hours=1)
        
        # Cleanup
        shareable.cleanup_expired_links()
        
        assert valid_link in shareable._links
        assert expired_link not in shareable._links


class TestExportService:
    """Test the export service functionality."""
    
    @pytest.fixture
    def export_service(self):
        """Create export service instance for testing."""
        with patch('resume_optimizer.services.export.get_settings') as mock_settings:
            settings_mock = Mock()
            settings_mock.base_url = "http://localhost:8000"
            settings_mock.smtp_server = "smtp.example.com"
            settings_mock.smtp_port = 587
            settings_mock.smtp_username = "test@example.com"
            settings_mock.smtp_password = "password"
            settings_mock.smtp_use_tls = True
            mock_settings.return_value = settings_mock
            return ExportService()
    
    def test_export_service_initialization(self, export_service):
        """Test export service initializes correctly."""
        assert export_service.jinja_env is not None
        assert export_service.shareable_links is not None
        assert export_service.styles is not None
    
    @pytest.mark.asyncio
    async def test_generate_pdf(self, export_service, sample_optimized_profile):
        """Test PDF generation."""
        pdf_bytes = await export_service.generate_pdf(sample_optimized_profile)
        
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
        # PDF files start with %PDF
        assert pdf_bytes.startswith(b'%PDF')
    
    @pytest.mark.asyncio
    async def test_generate_pdf_with_template(self, export_service, sample_optimized_profile):
        """Test PDF generation with specific template."""
        pdf_bytes = await export_service.generate_pdf(sample_optimized_profile, 'professional')
        
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
    
    @pytest.mark.asyncio
    async def test_generate_json(self, export_service, sample_optimized_profile):
        """Test JSON export generation."""
        json_data = await export_service.generate_json(sample_optimized_profile)
        
        assert isinstance(json_data, dict)
        assert 'profile' in json_data
        assert 'optimization_results' in json_data
        assert 'metadata' in json_data
        
        # Verify profile data
        assert json_data['profile']['name'] == sample_optimized_profile.optimized_profile.name
        assert json_data['profile']['email'] == sample_optimized_profile.optimized_profile.email
        
        # Verify optimization results
        opt_results = json_data['optimization_results']
        assert 'match_score_before' in opt_results
        assert 'match_score_after' in opt_results
        assert 'improvement_summary' in opt_results
        assert 'applied_recommendations' in opt_results
        
        # Verify metadata
        metadata = json_data['metadata']
        assert 'optimization_timestamp' in metadata
        assert 'export_timestamp' in metadata
        assert 'overall_improvement' in metadata
        assert 'recommendations_applied' in metadata
    
    @pytest.mark.asyncio
    async def test_generate_html_preview(self, export_service, sample_profile_data):
        """Test HTML preview generation."""
        html_content = await export_service.generate_html_preview(sample_profile_data)
        
        assert isinstance(html_content, str)
        assert '<!DOCTYPE html>' in html_content
        assert sample_profile_data.name in html_content
        assert sample_profile_data.email in html_content
        assert '<style>' in html_content
    
    @pytest.mark.asyncio
    async def test_generate_html_preview_with_template(self, export_service, sample_profile_data):
        """Test HTML preview generation with specific template."""
        html_content = await export_service.generate_html_preview(sample_profile_data, 'modern')
        
        assert isinstance(html_content, str)
        assert sample_profile_data.name in html_content
        assert 'modern' in html_content.lower()
    
    @pytest.mark.asyncio
    async def test_create_shareable_link(self, export_service):
        """Test creating shareable link."""
        resume_data = {"name": "John Doe", "email": "john@example.com"}
        
        shareable_url = await export_service.create_shareable_link(resume_data)
        
        assert isinstance(shareable_url, str)
        assert 'http://localhost:8000/shared/' in shareable_url
        
        # Extract link ID and verify it exists
        link_id = shareable_url.split('/')[-1]
        retrieved_data = await export_service.get_shared_resume(link_id)
        assert retrieved_data == resume_data
    
    @pytest.mark.asyncio
    async def test_get_shared_resume_valid(self, export_service):
        """Test retrieving shared resume with valid link."""
        resume_data = {"name": "John Doe", "email": "john@example.com"}
        
        shareable_url = await export_service.create_shareable_link(resume_data)
        link_id = shareable_url.split('/')[-1]
        
        retrieved_data = await export_service.get_shared_resume(link_id)
        
        assert retrieved_data == resume_data
    
    @pytest.mark.asyncio
    async def test_get_shared_resume_invalid(self, export_service):
        """Test retrieving shared resume with invalid link."""
        result = await export_service.get_shared_resume("invalid-link-id")
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_send_email_success(self, export_service, sample_optimized_profile):
        """Test successful email sending."""
        pdf_bytes = await export_service.generate_pdf(sample_optimized_profile)
        
        with patch('smtplib.SMTP') as mock_smtp:
            mock_server = Mock()
            mock_smtp.return_value = mock_server
            
            result = await export_service.send_email(
                pdf_bytes, 
                "recipient@example.com", 
                "John Doe",
                "Resume Application"
            )
            
            assert result is True
            mock_smtp.assert_called_once()
            mock_server.starttls.assert_called_once()
            mock_server.login.assert_called_once()
            mock_server.sendmail.assert_called_once()
            mock_server.quit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_email_failure(self, export_service, sample_optimized_profile):
        """Test email sending failure."""
        pdf_bytes = await export_service.generate_pdf(sample_optimized_profile)
        
        with patch('smtplib.SMTP') as mock_smtp:
            mock_smtp.side_effect = Exception("SMTP Error")
            
            result = await export_service.send_email(
                pdf_bytes, 
                "recipient@example.com", 
                "John Doe"
            )
            
            assert result is False
    
    @pytest.mark.asyncio
    async def test_get_available_templates(self, export_service):
        """Test getting available templates."""
        templates = await export_service.get_available_templates()
        
        assert isinstance(templates, list)
        assert 'professional' in templates
        assert 'modern' in templates
        assert 'minimal' in templates
    
    @pytest.mark.asyncio
    async def test_validate_template_valid(self, export_service):
        """Test validating valid template."""
        result = await export_service.validate_template('professional')
        assert result is True
        
        result = await export_service.validate_template('modern')
        assert result is True
        
        result = await export_service.validate_template('minimal')
        assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_template_invalid(self, export_service):
        """Test validating invalid template."""
        result = await export_service.validate_template('nonexistent')
        assert result is False
    
    def test_cleanup_expired_links(self, export_service):
        """Test cleanup of expired links."""
        # This should not raise any errors
        export_service.cleanup_expired_links()
    
    @pytest.mark.asyncio
    async def test_pdf_generation_error_handling(self, export_service):
        """Test PDF generation error handling."""
        # Create invalid optimized profile
        invalid_profile = Mock()
        invalid_profile.optimized_profile = None
        
        with pytest.raises(Exception) as exc_info:
            await export_service.generate_pdf(invalid_profile)
        
        assert "Failed to generate PDF" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_json_generation_error_handling(self, export_service):
        """Test JSON generation error handling."""
        # Create invalid optimized profile
        invalid_profile = Mock()
        invalid_profile.optimized_profile = None
        invalid_profile.model_dump.side_effect = Exception("Model error")
        
        with pytest.raises(Exception) as exc_info:
            await export_service.generate_json(invalid_profile)
        
        assert "Failed to generate JSON export" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_html_preview_error_handling(self, export_service):
        """Test HTML preview error handling."""
        with pytest.raises(Exception) as exc_info:
            await export_service.generate_html_preview(None, 'nonexistent_template')
        
        assert "Failed to generate HTML preview" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_shareable_link_error_handling(self, export_service):
        """Test shareable link creation error handling."""
        # Mock the shareable_links to raise an error
        export_service.shareable_links.create_link = Mock(side_effect=Exception("Link error"))
        
        with pytest.raises(Exception) as exc_info:
            await export_service.create_shareable_link({"test": "data"})
        
        assert "Failed to create shareable link" in str(exc_info.value)


class TestExportServiceIntegration:
    """Integration tests for export service."""
    
    @pytest.mark.asyncio
    async def test_complete_export_workflow(self, sample_optimized_profile):
        """Test complete export workflow from optimization to sharing."""
        with patch('resume_optimizer.services.export.get_settings') as mock_settings:
            settings_mock = Mock()
            settings_mock.base_url = "http://localhost:8000"
            settings_mock.smtp_server = None  # No email config
            mock_settings.return_value = settings_mock
            
            export_service = ExportService()
            
            # Generate PDF
            pdf_bytes = await export_service.generate_pdf(sample_optimized_profile)
            assert len(pdf_bytes) > 0
            
            # Generate JSON
            json_data = await export_service.generate_json(sample_optimized_profile)
            assert 'profile' in json_data
            
            # Generate HTML preview
            html_content = await export_service.generate_html_preview(
                sample_optimized_profile.optimized_profile
            )
            assert sample_optimized_profile.optimized_profile.name in html_content
            
            # Create shareable link
            shareable_url = await export_service.create_shareable_link(json_data)
            assert 'http://localhost:8000/shared/' in shareable_url
            
            # Retrieve shared data
            link_id = shareable_url.split('/')[-1]
            retrieved_data = await export_service.get_shared_resume(link_id)
            assert retrieved_data == json_data
    
    @pytest.mark.asyncio
    async def test_multiple_template_generation(self, sample_profile_data):
        """Test generating previews with all available templates."""
        with patch('resume_optimizer.services.export.get_settings') as mock_settings:
            settings_mock = Mock()
            settings_mock.base_url = "http://localhost:8000"
            mock_settings.return_value = settings_mock
            
            export_service = ExportService()
            templates = await export_service.get_available_templates()
            
            for template in templates:
                html_content = await export_service.generate_html_preview(
                    sample_profile_data, template
                )
                assert sample_profile_data.name in html_content
                assert isinstance(html_content, str)
                assert len(html_content) > 0