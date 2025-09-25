"""Gemini API client with authentication, error handling, and rate limiting."""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from google.api_core import exceptions as google_exceptions

from ..config import get_gemini_config, GeminiConfig
from .cache import get_gemini_cache, GeminiResponseCache


logger = logging.getLogger(__name__)


class GeminiAPIError(Exception):
    """Base exception for Gemini API errors."""
    pass


class AuthenticationError(GeminiAPIError):
    """Raised when API authentication fails."""
    pass


class RateLimitError(GeminiAPIError):
    """Raised when API rate limit is exceeded."""
    pass


class QuotaExceededError(GeminiAPIError):
    """Raised when API quota is exceeded."""
    pass


class InvalidRequestError(GeminiAPIError):
    """Raised when the request is invalid."""
    pass


class GeminiClient:
    """
    Gemini API client with comprehensive error handling, rate limiting, and retry logic.
    
    Handles authentication, request management, and provides structured responses
    for job description analysis and ideal candidate generation.
    """
    
    def __init__(self, config: Optional[GeminiConfig] = None):
        """Initialize the Gemini client with configuration."""
        self.config = config or get_gemini_config()
        self._model = None
        self._last_request_time = None
        self._request_count = 0
        self._quota_reset_time = datetime.now()
        
        # Rate limiting configuration
        self._max_requests_per_minute = 60
        self._min_request_interval = 1.0  # seconds between requests
        
        # Initialize caching
        self._cache = get_gemini_cache()
        
        # Initialize the client
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Gemini API client."""
        try:
            genai.configure(api_key=self.config.api_key)
            
            # Configure safety settings to be less restrictive for job descriptions
            safety_settings = {
                HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
                HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
                HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
                HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
            }
            
            # Initialize the model
            self._model = genai.GenerativeModel(
                model_name=self.config.model,
                safety_settings=safety_settings
            )
            
            logger.info(f"Gemini client initialized with model: {self.config.model}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise AuthenticationError(f"Failed to initialize Gemini API: {e}")
    
    async def _enforce_rate_limit(self):
        """Enforce rate limiting between requests."""
        if self._last_request_time:
            time_since_last = (datetime.now() - self._last_request_time).total_seconds()
            if time_since_last < self._min_request_interval:
                sleep_time = self._min_request_interval - time_since_last
                logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
                await asyncio.sleep(sleep_time)
        
        self._last_request_time = datetime.now()
        self._request_count += 1
    
    async def _handle_api_error(self, error: Exception) -> None:
        """Handle and classify API errors."""
        error_message = str(error).lower()
        
        if "authentication" in error_message or "api key" in error_message:
            raise AuthenticationError(f"Authentication failed: {error}")
        elif "quota" in error_message or "limit exceeded" in error_message:
            if "rate" in error_message:
                raise RateLimitError(f"Rate limit exceeded: {error}")
            else:
                raise QuotaExceededError(f"Quota exceeded: {error}")
        elif "invalid" in error_message or "bad request" in error_message:
            raise InvalidRequestError(f"Invalid request: {error}")
        else:
            raise GeminiAPIError(f"API error: {error}")
    
    async def _retry_with_backoff(self, func, *args, **kwargs):
        """Retry function with exponential backoff."""
        max_retries = self.config.max_retries
        base_delay = 1.0
        
        for attempt in range(max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except (RateLimitError, google_exceptions.ResourceExhausted) as e:
                if attempt == max_retries:
                    raise e
                
                delay = base_delay * (2 ** attempt)
                logger.warning(f"Rate limit hit, retrying in {delay} seconds (attempt {attempt + 1}/{max_retries + 1})")
                await asyncio.sleep(delay)
            except (QuotaExceededError, AuthenticationError, InvalidRequestError):
                # Don't retry these errors
                raise
            except GeminiAPIError:
                # Don't retry GeminiAPIError (already processed)
                raise
            except Exception as e:
                if attempt == max_retries:
                    await self._handle_api_error(e)
                
                delay = base_delay * (2 ** attempt)
                logger.warning(f"API error, retrying in {delay} seconds: {e}")
                await asyncio.sleep(delay)
    
    async def generate_content(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate content using Gemini API with error handling and retries.
        
        Args:
            prompt: The prompt to send to the API
            **kwargs: Additional parameters for the API call
            
        Returns:
            Dict containing the API response
            
        Raises:
            GeminiAPIError: For various API-related errors
        """
        if not self._model:
            raise AuthenticationError("Gemini client not properly initialized")
        
        # Check cache first
        cached_response = await self._cache.get_response(prompt, **kwargs)
        if cached_response:
            logger.debug("Returning cached Gemini response")
            return cached_response
        
        async def _make_request():
            await self._enforce_rate_limit()
            
            try:
                # Make the API call
                response = self._model.generate_content(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=kwargs.get('temperature', 0.1),
                        top_p=kwargs.get('top_p', 0.8),
                        top_k=kwargs.get('top_k', 40),
                        max_output_tokens=kwargs.get('max_tokens', 4000),
                    )
                )
                
                # Check if response was blocked
                if response.candidates and response.candidates[0].finish_reason.name == 'SAFETY':
                    raise InvalidRequestError("Response was blocked due to safety filters")
                
                # Extract text from response
                if response.text:
                    result = {
                        'text': response.text,
                        'usage': getattr(response, 'usage_metadata', {}),
                        'finish_reason': response.candidates[0].finish_reason.name if response.candidates else 'STOP'
                    }
                    
                    # Cache the response
                    await self._cache.cache_response(prompt, result, ttl_minutes=60, **kwargs)
                    
                    return result
                else:
                    raise InvalidRequestError("No text content in response")
                    
            except (InvalidRequestError, AuthenticationError, RateLimitError, QuotaExceededError, GeminiAPIError):
                # Re-raise already classified errors
                raise
            except Exception as e:
                await self._handle_api_error(e)
        
        return await self._retry_with_backoff(_make_request)
    
    async def generate_structured_content(self, prompt: str, expected_format: str = "json", **kwargs) -> Dict[str, Any]:
        """
        Generate structured content with format validation.
        
        Args:
            prompt: The prompt to send to the API
            expected_format: Expected response format ('json' or 'text')
            **kwargs: Additional parameters for the API call
            
        Returns:
            Dict containing parsed structured response
            
        Raises:
            GeminiAPIError: For various API-related errors
            InvalidRequestError: If response format is invalid
        """
        # Add format instruction to prompt
        if expected_format == "json":
            structured_prompt = f"{prompt}\n\nPlease respond with valid JSON only, no additional text or formatting."
        else:
            structured_prompt = prompt
        
        response = await self.generate_content(structured_prompt, **kwargs)
        
        if expected_format == "json":
            try:
                # Clean the response text
                text = response['text'].strip()
                
                # Remove markdown code blocks if present
                if text.startswith('```json'):
                    text = text[7:]
                if text.startswith('```'):
                    text = text[3:]
                if text.endswith('```'):
                    text = text[:-3]
                
                text = text.strip()
                
                # Parse JSON
                parsed_data = json.loads(text)
                response['parsed_data'] = parsed_data
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.error(f"Raw response: {response['text']}")
                raise InvalidRequestError(f"Invalid JSON response: {e}")
        
        return response
    
    async def health_check(self) -> bool:
        """
        Perform a health check on the Gemini API connection.
        
        Returns:
            True if the API is accessible, False otherwise
        """
        try:
            test_prompt = "Respond with 'OK' if you can read this message."
            response = await self.generate_content(test_prompt)
            return 'ok' in response.get('text', '').lower()
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    @property
    def is_configured(self) -> bool:
        """Check if the client is properly configured."""
        return self.config.is_configured and self._model is not None
    
    @property
    def request_count(self) -> int:
        """Get the number of requests made in this session."""
        return self._request_count
    
    def reset_quota_tracking(self):
        """Reset quota tracking (useful for testing)."""
        self._request_count = 0
        self._quota_reset_time = datetime.now()