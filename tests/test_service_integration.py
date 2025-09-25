"""Integration tests for all services working together."""

import pytest
import asyncio
import json
import os
from datetime import date
from unittest.mock import patch, AsyncMock, MagicMock

from resume_optimizer.services.profile import ProfileService
from resume_optimizer.services.job_description import JobDescriptionService
from resume_optimizer.services.analysis import AnalysisService
from resume_optimizer.services.optimization import OptimizationService
from resume_optimizer.services.export import ExportService
from resume_optimizer.services.analytics import AnalyticsService
from resume_optimizer.services.gemini_client import GeminiClient

from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Project, Skill, Award
from resume_optimizer.models.job_description import JobDescription, ParsedSections
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement


@pytest.fixture(autouse=True)
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {'GEMINI_API_KEY': 'test-api-key'}):
        yield


@pytest.fixture
def sample_profile_data():
    """Sample profile data for integration testing."""
    return ProfileData(
        name="Alex Chen",
        email="alex.chen@example.com",
        phone="555-123-4567",
        location="San Francisco, CA",
        summary="Experienced software engineer specializing in cloud architecture",
        linkedin_url="https://linkedin.com/in/alexchen",
        github_url="https://github.com/alexchen",
        education=[
            Education(
                degree="Master of Science in Computer Science",
                institution="Stanford University",
                graduation_year=2020,
                gpa=3.8,
                relevant_coursework=["Distributed Systems", "Machine Learning", "Cloud Computing"]
            )
        ],
        experience=[
            WorkExperience(
                title="Senior Software Engineer",
                company="CloudTech Corp",
                start_date=date(2021, 1, 1),
                end_date=date(2024, 1, 1),
                description="Led development of scalable cloud infrastructure",
                achievements=[
                    "Designed microservices architecture serving 1M+ users",
                    "Reduced system latency by 40%",
                    "Led team of 6 engineers"
                ],
                technologies=["Python", "AWS", "Kubernetes", "Docker", "React"]
            )
        ],
        projects=[
            Project(
                name="Cloud Migration Tool",
                description="Automated tool for migrating legacy applications to cloud",
                technologies=["Python", "AWS", "Terraform", "Docker"],
                start_date=date(2023, 1, 1),
                end_date=date(2023, 12, 31),
                url="https://github.com/alexchen/cloud-migration",
                achievements=["Reduced migration time by 70%", "Used by 100+ companies"]
            )
        ],
        skills=[
            Skill(name="Python", category="technical", proficiency="expert", years_experience=5),
            Skill(name="AWS", category="technical", proficiency="advanced", years_experience=4),
            Skill(name="React", category="technical", proficiency="intermediate", years_experience=2),
            Skill(name="Leadership", category="soft", proficiency="advanced"),
            Skill(name="Communication", category="soft", proficiency="expert")
        ],
        hobbies=["Rock climbing", "Photography", "Open source"],
        awards=[
            Award(
                name="Innovation Award 2023",
                issuer="CloudTech Corp",
                date_received=date(2023, 12, 1),
                description="Outstanding technical innovation"
            )
        ]
    )


@pytest.fixture
def sample_job_description_text():
    """Sample job description text."""
    return """
    Senior Cloud Engineer - Platform Team
    
    We are looking for a Senior Cloud Engineer to join our Platform team. The ideal candidate will have:
    
    Required Skills:
    - 5+ years of experience with Python development
    - Expert knowledge of AWS services (EC2, S3, Lambda, RDS)
    - Experience with containerization (Docker, Kubernetes)
    - Strong understanding of microservices architecture
    - Experience with Infrastructure as Code (Terraform, CloudFormation)
    - Excellent communication and leadership skills
    
    Preferred Skills:
    - Experience with React or other frontend frameworks
    - Knowledge of machine learning and AI technologies
    - Open source contributions
    - Startup experience
    
    Responsibilities:
    - Design and implement scalable cloud infrastructure
    - Lead technical initiatives and mentor junior engineers
    - Collaborate with cross-functional teams
    - Ensure system reliability and performance
    
    Requirements:
    - Bachelor's or Master's degree in Computer Science or related field
    - 5+ years of software engineering experience
    - Strong problem-solving skills
    - Ability to work in fast-paced environment
    """


