"""Configuration management for the resume optimizer platform."""

import os
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Gemini API Configuration
    gemini_api_key: str
    gemini_model: str = "gemini-1.5-pro"
    
    # Application Configuration
    app_name: str = "Resume Optimizer"
    debug: bool = False
    base_url: str = "http://localhost:8000"
    
    # Session Configuration
    session_ttl_minutes: int = 60
    
    # API Configuration
    api_timeout_seconds: int = 30
    max_retries: int = 3
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window_minutes: int = 60
    
    # Email Configuration (optional)
    smtp_server: Optional[str] = None
    smtp_port: int = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_use_tls: bool = True
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"  # Ignore extra environment variables
    }
    
    @field_validator("gemini_api_key")
    @classmethod
    def validate_gemini_api_key(cls, v):
        if not v or v.strip() == "":
            raise ValueError("GEMINI_API_KEY is required and cannot be empty")
        return v.strip()
    
    @field_validator("session_ttl_minutes")
    @classmethod
    def validate_session_ttl(cls, v):
        if v <= 0:
            raise ValueError("Session TTL must be positive")
        return v


class GeminiConfig:
    """Gemini API specific configuration."""
    
    def __init__(self, settings: Settings):
        self.api_key = settings.gemini_api_key
        self.model = settings.gemini_model
        self.timeout = settings.api_timeout_seconds
        self.max_retries = settings.max_retries
    
    @property
    def is_configured(self) -> bool:
        """Check if Gemini API is properly configured."""
        return bool(self.api_key and self.api_key.strip())


# Global settings instance - will be initialized when needed
settings = None
gemini_config = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global settings
    if settings is None:
        settings = Settings()
    return settings


def get_gemini_config() -> GeminiConfig:
    """Get or create the global Gemini config instance."""
    global gemini_config
    if gemini_config is None:
        gemini_config = GeminiConfig(get_settings())
    return gemini_config