"""
Main OCR service orchestrating all components.

This module provides the primary OCR processing service that coordinates
image processing, API calls, caching, and database persistence.
"""

import asyncio
import time
from typing import Optional, Union
from uuid import UUID

from app.services.mathpix_client import MathpixClient, MathpixResult
from app.services.image_processor import ImageProcessor, ProcessedImage, ImageProcessingError
from app.services.correction_engine import CorrectionEngine, HybridOCRResult
from app.core.redis_client import RedisService, CachedEquation
from app.services.database_service import EquationService, get_equation_service
from app.models.schemas import (
    OCRResponse, ConfidenceScores, EquationCreate,
    ImageValidation, ErrorResponse
)
from app.models.hybrid_schemas import (
    HybridOCRResponse, HybridOCRRequest, EnhancedConfidenceScores,
    ProcessingMetadata, CorrectionDetail, CorrectionSummary,
    StructuralValidation, ConfidenceAnalysisResult, ProcessingStage
)
from app.core.logging import get_logger, log_ocr_request
from app.core.database import AsyncSession

logger = get_logger(__name__)


class OCRService:
    """Main service for OCR processing workflow."""
    
    def __init__(self):
        self.redis_service = RedisService()
        self.image_processor = ImageProcessor()
        self.correction_engine = CorrectionEngine()
    
    async def process_equation(
        self,
        image_bytes: bytes,
        mime_type: str,
        session: AsyncSession,
        user_id: Optional[UUID] = None
    ) -> OCRResponse:
        """
        Main OCR processing pipeline.
        
        Steps:
        1. Validate and preprocess image
        2. Check cache for duplicate processing
        3. Select OCR provider based on complexity
        4. Process with retry logic
        5. Cache and persist results
        6. Return formatted response
        
        Args:
            image_bytes: Raw image data
            mime_type: Image MIME type
            session: Database session
            user_id: Optional user ID for tracking
            
        Returns:
            OCRResponse with results or error information
        """
        start_time = time.time()
        
        try:
            # Step 1: Validate image
            validation = self.image_processor.validate_image(image_bytes, mime_type)
            if not validation.is_valid:
                return OCRResponse(
                    success=False,
                    latex="",
                    confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                    processing_time_ms=int((time.time() - start_time) * 1000),
                    provider="none",
                    error_message=validation.error_message
                )
            
            # Step 2: Preprocess image
            try:
                processed_image = self.image_processor.preprocess_image(image_bytes, mime_type)
            except ImageProcessingError as e:
                return OCRResponse(
                    success=False,
                    latex="",
                    confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                    processing_time_ms=int((time.time() - start_time) * 1000),
                    provider="none",
                    error_message=f"Image processing failed: {str(e)}"
                )
            
            # Step 3: Check cache for duplicate
            cached_result = await self.redis_service.get_cached_equation(processed_image.image_hash)
            if cached_result:
                # Return cached result
                confidence_scores = ConfidenceScores.parse_obj(cached_result.confidence_scores)
                
                logger.info("cache_hit_served", image_hash=processed_image.image_hash[:16])
                
                return OCRResponse(
                    success=True,
                    latex=cached_result.latex,
                    confidence_scores=confidence_scores,
                    processing_time_ms=int((time.time() - start_time) * 1000),
                    provider=f"{cached_result.provider}_cached"
                )
            
            # Step 4: Analyze complexity for provider selection
            complexity = self.image_processor.analyze_complexity(processed_image.image_bytes)
            provider = self._select_provider(complexity)
            
            # Step 5: Process with selected provider
            ocr_result = await self._process_with_provider(
                processed_image.image_bytes,
                processed_image.mime_type,
                provider
            )
            
            # Step 6: Handle provider failures and fallbacks
            if not ocr_result.success and provider == "mathpix":
                logger.warning("mathpix_failed_trying_fallback", image_hash=processed_image.image_hash[:16])
                # Could implement Google Vision fallback here in the future
            
            # Step 7: Cache successful results
            if ocr_result.success and ocr_result.confidence_scores.overall > 0.1:
                await self.redis_service.cache_equation(
                    processed_image.image_hash,
                    ocr_result.latex,
                    ocr_result.confidence_scores,
                    ocr_result.processing_time_ms,
                    provider
                )
            
            # Step 8: Persist to database
            equation_id = None
            if ocr_result.success:
                equation_service = EquationService(session)
                equation_data = EquationCreate(
                    user_id=user_id,
                    latex_content=ocr_result.latex,
                    original_image_hash=processed_image.image_hash,
                    confidence_scores=ocr_result.confidence_scores,
                    processing_time_ms=ocr_result.processing_time_ms,
                    provider=provider
                )
                
                saved_equation = await equation_service.create_equation(equation_data)
                if saved_equation:
                    equation_id = saved_equation.id
            
            # Step 9: Calculate total processing time
            total_time_ms = int((time.time() - start_time) * 1000)
            
            # Step 10: Log processing metrics
            log_ocr_request(
                logger,
                str(user_id) if user_id else None,
                len(image_bytes),
                total_time_ms,
                provider,
                ocr_result.confidence_scores.overall if ocr_result.success else 0.0,
                ocr_result.success
            )
            
            # Step 11: Return response
            return OCRResponse(
                success=ocr_result.success,
                latex=ocr_result.latex,
                confidence_scores=ocr_result.confidence_scores,
                processing_time_ms=total_time_ms,
                provider=provider,
                equation_id=equation_id,
                error_message=ocr_result.error_message if not ocr_result.success else None
            )
            
        except Exception as e:
            # Handle unexpected errors
            processing_time = int((time.time() - start_time) * 1000)
            logger.error(
                "ocr_processing_unexpected_error",
                error=str(e),
                user_id=str(user_id) if user_id else None,
                processing_time_ms=processing_time
            )
            
            return OCRResponse(
                success=False,
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=processing_time,
                provider="error",
                error_message=f"Unexpected error during processing: {str(e)}"
            )
    
    def _select_provider(self, complexity: float) -> str:
        """
        Select OCR provider based on image complexity.
        
        Args:
            complexity: Complexity score (0.0 to 1.0)
            
        Returns:
            Provider name ('mathpix' or 'google')
        """
        # For Week 1, always use Mathpix
        # Future implementation could use Google Vision for simple equations
        if complexity < 0.3:
            # Simple equations could use Google Vision in the future
            return "mathpix"  # For now, always Mathpix
        else:
            # Complex equations definitely need Mathpix
            return "mathpix"
    
    async def _process_with_provider(
        self,
        image_bytes: bytes,
        mime_type: str,
        provider: str
    ) -> MathpixResult:
        """
        Process image with the specified provider.
        
        Args:
            image_bytes: Processed image data
            mime_type: Image MIME type
            provider: Provider name ('mathpix' or 'google')
            
        Returns:
            MathpixResult with processing results
        """
        
        if provider == "mathpix":
            return await self._process_with_mathpix(image_bytes, mime_type)
        elif provider == "google":
            # Future implementation for Google Vision API
            return MathpixResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                error_message="Google Vision API not implemented yet"
            )
        else:
            return MathpixResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                error_message=f"Unknown provider: {provider}"
            )
    
    async def _process_with_mathpix(self, image_bytes: bytes, mime_type: str) -> MathpixResult:
        """Process image with Mathpix API."""
        
        async with MathpixClient() as client:
            return await client.process_image(image_bytes, mime_type)
    
    async def process_equation_hybrid(
        self,
        image_bytes: bytes,
        mime_type: str,
        session: AsyncSession,
        request: Optional[HybridOCRRequest] = None
    ) -> HybridOCRResponse:
        """
        Process equation with hybrid OCR enhancement pipeline.
        
        This method provides the full hybrid OCR experience with:
        - Raw OCR preservation
        - Multi-dimensional confidence analysis
        - Dictionary-based corrections
        - Structural validation
        - Risk assessment and recommendations
        
        Args:
            image_bytes: Raw image data
            mime_type: Image MIME type
            session: Database session
            request: Optional hybrid processing request with options
            
        Returns:
            HybridOCRResponse with enhanced results and transparency metadata
        """
        start_time = time.time()
        
        # Set defaults for request if not provided
        if request is None:
            request = HybridOCRRequest()
        
        logger.info("starting_hybrid_ocr_processing", 
                   user_id=str(request.user_id) if request.user_id else None,
                   context_hint=request.context_hint)
        
        try:
            # Step 1: Standard OCR processing (reuse existing logic)
            standard_result = await self.process_equation(
                image_bytes, mime_type, session, request.user_id
            )
            
            # If standard processing failed, return hybrid response with raw data
            if not standard_result.success:
                return self._create_fallback_hybrid_response(
                    standard_result, start_time, "Standard OCR processing failed"
                )
            
            # Step 2: Hybrid processing enhancement
            hybrid_result = self.correction_engine.process_corrections(
                raw_latex=standard_result.latex,
                raw_confidence=standard_result.confidence_scores,
                provider=standard_result.provider,
                context_hint=request.context_hint
            )
            
            # Step 3: Convert to response format
            enhanced_response = await self._convert_to_hybrid_response(
                hybrid_result, standard_result, request, session, start_time
            )
            
            # Step 4: Save correction records to database if successful
            if enhanced_response.success and enhanced_response.equation_id:
                await self._save_correction_records(
                    enhanced_response.equation_id, 
                    hybrid_result, 
                    session
                )
            
            logger.info("hybrid_ocr_processing_complete",
                       processing_time_ms=enhanced_response.processing_time_ms,
                       corrections_applied=len(enhanced_response.correction_summary.corrections_applied),
                       confidence_improvement=enhanced_response.metadata.confidence_after - enhanced_response.metadata.confidence_before,
                       recommended_for_use=enhanced_response.recommended_for_use)
            
            return enhanced_response
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            logger.error("hybrid_ocr_processing_failed",
                        error=str(e),
                        processing_time_ms=processing_time,
                        user_id=str(request.user_id) if request.user_id else None)
            
            # Return fallback response with error information
            return self._create_error_hybrid_response(processing_time, str(e))
    
    async def health_check(self) -> dict:
        """
        Perform health check on all OCR service components.
        
        Returns:
            Dictionary with component health status
        """
        health_status = {
            "ocr_service": "healthy",
            "redis": await self.redis_service.health_check(),
            "mathpix": False,
            "image_processor": "healthy",
            "correction_engine": "healthy",
            "confidence_analyzer": "healthy",
            "math_dictionary": "healthy"
        }
        
        # Check Mathpix API
        try:
            async with MathpixClient() as client:
                health_status["mathpix"] = await client.health_check()
        except Exception as e:
            logger.error("mathpix_health_check_failed", error=str(e))
            health_status["mathpix"] = False
        
        # Test correction engine components
        try:
            # Quick test of correction engine
            test_result = self.correction_engine.process_corrections(
                "test ligenvalues", 
                ConfidenceScores(overall=0.8, symbols=[]),
                "mathpix"
            )
            if not test_result.success:
                health_status["correction_engine"] = "unhealthy"
        except Exception as e:
            logger.error("correction_engine_health_check_failed", error=str(e))
            health_status["correction_engine"] = "unhealthy"
        
        # Overall service health
        if not health_status["mathpix"]:
            health_status["ocr_service"] = "degraded"
        elif health_status["correction_engine"] == "unhealthy":
            health_status["ocr_service"] = "degraded"
        
        return health_status
    
    def _create_fallback_hybrid_response(
        self, 
        standard_result: OCRResponse, 
        start_time: float,
        error_reason: str
    ) -> HybridOCRResponse:
        """Create fallback hybrid response when standard processing fails."""
        processing_time = int((time.time() - start_time) * 1000)
        
        return HybridOCRResponse(
            success=False,
            recommended_for_use=False,
            raw_latex=standard_result.latex,
            raw_confidence_scores=standard_result.confidence_scores.model_dump(),
            raw_provider=standard_result.provider,
            corrected_latex=standard_result.latex,
            enhanced_confidence_scores=EnhancedConfidenceScores(
                overall=standard_result.confidence_scores.overall,
                symbols=[],
                mathematical_validity=0.0,
                symbol_confidence=0.0,
                contextual_consistency=0.0
            ),
            confidence_analysis=ConfidenceAnalysisResult(
                overall_confidence=standard_result.confidence_scores.overall,
                mathematical_validity=0.0,
                symbol_confidence=0.0,
                contextual_consistency=0.0,
                risk_level="high",
                issues=[],
                recommendations=[f"Fallback mode: {error_reason}"],
                mathematical_context=[]
            ),
            correction_summary=CorrectionSummary(
                corrections_applied=[],
                corrections_skipped=[],
                total_confidence=0.0,
                needs_manual_review=True
            ),
            structural_validation=StructuralValidation(
                is_valid=False,
                syntax_errors=[error_reason],
                structure_score=0.0,
                repairs_applied=[]
            ),
            metadata=ProcessingMetadata(
                processing_time_ms=processing_time,
                stages_completed=[ProcessingStage.CONFIDENCE_ANALYSIS],
                confidence_before=standard_result.confidence_scores.overall,
                confidence_after=standard_result.confidence_scores.overall,
                corrections_count=0,
                risk_level_before="high",
                risk_level_after="high",
                validation_passed=False,
                manual_review_required=True,
                reasoning=[error_reason],
                provider=standard_result.provider
            ),
            processing_time_ms=processing_time,
            equation_id=standard_result.equation_id,
            error_message=standard_result.error_message
        )
    
    def _create_error_hybrid_response(self, processing_time: int, error_message: str) -> HybridOCRResponse:
        """Create error hybrid response for unexpected failures."""
        return HybridOCRResponse(
            success=False,
            recommended_for_use=False,
            raw_latex="",
            raw_confidence_scores={"overall": 0.0, "symbols": []},
            raw_provider="error",
            corrected_latex="",
            enhanced_confidence_scores=EnhancedConfidenceScores(
                overall=0.0,
                symbols=[],
                mathematical_validity=0.0,
                symbol_confidence=0.0,
                contextual_consistency=0.0
            ),
            confidence_analysis=ConfidenceAnalysisResult(
                overall_confidence=0.0,
                mathematical_validity=0.0,
                symbol_confidence=0.0,
                contextual_consistency=0.0,
                risk_level="critical",
                issues=[],
                recommendations=["Processing failed - manual intervention required"],
                mathematical_context=[]
            ),
            correction_summary=CorrectionSummary(
                corrections_applied=[],
                corrections_skipped=[],
                total_confidence=0.0,
                needs_manual_review=True
            ),
            structural_validation=StructuralValidation(
                is_valid=False,
                syntax_errors=[f"Processing error: {error_message}"],
                structure_score=0.0,
                repairs_applied=[]
            ),
            metadata=ProcessingMetadata(
                processing_time_ms=processing_time,
                stages_completed=[],
                confidence_before=0.0,
                confidence_after=0.0,
                corrections_count=0,
                risk_level_before="critical",
                risk_level_after="critical",
                validation_passed=False,
                manual_review_required=True,
                reasoning=[f"Processing failed: {error_message}"],
                provider="error"
            ),
            processing_time_ms=processing_time,
            equation_id=None,
            error_message=error_message
        )
    
    async def _convert_to_hybrid_response(
        self,
        hybrid_result: HybridOCRResult,
        standard_result: OCRResponse,
        request: HybridOCRRequest,
        session: AsyncSession,
        start_time: float
    ) -> HybridOCRResponse:
        """Convert internal hybrid result to API response format."""
        
        # Convert corrections to response format
        corrections_applied = [
            CorrectionDetail(
                original=c.original,
                corrected=c.corrected,
                confidence=c.confidence,
                correction_type=c.context_type,
                reasoning=c.reasoning,
                position=c.position,
                context=c.context_type
            ) for c in hybrid_result.corrections_applied
        ]
        
        # Convert enhanced confidence scores
        enhanced_symbols = []
        for symbol in hybrid_result.enhanced_confidence.symbols:
            enhanced_symbols.append({
                "symbol": symbol.symbol,
                "confidence": symbol.confidence,
                "position": symbol.position,
                "was_corrected": any(c.original in symbol.symbol or symbol.symbol in c.corrected 
                                   for c in hybrid_result.corrections_applied),
                "original_confidence": symbol.confidence  # Could be enhanced with pre-correction data
            })
        
        enhanced_confidence = EnhancedConfidenceScores(
            overall=hybrid_result.enhanced_confidence.overall,
            symbols=enhanced_symbols,
            mathematical_validity=hybrid_result.confidence_analysis.mathematical_validity,
            symbol_confidence=hybrid_result.confidence_analysis.symbol_confidence,
            contextual_consistency=hybrid_result.confidence_analysis.contextual_consistency
        )
        
        # Convert confidence analysis
        confidence_analysis = ConfidenceAnalysisResult(
            overall_confidence=hybrid_result.confidence_analysis.overall_confidence,
            mathematical_validity=hybrid_result.confidence_analysis.mathematical_validity,
            symbol_confidence=hybrid_result.confidence_analysis.symbol_confidence,
            contextual_consistency=hybrid_result.confidence_analysis.contextual_consistency,
            risk_level=hybrid_result.confidence_analysis.risk_level.value,
            issues=[
                {
                    "type": issue.type,
                    "severity": issue.severity,
                    "description": issue.description,
                    "position": issue.position,
                    "confidence_impact": issue.confidence_impact
                } for issue in hybrid_result.confidence_analysis.issues
            ],
            recommendations=hybrid_result.confidence_analysis.recommendations,
            mathematical_context=hybrid_result.confidence_analysis.metadata.get('mathematical_context', [])
        )
        
        # Create response
        total_processing_time = int((time.time() - start_time) * 1000)
        
        return HybridOCRResponse(
            success=hybrid_result.success,
            recommended_for_use=hybrid_result.recommended_for_use,
            raw_latex=hybrid_result.raw_latex,
            raw_confidence_scores=hybrid_result.raw_confidence.model_dump(),
            raw_provider=hybrid_result.raw_provider,
            corrected_latex=hybrid_result.corrected_latex,
            enhanced_confidence_scores=enhanced_confidence,
            confidence_analysis=confidence_analysis,
            correction_summary=CorrectionSummary(
                corrections_applied=corrections_applied,
                corrections_skipped=[],  # Would need to track skipped corrections
                total_confidence=hybrid_result.confidence_analysis.overall_confidence,
                needs_manual_review=hybrid_result.metadata.manual_review_required
            ),
            structural_validation=StructuralValidation(
                is_valid=hybrid_result.structural_validation.is_valid,
                syntax_errors=hybrid_result.structural_validation.syntax_errors,
                structure_score=hybrid_result.structural_validation.structure_score,
                repairs_applied=hybrid_result.structural_validation.repairs_applied
            ),
            metadata=ProcessingMetadata(
                processing_time_ms=hybrid_result.metadata.processing_time_ms,
                stages_completed=[ProcessingStage(stage) for stage in hybrid_result.metadata.stages_completed],
                confidence_before=hybrid_result.metadata.confidence_before,
                confidence_after=hybrid_result.metadata.confidence_after,
                corrections_count=hybrid_result.metadata.corrections_count,
                risk_level_before=hybrid_result.metadata.risk_level_before,
                risk_level_after=hybrid_result.metadata.risk_level_after,
                validation_passed=hybrid_result.metadata.validation_passed,
                manual_review_required=hybrid_result.metadata.manual_review_required,
                reasoning=hybrid_result.metadata.reasoning,
                provider=hybrid_result.raw_provider
            ),
            processing_time_ms=total_processing_time,
            equation_id=standard_result.equation_id,
            error_message=hybrid_result.error_message
        )
    
    async def _save_correction_records(
        self,
        equation_id: UUID,
        hybrid_result: HybridOCRResult,
        session: AsyncSession
    ) -> None:
        """Save correction records to database for analytics and learning."""
        try:
            from app.models.database import CorrectionRecord
            
            for correction in hybrid_result.corrections_applied:
                correction_record = CorrectionRecord(
                    equation_id=equation_id,
                    correction_type=correction.context_type,
                    original_text=correction.original,
                    corrected_text=correction.corrected,
                    confidence=int(correction.confidence * 100),  # Store as integer 0-100
                    position_start=correction.position[0] if correction.position else None,
                    position_end=correction.position[1] if correction.position else None,
                    reasoning=correction.reasoning,
                    applied=True
                )
                session.add(correction_record)
            
            await session.commit()
            
            logger.debug("correction_records_saved", 
                        equation_id=str(equation_id),
                        corrections_count=len(hybrid_result.corrections_applied))
            
        except Exception as e:
            logger.error("failed_to_save_correction_records", 
                        error=str(e), 
                        equation_id=str(equation_id))
            await session.rollback()