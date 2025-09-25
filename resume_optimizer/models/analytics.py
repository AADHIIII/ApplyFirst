"""
Analytics and KPI tracking models for resume optimization platform.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


class WorkflowStage(str, Enum):
    """Stages in the resume optimization workflow."""
    PROFILE_INPUT = "profile_input"
    JD_INPUT = "job_description_input"
    JD_ANALYSIS = "job_description_analysis"
    OPTIMIZATION = "optimization"
    EXPORT = "export"
    SHARE = "share"


class EventType(str, Enum):
    """Types of analytics events."""
    WORKFLOW_START = "workflow_start"
    WORKFLOW_COMPLETE = "workflow_complete"
    STAGE_START = "stage_start"
    STAGE_COMPLETE = "stage_complete"
    DOWNLOAD = "download"
    SHARE = "share"
    ERROR = "error"
    MATCH_SCORE = "match_score"


class AnalyticsEvent(BaseModel):
    """Individual analytics event."""
    session_id: str
    event_type: EventType
    timestamp: datetime
    stage: Optional[WorkflowStage] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    duration_ms: Optional[int] = None


class WorkflowMetrics(BaseModel):
    """Metrics for a complete workflow session."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_duration_ms: Optional[int] = None
    stages_completed: List[WorkflowStage] = Field(default_factory=list)
    match_score: Optional[float] = None
    downloaded: bool = False
    shared: bool = False
    error_count: int = 0
    success: bool = False


class KPIMetrics(BaseModel):
    """Key Performance Indicator metrics."""
    # Requirement 8.1: Time tracking
    avg_completion_time_ms: float = Field(description="Average time to complete workflow")
    completion_time_percentiles: Dict[str, float] = Field(description="Completion time percentiles")
    under_5min_percentage: float = Field(description="Percentage completing under 5 minutes")
    
    # Requirement 8.2: Success rate monitoring
    download_success_rate: float = Field(description="Percentage of users who download resume")
    share_success_rate: float = Field(description="Percentage of users who share resume")
    
    # Requirement 8.3: Match score distribution
    avg_match_score: float = Field(description="Average match score achieved")
    match_score_distribution: Dict[str, int] = Field(description="Distribution of match scores")
    high_match_percentage: float = Field(description="Percentage achieving 80%+ match score")
    
    # Requirement 8.4: Conversion funnel
    conversion_rates: Dict[str, float] = Field(description="Conversion rates between stages")
    
    # Requirement 8.5: User satisfaction metrics
    error_rate: float = Field(description="Percentage of events that are errors")
    completion_rate: float = Field(description="Percentage of workflows completed successfully")


class FunnelMetrics(BaseModel):
    """Conversion funnel analytics."""
    total_sessions: int
    profile_input_sessions: int
    jd_input_sessions: int
    analysis_sessions: int
    optimization_sessions: int
    export_sessions: int
    share_sessions: int
    
    # Conversion rates
    profile_to_jd_rate: float
    jd_to_analysis_rate: float
    analysis_to_optimization_rate: float
    optimization_to_export_rate: float
    export_to_share_rate: float
    overall_completion_rate: float


class TimeMetrics(BaseModel):
    """Time-based performance metrics."""
    avg_total_time_ms: float
    avg_profile_input_time_ms: float
    avg_jd_processing_time_ms: float
    avg_analysis_time_ms: float
    avg_optimization_time_ms: float
    avg_export_time_ms: float
    
    # Performance targets
    under_5min_count: int
    under_5min_percentage: float
    
    # Percentiles
    p50_completion_time_ms: float
    p90_completion_time_ms: float
    p95_completion_time_ms: float


class MatchScoreMetrics(BaseModel):
    """Match score distribution and statistics."""
    total_scores: int
    avg_score: float
    median_score: float
    min_score: float
    max_score: float
    
    # Distribution buckets
    score_0_20: int
    score_20_40: int
    score_40_60: int
    score_60_80: int
    score_80_100: int
    
    # Success metrics
    high_score_count: int  # 80%+
    high_score_percentage: float


class ErrorMetrics(BaseModel):
    """Error tracking and analysis."""
    total_errors: int
    error_rate: float
    
    # Error types
    api_errors: int
    validation_errors: int
    network_errors: int
    timeout_errors: int
    
    # Error by stage
    profile_errors: int
    jd_processing_errors: int
    analysis_errors: int
    optimization_errors: int
    export_errors: int


class SessionSummary(BaseModel):
    """Summary of a user session for analytics."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_ms: Optional[int]
    completed_stages: List[WorkflowStage]
    final_match_score: Optional[float]
    downloaded: bool
    shared: bool
    error_count: int
    success: bool


class AnalyticsReport(BaseModel):
    """Comprehensive analytics report."""
    report_date: datetime
    period_days: int
    
    # Overall metrics
    total_sessions: int
    successful_sessions: int
    success_rate: float
    
    # Detailed metrics
    kpi_metrics: KPIMetrics
    funnel_metrics: FunnelMetrics
    time_metrics: TimeMetrics
    match_score_metrics: MatchScoreMetrics
    error_metrics: ErrorMetrics
    
    # Top insights
    insights: List[str] = Field(default_factory=list)


class PrivacyCompliantMetrics(BaseModel):
    """Analytics data that complies with privacy requirements."""
    timestamp: datetime
    total_sessions: int
    total_events: int
    stage_completions: Dict[str, int]
    avg_completion_time_ms: Optional[float] = None
    success_rate: Optional[float] = None
    
    class Config:
        # Ensure no personally identifiable information is included
        extra = "forbid"