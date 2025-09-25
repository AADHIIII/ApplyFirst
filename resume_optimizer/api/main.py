"""Main FastAPI application for the Resume Optimizer platform."""

import logging
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Any
import time

from fastapi import FastAPI, HTTPException, Depends, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os

from ..config import get_settings, get_gemini_config
from .middleware import SessionMiddleware, APIKeyValidationMiddleware, RateLimitMiddleware
from .routes import profile, job_description, optimization, export, analytics
from .exceptions import (
    ConfigurationError, 
    ValidationError, 
    ServiceError,
    RateLimitError,
    SessionError
)
from ..services.logging_service import setup_logging, get_logging_service
from ..services.error_handler import get_error_handler


# Setup comprehensive logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Resume Optimizer API...")
    
    # Validate configuration
    try:
        settings = get_settings()
        gemini_config = get_gemini_config()
        
        if not gemini_config.is_configured:
            logger.error("Gemini API key not configured")
            raise ConfigurationError("Gemini API key is required")
        
        logger.info(f"Application configured: {settings.app_name}")
        logger.info(f"Gemini model: {gemini_config.model}")
        
    except Exception as e:
        logger.error(f"Configuration error: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Resume Optimizer API...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    logging_service = get_logging_service()
    
    app = FastAPI(
        title="Resume Optimizer API",
        description="AI-powered resume optimization platform for job seekers",
        version="1.0.0",
        lifespan=lifespan,
        debug=settings.debug
    )
    
    # Add request logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Log all HTTP requests with timing and error information."""
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        # Add request ID to request state
        request.state.request_id = request_id
        
        # Get session ID if available
        session_id = request.headers.get("X-Session-ID")
        
        try:
            response = await call_next(request)
            
            # Calculate response time
            response_time = time.time() - start_time
            
            # Log the request
            logging_service.log_api_request(
                method=request.method,
                endpoint=str(request.url.path),
                status_code=response.status_code,
                response_time=response_time,
                user_session=session_id,
                request_id=request_id
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except Exception as e:
            # Calculate response time for failed requests
            response_time = time.time() - start_time
            
            # Log the failed request
            logging_service.log_api_request(
                method=request.method,
                endpoint=str(request.url.path),
                status_code=500,
                response_time=response_time,
                user_session=session_id,
                request_id=request_id,
                error=str(e)
            )
            
            # Re-raise the exception
            raise
    
    # Add middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Configure appropriately for production
    )
    
    # Custom middleware
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(APIKeyValidationMiddleware)
    app.add_middleware(SessionMiddleware)
    
    # Exception handlers
    @app.exception_handler(ConfigurationError)
    async def configuration_error_handler(request: Request, exc: ConfigurationError):
        return JSONResponse(
            status_code=500,
            content={
                "error": "Configuration Error",
                "message": str(exc),
                "type": "configuration_error"
            }
        )
    
    @app.exception_handler(ValidationError)
    async def validation_error_handler(request: Request, exc: ValidationError):
        return JSONResponse(
            status_code=400,
            content={
                "error": "Validation Error",
                "message": str(exc),
                "type": "validation_error"
            }
        )
    
    @app.exception_handler(ServiceError)
    async def service_error_handler(request: Request, exc: ServiceError):
        return JSONResponse(
            status_code=500,
            content={
                "error": "Service Error",
                "message": str(exc),
                "type": "service_error"
            }
        )
    
    @app.exception_handler(RateLimitError)
    async def rate_limit_error_handler(request: Request, exc: RateLimitError):
        return JSONResponse(
            status_code=429,
            content={
                "error": "Rate Limit Exceeded",
                "message": str(exc),
                "type": "rate_limit_error"
            }
        )
    
    @app.exception_handler(SessionError)
    async def session_error_handler(request: Request, exc: SessionError):
        return JSONResponse(
            status_code=400,
            content={
                "error": "Session Error",
                "message": str(exc),
                "type": "session_error"
            }
        )
    
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "HTTP Error",
                "message": exc.detail,
                "type": "http_error"
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Enhanced exception handler with comprehensive error logging and user-friendly responses."""
        logging_service = get_logging_service()
        error_handler = get_error_handler()
        
        # Get request context
        request_id = getattr(request.state, 'request_id', str(uuid.uuid4()))
        session_id = request.headers.get("X-Session-ID")
        
        # Create error context
        error_context = {
            "operation": "api_request",
            "method": request.method,
            "endpoint": str(request.url.path),
            "user_agent": request.headers.get("User-Agent"),
            "ip_address": request.client.host if request.client else None,
        }
        
        # Log the error with full context
        logging_service.log_error(
            exc, 
            error_context, 
            severity="ERROR",
            user_session=session_id,
            request_id=request_id
        )
        
        # Handle the error and get user-friendly response
        from ..services.error_handler import ErrorContext
        context = ErrorContext(
            operation="api_request",
            user_session_id=session_id,
            request_id=request_id,
            additional_data=error_context
        )
        
        error_response = await error_handler.handle_error(exc, context)
        
        # Return user-friendly error response
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": error_response.get("user_message", "An unexpected error occurred"),
                "type": "internal_error",
                "request_id": request_id,
                "recovery_action": error_response.get("recovery_action", {}),
                "timestamp": error_response["context"]["timestamp"]
            }
        )
    
    # Health check endpoints
    @app.get("/health")
    async def health_check():
        """Comprehensive health check endpoint."""
        logging_service = get_logging_service()
        error_handler = get_error_handler()
        
        try:
            # Get health metrics
            health_metrics = logging_service.get_health_metrics()
            error_stats = error_handler.get_error_statistics()
            
            # Check Gemini API health
            from ..services.gemini_client import GeminiClient
            gemini_client = GeminiClient()
            gemini_healthy = await gemini_client.health_check()
            
            # Determine overall health status
            overall_status = "healthy"
            if health_metrics["status"] != "healthy" or not gemini_healthy:
                overall_status = "degraded"
            if health_metrics["error_rate_hour"] > 0.2:  # More than 20% errors
                overall_status = "unhealthy"
            
            return {
                "status": overall_status,
                "timestamp": health_metrics["timestamp"],
                "version": "1.0.0",
                "services": {
                    "api": health_metrics["status"],
                    "gemini_api": "healthy" if gemini_healthy else "unhealthy",
                    "logging": "healthy",
                    "error_handler": "healthy"
                },
                "metrics": {
                    "error_rate_hour": health_metrics["error_rate_hour"],
                    "total_logs_hour": health_metrics["total_logs_hour"],
                    "total_errors": error_stats["total_errors"],
                    "circuit_breakers_active": len(error_stats["circuit_breakers"])
                }
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "timestamp": "2024-01-01T00:00:00Z",
                "version": "1.0.0",
                "error": str(e)
            }
    
    @app.get("/health/detailed")
    async def detailed_health_check():
        """Detailed health check with comprehensive metrics."""
        logging_service = get_logging_service()
        error_handler = get_error_handler()
        
        try:
            log_stats = logging_service.get_log_statistics()
            error_stats = error_handler.get_error_statistics()
            
            return {
                "status": "healthy",
                "timestamp": "2024-01-01T00:00:00Z",
                "version": "1.0.0",
                "logging": log_stats,
                "errors": error_stats,
                "system": {
                    "uptime": "unknown",  # Could be implemented with startup tracking
                    "memory_usage": "unknown",  # Could be implemented with psutil
                }
            }
            
        except Exception as e:
            logger.error(f"Detailed health check failed: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    # Include routers
    app.include_router(profile.router, prefix="/api/v1/profile", tags=["Profile"])
    app.include_router(job_description.router, prefix="/api/v1/job-description", tags=["Job Description"])
    app.include_router(optimization.router, prefix="/api/v1/optimization", tags=["Optimization"])
    app.include_router(export.router, prefix="/api/v1/export", tags=["Export"])
    app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])
    
    # Mount static files
    static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
    if os.path.exists(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")
        
        # Serve the main frontend at root
        @app.get("/")
        async def serve_frontend():
            from fastapi.responses import FileResponse
            index_path = os.path.join(static_dir, "index.html")
            if os.path.exists(index_path):
                return FileResponse(index_path)
            else:
                return {"message": "Frontend not available"}
    
    return app


# Create the application instance (lazy loading for testing)
app = None

def get_app():
    """Get or create the FastAPI application instance."""
    global app
    if app is None:
        app = create_app()
    return app