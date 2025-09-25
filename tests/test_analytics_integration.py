"""
Integration tests for analytics tracking across the resume optimization workflow.

Tests the complete integration of analytics tracking with existing services
to ensure all KPI requirements are met in real workflow scenarios.
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, patch

from resume_optimizer.services.analytics import analytics_service, WorkflowStage
from resume_optimizer.services.profile import ProfileService
from resume_optimizer.services.optimization import OptimizationService
from resume_optimizer.services.export import ExportService
from resume_optimizer.models.profile import ProfileData, Education, WorkExperience, Skill
from resume_optimizer.models.analysis import IdealCandidate, SkillRequirement, ExperienceRequirement
from resume_optimizer.models.optimization import OptimizedProfile, MatchScore


class TestAnalyticsIntegration:
    """Integration tests for analytics tracking across services."""
    
    @pytest.fixture
    def sample_profile_data(self):
        """Sample profile data for testing."""
        return ProfileData(
            name="John Doe",
            email="john.doe@example.com",
            phone="+1-555-0123",
            location="San Francisco, CA",
            summary="Software engineer with 5 years experience",
            education=[
                Education(
                    degree="Bachelor of Science in Computer Science",
                    institution="University of California",
                    graduation_year=2019,
                    gpa=3.8,
                    relevant_coursework=["Data Structures", "Algorithms", "Software Engineering"]
                )
            ],
            experience=[
                WorkExperience(
                    title="Senior Software Engineer",
                    company="Tech Corp",
                    start_date=datetime(2021, 1, 1).date(),
                    end_date=None,
                    description="Lead development of web applications",
                    achievements=["Improved performance by 40%", "Led team of 5 developers"],
                    technologies=["Python", "JavaScript", "React", "PostgreSQL"]
                )
            ],
            skills=[
                Skill(name="Python", category="technical", proficiency="advanced"),
                Skill(name="JavaScript", category="technical", proficiency="intermediate"),
                Skill(name="Leadership", category="soft", proficiency="advanced")
            ],
            projects=[],
            hobbies=["Photography", "Hiking"],
            awards=[]
        )
    
    @pytest.fixture
    def sample_ideal_candidate(self):
        """Sample ideal candidate for testing."""
        return IdealCandidate(
            required_skills=[
                SkillRequirement(
                    name="Python",
                    category="technical",
                    proficiency_level="advanced",
                    years_experience=3,
                    importance="high"
                ),
                SkillRequirement(
                    name="React",
                    category="technical", 
                    proficiency_level="intermediate",
                    years_experience=2,
                    importance="medium"
                )
            ],
            preferred_education=[],
            experience_requirements=ExperienceRequirement(
                min_years=3,
                max_years=10,
                required_roles=["Software Engineer", "Developer"],
                preferred_industries=["Technology", "Software"],
                leadership_experience=True
            ),
            ideal_projects=[],
            personality_traits=["collaborative", "innovative"],
            cultural_fit_indicators=["team player", "continuous learner"],
            quantified_outcomes=["performance improvements", "team leadership"],
            confidence_score=0.85
        )
    
    @pytest.mark.asyncio
    async def test_complete_workflow_analytics_tracking(self, sample_profile_data, sample_ideal_candidate):
        """Test analytics tracking through complete workflow."""
        session_id = "integration-test-session"
        
        # Initialize services
        profile_service = ProfileService()
        optimization_service = OptimizationService()
        export_service = ExportService()
        
        # Step 1: Profile creation (should start workflow and profile input stage)
        profile = await profile_service.create_profile(sample_profile_data, session_id)
        
        # Verify workflow was started
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        assert workflow_metrics is not None
        assert workflow_metrics.session_id == session_id
        assert WorkflowStage.PROFILE_INPUT in workflow_metrics.stages_completed
        
        # Step 2: Job description analysis (simulate)
        await analytics_service.start_stage(session_id, WorkflowStage.JD_INPUT)
        await analytics_service.complete_stage(session_id, WorkflowStage.JD_INPUT, success=True)
        
        await analytics_service.start_stage(session_id, WorkflowStage.JD_ANALYSIS)
        await analytics_service.complete_stage(session_id, WorkflowStage.JD_ANALYSIS, success=True)
        
        # Step 3: Optimization (should track optimization stage and match score)
        comparison = await optimization_service.compare_profile_to_ideal(
            sample_profile_data, 
            sample_ideal_candidate,
            session_id=session_id
        )
        
        match_score = await optimization_service.calculate_match_score(
            comparison, 
            session_id=session_id
        )
        
        # Verify optimization stage was tracked
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        assert WorkflowStage.OPTIMIZATION in workflow_metrics.stages_completed
        assert workflow_metrics.match_score is not None
        assert workflow_metrics.match_score == match_score.overall_score
        
        # Step 4: Export (should track export stage and download)
        optimized_profile = OptimizedProfile(
            session_id=session_id,
            optimized_profile=sample_profile_data,
            match_score_before=match_score,
            match_score_after=match_score,
            applied_recommendations=[],
            improvement_summary="Test optimization",
            optimization_timestamp=datetime.now().isoformat(),
            overall_improvement=5.0,
            recommendations_applied_count=0
        )
        
        # Mock PDF generation to avoid ReportLab dependencies in tests
        with patch.object(export_service, 'generate_pdf') as mock_generate_pdf:
            mock_generate_pdf.return_value = b"fake pdf content"
            
            pdf_content = await export_service.generate_pdf(
                optimized_profile, 
                session_id=session_id
            )
        
        # Verify export stage and download were tracked
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        assert WorkflowStage.EXPORT in workflow_metrics.stages_completed
        assert workflow_metrics.downloaded is True
        
        # Step 5: Complete workflow
        await analytics_service.complete_workflow(session_id, success=True)
        
        # Verify final workflow state
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        assert workflow_metrics.success is True
        assert workflow_metrics.end_time is not None
        assert workflow_metrics.total_duration_ms is not None
        assert workflow_metrics.total_duration_ms > 0
    
    @pytest.mark.asyncio
    async def test_error_tracking_integration(self, sample_profile_data):
        """Test error tracking integration across services."""
        session_id = "error-integration-test"
        
        # Start workflow
        profile_service = ProfileService()
        await profile_service.create_profile(sample_profile_data, session_id)
        
        # Simulate error in optimization service
        optimization_service = OptimizationService()
        
        # Mock an error in the optimization process
        with patch.object(optimization_service, 'compare_profile_to_ideal') as mock_compare:
            mock_compare.side_effect = Exception("Gemini API timeout")
            
            with pytest.raises(Exception):
                await optimization_service.compare_profile_to_ideal(
                    sample_profile_data,
                    None,  # This will cause an error
                    session_id=session_id
                )
        
        # Verify error was tracked
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        assert workflow_metrics.error_count > 0
        
        # Verify error event was recorded
        error_events = [
            e for e in analytics_service._events 
            if e.session_id == session_id and e.event_type.value == "error"
        ]
        assert len(error_events) > 0
    
    @pytest.mark.asyncio
    async def test_performance_tracking_requirements(self, sample_profile_data, sample_ideal_candidate):
        """Test that performance tracking meets requirement 8.1 (under 5 minutes)."""
        session_id = "performance-test-session"
        
        # Record start time
        start_time = datetime.utcnow()
        
        # Run complete workflow
        profile_service = ProfileService()
        optimization_service = OptimizationService()
        
        # Profile creation
        await profile_service.create_profile(sample_profile_data, session_id)
        
        # Simulate job description processing
        await analytics_service.start_stage(session_id, WorkflowStage.JD_INPUT)
        await analytics_service.complete_stage(session_id, WorkflowStage.JD_INPUT, success=True)
        
        await analytics_service.start_stage(session_id, WorkflowStage.JD_ANALYSIS)
        await analytics_service.complete_stage(session_id, WorkflowStage.JD_ANALYSIS, success=True)
        
        # Optimization
        comparison = await optimization_service.compare_profile_to_ideal(
            sample_profile_data,
            sample_ideal_candidate,
            session_id=session_id
        )
        
        match_score = await optimization_service.calculate_match_score(
            comparison,
            session_id=session_id
        )
        
        # Export simulation
        await analytics_service.start_stage(session_id, WorkflowStage.EXPORT)
        await analytics_service.record_download(session_id, "pdf")
        await analytics_service.complete_stage(session_id, WorkflowStage.EXPORT, success=True)
        
        # Complete workflow
        await analytics_service.complete_workflow(session_id, success=True)
        
        # Verify timing
        end_time = datetime.utcnow()
        actual_duration = (end_time - start_time).total_seconds() * 1000
        
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        tracked_duration = workflow_metrics.total_duration_ms
        
        # Verify tracked duration is reasonable (within 1 second of actual)
        assert abs(tracked_duration - actual_duration) < 1000
        
        # For this test, duration should be well under 5 minutes (300,000 ms)
        assert tracked_duration < 300000
    
    @pytest.mark.asyncio
    async def test_success_rate_tracking_integration(self):
        """Test success rate tracking meets requirement 8.2."""
        # Create multiple workflows with different outcomes
        sessions = []
        
        for i in range(5):
            session_id = f"success-rate-test-{i}"
            sessions.append(session_id)
            
            # Start workflow
            await analytics_service.start_workflow(session_id)
            
            # Simulate different success patterns
            if i < 3:  # First 3 sessions download
                await analytics_service.record_download(session_id, "pdf")
            
            if i < 2:  # First 2 sessions share
                await analytics_service.record_share(session_id, "link")
            
            # All sessions complete successfully
            await analytics_service.complete_workflow(session_id, success=True)
        
        # Calculate KPI metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify success rates
        assert kpi_metrics.download_success_rate == 60.0  # 3/5 * 100
        assert kpi_metrics.share_success_rate == 40.0     # 2/5 * 100
        assert kpi_metrics.completion_rate == 100.0       # 5/5 * 100
    
    @pytest.mark.asyncio
    async def test_match_score_distribution_integration(self, sample_profile_data, sample_ideal_candidate):
        """Test match score distribution tracking meets requirement 8.3."""
        # Create workflows with different match scores
        test_scores = [45.0, 65.0, 75.0, 85.0, 95.0]
        
        optimization_service = OptimizationService()
        
        for i, target_score in enumerate(test_scores):
            session_id = f"match-score-test-{i}"
            
            await analytics_service.start_workflow(session_id)
            
            # Mock match score calculation to return specific scores
            with patch.object(optimization_service, 'calculate_match_score') as mock_calc_score:
                mock_match_score = MatchScore(
                    overall_score=target_score,
                    skills_score=target_score,
                    education_score=target_score,
                    experience_score=target_score,
                    projects_score=target_score,
                    breakdown={},
                    points_earned=target_score,
                    weights={}
                )
                mock_calc_score.return_value = mock_match_score
                
                # Calculate match score (will record in analytics)
                await optimization_service.calculate_match_score(
                    None,  # comparison not needed for mocked test
                    session_id=session_id
                )
            
            await analytics_service.complete_workflow(session_id, success=True)
        
        # Calculate KPI metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify match score metrics
        assert kpi_metrics.avg_match_score == 73.0  # Average of test scores
        assert kpi_metrics.high_match_percentage == 40.0  # 2 out of 5 scores >= 80%
        
        # Verify distribution is populated
        assert len(kpi_metrics.match_score_distribution) > 0
    
    @pytest.mark.asyncio
    async def test_conversion_funnel_integration(self):
        """Test conversion funnel analytics meets requirement 8.4."""
        # Create workflows that drop off at different stages
        
        # Session 1: Complete all stages
        session1 = "funnel-complete"
        await analytics_service.start_workflow(session1)
        
        stages = [
            WorkflowStage.PROFILE_INPUT,
            WorkflowStage.JD_INPUT,
            WorkflowStage.JD_ANALYSIS,
            WorkflowStage.OPTIMIZATION,
            WorkflowStage.EXPORT
        ]
        
        for stage in stages:
            await analytics_service.start_stage(session1, stage)
            await analytics_service.complete_stage(session1, stage, success=True)
        
        await analytics_service.complete_workflow(session1, success=True)
        
        # Session 2: Drop off after JD input
        session2 = "funnel-dropout-jd"
        await analytics_service.start_workflow(session2)
        await analytics_service.start_stage(session2, WorkflowStage.PROFILE_INPUT)
        await analytics_service.complete_stage(session2, WorkflowStage.PROFILE_INPUT, success=True)
        await analytics_service.start_stage(session2, WorkflowStage.JD_INPUT)
        await analytics_service.complete_stage(session2, WorkflowStage.JD_INPUT, success=True)
        await analytics_service.complete_workflow(session2, success=False)
        
        # Session 3: Drop off after profile input
        session3 = "funnel-dropout-profile"
        await analytics_service.start_workflow(session3)
        await analytics_service.start_stage(session3, WorkflowStage.PROFILE_INPUT)
        await analytics_service.complete_stage(session3, WorkflowStage.PROFILE_INPUT, success=True)
        await analytics_service.complete_workflow(session3, success=False)
        
        # Calculate KPI metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify conversion rates are calculated
        conversion_rates = kpi_metrics.conversion_rates
        assert "overall_completion" in conversion_rates
        
        # Should show funnel drop-off
        assert conversion_rates["overall_completion"] < 100.0  # Not all sessions completed
    
    @pytest.mark.asyncio
    async def test_privacy_compliance_integration(self, sample_profile_data):
        """Test privacy compliance across integrated workflow."""
        session_id = "privacy-test-session"
        
        # Run workflow with personal data
        profile_service = ProfileService()
        await profile_service.create_profile(sample_profile_data, session_id)
        
        # Record some analytics events
        await analytics_service.record_match_score(session_id, 80.0)
        await analytics_service.record_download(session_id, "pdf")
        await analytics_service.complete_workflow(session_id, success=True)
        
        # Get privacy-compliant data
        privacy_data = analytics_service.get_privacy_compliant_data()
        
        # Verify no personal information is leaked
        personal_info = [
            sample_profile_data.name,
            sample_profile_data.email,
            sample_profile_data.phone,
            session_id
        ]
        
        privacy_data_str = str(privacy_data)
        for info in personal_info:
            assert info not in privacy_data_str
        
        # Verify only aggregated data is present
        assert isinstance(privacy_data["total_sessions"], int)
        assert isinstance(privacy_data["total_events"], int)
        assert isinstance(privacy_data["stage_completions"], dict)
    
    @pytest.mark.asyncio
    async def test_concurrent_workflow_analytics(self, sample_profile_data):
        """Test analytics tracking with concurrent workflows."""
        # Start multiple concurrent workflows
        session_ids = [f"concurrent-{i}" for i in range(5)]
        
        profile_service = ProfileService()
        
        # Start all workflows concurrently
        tasks = []
        for session_id in session_ids:
            task = profile_service.create_profile(sample_profile_data, session_id)
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        
        # Verify all workflows were tracked
        for session_id in session_ids:
            workflow_metrics = await analytics_service.get_session_metrics(session_id)
            assert workflow_metrics is not None
            assert workflow_metrics.session_id == session_id
        
        # Complete all workflows concurrently
        completion_tasks = []
        for session_id in session_ids:
            task = analytics_service.complete_workflow(session_id, success=True)
            completion_tasks.append(task)
        
        await asyncio.gather(*completion_tasks)
        
        # Verify all workflows completed successfully
        for session_id in session_ids:
            workflow_metrics = await analytics_service.get_session_metrics(session_id)
            assert workflow_metrics.success is True
    
    @pytest.mark.asyncio
    async def test_analytics_memory_management_integration(self):
        """Test analytics memory management with many workflows."""
        # Create many workflows to test memory limits
        session_count = 100
        
        for i in range(session_count):
            session_id = f"memory-test-{i}"
            await analytics_service.start_workflow(session_id)
            await analytics_service.record_match_score(session_id, 75.0 + (i % 25))
            await analytics_service.complete_workflow(session_id, success=True)
        
        # Verify events are limited to prevent memory issues
        assert len(analytics_service._events) <= analytics_service._max_events
        
        # Test cleanup functionality
        initial_session_count = len(analytics_service._active_workflows)
        await analytics_service.cleanup_old_sessions(hours=0)  # Clean all
        
        # Verify cleanup worked
        final_session_count = len(analytics_service._active_workflows)
        assert final_session_count < initial_session_count


if __name__ == "__main__":
    pytest.main([__file__])