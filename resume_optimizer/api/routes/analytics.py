"""
Analytics API routes for KPI tracking and monitoring.
"""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import JSONResponse

from resume_optimizer.services.analytics import analytics_service, WorkflowStage
from resume_optimizer.models.analytics import (
    KPIMetrics, 
    AnalyticsReport, 
    PrivacyCompliantMetrics,
    SessionSummary
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/kpis", response_model=KPIMetrics)
async def get_kpi_metrics(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze")
):
    """
    Get Key Performance Indicator metrics for the specified time period.
    
    Tracks metrics according to requirements:
    - 8.1: Time tracking for complete workflow processes
    - 8.2: Success rate monitoring for resume downloads and shares
    - 8.3: Match score distribution tracking
    - 8.4: Conversion funnel analytics from input to export
    - 8.5: User satisfaction with speed and ease
    """
    try:
        metrics = await analytics_service.get_kpi_metrics(days=days)
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get KPI metrics: {str(e)}")


@router.get("/report", response_model=AnalyticsReport)
async def get_analytics_report(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze")
):
    """Get comprehensive analytics report."""
    try:
        # Get KPI metrics
        kpi_metrics = await analytics_service.get_kpi_metrics(days=days)
        
        # Create report with insights
        insights = []
        
        # Performance insights
        if kpi_metrics.under_5min_percentage < 80:
            insights.append(f"Only {kpi_metrics.under_5min_percentage:.1f}% of workflows complete under 5 minutes (target: 80%+)")
        
        # Success rate insights
        if kpi_metrics.download_success_rate < 70:
            insights.append(f"Download success rate is {kpi_metrics.download_success_rate:.1f}% (target: 70%+)")
        
        # Match score insights
        if kpi_metrics.high_match_percentage < 60:
            insights.append(f"Only {kpi_metrics.high_match_percentage:.1f}% achieve high match scores (target: 60%+)")
        
        # Error rate insights
        if kpi_metrics.error_rate > 5:
            insights.append(f"Error rate is {kpi_metrics.error_rate:.1f}% (target: <5%)")
        
        # Create placeholder metrics for full report
        # In a real implementation, these would be calculated from actual data
        report = AnalyticsReport(
            report_date=datetime.utcnow(),
            period_days=days,
            total_sessions=len(analytics_service._active_workflows),
            successful_sessions=sum(1 for w in analytics_service._active_workflows.values() if w.success),
            success_rate=kpi_metrics.completion_rate,
            kpi_metrics=kpi_metrics,
            funnel_metrics=None,  # Would be implemented with actual funnel calculation
            time_metrics=None,    # Would be implemented with detailed time analysis
            match_score_metrics=None,  # Would be implemented with score analysis
            error_metrics=None,   # Would be implemented with error analysis
            insights=insights
        )
        
        return report
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate analytics report: {str(e)}")


@router.get("/session/{session_id}", response_model=Optional[SessionSummary])
async def get_session_metrics(session_id: str):
    """Get metrics for a specific session."""
    try:
        workflow_metrics = await analytics_service.get_session_metrics(session_id)
        
        if not workflow_metrics:
            return None
        
        return SessionSummary(
            session_id=workflow_metrics.session_id,
            start_time=workflow_metrics.start_time,
            end_time=workflow_metrics.end_time,
            duration_ms=workflow_metrics.total_duration_ms,
            completed_stages=workflow_metrics.stages_completed,
            final_match_score=workflow_metrics.match_score,
            downloaded=workflow_metrics.downloaded,
            shared=workflow_metrics.shared,
            error_count=workflow_metrics.error_count,
            success=workflow_metrics.success
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get session metrics: {str(e)}")


@router.get("/privacy-compliant", response_model=PrivacyCompliantMetrics)
async def get_privacy_compliant_metrics():
    """
    Get analytics data that complies with privacy requirements.
    
    Returns only aggregated, non-identifiable metrics to ensure user privacy.
    """
    try:
        data = analytics_service.get_privacy_compliant_data()
        
        return PrivacyCompliantMetrics(
            timestamp=datetime.fromisoformat(data["timestamp"]),
            total_sessions=data["total_sessions"],
            total_events=data["total_events"],
            stage_completions=data["stage_completions"]
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get privacy-compliant metrics: {str(e)}")


@router.post("/cleanup")
async def cleanup_old_sessions(
    hours: int = Query(24, ge=1, le=168, description="Hours of data to retain")
):
    """Clean up old session data to prevent memory leaks."""
    try:
        await analytics_service.cleanup_old_sessions(hours=hours)
        return {"message": f"Cleaned up sessions older than {hours} hours"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cleanup sessions: {str(e)}")


# Internal endpoints for tracking (not exposed to frontend)
@router.post("/track/workflow/start")
async def track_workflow_start(session_id: str):
    """Internal endpoint to start workflow tracking."""
    await analytics_service.start_workflow(session_id)
    return {"status": "started"}


@router.post("/track/workflow/complete")
async def track_workflow_complete(session_id: str, success: bool = True):
    """Internal endpoint to complete workflow tracking."""
    await analytics_service.complete_workflow(session_id, success)
    return {"status": "completed"}


@router.post("/track/stage/start")
async def track_stage_start(session_id: str, stage: WorkflowStage):
    """Internal endpoint to start stage tracking."""
    await analytics_service.start_stage(session_id, stage)
    return {"status": "started"}


@router.post("/track/stage/complete")
async def track_stage_complete(
    session_id: str, 
    stage: WorkflowStage, 
    success: bool = True,
    error_details: Optional[str] = None
):
    """Internal endpoint to complete stage tracking."""
    await analytics_service.complete_stage(session_id, stage, success, error_details)
    return {"status": "completed"}


@router.post("/track/match-score")
async def track_match_score(session_id: str, match_score: float):
    """Internal endpoint to record match score."""
    await analytics_service.record_match_score(session_id, match_score)
    return {"status": "recorded"}


@router.post("/track/download")
async def track_download(session_id: str, format_type: str = "pdf"):
    """Internal endpoint to record download event."""
    await analytics_service.record_download(session_id, format_type)
    return {"status": "recorded"}


@router.post("/track/share")
async def track_share(session_id: str, share_method: str = "link"):
    """Internal endpoint to record share event."""
    await analytics_service.record_share(session_id, share_method)
    return {"status": "recorded"}


@router.post("/track/error")
async def track_error(
    session_id: str, 
    error_type: str, 
    error_message: str,
    stage: Optional[WorkflowStage] = None
):
    """Internal endpoint to record error event."""
    await analytics_service.record_error(session_id, error_type, error_message, stage)
    return {"status": "recorded"}