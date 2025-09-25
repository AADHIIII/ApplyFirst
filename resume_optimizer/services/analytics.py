"""
Analytics and KPI tracking service for resume optimization platform.

This service tracks key performance indicators focused on speed and user success,
ensuring the platform solves the core problem of rapid resume creation for job seekers.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json
import logging
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class WorkflowStage(Enum):
    """Stages in the resume optimization workflow."""
    PROFILE_INPUT = "profile_input"
    JD_INPUT = "job_description_input"
    JD_ANALYSIS = "job_description_analysis"
    OPTIMIZATION = "optimization"
    EXPORT = "export"
    SHARE = "share"


class EventType(Enum):
    """Types of analytics events."""
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    STAGE_START = "stage_start"
    STAGE_COMPLETE = "stage_complete"
    DOWNLOAD = "download"
    SHARE = "share"
    ERROR = "error"
    MATCH_SCORE = "match_score"


@dataclass
class AnalyticsEvent:
    """Individual analytics event."""
    session_id: str
    event_type: EventType
    timestamp: datetime
    stage: Optional[WorkflowStage] = None
    data: Dict[str, Any] = field(default_factory=dict)
    duration_ms: Optional[int] = None


@dataclass
class WorkflowMetrics:
    """Metrics for a complete workflow session."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_duration_ms: Optional[int] = None
    stages_completed: List[WorkflowStage] = field(default_factory=list)
    match_score: Optional[float] = None
    downloaded: bool = False
    shared: bool = False
    error_count: int = 0
    success: bool = False


@dataclass
class KPIMetrics:
    """Key Performance Indicator metrics."""
    # Requirement 8.1: Time tracking
    avg_completion_time_ms: float
    completion_time_percentiles: Dict[str, float]
    under_5min_percentage: float
    
    # Requirement 8.2: Success rate monitoring
    download_success_rate: float
    share_success_rate: float
    
    # Requirement 8.3: Match score distribution
    avg_match_score: float
    match_score_distribution: Dict[str, int]
    high_match_percentage: float  # 80%+ match score
    
    # Requirement 8.4: Conversion funnel
    conversion_rates: Dict[str, float]
    
    # Requirement 8.5: User satisfaction metrics
    error_rate: float
    completion_rate: float


