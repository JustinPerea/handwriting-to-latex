"""
Structured logging configuration using structlog.

This module sets up structured logging for the application with JSON formatting
and request correlation IDs for debugging and monitoring.
"""

import structlog
import logging
import sys
from typing import Any

from app.core.config import settings


def setup_logging() -> None:
    """Configure structured logging for the application."""
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper())
    )
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


def log_ocr_request(
    logger: structlog.BoundLogger,
    user_id: str | None,
    image_size: int,
    processing_time_ms: int,
    provider: str,
    confidence: float,
    success: bool
) -> None:
    """Log OCR request with structured data."""
    logger.info(
        "ocr_request_processed",
        user_id=user_id,
        image_size_bytes=image_size,
        processing_time_ms=processing_time_ms,
        provider=provider,
        confidence_score=confidence,
        success=success
    )


def log_api_error(
    logger: structlog.BoundLogger,
    error: Exception,
    endpoint: str,
    user_id: str | None = None,
    **context: Any
) -> None:
    """Log API errors with context."""
    logger.error(
        "api_error",
        error_type=type(error).__name__,
        error_message=str(error),
        endpoint=endpoint,
        user_id=user_id,
        **context
    )