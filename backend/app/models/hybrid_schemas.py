"""
Pydantic models for hybrid OCR processing responses.

This module defines enhanced data models for the hybrid OCR system,
including confidence analysis, corrections, and transparency metadata.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, List, Optional, Union
from uuid import UUID
from datetime import datetime
from enum import Enum


class RiskLevel(str, Enum):
    """Risk levels for OCR results."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CorrectionType(str, Enum):
    """Types of corrections applied."""
    TERMINOLOGY = "terminology"
    SYMBOL_ARTIFACT = "symbol_artifact"
    LATEX_COMMAND = "latex_command"
    USER_DEFINED = "user_defined"
    STRUCTURAL = "structural"


class ProcessingStage(str, Enum):
    """Stages of hybrid OCR processing."""
    CONFIDENCE_ANALYSIS = "confidence_analysis"
    TERMINOLOGY = "terminology"
    SYMBOLS = "symbols"
    LATEX_STRUCTURE = "latex_structure"
    LATEX_POST_PROCESSING = "latex_post_processing"
    VALIDATION = "validation"
    FINALIZATION = "finalization"


# Enhanced symbol confidence with additional metadata
class EnhancedSymbolConfidence(BaseModel):
    """Enhanced symbol confidence with correction tracking."""
    symbol: str = Field(..., description="The recognized symbol")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0 and 1")
    position: List[int] = Field(..., description="Bounding box coordinates [x1, y1, x2, y2]")
    was_corrected: bool = Field(default=False, description="Whether this symbol was corrected")
    original_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Original confidence before corrections")


class EnhancedConfidenceScores(BaseModel):
    """Enhanced confidence scores with correction tracking."""
    overall: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    symbols: List[EnhancedSymbolConfidence] = Field(default_factory=list, description="Per-symbol confidence data")
    mathematical_validity: float = Field(..., ge=0.0, le=1.0, description="Mathematical validity score")
    symbol_confidence: float = Field(..., ge=0.0, le=1.0, description="Average symbol confidence")
    contextual_consistency: float = Field(..., ge=0.0, le=1.0, description="Contextual consistency score")


# Issue detection models
class Issue(BaseModel):
    """Detected issue in OCR results."""
    type: str = Field(..., description="Type of issue detected")
    severity: str = Field(..., description="Severity level (low, medium, high, critical)")
    description: str = Field(..., description="Human-readable description of the issue")
    position: Optional[List[int]] = Field(None, description="Position in text [start, end]")
    confidence_impact: float = Field(default=0.0, ge=0.0, le=1.0, description="Impact on confidence score")


# Correction models
class CorrectionDetail(BaseModel):
    """Detailed information about a single correction."""
    original: str = Field(..., description="Original text that was corrected")
    corrected: str = Field(..., description="Corrected text")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in this correction")
    correction_type: CorrectionType = Field(..., description="Type of correction applied")
    reasoning: str = Field(..., description="Explanation for why this correction was made")
    position: Optional[List[int]] = Field(None, description="Position in original text [start, end]")
    context: Optional[str] = Field(None, description="Mathematical context for this correction")


class CorrectionSummary(BaseModel):
    """Summary of all corrections applied."""
    corrections_applied: List[CorrectionDetail] = Field(default_factory=list, description="List of corrections that were applied")
    corrections_skipped: List[CorrectionDetail] = Field(default_factory=list, description="List of corrections that were skipped due to low confidence")
    total_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence in corrections")
    needs_manual_review: bool = Field(default=False, description="Whether manual review is recommended")


# LaTeX-specific validation models
class LaTeXIssue(BaseModel):
    """Represents a LaTeX syntax issue and its fix."""
    issue_type: str = Field(..., description="Type of LaTeX issue (missing_math_mode, unbalanced_delimiters, etc.)")
    position: List[int] = Field(..., description="Start and end position [start, end]")
    description: str = Field(..., description="Human-readable description of the issue")
    original_text: str = Field(..., description="Original problematic text")
    suggested_fix: str = Field(..., description="Suggested fix for the issue")
    severity: str = Field(..., description="Severity level (low, medium, high, critical)")
    auto_fixable: bool = Field(..., description="Whether this issue can be automatically fixed")


