"""
Tests for analytics and KPI tracking service.

Tests cover all requirements:
- 8.1: Time tracking for complete workflow processes
- 8.2: Success rate monitoring for resume downloads and shares
- 8.3: Match score distribution tracking
- 8.4: Conversion funnel analytics from input to export
- 8.5: User satisfaction with speed and ease
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

from resume_optimizer.services.analytics import (
    AnalyticsService, 
    WorkflowStage, 
    EventType,
    AnalyticsEvent,
    WorkflowMetrics,
    KPIMetrics
)


class TestAnalyticsService:
    """Test suite for AnalyticsService."""
    
    @pytest.fixture
    def analytics_service(self):
        """Create analytics service for testing."""
        return AnalyticsService()
    
    @pytest.fixture
    def sample_session_id(self):
        """Sample session ID for testing."""
        return "test-session-123"
    
    @pytest.mark.asyncio
    async def test_workflow_tracking_lifecycle(self, analytics_service, sample_session_id):
        """Test complete workflow tracking lifecycle."""
        # Start workflow
        await analytics_service.start_workflow(sample_session_id)
        
        # Verify workflow was created
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow is not None
        assert workflow.session_id == sample_session_id
        assert workflow.start_time is not None
        assert workflow.end_time is None
        assert not workflow.success
        
        # Complete workflow
        await analytics_service.complete_workflow(sample_session_id, success=True)
        
        # Verify workflow completion
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow.end_time is not None
        assert workflow.success
        assert workflow.total_duration_ms is not None
        assert workflow.total_duration_ms > 0
    
    @pytest.mark.asyncio
    async def test_stage_tracking(self, analytics_service, sample_session_id):
        """Test individual stage tracking."""
        await analytics_service.start_workflow(sample_session_id)
        
        # Test each workflow stage
        stages = [
            WorkflowStage.PROFILE_INPUT,
            WorkflowStage.JD_INPUT,
            WorkflowStage.JD_ANALYSIS,
            WorkflowStage.OPTIMIZATION,
            WorkflowStage.EXPORT
        ]
        
        for stage in stages:
            # Start stage
            await analytics_service.start_stage(sample_session_id, stage)
            
            # Simulate some processing time
            await asyncio.sleep(0.01)
            
            # Complete stage
            await analytics_service.complete_stage(sample_session_id, stage, success=True)
        
        # Verify all stages were completed
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert len(workflow.stages_completed) == len(stages)
        for stage in stages:
            assert stage in workflow.stages_completed
    
    @pytest.mark.asyncio
    async def test_match_score_tracking(self, analytics_service, sample_session_id):
        """Test match score recording and tracking."""
        await analytics_service.start_workflow(sample_session_id)
        
        # Record match score
        test_score = 85.5
        await analytics_service.record_match_score(sample_session_id, test_score)
        
        # Verify match score was recorded
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow.match_score == test_score
        
        # Verify event was recorded
        match_events = [
            e for e in analytics_service._events 
            if e.event_type == EventType.MATCH_SCORE and e.session_id == sample_session_id
        ]
        assert len(match_events) == 1
        assert match_events[0].data["match_score"] == test_score
    
    @pytest.mark.asyncio
    async def test_download_tracking(self, analytics_service, sample_session_id):
        """Test download event tracking."""
        await analytics_service.start_workflow(sample_session_id)
        
        # Record download
        await analytics_service.record_download(sample_session_id, "pdf")
        
        # Verify download was recorded
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow.downloaded
        
        # Verify event was recorded
        download_events = [
            e for e in analytics_service._events 
            if e.event_type == EventType.DOWNLOAD and e.session_id == sample_session_id
        ]
        assert len(download_events) == 1
        assert download_events[0].data["format"] == "pdf"
    
    @pytest.mark.asyncio
    async def test_share_tracking(self, analytics_service, sample_session_id):
        """Test share event tracking."""
        await analytics_service.start_workflow(sample_session_id)
        
        # Record share
        await analytics_service.record_share(sample_session_id, "email")
        
        # Verify share was recorded
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow.shared
        
        # Verify event was recorded
        share_events = [
            e for e in analytics_service._events 
            if e.event_type == EventType.SHARE and e.session_id == sample_session_id
        ]
        assert len(share_events) == 1
        assert share_events[0].data["method"] == "email"
    
    @pytest.mark.asyncio
    async def test_error_tracking(self, analytics_service, sample_session_id):
        """Test error event tracking."""
        await analytics_service.start_workflow(sample_session_id)
        
        # Record error
        error_type = "api_error"
        error_message = "Gemini API timeout"
        stage = WorkflowStage.JD_ANALYSIS
        
        await analytics_service.record_error(sample_session_id, error_type, error_message, stage)
        
        # Verify error was recorded
        workflow = await analytics_service.get_session_metrics(sample_session_id)
        assert workflow.error_count == 1
        
        # Verify event was recorded
        error_events = [
            e for e in analytics_service._events 
            if e.event_type == EventType.ERROR and e.session_id == sample_session_id
        ]
        assert len(error_events) == 1
        assert error_events[0].data["error_type"] == error_type
        assert error_events[0].data["error_message"] == error_message
        assert error_events[0].stage == stage
    
    @pytest.mark.asyncio
    async def test_kpi_metrics_calculation(self, analytics_service):
        """Test KPI metrics calculation."""
        # Create multiple test workflows with different outcomes
        test_sessions = []
        
        # Successful workflow under 5 minutes
        session1 = "session-1"
        await analytics_service.start_workflow(session1)
        await analytics_service.record_match_score(session1, 90.0)
        await analytics_service.record_download(session1, "pdf")
        await analytics_service.complete_workflow(session1, success=True)
        
        # Simulate completion time under 5 minutes
        workflow1 = analytics_service._active_workflows[session1]
        workflow1.total_duration_ms = 240000  # 4 minutes
        test_sessions.append(session1)
        
        # Successful workflow over 5 minutes
        session2 = "session-2"
        await analytics_service.start_workflow(session2)
        await analytics_service.record_match_score(session2, 75.0)
        await analytics_service.record_download(session2, "pdf")
        await analytics_service.record_share(session2, "link")
        await analytics_service.complete_workflow(session2, success=True)
        
        # Simulate completion time over 5 minutes
        workflow2 = analytics_service._active_workflows[session2]
        workflow2.total_duration_ms = 360000  # 6 minutes
        test_sessions.append(session2)
        
        # Failed workflow
        session3 = "session-3"
        await analytics_service.start_workflow(session3)
        await analytics_service.record_error(session3, "api_error", "Failed", WorkflowStage.JD_ANALYSIS)
        await analytics_service.complete_workflow(session3, success=False)
        
        workflow3 = analytics_service._active_workflows[session3]
        workflow3.total_duration_ms = 120000  # 2 minutes
        test_sessions.append(session3)
        
        # Calculate KPI metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify time tracking metrics (Requirement 8.1)
        assert kpi_metrics.avg_completion_time_ms > 0
        assert abs(kpi_metrics.under_5min_percentage - 66.67) < 0.1  # 2 out of 3 workflows (allow small float precision)
        
        # Verify success rate metrics (Requirement 8.2)
        assert abs(kpi_metrics.download_success_rate - 66.67) < 0.1  # 2 out of 3 downloaded
        assert abs(kpi_metrics.share_success_rate - 33.33) < 0.1   # 1 out of 3 shared
        
        # Verify match score metrics (Requirement 8.3)
        assert kpi_metrics.avg_match_score == 82.5  # (90 + 75) / 2
        assert kpi_metrics.high_match_percentage == 50.0  # 1 out of 2 scores >= 80%
        
        # Verify conversion funnel metrics (Requirement 8.4)
        assert "overall_completion" in kpi_metrics.conversion_rates
        
        # Verify user satisfaction metrics (Requirement 8.5)
        assert kpi_metrics.error_rate > 0  # Should have recorded errors
        assert abs(kpi_metrics.completion_rate - 66.67) < 0.1  # 2 out of 3 successful
    
    @pytest.mark.asyncio
    async def test_time_tracking_requirements(self, analytics_service):
        """Test time tracking meets requirement 8.1."""
        session_id = "time-test-session"
        
        # Start workflow and track timing
        start_time = datetime.utcnow()
        await analytics_service.start_workflow(session_id)
        
        # Simulate workflow stages with timing
        stages = [WorkflowStage.PROFILE_INPUT, WorkflowStage.JD_INPUT, WorkflowStage.OPTIMIZATION]
        
        for stage in stages:
            await analytics_service.start_stage(session_id, stage)
            await asyncio.sleep(0.01)  # Simulate processing time
            await analytics_service.complete_stage(session_id, stage, success=True)
        
        await analytics_service.complete_workflow(session_id, success=True)
        end_time = datetime.utcnow()
        
        # Verify timing data
        workflow = await analytics_service.get_session_metrics(session_id)
        assert workflow.total_duration_ms is not None
        assert workflow.total_duration_ms > 0
        
        # Verify timing is reasonable (should be close to actual elapsed time)
        actual_duration_ms = (end_time - start_time).total_seconds() * 1000
        assert abs(workflow.total_duration_ms - actual_duration_ms) < 1000  # Within 1 second tolerance
    
    @pytest.mark.asyncio
    async def test_success_rate_monitoring(self, analytics_service):
        """Test success rate monitoring meets requirement 8.2."""
        # Create workflows with different success patterns
        sessions = []
        
        # 3 successful downloads, 2 successful shares
        for i in range(5):
            session_id = f"success-test-{i}"
            await analytics_service.start_workflow(session_id)
            
            if i < 3:  # First 3 download
                await analytics_service.record_download(session_id, "pdf")
            
            if i < 2:  # First 2 share
                await analytics_service.record_share(session_id, "link")
            
            await analytics_service.complete_workflow(session_id, success=True)
            sessions.append(session_id)
        
        # Calculate metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify success rates
        assert kpi_metrics.download_success_rate == 60.0  # 3/5 * 100
        assert kpi_metrics.share_success_rate == 40.0     # 2/5 * 100
    
    @pytest.mark.asyncio
    async def test_match_score_distribution(self, analytics_service):
        """Test match score distribution tracking meets requirement 8.3."""
        # Create workflows with different match scores
        test_scores = [45.0, 65.0, 75.0, 85.0, 95.0]
        
        for i, score in enumerate(test_scores):
            session_id = f"score-test-{i}"
            await analytics_service.start_workflow(session_id)
            await analytics_service.record_match_score(session_id, score)
            await analytics_service.complete_workflow(session_id, success=True)
        
        # Calculate metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify match score metrics
        assert kpi_metrics.avg_match_score == 73.0  # Average of test scores
        assert kpi_metrics.high_match_percentage == 40.0  # 2 out of 5 scores >= 80%
        
        # Verify distribution buckets are populated
        assert len(kpi_metrics.match_score_distribution) > 0
    
    @pytest.mark.asyncio
    async def test_conversion_funnel_analytics(self, analytics_service):
        """Test conversion funnel analytics meets requirement 8.4."""
        # Create workflows that drop off at different stages
        sessions = []
        
        # Session 1: Complete all stages
        session1 = "funnel-complete"
        await analytics_service.start_workflow(session1)
        await analytics_service.start_stage(session1, WorkflowStage.PROFILE_INPUT)
        await analytics_service.complete_stage(session1, WorkflowStage.PROFILE_INPUT, success=True)
        await analytics_service.start_stage(session1, WorkflowStage.JD_INPUT)
        await analytics_service.complete_stage(session1, WorkflowStage.JD_INPUT, success=True)
        await analytics_service.start_stage(session1, WorkflowStage.OPTIMIZATION)
        await analytics_service.complete_stage(session1, WorkflowStage.OPTIMIZATION, success=True)
        await analytics_service.start_stage(session1, WorkflowStage.EXPORT)
        await analytics_service.complete_stage(session1, WorkflowStage.EXPORT, success=True)
        await analytics_service.complete_workflow(session1, success=True)
        
        # Session 2: Drop off after profile input
        session2 = "funnel-dropout-early"
        await analytics_service.start_workflow(session2)
        await analytics_service.start_stage(session2, WorkflowStage.PROFILE_INPUT)
        await analytics_service.complete_stage(session2, WorkflowStage.PROFILE_INPUT, success=True)
        await analytics_service.complete_workflow(session2, success=False)
        
        # Calculate metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=1)
        
        # Verify conversion rates are calculated
        assert "overall_completion" in kpi_metrics.conversion_rates
        conversion_rates = kpi_metrics.conversion_rates
        
        # Should have some conversion data
        assert conversion_rates["overall_completion"] >= 0
    
    @pytest.mark.asyncio
    async def test_privacy_compliance(self, analytics_service):
        """Test privacy-compliant data collection."""
        # Create some test data
        session_id = "privacy-test-session"
        await analytics_service.start_workflow(session_id)
        await analytics_service.record_match_score(session_id, 80.0)
        await analytics_service.complete_workflow(session_id, success=True)
        
        # Get privacy-compliant data
        privacy_data = analytics_service.get_privacy_compliant_data()
        
        # Verify no personally identifiable information
        assert "session_id" not in str(privacy_data)
        assert session_id not in str(privacy_data)
        
        # Verify only aggregated data is included
        required_fields = ["total_sessions", "total_events", "stage_completions", "timestamp"]
        for field in required_fields:
            assert field in privacy_data
        
        # Verify data types are appropriate
        assert isinstance(privacy_data["total_sessions"], int)
        assert isinstance(privacy_data["total_events"], int)
        assert isinstance(privacy_data["stage_completions"], dict)
    
    @pytest.mark.asyncio
    async def test_memory_management(self, analytics_service):
        """Test memory management and cleanup."""
        # Create many events to test memory limits
        for i in range(analytics_service._max_events + 100):
            session_id = f"memory-test-{i}"
            await analytics_service.start_workflow(session_id)
        
        # Verify events are limited to max_events
        assert len(analytics_service._events) <= analytics_service._max_events
        
        # Test session cleanup
        old_session_count = len(analytics_service._active_workflows)
        await analytics_service.cleanup_old_sessions(hours=0)  # Clean up all sessions
        
        # Verify sessions were cleaned up
        assert len(analytics_service._active_workflows) < old_session_count
    
    @pytest.mark.asyncio
    async def test_error_handling_in_analytics(self, analytics_service):
        """Test error handling within analytics service."""
        session_id = "error-handling-test"
        
        # Test handling of invalid session operations
        # Should not raise exceptions for missing sessions
        result = await analytics_service.get_session_metrics("non-existent-session")
        assert result is None
        
        # Test stage completion without start should not crash
        await analytics_service.complete_stage(session_id, WorkflowStage.PROFILE_INPUT, success=True)
        
        # Verify service remains functional
        await analytics_service.start_workflow(session_id)
        workflow = await analytics_service.get_session_metrics(session_id)
        assert workflow is not None
    
    @pytest.mark.asyncio
    async def test_concurrent_session_handling(self, analytics_service):
        """Test handling of concurrent sessions."""
        # Create multiple concurrent sessions
        session_ids = [f"concurrent-{i}" for i in range(10)]
        
        # Start all sessions concurrently
        tasks = [analytics_service.start_workflow(sid) for sid in session_ids]
        await asyncio.gather(*tasks)
        
        # Verify all sessions were created
        for session_id in session_ids:
            workflow = await analytics_service.get_session_metrics(session_id)
            assert workflow is not None
            assert workflow.session_id == session_id
        
        # Complete all sessions concurrently
        tasks = [analytics_service.complete_workflow(sid, success=True) for sid in session_ids]
        await asyncio.gather(*tasks)
        
        # Verify all sessions were completed
        for session_id in session_ids:
            workflow = await analytics_service.get_session_metrics(session_id)
            assert workflow.success
    
    def test_analytics_models_validation(self):
        """Test analytics model validation."""
        from resume_optimizer.models.analytics import (
            AnalyticsEvent, WorkflowMetrics, KPIMetrics
        )
        
        # Test AnalyticsEvent validation
        event = AnalyticsEvent(
            session_id="test-session",
            event_type=EventType.WORKFLOW_START,
            timestamp=datetime.utcnow()
        )
        assert event.session_id == "test-session"
        assert event.event_type.value == EventType.WORKFLOW_START.value
        
        # Test WorkflowMetrics validation
        metrics = WorkflowMetrics(
            session_id="test-session",
            start_time=datetime.utcnow()
        )
        assert metrics.session_id == "test-session"
        assert not metrics.success  # Default value
        
        # Test KPIMetrics validation
        kpi = KPIMetrics(
            avg_completion_time_ms=300000.0,
            completion_time_percentiles={"p50": 250000, "p90": 400000},
            under_5min_percentage=80.0,
            download_success_rate=75.0,
            share_success_rate=45.0,
            avg_match_score=82.5,
            match_score_distribution={"80-89%": 5, "90-99%": 3},
            high_match_percentage=60.0,
            conversion_rates={"overall_completion": 85.0},
            error_rate=2.5,
            completion_rate=90.0
        )
        assert kpi.avg_completion_time_ms == 300000.0
        assert kpi.under_5min_percentage == 80.0


if __name__ == "__main__":
    pytest.main([__file__])