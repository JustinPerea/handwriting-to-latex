"""
Custom exceptions for the handwriting-to-LaTeX converter.

This module defines all custom exceptions used throughout the application
with proper error codes and messages for different failure scenarios.
"""

from typing import Optional, Dict, Any


class HandwritingLatexException(Exception):
    """Base exception for all application-specific errors."""
    
    def __init__(
        self, 
        message: str, 
        error_code: str = "UNKNOWN_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}


class ImageValidationError(HandwritingLatexException):
    """Raised when image validation fails."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="IMAGE_VALIDATION_ERROR",
            details=details
        )


class ImageProcessingError(HandwritingLatexException):
    """Raised when image processing fails."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="IMAGE_PROCESSING_ERROR",
            details=details
        )


class OCRProviderError(HandwritingLatexException):
    """Base class for OCR provider errors."""
    pass


class MathpixAPIError(OCRProviderError):
    """Raised when Mathpix API calls fail."""
    
    def __init__(self, message: str, status_code: Optional[int] = None):
        details = {"status_code": status_code} if status_code else {}
        super().__init__(
            message=message,
            error_code="MATHPIX_API_ERROR",
            details=details
        )


class MathpixAuthenticationError(MathpixAPIError):
    """Raised when Mathpix authentication fails."""
    
    def __init__(self, message: str = "Invalid Mathpix API credentials"):
        super().__init__(message)
        self.error_code = "MATHPIX_AUTHENTICATION_ERROR"


class MathpixRateLimitError(MathpixAPIError):
    """Raised when Mathpix rate limit is exceeded."""
    
    def __init__(self, message: str = "Mathpix API rate limit exceeded", retry_after: Optional[int] = None):
        details = {"retry_after_seconds": retry_after} if retry_after else {}
        super().__init__(message)
        self.error_code = "MATHPIX_RATE_LIMIT_ERROR"
        self.details.update(details)


class GoogleVisionAPIError(OCRProviderError):
    """Raised when Google Vision API calls fail."""
    
    def __init__(self, message: str, status_code: Optional[int] = None):
        details = {"status_code": status_code} if status_code else {}
        super().__init__(
            message=message,
            error_code="GOOGLE_VISION_API_ERROR",
            details=details
        )


class DatabaseError(HandwritingLatexException):
    """Raised when database operations fail."""
    
    def __init__(self, message: str, operation: str, details: Optional[Dict[str, Any]] = None):
        error_details = {"operation": operation}
        if details:
            error_details.update(details)
        
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            details=error_details
        )


class CacheError(HandwritingLatexException):
    """Raised when Redis cache operations fail."""
    
    def __init__(self, message: str, operation: str):
        super().__init__(
            message=message,
            error_code="CACHE_ERROR",
            details={"operation": operation}
        )


class RateLimitExceededError(HandwritingLatexException):
    """Raised when user rate limit is exceeded."""
    
    def __init__(
        self, 
        message: str,
        requests_used: int,
        requests_limit: int,
        reset_time: str,
        tier: str = "free"
    ):
        super().__init__(
            message=message,
            error_code="RATE_LIMIT_EXCEEDED",
            details={
                "requests_used": requests_used,
                "requests_limit": requests_limit,
                "reset_time": reset_time,
                "tier": tier
            }
        )


class ConfigurationError(HandwritingLatexException):
    """Raised when application configuration is invalid."""
    
    def __init__(self, message: str, config_key: str):
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            details={"config_key": config_key}
        )


class ValidationError(HandwritingLatexException):
    """Raised when input validation fails."""
    
    def __init__(self, message: str, field: str, value: Any = None):
        details = {"field": field}
        if value is not None:
            details["value"] = str(value)
        
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            details=details
        )