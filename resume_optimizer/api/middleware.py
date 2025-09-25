"""Custom middleware for the Resume Optimizer API."""

import time
import uuid
from typing import Dict, Optional
from collections import defaultdict, deque

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from ..config import get_settings, get_gemini_config
from .exceptions import RateLimitError, SessionError, ConfigurationError


class SessionMiddleware(BaseHTTPMiddleware):
    """Middleware for session management."""
    
    async def dispatch(self, request: Request, call_next):
        """Process request with session management."""
        # Get or create session ID
        session_id = request.headers.get("X-Session-ID")
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Add session ID to request state
        request.state.session_id = session_id
        
        # Process request
        response = await call_next(request)
        
        # Add session ID to response headers
        response.headers["X-Session-ID"] = session_id
        
        return response


class APIKeyValidationMiddleware(BaseHTTPMiddleware):
    """Middleware for API key validation."""
    
    def __init__(self, app):
        super().__init__(app)
        self._gemini_config = None
    
    @property
    def gemini_config(self):
        """Lazy load Gemini config."""
        if self._gemini_config is None:
            self._gemini_config = get_gemini_config()
        return self._gemini_config
    
    async def dispatch(self, request: Request, call_next):
        """Process request with API key validation."""
        # Skip validation for health check and non-AI endpoints
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        # Validate Gemini API configuration for AI-dependent endpoints
        ai_endpoints = ["/api/v1/job-description/analyze", "/api/v1/optimization"]
        if any(request.url.path.startswith(endpoint) for endpoint in ai_endpoints):
            if not self.gemini_config.is_configured:
                raise ConfigurationError("Gemini API key not configured")
        
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting."""
    
    def __init__(self, app):
        super().__init__(app)
        self.settings = get_settings()
        self.requests: Dict[str, deque] = defaultdict(deque)
        self.window_size = self.settings.rate_limit_window_minutes * 60  # Convert to seconds
        self.max_requests = self.settings.rate_limit_requests
    
    def _get_client_id(self, request: Request) -> str:
        """Get client identifier for rate limiting."""
        # Use session ID if available, otherwise fall back to IP
        session_id = getattr(request.state, 'session_id', None)
        if session_id:
            return f"session:{session_id}"
        
        # Get client IP
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return f"ip:{forwarded_for.split(',')[0].strip()}"
        
        client_host = request.client.host if request.client else "unknown"
        return f"ip:{client_host}"
    
    def _is_rate_limited(self, client_id: str) -> bool:
        """Check if client is rate limited."""
        now = time.time()
        client_requests = self.requests[client_id]
        
        # Remove old requests outside the window
        while client_requests and client_requests[0] <= now - self.window_size:
            client_requests.popleft()
        
        # Check if limit exceeded
        if len(client_requests) >= self.max_requests:
            return True
        
        # Add current request
        client_requests.append(now)
        return False
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting."""
        client_id = self._get_client_id(request)
        
        # Skip rate limiting check for health endpoint, but still add headers
        if request.url.path != "/health":
            if self._is_rate_limited(client_id):
                raise RateLimitError(
                    f"Rate limit exceeded. Maximum {self.max_requests} requests "
                    f"per {self.settings.rate_limit_window_minutes} minutes."
                )
        
        response = await call_next(request)
        
        # Add rate limit headers to all responses
        client_requests = self.requests[client_id]
        remaining = max(0, self.max_requests - len(client_requests))
        
        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Window"] = str(self.settings.rate_limit_window_minutes)
        
        return response