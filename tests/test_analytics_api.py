"""
Tests for analytics API routes and endpoints.
"""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from resume_optimizer.api.main import get_app
from resume_optimizer.services.analytics import WorkflowStage
from resume_optimizer.models.analytics import KPIMetrics


class TestAnalyticsAPI:
    """Test suite for analytics API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        app = get_app()
        return TestClient(app)
    
    @pytest.fixture
    def sample_kpi_metrics(self):
        """Sample KPI metrics for testing."""
        return KPIMetrics(
            avg_completion_time_ms=240000.0,
            completion_time_percentiles={"p50": 200000, "p90": 350000, "p95": 400000},
            under_5min_percentage=85.0,
            download_success_rate=78.5,
            share_success_rate=42.3,
            avg_match_score=82.7,
            match_score_distribution={"80-89%": 15, "90-99%": 8, "70-79%": 12},
            high_match_percentage=65.2,
            conversion_rates={
                "profile_to_jd": 95.0,
                "jd_to_analysis": 88.0,
                "analysis_to_optimization": 92.0,
                "optimization_to_export": 75.0,
                "overall_completion": 68.0
            },
            error_rate=3.2,
            completion_rate=87.5
        )
    
    def test_get_kpi_metrics_success(self, client, sample_kpi_metrics):
        """Test successful KPI metrics retrieval."""
        with patch('resume_optimizer.services.analytics.analytics_service.get_kpi_metrics') as mock_get_kpis:
            mock_get_kpis.return_value = sample_kpi_metrics
            
            response = client.get("/api/v1/analytics/kpis?days=7")
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify all required KPI fields are present
            assert "avg_completion_time_ms" in data
            assert "under_5min_percentage" in data
            assert "download_success_rate" in data
            assert "share_success_rate" in data
            assert "avg_match_score" in data
            assert "high_match_percentage" in data
            assert "conversion_rates" in data
            assert "error_rate" in data
            assert "completion_rate" in data
            
            # Verify specific values
            assert data["avg_completion_time_ms"] == 240000.0
            assert data["under_5min_percentage"] == 85.0
            assert data["download_success_rate"] == 78.5
            assert data["avg_match_score"] == 82.7
    
    def test_get_kpi_metrics_with_custom_days(self, client, sample_kpi_metrics):
        """Test KPI metrics with custom time period."""
        with patch('resume_optimizer.services.analytics.analytics_service.get_kpi_metrics') as mock_get_kpis:
            mock_get_kpis.return_value = sample_kpi_metrics
            
            response = client.get("/api/v1/analytics/kpis?days=30")
            
            assert response.status_code == 200
            mock_get_kpis.assert_called_once_with(days=30)
    
    def test_get_kpi_metrics_invalid_days(self, client):
        """Test KPI metrics with invalid days parameter."""
        # Test days too small
        response = client.get("/api/v1/analytics/kpis?days=0")
        assert response.status_code == 422
        
        # Test days too large
        response = client.get("/api/v1/analytics/kpis?days=100")
        assert response.status_code == 422
    
    def test_get_kpi_metrics_error_handling(self, client):
        """Test KPI metrics error handling."""
        with patch('resume_optimizer.services.analytics.analytics_service.get_kpi_metrics') as mock_get_kpis:
            mock_get_kpis.side_effect = Exception("Database connection failed")
            
            response = client.get("/api/v1/analytics/kpis?days=7")
            
            assert response.status_code == 500
            data = response.json()
            assert "Failed to get KPI metrics" in data["detail"]
    
    def test_get_analytics_report_success(self, client, sample_kpi_metrics):
        """Test successful analytics report generation."""
        with patch('resume_optimizer.services.analytics.analytics_service.get_kpi_metrics') as mock_get_kpis:
            mock_get_kpis.return_value = sample_kpi_metrics
            
            response = client.get("/api/v1/analytics/report?days=7")
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify report structure
            assert "report_date" in data
            assert "period_days" in data
            assert "total_sessions" in data
            assert "successful_sessions" in data
            assert "success_rate" in data
            assert "kpi_metrics" in data
            assert "insights" in data
            
            # Verify insights are generated
            assert isinstance(data["insights"], list)
    
    def test_get_session_metrics_success(self, client):
        """Test successful session metrics retrieval."""
        from resume_optimizer.models.analytics import WorkflowMetrics
        
        sample_workflow = WorkflowMetrics(
            session_id="test-session-123",
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow(),
            total_duration_ms=180000,
            stages_completed=[WorkflowStage.PROFILE_INPUT, WorkflowStage.EXPORT],
            match_score=85.5,
            downloaded=True,
            shared=False,
            error_count=0,
            success=True
        )
        
        with patch('resume_optimizer.services.analytics.analytics_service.get_session_metrics') as mock_get_session:
            mock_get_session.return_value = sample_workflow
            
            response = client.get("/api/v1/analytics/session/test-session-123")
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["session_id"] == "test-session-123"
            assert data["duration_ms"] == 180000
            assert data["final_match_score"] == 85.5
            assert data["downloaded"] is True
            assert data["shared"] is False
            assert data["success"] is True
    
    def test_get_session_metrics_not_found(self, client):
        """Test session metrics for non-existent session."""
        with patch('resume_optimizer.services.analytics.analytics_service.get_session_metrics') as mock_get_session:
            mock_get_session.return_value = None
            
            response = client.get("/api/v1/analytics/session/non-existent-session")
            
            assert response.status_code == 200
            assert response.json() is None
    
    def test_get_privacy_compliant_metrics(self, client):
        """Test privacy-compliant metrics endpoint."""
        sample_privacy_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_sessions": 150,
            "total_events": 1250,
            "stage_completions": {
                "profile_input": 150,
                "job_description_input": 142,
                "optimization": 135,
                "export": 128
            }
        }
        
        with patch('resume_optimizer.services.analytics.analytics_service.get_privacy_compliant_data') as mock_get_privacy:
            mock_get_privacy.return_value = sample_privacy_data
            
            response = client.get("/api/v1/analytics/privacy-compliant")
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["total_sessions"] == 150
            assert data["total_events"] == 1250
            assert "stage_completions" in data
            assert "timestamp" in data
            
            # Verify no sensitive data is included
            assert "session_id" not in str(data)
            assert "user_id" not in str(data)
    
    def test_cleanup_old_sessions(self, client):
        """Test session cleanup endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.cleanup_old_sessions') as mock_cleanup:
            mock_cleanup.return_value = None
            
            response = client.post("/api/v1/analytics/cleanup?hours=48")
            
            assert response.status_code == 200
            data = response.json()
            assert "Cleaned up sessions older than 48 hours" in data["message"]
            mock_cleanup.assert_called_once_with(hours=48)
    
    def test_track_workflow_start(self, client):
        """Test workflow start tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.start_workflow') as mock_start:
            mock_start.return_value = None
            
            response = client.post("/api/v1/analytics/track/workflow/start?session_id=test-session")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "started"
            mock_start.assert_called_once_with("test-session")
    
    def test_track_workflow_complete(self, client):
        """Test workflow completion tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.complete_workflow') as mock_complete:
            mock_complete.return_value = None
            
            response = client.post("/api/v1/analytics/track/workflow/complete?session_id=test-session&success=true")
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "completed"
            mock_complete.assert_called_once_with("test-session", True)
    
    def test_track_stage_start(self, client):
        """Test stage start tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.start_stage') as mock_start_stage:
            mock_start_stage.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/stage/start?session_id=test-session&stage=profile_input"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "started"
            mock_start_stage.assert_called_once_with("test-session", WorkflowStage.PROFILE_INPUT)
    
    def test_track_stage_complete(self, client):
        """Test stage completion tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.complete_stage') as mock_complete_stage:
            mock_complete_stage.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/stage/complete"
                "?session_id=test-session&stage=optimization&success=true"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "completed"
            mock_complete_stage.assert_called_once_with("test-session", WorkflowStage.OPTIMIZATION, True, None)
    
    def test_track_match_score(self, client):
        """Test match score tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.record_match_score') as mock_record_score:
            mock_record_score.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/match-score?session_id=test-session&match_score=87.5"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "recorded"
            mock_record_score.assert_called_once_with("test-session", 87.5)
    
    def test_track_download(self, client):
        """Test download tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.record_download') as mock_record_download:
            mock_record_download.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/download?session_id=test-session&format_type=pdf"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "recorded"
            mock_record_download.assert_called_once_with("test-session", "pdf")
    
    def test_track_share(self, client):
        """Test share tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.record_share') as mock_record_share:
            mock_record_share.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/share?session_id=test-session&share_method=email"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "recorded"
            mock_record_share.assert_called_once_with("test-session", "email")
    
    def test_track_error(self, client):
        """Test error tracking endpoint."""
        with patch('resume_optimizer.services.analytics.analytics_service.record_error') as mock_record_error:
            mock_record_error.return_value = None
            
            response = client.post(
                "/api/v1/analytics/track/error"
                "?session_id=test-session&error_type=api_error&error_message=Timeout&stage=job_description_analysis"
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "recorded"
            mock_record_error.assert_called_once_with(
                "test-session", 
                "api_error", 
                "Timeout", 
                WorkflowStage.JD_ANALYSIS
            )
    
    def test_analytics_endpoints_error_handling(self, client):
        """Test error handling across analytics endpoints."""
        # Test KPI metrics error
        with patch('resume_optimizer.services.analytics.analytics_service.get_kpi_metrics') as mock_kpis:
            mock_kpis.side_effect = Exception("Service unavailable")
            
            response = client.get("/api/v1/analytics/kpis")
            assert response.status_code == 500
        
        # Test session metrics error
        with patch('resume_optimizer.services.analytics.analytics_service.get_session_metrics') as mock_session:
            mock_session.side_effect = Exception("Database error")
            
            response = client.get("/api/v1/analytics/session/test-session")
            assert response.status_code == 500
        
        # Test cleanup error
        with patch('resume_optimizer.services.analytics.analytics_service.cleanup_old_sessions') as mock_cleanup:
            mock_cleanup.side_effect = Exception("Cleanup failed")
            
            response = client.post("/api/v1/analytics/cleanup")
            assert response.status_code == 500
    
    def test_analytics_data_validation(self, client):
        """Test data validation in analytics endpoints."""
        # Test invalid stage parameter
        response = client.post(
            "/api/v1/analytics/track/stage/start?session_id=test&stage=invalid_stage"
        )
        assert response.status_code == 422
        
        # Test invalid match score
        response = client.post(
            "/api/v1/analytics/track/match-score?session_id=test&match_score=150"
        )
        # Should still work as we don't validate score range in the endpoint
        # But the service might validate it
        
        # Test missing required parameters
        response = client.post("/api/v1/analytics/track/workflow/start")
        assert response.status_code == 422  # Missing session_id


if __name__ == "__main__":
    pytest.main([__file__])