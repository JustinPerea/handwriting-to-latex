"""
Pydantic models for API request/response validation.

This module defines all the data models used for API communication,
ensuring type safety and validation for OCR processing requests and responses.
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime


class SymbolConfidence(BaseModel):
    """Individual symbol confidence data."""
    symbol: str = Field(..., description="The recognized symbol")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0 and 1")
    position: List[int] = Field(..., description="Bounding box coordinates [x1, y1, x2, y2]")


class ConfidenceScores(BaseModel):
    """Confidence scores for OCR results."""
    overall: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    symbols: List[SymbolConfidence] = Field(default_factory=list, description="Per-symbol confidence data")


class OCRRequest(BaseModel):
    """OCR processing request model."""
    user_id: Optional[UUID] = Field(None, description="Optional user ID for tracking")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Processing options")
    
    model_config = {
        "json_encoders": {
            UUID: str
        }
    }


class OCRResponse(BaseModel):
    """OCR processing response model."""
    success: bool = Field(..., description="Whether the OCR processing was successful")
    latex: str = Field(..., description="The generated LaTeX string")
    confidence_scores: ConfidenceScores = Field(..., description="Confidence scores for the result")
    processing_time_ms: int = Field(..., ge=0, description="Processing time in milliseconds")
    provider: str = Field(..., description="OCR provider used ('mathpix' or 'google')")
    equation_id: Optional[UUID] = Field(None, description="Database ID of the saved equation")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")
    
    model_config = {
        "json_encoders": {
            UUID: str
        }
    }


class ErrorResponse(BaseModel):
    """Standard error response model."""
    success: bool = Field(False, description="Always false for error responses")
    error_code: str = Field(..., description="Machine-readable error code")
    error_message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")


# Database models for ORM
class UserCreate(BaseModel):
    """User creation model."""
    email: str = Field(..., description="User email address")
    tier: str = Field(default="free", description="User tier (free, student, premium)")
    edu_verified: bool = Field(default=False, description="Whether user has verified .edu email")


class UserResponse(BaseModel):
    """User response model."""
    id: UUID
    email: str
    tier: str
    edu_verified: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = {
        "from_attributes": True,
        "json_encoders": {
            UUID: str,
            datetime: lambda v: v.isoformat()
        }
    }


class EquationCreate(BaseModel):
    """Equation creation model."""
    user_id: Optional[UUID] = None
    latex_content: str = Field(..., min_length=1, description="LaTeX content")
    original_image_hash: str = Field(..., description="SHA-256 hash of the original image")
    confidence_scores: ConfidenceScores = Field(..., description="Confidence scores")
    processing_time_ms: int = Field(..., ge=0, description="Processing time in milliseconds")
    provider: str = Field(..., description="OCR provider used")


class EquationResponse(BaseModel):
    """Equation response model."""
    id: UUID
    user_id: Optional[UUID]
    latex_content: str
    original_image_hash: str
    confidence_scores: Dict[str, Any]  # JSONB field from database
    processing_time_ms: int
    provider: str
    created_at: datetime
    
    model_config = {
        "from_attributes": True,
        "json_encoders": {
            UUID: str,
            datetime: lambda v: v.isoformat()
        }
    }


# Validation models
class ImageValidation(BaseModel):
    """Image validation result."""
    is_valid: bool
    file_size: int
    mime_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    error_message: Optional[str] = None


class RateLimitStatus(BaseModel):
    """Rate limit status model."""
    requests_used: int
    requests_limit: int
    reset_time: datetime
    
    @property
    def requests_remaining(self) -> int:
        """Calculate remaining requests."""
        return max(0, self.requests_limit - self.requests_used)
    
    @property
    def is_exceeded(self) -> bool:
        """Check if rate limit is exceeded."""
        return self.requests_used >= self.requests_limit