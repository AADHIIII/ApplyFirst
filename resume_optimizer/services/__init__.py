"""Services for the resume optimizer platform."""

from .profile import ProfileService, SessionStore, ResumeTemplate
from .job_description import JobDescriptionService
from .gemini_client import GeminiClient, GeminiAPIError, AuthenticationError, RateLimitError, QuotaExceededError
from .analysis import AnalysisService, AnalysisError
from .optimization import OptimizationService, OptimizationError
from .export import ExportService, ShareableLink, TemplateLoader
from .analytics import AnalyticsService, analytics_service

__all__ = [
    "ProfileService", "SessionStore", "ResumeTemplate", 
    "JobDescriptionService",
    "GeminiClient", "GeminiAPIError", "AuthenticationError", "RateLimitError", "QuotaExceededError",
    "AnalysisService", "AnalysisError",
    "OptimizationService", "OptimizationError",
    "ExportService", "ShareableLink", "TemplateLoader",
    "AnalyticsService", "analytics_service"
]