class TestCompleteServiceIntegration:
    """Test all services working together in realistic scenarios."""
    
    @pytest.mark.asyncio
    async def test_complete_optimization_pipeline(self, sample_profile_data, sample_job_description_text):
        """Test the complete optimization pipeline from profile to final resume."""
        
        # Initialize all services
        profile_service = ProfileService()
        jd_service = JobDescriptionService()
        analysis_service = AnalysisService()
        optimization_service = OptimizationService()
        export_service = ExportService()
        analytics_service = AnalyticsService()
        
        try:
            # Step 1: Create and store profile
            print("Step 1: Creating profile...")
            profile = await profile_service.create_profile(sample_profile_data)
            assert profile is not None
            assert profile.session_id is not None
            
            session_id = profile.session_id
            
            # Step 2: Process job description
            print("Step 2: Processing job description...")
            jd = await jd_service.process_text_input(
                text=sample_job_description_text,
                title="Senior Cloud Engineer",
                company="TechCorp"
            )
            assert jd is not None
            assert jd.title == "Senior Cloud Engineer"
            assert jd.company == "TechCorp"
            
            # Step 3: Analyze job description with mocked Gemini response
            print("Step 3: Analyzing job description...")
            
            # Mock Gemini API response
            mock_ideal_candidate = {
                "required_skills": [
                    {"name": "Python", "category": "technical", "proficiency_level": "expert", "years_required": 5, "is_mandatory": True},
                    {"name": "AWS", "category": "technical", "proficiency_level": "expert", "years_required": 4, "is_mandatory": True},
                    {"name": "Kubernetes", "category": "technical", "proficiency_level": "advanced", "years_required": 3, "is_mandatory": True},
                    {"name": "Terraform", "category": "technical", "proficiency_level": "intermediate", "years_required": 2, "is_mandatory": True},
                    {"name": "Leadership", "category": "soft", "proficiency_level": "advanced", "is_mandatory": True}
                ],
                "preferred_education": [
                    {"degree_level": "master", "field_of_study": ["Computer Science"], "is_mandatory": False}
                ],
                "experience_requirements": {
                    "min_years_total": 5,
                    "min_years_relevant": 4,
                    "leadership_required": True,
                    "industry_experience": ["Technology", "Cloud Computing"],
                    "role_types": ["Senior Engineer", "Cloud Engineer"]
                },
                "personality_traits": ["problem-solving", "collaborative", "innovative"],
                "cultural_fit_indicators": ["startup experience", "open source contributions"],
                "quantified_outcomes": ["improve system performance by 40%", "lead teams of 5+ engineers"],
                "confidence_score": 0.9
            }
            
            with patch.object(analysis_service.gemini_client, 'generate_content', 
                            return_value=json.dumps(mock_ideal_candidate)):
                ideal_candidate = await analysis_service.analyze_job_description(jd)
                assert ideal_candidate is not None
                assert ideal_candidate.confidence_score == 0.9
                assert len(ideal_candidate.required_skills) == 5
            
            # Step 4: Compare profile to ideal candidate
            print("Step 4: Comparing profile to ideal candidate...")
            comparison = await optimization_service.compare_profile_to_ideal(
                sample_profile_data, 
                ideal_candidate
            )
            assert comparison is not None
            assert comparison.confidence_level == 0.9
            
            # Should have some matches (Python, AWS, Leadership)
            assert len(comparison.matching_skills) >= 2
            
            # Should identify Terraform as missing
            assert "Terraform" in comparison.missing_skills
            
            # Step 5: Calculate match score
            print("Step 5: Calculating match score...")
            match_score = await optimization_service.calculate_match_score(comparison)
            assert match_score is not None
            assert 40 <= match_score.overall_score <= 90
            assert match_score.skills_score > 0
            assert match_score.experience_score > 0
            
            # Step 6: Generate recommendations
            print("Step 6: Generating recommendations...")
            recommendations = await optimization_service.generate_recommendations(
                comparison, 
                sample_profile_data, 
                ideal_candidate
            )
            assert recommendations is not None
            assert len(recommendations) <= 5
            assert len(recommendations) > 0
            
            # Should recommend adding Terraform
            terraform_rec = any("terraform" in r.description.lower() for r in recommendations)
            assert terraform_rec
            
            # Step 7: Apply optimizations
            print("Step 7: Applying optimizations...")
            optimized_profile = await optimization_service.apply_optimizations(
                sample_profile_data, 
                recommendations
            )
            assert optimized_profile is not None
            assert optimized_profile.overall_improvement > 0
            assert len(optimized_profile.applied_recommendations) > 0
            
            # Step 8: Update profile with optimizations
            print("Step 8: Updating profile with optimizations...")
            updated_profile = await profile_service.update_profile(
                session_id, 
                optimized_profile.optimized_profile.model_dump()
            )
            assert updated_profile is not None
            
            # Step 9: Generate final resume
            print("Step 9: Generating final resume...")
            resume_data = await profile_service.generate_base_resume(session_id)
            assert resume_data is not None
            assert "personal_info" in resume_data
            assert "skills" in resume_data
            
            # Step 10: Export as PDF
            print("Step 10: Exporting as PDF...")
            pdf_content = await export_service.generate_pdf(
                updated_profile.profile_data, 
                template="professional"
            )
            assert pdf_content is not None
            assert len(pdf_content) > 1000  # Should have substantial content
            
            # Step 11: Export as JSON
            print("Step 11: Exporting as JSON...")
            json_export = await export_service.generate_json_export(
                updated_profile.profile_data,
                optimization_results={
                    "match_score": match_score.model_dump(),
                    "recommendations": [r.model_dump() for r in recommendations],
                    "comparison": comparison.model_dump()
                }
            )
            assert json_export is not None
            assert "profile" in json_export
            assert "optimization_results" in json_export
            
            # Step 12: Track analytics
            print("Step 12: Tracking analytics...")
            await analytics_service.track_workflow_completion(
                session_id=session_id,
                completion_time_seconds=120,  # 2 minutes
                match_score=match_score.overall_score,
                recommendations_applied=len(optimized_profile.applied_recommendations),
                export_format="pdf"
            )
            
            # Verify analytics
            session_analytics = await analytics_service.get_session_analytics(session_id)
            assert session_analytics is not None
            assert session_analytics["workflow_completed"] is True
            assert session_analytics["match_score"] == match_score.overall_score
            
            print("✅ Complete service integration test passed!")
            
        finally:
            # Cleanup
            profile_service.cleanup()
    
    @pytest.mark.asyncio
    async def test_concurrent_user_sessions(self, sample_profile_data, sample_job_description_text):
        """Test multiple users going through the workflow concurrently."""
        
        async def user_workflow(user_id: int):
            """Simulate a single user's workflow."""
            # Modify profile data for each user
            user_profile_data = sample_profile_data.model_copy()
            user_profile_data.name = f"User {user_id}"
            user_profile_data.email = f"user{user_id}@example.com"
            
            # Initialize services
            profile_service = ProfileService()
            jd_service = JobDescriptionService()
            
            try:
                # Create profile
                profile = await profile_service.create_profile(user_profile_data)
                assert profile.session_id is not None
                
                # Process job description
                jd = await jd_service.process_text_input(
                    text=sample_job_description_text,
                    title=f"Job for User {user_id}",
                    company="TestCorp"
                )
                assert jd is not None
                
                # Generate resume
                resume = await profile_service.generate_base_resume(profile.session_id)
                assert resume is not None
                assert resume["personal_info"]["name"] == f"User {user_id}"
                
                return profile.session_id
                
            finally:
                profile_service.cleanup()
        
        # Run 5 concurrent user workflows
        print("Running 5 concurrent user workflows...")
        session_ids = await asyncio.gather(*[user_workflow(i) for i in range(5)])
        
        # Verify all sessions are unique
        assert len(set(session_ids)) == 5
        
        print("✅ Concurrent user sessions test passed!")
    
    @pytest.mark.asyncio
    async def test_error_propagation_between_services(self, sample_profile_data):
        """Test how errors propagate between services and are handled gracefully."""
        
        profile_service = ProfileService()
        jd_service = JobDescriptionService()
        analysis_service = AnalysisService()
        
        try:
            # Create valid profile
            profile = await profile_service.create_profile(sample_profile_data)
            session_id = profile.session_id
            
            # Test 1: Invalid job description should be handled gracefully
            with pytest.raises(Exception):
                await jd_service.process_text_input(
                    text="",  # Empty text should fail
                    title="Test Job",
                    company="Test Company"
                )
            
            # Test 2: Invalid URL should fallback gracefully
            try:
                await jd_service.process_url_input(
                    url="https://invalid-url-that-does-not-exist.com/job",
                    title="Test Job",
                    company="Test Company"
                )
            except Exception as e:
                # Should get a specific error about URL extraction
                assert "extraction" in str(e).lower() or "url" in str(e).lower()
            
            # Test 3: Analysis service should handle Gemini API failures
            valid_jd = await jd_service.process_text_input(
                text="Valid job description with requirements",
                title="Test Job",
                company="Test Company"
            )
            
            # Mock Gemini API failure
            with patch.object(analysis_service.gemini_client, 'generate_content', 
                            side_effect=Exception("API Error")):
                try:
                    await analysis_service.analyze_job_description(valid_jd)
                except Exception as e:
                    # Should get a service-specific error
                    assert "analysis" in str(e).lower() or "api" in str(e).lower()
            
            print("✅ Error propagation test passed!")
            
        finally:
            profile_service.cleanup()
    
    @pytest.mark.asyncio
    async def test_data_consistency_across_services(self, sample_profile_data, sample_job_description_text):
        """Test that data remains consistent as it flows between services."""
        
        profile_service = ProfileService()
        jd_service = JobDescriptionService()
        optimization_service = OptimizationService()
        export_service = ExportService()
        
        try:
            # Create profile
            profile = await profile_service.create_profile(sample_profile_data)
            session_id = profile.session_id
            
            # Verify profile data consistency
            retrieved_profile = await profile_service.get_profile(session_id)
            assert retrieved_profile.profile_data.name == sample_profile_data.name
            assert retrieved_profile.profile_data.email == sample_profile_data.email
            assert len(retrieved_profile.profile_data.skills) == len(sample_profile_data.skills)
            
            # Process job description
            jd = await jd_service.process_text_input(
                text=sample_job_description_text,
                title="Senior Cloud Engineer",
                company="TechCorp"
            )
            
            # Verify job description data consistency
            assert jd.extracted_text == sample_job_description_text
            assert jd.title == "Senior Cloud Engineer"
            assert jd.company == "TechCorp"
            
            # Generate resume and verify data consistency
            resume = await profile_service.generate_base_resume(session_id)
            
            # Check that resume reflects original profile data
            assert resume["personal_info"]["name"] == sample_profile_data.name
            assert resume["personal_info"]["email"] == sample_profile_data.email
            
            # Check skills are properly categorized
            original_technical_skills = [s.name for s in sample_profile_data.skills if s.category == "technical"]
            resume_technical_skills = list(resume["skills"]["technical"].keys())
            
            for skill in original_technical_skills:
                assert skill in resume_technical_skills
            
            # Export and verify data consistency
            json_export = await export_service.generate_json_export(
                sample_profile_data,
                optimization_results={}
            )
            
            assert json_export["profile"]["name"] == sample_profile_data.name
            assert json_export["profile"]["email"] == sample_profile_data.email
            
            print("✅ Data consistency test passed!")
            
        finally:
            profile_service.cleanup()
    
    @pytest.mark.asyncio
    async def test_performance_under_load(self, sample_profile_data, sample_job_description_text):
        """Test system performance under simulated load."""
        import time
        
        async def single_operation():
            """Perform a single complete operation."""
            profile_service = ProfileService()
            jd_service = JobDescriptionService()
            
            try:
                # Create profile
                profile = await profile_service.create_profile(sample_profile_data)
                
                # Process job description
                jd = await jd_service.process_text_input(
                    text=sample_job_description_text,
                    title="Test Job",
                    company="Test Company"
                )
                
                # Generate resume
                resume = await profile_service.generate_base_resume(profile.session_id)
                
                return True
                
            except Exception as e:
                print(f"Operation failed: {e}")
                return False
                
            finally:
                profile_service.cleanup()
        
        # Run 10 operations concurrently
        start_time = time.time()
        results = await asyncio.gather(*[single_operation() for _ in range(10)])
        end_time = time.time()
        
        # Verify all operations succeeded
        success_rate = sum(results) / len(results)
        assert success_rate >= 0.8, f"Success rate {success_rate} is below 80%"
        
        # Verify reasonable performance (should complete in under 30 seconds)
        total_time = end_time - start_time
        assert total_time < 30, f"10 operations took {total_time:.2f} seconds, should be under 30"
        
        print(f"✅ Performance test passed: {success_rate*100:.1f}% success rate in {total_time:.2f} seconds")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])