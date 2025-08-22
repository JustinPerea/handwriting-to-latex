"""
Application configuration management using Pydantic Settings.

This module handles all environment variable configuration and application settings
with validation and type conversion.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application configuration with environment variable support."""
    
    # Application settings
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production"
    MAX_IMAGE_SIZE: int = 10485760  # 10MB in bytes
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "https://localhost:3000",
        "https://localhost:5173"
    ]
    
    # Database configuration
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/handwriting_latex"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    
    # Redis configuration
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 86400  # 24 hours
    
    # Mathpix API configuration
    MATHPIX_APP_ID: str = ""
    MATHPIX_APP_KEY: str = ""
    MATHPIX_API_URL: str = "https://api.mathpix.com/v3/text"
    MATHPIX_RATE_LIMIT: int = 100  # requests per minute
    
    # Google Vision API configuration (fallback)
    GOOGLE_CLOUD_PROJECT: str = ""
    GOOGLE_APPLICATION_CREDENTIALS: str = ""
    
    # Rate limiting
    RATE_LIMIT_FREE_TIER: int = 10  # requests per hour
    RATE_LIMIT_STUDENT_TIER: int = 1000  # requests per month
    
    # Image processing
    MAX_IMAGE_WIDTH: int = 2560
    MAX_IMAGE_HEIGHT: int = 1920
    IMAGE_QUALITY: int = 85
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Hybrid OCR Processing Configuration
    HYBRID_OCR_ENABLED: bool = True
    HYBRID_CONFIDENCE_THRESHOLD_LOW: float = 0.3  # Below this: aggressive corrections
    HYBRID_CONFIDENCE_THRESHOLD_HIGH: float = 0.8  # Above this: conservative corrections
    HYBRID_PROCESSING_TIMEOUT_MS: int = 500  # Maximum additional processing time
    HYBRID_DICTIONARY_UPDATE_FREQUENCY: int = 86400  # Update frequency in seconds (24 hours)
    HYBRID_CORRECTION_TRACKING_ENABLED: bool = True
    
    # Correction Engine Settings
    CORRECTION_LEVEL_DEFAULT: str = "auto"  # auto, conservative, aggressive
    CORRECTION_TERMINOLOGY_ENABLED: bool = True
    CORRECTION_SYMBOLS_ENABLED: bool = True
    CORRECTION_LATEX_STRUCTURE_ENABLED: bool = True
    CORRECTION_USER_FEEDBACK_ENABLED: bool = True
    
    # Confidence Analysis Settings
    CONFIDENCE_ANALYSIS_ENABLED: bool = True
    CONFIDENCE_RISK_THRESHOLDS: dict = {
        "low": 0.8,      # Above 0.8: low risk
        "medium": 0.6,   # 0.6-0.8: medium risk
        "high": 0.3,     # 0.3-0.6: high risk
        "critical": 0.0  # Below 0.3: critical risk
    }
    
    # Mathematical Dictionary Settings
    MATH_DICTIONARY_ENABLED: bool = True
    MATH_DICTIONARY_AUTO_LEARN: bool = True  # Learn from user corrections
    MATH_DICTIONARY_MIN_CONFIDENCE: float = 0.9  # Minimum confidence for dictionary corrections
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": True
    }


# Create settings instance
settings = Settings()


def get_database_url() -> str:
    """Get the database URL with proper formatting."""
    return settings.DATABASE_URL


def get_redis_url() -> str:
    """Get the Redis URL with proper formatting."""
    return settings.REDIS_URL