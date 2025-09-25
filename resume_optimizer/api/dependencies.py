"""Dependency injection for FastAPI routes."""

import logging
from typing import Optional

from fastapi import Request, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..services.profile import ProfileService
from ..services.job_description import JobDescriptionService
from ..services.analysis import AnalysisService
from ..services.optimization import OptimizationService
from ..services.export import ExportService
from ..services.gemini_client import GeminiClient
from ..config import get_settings, get_gemini_config
from .exceptions import SessionError, ConfigurationError


logger = logging.getLogger(__name__)

# Security scheme for API key authentication (optional)
security = HTTPBearer(auto_error=False)

# Service instances (will be created as singletons)
_profile_service: Optional[ProfileService] = None
_job_description_service: Optional[JobDescriptionService] = None
_analysis_service: Optional[AnalysisService] = None
_optimization_service: Optional[OptimizationService] = None
_export_service: Optional[ExportService] = None
_gemini_client: Optional[GeminiClient] = None


def get_session_id(request: Request) -> str:
    """Get session ID from request state.
    
    Args:
        request: FastAPI request object
    
    Returns:
        Session ID string
    
    Raises:
        SessionError: If session ID is not found
    """
    session_id = getattr(request.state, 'session_id', None)
    if not session_id:
        raise SessionError("Session ID not found in request")
    return session_id


def get_gemini_client() -> GeminiClient:
    """Get or create Gemini client instance.
    
    Returns:
        GeminiClient instance
    
    Raises:
        ConfigurationError: If Gemini configuration is invalid
    """
    global _gemini_client
    
    if _gemini_client is None:
        try:
            gemini_config = get_gemini_config()
            if not gemini_config.is_configured:
                raise ConfigurationError("Gemini API key not configured")
            
            _gemini_client = GeminiClient(
                api_key=gemini_config.api_key,
                model=gemini_config.model,
                timeout=gemini_config.timeout,
                max_retries=gemini_config.max_retries
            )
            logger.info("Gemini client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise ConfigurationError(f"Gemini client initialization failed: {e}")
    
    return _gemini_client


def get_profile_service() -> ProfileService:
    """Get or create profile service instance.
    
    Returns:
        ProfileService instance
    """
    global _profile_service
    
    if _profile_service is None:
        try:
            _profile_service = ProfileService()
            logger.info("Profile service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize profile service: {e}")
            raise ConfigurationError(f"Profile service initialization failed: {e}")
    
    return _profile_service


def get_job_description_service() -> JobDescriptionService:
    """Get or create job description service instance.
    
    Returns:
        JobDescriptionService instance
    """
    global _job_description_service
    
    if _job_description_service is None:
        try:
            settings = get_settings()
            _job_description_service = JobDescriptionService(
                timeout=settings.api_timeout_seconds,
                max_retries=settings.max_retries
            )
            logger.info("Job description service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize job description service: {e}")
            raise ConfigurationError(f"Job description service initialization failed: {e}")
    
    return _job_description_service


def get_analysis_service() -> AnalysisService:
    """Get or create analysis service instance.
    
    Returns:
        AnalysisService instance
    
    Raises:
        ConfigurationError: If service initialization fails
    """
    global _analysis_service
    
    if _analysis_service is None:
        try:
            gemini_client = get_gemini_client()
            _analysis_service = AnalysisService(gemini_client)
            logger.info("Analysis service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize analysis service: {e}")
            raise ConfigurationError(f"Analysis service initialization failed: {e}")
    
    return _analysis_service


def get_optimization_service() -> OptimizationService:
    """Get or create optimization service instance.
    
    Returns:
        OptimizationService instance
    """
    global _optimization_service
    
    if _optimization_service is None:
        try:
            _optimization_service = OptimizationService()
            logger.info("Optimization service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize optimization service: {e}")
            raise ConfigurationError(f"Optimization service initialization failed: {e}")
    
    return _optimization_service


def get_export_service() -> ExportService:
    """Get or create export service instance.
    
    Returns:
        ExportService instance
    """
    global _export_service
    
    if _export_service is None:
        try:
            _export_service = ExportService()
            logger.info("Export service initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize export service: {e}")
            raise ConfigurationError(f"Export service initialization failed: {e}")
    
    return _export_service


def get_api_key(credentials: Optional[HTTPAuthorizationCredentials] = None) -> Optional[str]:
    """Get API key from authorization header (optional).
    
    Args:
        credentials: HTTP authorization credentials
    
    Returns:
        API key if provided, None otherwise
    """
    if credentials:
        return credentials.credentials
    return None


def reset_services():
    """Reset all service instances (useful for testing)."""
    global _profile_service, _job_description_service, _analysis_service
    global _optimization_service, _export_service, _gemini_client
    
    _profile_service = None
    _job_description_service = None
    _analysis_service = None
    _optimization_service = None
    _export_service = None
    _gemini_client = None
    
    logger.info("All service instances reset")