class AnalyticsService:
    """Service for tracking analytics and KPIs."""
    
    def __init__(self):
        self._events: List[AnalyticsEvent] = []
        self._active_workflows: Dict[str, WorkflowMetrics] = {}
        self._stage_timers: Dict[str, Dict[WorkflowStage, float]] = defaultdict(dict)
        self._max_events = 10000  # Limit memory usage
        
    async def start_workflow(self, session_id: str) -> None:
        """Start tracking a new workflow session."""
        now = datetime.utcnow()
        
        # Create workflow metrics
        self._active_workflows[session_id] = WorkflowMetrics(
            session_id=session_id,
            start_time=now
        )
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.WORKFLOW_START,
            timestamp=now
        )
        await self._record_event(event)
        
        logger.info(f"Started workflow tracking for session {session_id}")
    
    async def start_stage(self, session_id: str, stage: WorkflowStage) -> None:
        """Start tracking a workflow stage."""
        now = datetime.utcnow()
        
        # Record stage start time
        self._stage_timers[session_id][stage] = time.time() * 1000
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.STAGE_START,
            timestamp=now,
            stage=stage
        )
        await self._record_event(event)
        
        logger.debug(f"Started stage {stage.value} for session {session_id}")
    
    async def complete_stage(self, session_id: str, stage: WorkflowStage, 
                           success: bool = True, error_details: Optional[str] = None) -> None:
        """Complete tracking a workflow stage."""
        now = datetime.utcnow()
        
        # Calculate duration
        duration_ms = None
        if session_id in self._stage_timers and stage in self._stage_timers[session_id]:
            start_time = self._stage_timers[session_id][stage]
            duration_ms = int(time.time() * 1000 - start_time)
            del self._stage_timers[session_id][stage]
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            workflow = self._active_workflows[session_id]
            if success:
                workflow.stages_completed.append(stage)
            else:
                workflow.error_count += 1
        
        # Record event
        event_data = {"success": success}
        if error_details:
            event_data["error"] = error_details
            
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.STAGE_COMPLETE,
            timestamp=now,
            stage=stage,
            duration_ms=duration_ms,
            data=event_data
        )
        await self._record_event(event)
        
        logger.debug(f"Completed stage {stage.value} for session {session_id} "
                    f"in {duration_ms}ms (success: {success})")
    
    async def record_match_score(self, session_id: str, match_score: float) -> None:
        """Record a match score for analytics."""
        now = datetime.utcnow()
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            self._active_workflows[session_id].match_score = match_score
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.MATCH_SCORE,
            timestamp=now,
            data={"match_score": match_score}
        )
        await self._record_event(event)
        
        logger.debug(f"Recorded match score {match_score} for session {session_id}")
    
    async def record_download(self, session_id: str, format_type: str = "pdf") -> None:
        """Record a resume download event."""
        now = datetime.utcnow()
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            self._active_workflows[session_id].downloaded = True
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.DOWNLOAD,
            timestamp=now,
            data={"format": format_type}
        )
        await self._record_event(event)
        
        logger.info(f"Recorded download ({format_type}) for session {session_id}")
    
    async def record_share(self, session_id: str, share_method: str = "link") -> None:
        """Record a resume share event."""
        now = datetime.utcnow()
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            self._active_workflows[session_id].shared = True
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.SHARE,
            timestamp=now,
            data={"method": share_method}
        )
        await self._record_event(event)
        
        logger.info(f"Recorded share ({share_method}) for session {session_id}")
    
    async def complete_workflow(self, session_id: str, success: bool = True) -> None:
        """Complete tracking a workflow session."""
        now = datetime.utcnow()
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            workflow = self._active_workflows[session_id]
            workflow.end_time = now
            workflow.success = success
            
            # Calculate total duration
            if workflow.start_time:
                duration = now - workflow.start_time
                workflow.total_duration_ms = max(1, int(duration.total_seconds() * 1000))  # Ensure at least 1ms
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.WORKFLOW_COMPLETE,
            timestamp=now,
            data={"success": success}
        )
        await self._record_event(event)
        
        logger.info(f"Completed workflow for session {session_id} (success: {success})")
    
    async def record_error(self, session_id: str, error_type: str, 
                          error_message: str, stage: Optional[WorkflowStage] = None) -> None:
        """Record an error event."""
        now = datetime.utcnow()
        
        # Update workflow metrics
        if session_id in self._active_workflows:
            self._active_workflows[session_id].error_count += 1
        
        # Record event
        event = AnalyticsEvent(
            session_id=session_id,
            event_type=EventType.ERROR,
            timestamp=now,
            stage=stage,
            data={
                "error_type": error_type,
                "error_message": error_message
            }
        )
        await self._record_event(event)
        
        logger.warning(f"Recorded error for session {session_id}: {error_type} - {error_message}")
    
    async def get_kpi_metrics(self, days: int = 7) -> KPIMetrics:
        """Calculate KPI metrics for the specified time period."""
        cutoff_time = datetime.utcnow() - timedelta(days=days)
        
        # Filter events and workflows for the time period
        recent_events = [e for e in self._events if e.timestamp >= cutoff_time]
        completed_workflows = [
            w for w in self._active_workflows.values() 
            if w.end_time and w.end_time >= cutoff_time
        ]
        
        return await self._calculate_kpis(recent_events, completed_workflows)
    
    async def _calculate_kpis(self, events: List[AnalyticsEvent], 
                            workflows: List[WorkflowMetrics]) -> KPIMetrics:
        """Calculate KPI metrics from events and workflows."""
        
        # Requirement 8.1: Time tracking
        completion_times = [w.total_duration_ms for w in workflows if w.total_duration_ms]
        avg_completion_time = sum(completion_times) / len(completion_times) if completion_times else 0
        
        # Calculate percentiles
        sorted_times = sorted(completion_times)
        percentiles = {}
        if sorted_times:
            percentiles = {
                "p50": sorted_times[len(sorted_times) // 2],
                "p90": sorted_times[int(len(sorted_times) * 0.9)],
                "p95": sorted_times[int(len(sorted_times) * 0.95)]
            }
        
        # Under 5 minutes percentage (300,000 ms)
        under_5min = sum(1 for t in completion_times if t <= 300000)
        under_5min_percentage = (under_5min / len(completion_times) * 100) if completion_times else 0
        
        # Requirement 8.2: Success rate monitoring
        total_workflows = len(workflows)
        downloaded_count = sum(1 for w in workflows if w.downloaded)
        shared_count = sum(1 for w in workflows if w.shared)
        
        download_success_rate = (downloaded_count / total_workflows * 100) if total_workflows else 0
        share_success_rate = (shared_count / total_workflows * 100) if total_workflows else 0
        
        # Requirement 8.3: Match score distribution
        match_scores = [w.match_score for w in workflows if w.match_score is not None]
        avg_match_score = sum(match_scores) / len(match_scores) if match_scores else 0
        
        # Match score distribution (buckets of 10%)
        distribution = defaultdict(int)
        for score in match_scores:
            bucket = f"{int(score // 10) * 10}-{int(score // 10) * 10 + 9}%"
            distribution[bucket] += 1
        
        # High match percentage (80%+)
        high_match_count = sum(1 for score in match_scores if score >= 80)
        high_match_percentage = (high_match_count / len(match_scores) * 100) if match_scores else 0
        
        # Requirement 8.4: Conversion funnel
        conversion_rates = await self._calculate_conversion_rates(workflows)
        
        # Requirement 8.5: User satisfaction metrics
        error_events = [e for e in events if e.event_type == EventType.ERROR]
        error_rate = (len(error_events) / len(events) * 100) if events else 0
        
        successful_workflows = sum(1 for w in workflows if w.success)
        completion_rate = (successful_workflows / total_workflows * 100) if total_workflows else 0
        
        return KPIMetrics(
            avg_completion_time_ms=avg_completion_time,
            completion_time_percentiles=percentiles,
            under_5min_percentage=under_5min_percentage,
            download_success_rate=download_success_rate,
            share_success_rate=share_success_rate,
            avg_match_score=avg_match_score,
            match_score_distribution=dict(distribution),
            high_match_percentage=high_match_percentage,
            conversion_rates=conversion_rates,
            error_rate=error_rate,
            completion_rate=completion_rate
        )
    
    async def _calculate_conversion_rates(self, workflows: List[WorkflowMetrics]) -> Dict[str, float]:
        """Calculate conversion rates for the funnel."""
        total = len(workflows)
        if total == 0:
            return {}
        
        # Count workflows that reached each stage
        profile_input = sum(1 for w in workflows if WorkflowStage.PROFILE_INPUT in w.stages_completed)
        jd_input = sum(1 for w in workflows if WorkflowStage.JD_INPUT in w.stages_completed)
        analysis = sum(1 for w in workflows if WorkflowStage.JD_ANALYSIS in w.stages_completed)
        optimization = sum(1 for w in workflows if WorkflowStage.OPTIMIZATION in w.stages_completed)
        export = sum(1 for w in workflows if WorkflowStage.EXPORT in w.stages_completed)
        
        return {
            "profile_to_jd": (jd_input / profile_input * 100) if profile_input else 0,
            "jd_to_analysis": (analysis / jd_input * 100) if jd_input else 0,
            "analysis_to_optimization": (optimization / analysis * 100) if analysis else 0,
            "optimization_to_export": (export / optimization * 100) if optimization else 0,
            "overall_completion": (export / total * 100) if total else 0
        }
    
    async def _record_event(self, event: AnalyticsEvent) -> None:
        """Record an analytics event."""
        self._events.append(event)
        
        # Limit memory usage by keeping only recent events
        if len(self._events) > self._max_events:
            self._events = self._events[-self._max_events:]
    
    async def get_session_metrics(self, session_id: str) -> Optional[WorkflowMetrics]:
        """Get metrics for a specific session."""
        return self._active_workflows.get(session_id)
    
    async def cleanup_old_sessions(self, hours: int = 24) -> None:
        """Clean up old session data to prevent memory leaks."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Remove old workflows
        old_sessions = [
            sid for sid, workflow in self._active_workflows.items()
            if workflow.start_time < cutoff_time
        ]
        
        for session_id in old_sessions:
            del self._active_workflows[session_id]
            if session_id in self._stage_timers:
                del self._stage_timers[session_id]
        
        logger.info(f"Cleaned up {len(old_sessions)} old sessions")
    
    def get_privacy_compliant_data(self) -> Dict[str, Any]:
        """Get analytics data that complies with privacy requirements."""
        # Return only aggregated, non-identifiable metrics
        total_sessions = len(self._active_workflows)
        total_events = len(self._events)
        
        # Aggregate stage completion counts
        stage_completions = defaultdict(int)
        for workflow in self._active_workflows.values():
            for stage in workflow.stages_completed:
                stage_completions[stage.value] += 1
        
        return {
            "total_sessions": total_sessions,
            "total_events": total_events,
            "stage_completions": dict(stage_completions),
            "timestamp": datetime.utcnow().isoformat()
        }


# Global analytics service instance
analytics_service = AnalyticsService()