class LaTeXValidationResult(BaseModel):
    """Result of comprehensive LaTeX syntax validation and post-processing."""
    is_valid: bool = Field(..., description="Whether the LaTeX is ready for compilation without warnings")
    issues: List[LaTeXIssue] = Field(default_factory=list, description="List of LaTeX issues found")
    corrected_latex: str = Field(..., description="LaTeX after post-processing fixes")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence in the corrected LaTeX")
    compilation_warnings_fixed: int = Field(..., ge=0, description="Number of compilation warnings fixed")
    fixes_applied: List[str] = Field(default_factory=list, description="List of fixes that were applied")
    compilation_readiness: Dict[str, bool] = Field(default_factory=dict, description="Compilation readiness checks")


# Structural validation models (enhanced)
class StructuralValidation(BaseModel):
    """LaTeX structural validation results with enhanced LaTeX post-processing."""
    is_valid: bool = Field(..., description="Whether the LaTeX structure is valid")
    syntax_errors: List[str] = Field(default_factory=list, description="List of syntax errors found")
    structure_score: float = Field(..., ge=0.0, le=1.0, description="Overall structural integrity score")
    repairs_applied: List[str] = Field(default_factory=list, description="List of structural repairs that were applied")
    latex_validation: Optional[LaTeXValidationResult] = Field(None, description="Advanced LaTeX validation results")
    compilation_ready: bool = Field(default=False, description="Whether LaTeX is ready for compilation without warnings")


# Confidence analysis models
class ConfidenceAnalysisResult(BaseModel):
    """Complete confidence analysis results."""
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence after analysis")
    mathematical_validity: float = Field(..., ge=0.0, le=1.0, description="Mathematical validity score")
    symbol_confidence: float = Field(..., ge=0.0, le=1.0, description="Symbol-level confidence score")
    contextual_consistency: float = Field(..., ge=0.0, le=1.0, description="Contextual consistency score")
    risk_level: RiskLevel = Field(..., description="Assessed risk level for using these results")
    issues: List[Issue] = Field(default_factory=list, description="Issues detected in the OCR results")
    recommendations: List[str] = Field(default_factory=list, description="Recommendations for using these results")
    mathematical_context: List[str] = Field(default_factory=list, description="Detected mathematical contexts")


# Processing metadata models
class ProcessingMetadata(BaseModel):
    """Metadata about the hybrid processing pipeline."""
    processing_time_ms: int = Field(..., ge=0, description="Total processing time in milliseconds")
    stages_completed: List[ProcessingStage] = Field(default_factory=list, description="Processing stages that were completed")
    confidence_before: float = Field(..., ge=0.0, le=1.0, description="Confidence before corrections")
    confidence_after: float = Field(..., ge=0.0, le=1.0, description="Confidence after corrections")
    corrections_count: int = Field(..., ge=0, description="Number of corrections applied")
    risk_level_before: RiskLevel = Field(..., description="Risk level before corrections")
    risk_level_after: RiskLevel = Field(..., description="Risk level after corrections")
    validation_passed: bool = Field(..., description="Whether structural validation passed")
    manual_review_required: bool = Field(..., description="Whether manual review is required")
    reasoning: List[str] = Field(default_factory=list, description="Human-readable reasoning for processing decisions")
    provider: str = Field(..., description="Original OCR provider")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Processing timestamp")


# Main hybrid OCR response model
class HybridOCRResponse(BaseModel):
    """Complete hybrid OCR processing response."""
    # Success indicators
    success: bool = Field(..., description="Whether the OCR processing was successful")
    recommended_for_use: bool = Field(..., description="Whether the results are recommended for direct use")
    
    # Raw OCR results (preserved completely)
    raw_latex: str = Field(..., description="Original LaTeX from OCR provider")
    raw_confidence_scores: Dict[str, Any] = Field(..., description="Original confidence scores from OCR provider")  # Keep as dict for backward compatibility
    raw_provider: str = Field(..., description="Original OCR provider name")
    
    # Enhanced results
    corrected_latex: str = Field(..., description="LaTeX after corrections and improvements")
    enhanced_confidence_scores: EnhancedConfidenceScores = Field(..., description="Enhanced confidence scores with correction tracking")
    
    # Analysis results
    confidence_analysis: ConfidenceAnalysisResult = Field(..., description="Multi-dimensional confidence analysis")
    correction_summary: CorrectionSummary = Field(..., description="Summary of corrections applied")
    structural_validation: StructuralValidation = Field(..., description="LaTeX structural validation results")
    
    # Processing metadata
    metadata: ProcessingMetadata = Field(..., description="Processing metadata and transparency information")
    
    # Standard fields for backward compatibility
    processing_time_ms: int = Field(..., ge=0, description="Processing time in milliseconds")
    equation_id: Optional[UUID] = Field(None, description="Database ID of the saved equation")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")
    
    model_config = {
        "json_encoders": {
            UUID: str,
            datetime: lambda v: v.isoformat()
        }
    }
    
    @field_validator('enhanced_confidence_scores', mode='before')
    @classmethod
    def validate_enhanced_confidence(cls, v):
        """Ensure enhanced confidence scores are properly structured."""
        if isinstance(v, dict):
            return EnhancedConfidenceScores(**v)
        return v


