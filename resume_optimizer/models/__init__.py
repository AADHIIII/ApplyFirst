"""Data models for the resume optimizer platform."""

from .profile import Profile, ProfileData, Education, WorkExperience, Project, Skill, Award
from .job_description import JobDescription, ParsedSections, ParsedJobDescription
from .analysis import IdealCandidate, SkillRequirement, EducationRequirement, ExperienceRequirement, ProjectType
from .optimization import MatchScore, Recommendation, Comparison, OptimizedProfile
from .analytics import (
    AnalyticsEvent, WorkflowMetrics, KPIMetrics, FunnelMetrics, 
    TimeMetrics, MatchScoreMetrics, ErrorMetrics, SessionSummary,
    AnalyticsReport, PrivacyCompliantMetrics, WorkflowStage, EventType
)

__all__ = [
    "Profile",
    "ProfileData", 
    "Education",
    "WorkExperience",
    "Project",
    "Skill",
    "Award",
    "JobDescription",
    "ParsedSections",
    "ParsedJobDescription",
    "IdealCandidate",
    "SkillRequirement",
    "EducationRequirement", 
    "ExperienceRequirement",
    "ProjectType",
    "MatchScore",
    "Recommendation",
    "Comparison",
    "OptimizedProfile",
    "AnalyticsEvent",
    "WorkflowMetrics",
    "KPIMetrics",
    "FunnelMetrics",
    "TimeMetrics",
    "MatchScoreMetrics",
    "ErrorMetrics",
    "SessionSummary",
    "AnalyticsReport",
    "PrivacyCompliantMetrics",
    "WorkflowStage",
    "EventType",
]