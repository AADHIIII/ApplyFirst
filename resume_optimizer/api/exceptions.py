"""Custom exceptions for the Resume Optimizer API."""


class ResumeOptimizerError(Exception):
    """Base exception for all Resume Optimizer errors."""
    pass


class ConfigurationError(ResumeOptimizerError):
    """Raised when there's a configuration issue."""
    pass


class ValidationError(ResumeOptimizerError):
    """Raised when input validation fails."""
    pass


class ServiceError(ResumeOptimizerError):
    """Raised when a service operation fails."""
    pass


class RateLimitError(ResumeOptimizerError):
    """Raised when rate limits are exceeded."""
    pass


class SessionError(ResumeOptimizerError):
    """Raised when session operations fail."""
    pass


class GeminiAPIError(ServiceError):
    """Raised when Gemini API operations fail."""
    pass


class WebScrapingError(ServiceError):
    """Raised when web scraping operations fail."""
    pass


class ExportError(ServiceError):
    """Raised when export operations fail."""
    pass