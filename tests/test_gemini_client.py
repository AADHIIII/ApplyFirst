"""Tests for Gemini API client."""

import pytest
import asyncio
import json
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timedelta

from resume_optimizer.services.gemini_client import (
    GeminiClient, GeminiAPIError, AuthenticationError, 
    RateLimitError, QuotaExceededError, InvalidRequestError
)
from resume_optimizer.config import GeminiConfig, Settings


class TestGeminiClient:
    """Test cases for GeminiClient."""
    
    @pytest.fixture
    def mock_config(self):
        """Create a mock Gemini configuration."""
        settings = Mock(spec=Settings)
        settings.gemini_api_key = "test-api-key"
        settings.gemini_model = "gemini-1.5-pro"
        settings.api_timeout_seconds = 30
        settings.max_retries = 3
        
        config = GeminiConfig(settings)
        return config
    
    @pytest.fixture
    def mock_genai(self):
        """Mock the google.generativeai module."""
        with patch('resume_optimizer.services.gemini_client.genai') as mock:
            yield mock
    
    @pytest.fixture
    def client(self, mock_config, mock_genai):
        """Create a GeminiClient instance with mocked dependencies."""
        mock_model = Mock()
        mock_genai.GenerativeModel.return_value = mock_model
        
        client = GeminiClient(mock_config)
        client._model = mock_model
        return client
    
    def test_initialization_success(self, mock_config, mock_genai):
        """Test successful client initialization."""
        mock_model = Mock()
        mock_genai.GenerativeModel.return_value = mock_model
        
        client = GeminiClient(mock_config)
        
        mock_genai.configure.assert_called_once_with(api_key="test-api-key")
        mock_genai.GenerativeModel.assert_called_once()
        assert client.is_configured
    
    def test_initialization_failure(self, mock_config, mock_genai):
        """Test client initialization failure."""
        mock_genai.configure.side_effect = Exception("API key invalid")
        
        with pytest.raises(AuthenticationError, match="Failed to initialize Gemini API"):
            GeminiClient(mock_config)
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, client):
        """Test rate limiting enforcement."""
        # Set a recent request time
        client._last_request_time = datetime.now() - timedelta(seconds=0.5)
        client._min_request_interval = 1.0
        
        start_time = datetime.now()
        await client._enforce_rate_limit()
        end_time = datetime.now()
        
        # Should have slept for approximately 0.5 seconds
        elapsed = (end_time - start_time).total_seconds()
        assert elapsed >= 0.4  # Allow some tolerance
    
    @pytest.mark.asyncio
    async def test_generate_content_success(self, client):
        """Test successful content generation."""
        # Mock successful response
        mock_response = Mock()
        mock_response.text = "Generated content"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        mock_response.usage_metadata = {"input_tokens": 10, "output_tokens": 5}
        
        client._model.generate_content.return_value = mock_response
        
        result = await client.generate_content("Test prompt")
        
        assert result['text'] == "Generated content"
        assert result['finish_reason'] == "STOP"
        assert 'usage' in result
    
    @pytest.mark.asyncio
    async def test_generate_content_safety_block(self, client):
        """Test handling of safety-blocked responses."""
        mock_response = Mock()
        mock_response.text = None
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "SAFETY"
        
        client._model.generate_content.return_value = mock_response
        
        with pytest.raises(InvalidRequestError, match="blocked due to safety filters"):
            await client.generate_content("Test prompt")
    
    @pytest.mark.asyncio
    async def test_generate_content_no_text(self, client):
        """Test handling of responses with no text content."""
        mock_response = Mock()
        mock_response.text = None
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        
        client._model.generate_content.return_value = mock_response
        
        with pytest.raises(InvalidRequestError, match="No text content in response"):
            await client.generate_content("Test prompt")
    
    @pytest.mark.asyncio
    async def test_error_classification(self, client):
        """Test proper error classification."""
        # Test authentication error
        client._model.generate_content.side_effect = Exception("authentication failed")
        with pytest.raises(AuthenticationError):
            await client.generate_content("Test prompt")
        
        # Test rate limit error
        client._model.generate_content.side_effect = Exception("rate limit exceeded")
        with pytest.raises(RateLimitError):
            await client.generate_content("Test prompt")
        
        # Test quota error
        client._model.generate_content.side_effect = Exception("quota exceeded")
        with pytest.raises(QuotaExceededError):
            await client.generate_content("Test prompt")
        
        # Test invalid request error
        client._model.generate_content.side_effect = Exception("invalid request")
        with pytest.raises(InvalidRequestError):
            await client.generate_content("Test prompt")
    
    @pytest.mark.asyncio
    async def test_retry_with_backoff(self, client):
        """Test retry mechanism with exponential backoff."""
        call_count = 0
        
        def mock_generate_content(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("rate limit exceeded")
            
            # Success on third try
            mock_response = Mock()
            mock_response.text = "Success after retries"
            mock_response.candidates = [Mock()]
            mock_response.candidates[0].finish_reason.name = "STOP"
            return mock_response
        
        client._model.generate_content.side_effect = mock_generate_content
        
        # Should succeed after retries
        result = await client.generate_content("Test prompt")
        assert result['text'] == "Success after retries"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_exhaustion(self, client):
        """Test behavior when all retries are exhausted."""
        client._model.generate_content.side_effect = Exception("persistent error")
        
        with pytest.raises(GeminiAPIError, match="persistent error"):
            await client.generate_content("Test prompt")
    
    @pytest.mark.asyncio
    async def test_generate_structured_content_json(self, client):
        """Test structured JSON content generation."""
        mock_response = Mock()
        mock_response.text = '{"key": "value", "number": 42}'
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        
        client._model.generate_content.return_value = mock_response
        
        result = await client.generate_structured_content("Test prompt", "json")
        
        assert result['parsed_data'] == {"key": "value", "number": 42}
    
    @pytest.mark.asyncio
    async def test_generate_structured_content_json_with_markdown(self, client):
        """Test JSON parsing with markdown code blocks."""
        mock_response = Mock()
        mock_response.text = '```json\n{"key": "value"}\n```'
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        
        client._model.generate_content.return_value = mock_response
        
        result = await client.generate_structured_content("Test prompt", "json")
        
        assert result['parsed_data'] == {"key": "value"}
    
    @pytest.mark.asyncio
    async def test_generate_structured_content_invalid_json(self, client):
        """Test handling of invalid JSON responses."""
        mock_response = Mock()
        mock_response.text = 'This is not valid JSON'
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        
        client._model.generate_content.return_value = mock_response
        
        with pytest.raises(InvalidRequestError, match="Invalid JSON response"):
            await client.generate_structured_content("Test prompt", "json")
    
    @pytest.mark.asyncio
    async def test_health_check_success(self, client):
        """Test successful health check."""
        mock_response = Mock()
        mock_response.text = "OK - I can read this message"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason.name = "STOP"
        
        client._model.generate_content.return_value = mock_response
        
        result = await client.health_check()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_health_check_failure(self, client):
        """Test health check failure."""
        client._model.generate_content.side_effect = Exception("API error")
        
        result = await client.health_check()
        assert result is False
    
    def test_request_count_tracking(self, client):
        """Test request count tracking."""
        initial_count = client.request_count
        
        # Simulate some requests
        client._request_count += 5
        
        assert client.request_count == initial_count + 5
    
    def test_quota_reset(self, client):
        """Test quota tracking reset."""
        client._request_count = 100
        
        client.reset_quota_tracking()
        
        assert client.request_count == 0
    
    def test_is_configured_property(self, mock_config):
        """Test is_configured property."""
        with patch('resume_optimizer.services.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_genai.GenerativeModel.return_value = mock_model
            
            client = GeminiClient(mock_config)
            assert client.is_configured
            
            # Test with no model
            client._model = None
            assert not client.is_configured


class TestGeminiClientIntegration:
    """Integration tests for GeminiClient (require actual API key)."""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_real_api_call(self):
        """Test actual API call (requires GEMINI_API_KEY environment variable)."""
        import os
        
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            pytest.skip("GEMINI_API_KEY not set")
        
        settings = Mock(spec=Settings)
        settings.gemini_api_key = api_key
        settings.gemini_model = "gemini-1.5-pro"
        settings.api_timeout_seconds = 30
        settings.max_retries = 3
        
        config = GeminiConfig(settings)
        client = GeminiClient(config)
        
        # Test simple content generation
        result = await client.generate_content("Say 'Hello, World!' in response to this message.")
        
        assert 'text' in result
        assert len(result['text']) > 0
        assert 'hello' in result['text'].lower()
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_real_structured_content(self):
        """Test structured content generation with real API."""
        import os
        
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            pytest.skip("GEMINI_API_KEY not set")
        
        settings = Mock(spec=Settings)
        settings.gemini_api_key = api_key
        settings.gemini_model = "gemini-1.5-pro"
        settings.api_timeout_seconds = 30
        settings.max_retries = 3
        
        config = GeminiConfig(settings)
        client = GeminiClient(config)
        
        # Test JSON generation
        prompt = 'Return a JSON object with keys "message" and "status" where message is "Hello" and status is "success".'
        result = await client.generate_structured_content(prompt, "json")
        
        assert 'parsed_data' in result
        assert isinstance(result['parsed_data'], dict)
        assert 'message' in result['parsed_data']
        assert 'status' in result['parsed_data']