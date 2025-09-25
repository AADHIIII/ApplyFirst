"""Tests for configuration management."""

import pytest
import os
from unittest.mock import patch
from pydantic import ValidationError

from resume_optimizer.config import Settings, GeminiConfig, get_settings, get_gemini_config


class TestSettings:
    """Test Settings configuration."""
    
    def test_valid_settings_with_env_vars(self):
        """Test valid settings creation with environment variables."""
        with patch.dict(os.environ, {
            'GEMINI_API_KEY': 'test_api_key_123',
            'GEMINI_MODEL': 'gemini-1.5-pro',
            'DEBUG': 'true',
            'SESSION_TTL_MINUTES': '120'
        }):
            settings = Settings()
            assert settings.gemini_api_key == 'test_api_key_123'
            assert settings.gemini_model == 'gemini-1.5-pro'
            assert settings.debug is True
            assert settings.session_ttl_minutes == 120
    
    def test_missing_gemini_api_key(self):
        """Test validation error when Gemini API key is missing."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValidationError) as exc_info:
                Settings()
            
            # Check that the error is about the missing API key
            errors = exc_info.value.errors()
            assert any('gemini_api_key' in str(error) for error in errors)
    
    def test_empty_gemini_api_key(self):
        """Test validation error when Gemini API key is empty."""
        with patch.dict(os.environ, {'GEMINI_API_KEY': '   '}):
            with pytest.raises(ValidationError) as exc_info:
                Settings()
            
            errors = exc_info.value.errors()
            assert any('cannot be empty' in str(error) for error in errors)
    
    def test_invalid_session_ttl(self):
        """Test validation error for invalid session TTL."""
        with patch.dict(os.environ, {
            'GEMINI_API_KEY': 'test_key',
            'SESSION_TTL_MINUTES': '-10'
        }):
            with pytest.raises(ValidationError) as exc_info:
                Settings()
            
            errors = exc_info.value.errors()
            assert any('positive' in str(error) for error in errors)
    
    def test_default_values(self):
        """Test default configuration values."""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            settings = Settings()
            assert settings.gemini_model == 'gemini-1.5-pro'
            assert settings.app_name == 'Resume Optimizer'
            assert settings.debug is False
            assert settings.session_ttl_minutes == 60
            assert settings.api_timeout_seconds == 30
            assert settings.max_retries == 3
    
    def test_api_key_whitespace_trimming(self):
        """Test that API key whitespace is trimmed."""
        with patch.dict(os.environ, {'GEMINI_API_KEY': '  test_key_with_spaces  '}):
            settings = Settings()
            assert settings.gemini_api_key == 'test_key_with_spaces'


class TestGeminiConfig:
    """Test GeminiConfig class."""
    
    def test_gemini_config_creation(self):
        """Test GeminiConfig creation from Settings."""
        with patch.dict(os.environ, {
            'GEMINI_API_KEY': 'test_gemini_key',
            'GEMINI_MODEL': 'gemini-1.5-pro',
            'API_TIMEOUT_SECONDS': '45',
            'MAX_RETRIES': '5'
        }):
            settings = Settings()
            gemini_config = GeminiConfig(settings)
            
            assert gemini_config.api_key == 'test_gemini_key'
            assert gemini_config.model == 'gemini-1.5-pro'
            assert gemini_config.timeout == 45
            assert gemini_config.max_retries == 5
    
    def test_is_configured_true(self):
        """Test is_configured returns True when API key is present."""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'valid_key'}):
            settings = Settings()
            gemini_config = GeminiConfig(settings)
            assert gemini_config.is_configured is True
    
    def test_is_configured_false_empty_key(self):
        """Test is_configured returns False when API key is empty."""
        # This test simulates a scenario where validation passed but key is effectively empty
        # In practice, this shouldn't happen due to validation, but we test the property logic
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            settings = Settings()
            gemini_config = GeminiConfig(settings)
            
            # Manually set empty key to test the property
            gemini_config.api_key = ''
            assert gemini_config.is_configured is False
    
    def test_is_configured_false_whitespace_key(self):
        """Test is_configured returns False when API key is only whitespace."""
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            settings = Settings()
            gemini_config = GeminiConfig(settings)
            
            # Manually set whitespace key to test the property
            gemini_config.api_key = '   '
            assert gemini_config.is_configured is False


class TestConfigurationIntegration:
    """Test configuration integration scenarios."""
    
    def test_production_like_config(self):
        """Test production-like configuration."""
        with patch.dict(os.environ, {
            'GEMINI_API_KEY': 'prod_api_key_12345',
            'GEMINI_MODEL': 'gemini-1.5-pro',
            'DEBUG': 'false',
            'SESSION_TTL_MINUTES': '30',
            'API_TIMEOUT_SECONDS': '60',
            'MAX_RETRIES': '5',
            'RATE_LIMIT_REQUESTS': '50',
            'RATE_LIMIT_WINDOW_MINUTES': '60'
        }):
            settings = Settings()
            
            assert settings.gemini_api_key == 'prod_api_key_12345'
            assert settings.debug is False
            assert settings.session_ttl_minutes == 30
            assert settings.api_timeout_seconds == 60
            assert settings.max_retries == 5
            assert settings.rate_limit_requests == 50
            assert settings.rate_limit_window_minutes == 60
    
    def test_development_config(self):
        """Test development configuration."""
        with patch.dict(os.environ, {
            'GEMINI_API_KEY': 'dev_api_key',
            'DEBUG': 'true',
            'SESSION_TTL_MINUTES': '120',  # Longer sessions for dev
            'API_TIMEOUT_SECONDS': '10'    # Shorter timeout for dev
        }):
            settings = Settings()
            
            assert settings.gemini_api_key == 'dev_api_key'
            assert settings.debug is True
            assert settings.session_ttl_minutes == 120
            assert settings.api_timeout_seconds == 10
    
    def test_config_from_env_file(self):
        """Test that config can be loaded from .env file."""
        # This test verifies the model_config settings
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'test_key'}):
            settings = Settings()
            
            # Verify that the model_config is set up correctly
            assert settings.model_config["env_file"] == ".env"
            assert settings.model_config["env_file_encoding"] == "utf-8"