# Correction tracking models for database storage
class CorrectionRecord(BaseModel):
    """Record of corrections for database storage."""
    equation_id: UUID = Field(..., description="Reference to the equation")
    correction_type: CorrectionType = Field(..., description="Type of correction")
    original_text: str = Field(..., description="Original text before correction")
    corrected_text: str = Field(..., description="Text after correction")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in the correction")
    position_start: Optional[int] = Field(None, description="Start position of correction")
    position_end: Optional[int] = Field(None, description="End position of correction")
    reasoning: str = Field(..., description="Reasoning for the correction")
    applied: bool = Field(..., description="Whether the correction was applied")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserFeedback(BaseModel):
    """User feedback on corrections."""
    equation_id: UUID = Field(..., description="Reference to the equation")
    correction_id: Optional[UUID] = Field(None, description="Reference to specific correction")
    feedback_type: str = Field(..., description="Type of feedback (accepted, rejected, suggested)")
    original_result: str = Field(..., description="Original OCR result")
    user_preferred: str = Field(..., description="User's preferred result")
    confidence_rating: Optional[int] = Field(None, ge=1, le=5, description="User's confidence rating (1-5)")
    comments: Optional[str] = Field(None, description="User comments")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# Request models for the hybrid API
class HybridOCRRequest(BaseModel):
    """Request model for hybrid OCR processing."""
    user_id: Optional[UUID] = Field(None, description="Optional user ID for tracking")
    context_hint: Optional[str] = Field(None, description="Hint about mathematical context (eigenvalue, matrix, etc.)")
    correction_level: str = Field(default="auto", description="Level of corrections to apply (conservative, auto, aggressive)")
    include_alternatives: bool = Field(default=False, description="Whether to include alternative interpretations")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional processing options")
    
    model_config = {
        "json_encoders": {
            UUID: str
        }
    }


# Response model for health checks with hybrid components
class HybridHealthStatus(BaseModel):
    """Health status for hybrid OCR components."""
    ocr_service: str = Field(..., description="Main OCR service status")
    confidence_analyzer: str = Field(..., description="Confidence analyzer status") 
    math_dictionary: str = Field(..., description="Mathematical dictionary status")
    correction_engine: str = Field(..., description="Correction engine status")
    redis: bool = Field(..., description="Redis cache status")
    mathpix: bool = Field(..., description="Mathpix API status")
    database: bool = Field(..., description="Database status")
    overall_status: str = Field(..., description="Overall system health status")


# Analytics and metrics models
class ProcessingMetrics(BaseModel):
    """Metrics for hybrid processing performance."""
    total_requests: int = Field(default=0, description="Total requests processed")
    successful_corrections: int = Field(default=0, description="Number of successful corrections")
    confidence_improvements: float = Field(default=0.0, description="Average confidence improvement")
    processing_time_avg: float = Field(default=0.0, description="Average processing time in milliseconds")
    risk_level_distribution: Dict[str, int] = Field(default_factory=dict, description="Distribution of risk levels")
    correction_type_distribution: Dict[str, int] = Field(default_factory=dict, description="Distribution of correction types")
    manual_review_rate: float = Field(default=0.0, description="Percentage requiring manual review")
    user_satisfaction_avg: Optional[float] = Field(None, description="Average user satisfaction rating")
    
    
# Export all models for easy importing
__all__ = [
    "RiskLevel",
    "CorrectionType", 
    "ProcessingStage",
    "EnhancedSymbolConfidence",
    "EnhancedConfidenceScores",
    "Issue",
    "CorrectionDetail",
    "CorrectionSummary",
    "LaTeXIssue",
    "LaTeXValidationResult",
    "StructuralValidation",
    "ConfidenceAnalysisResult",
    "ProcessingMetadata",
    "HybridOCRResponse",
    "CorrectionRecord",
    "UserFeedback",
    "HybridOCRRequest",
    "HybridHealthStatus",
    "ProcessingMetrics"
]