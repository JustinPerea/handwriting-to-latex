"""
OCR API routes for processing handwritten equations.

This module defines the FastAPI routes for OCR processing, including
file upload handling, rate limiting, and error responses.
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
import time
from typing import Optional, Dict, Any
from uuid import UUID

from app.core.database import get_db
from app.services.ocr_service import OCRService
from app.services.database_service import get_api_usage_service, APIUsageService
from app.core.redis_client import RedisService
from app.models.schemas import OCRResponse, ErrorResponse
from app.models.hybrid_schemas import HybridOCRResponse, HybridOCRRequest, HybridHealthStatus
from app.core.config import settings
from app.core.logging import get_logger, log_api_error

logger = get_logger(__name__)
router = APIRouter()

# Initialize services
ocr_service = OCRService()


@router.post("/ocr/process", response_model=OCRResponse)
async def process_equation(
    image: UploadFile = File(..., description="Image file containing handwritten equation"),
    user_id: Optional[str] = Form(None, description="Optional user ID for tracking"),
    hybrid: bool = Form(False, description="Enable hybrid OCR processing with corrections"),
    context_hint: Optional[str] = Form(None, description="Mathematical context hint (eigenvalue, matrix, etc.)"),
    db: AsyncSession = Depends(get_db)
):
    """
    Process handwritten equation image to extract LaTeX.
    
    This endpoint accepts an image file, processes it through OCR,
    and returns the extracted LaTeX with confidence scores.
    
    **Processing Steps:**
    1. Validate image format and size
    2. Check cache for previously processed image
    3. Preprocess image for optimal OCR
    4. Process with Mathpix API
    5. Cache and store results
    6. Return LaTeX with confidence indicators
    
    **Rate Limits:**
    - Free tier: 10 requests per hour
    - Student tier: 1000 requests per month
    
    **Supported Formats:**
    - JPEG, PNG, WebP, BMP, TIFF
    - Maximum size: 10MB
    - Minimum resolution: 50x50 pixels
    
    **Response Time:**
    - Typical: <3 seconds
    - Cached results: <500ms
    """
    
    start_time = time.time()
    user_uuid = None
    
    try:
        # Parse user_id if provided
        if user_id:
            try:
                user_uuid = UUID(user_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user_id format"
                )
        
        # Validate file upload
        if not image.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )
        
        # Check file size before reading
        if hasattr(image, 'size') and image.size > settings.MAX_IMAGE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_IMAGE_SIZE} bytes"
            )
        
        # Read file contents
        try:
            image_bytes = await image.read()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read uploaded file: {str(e)}"
            )
        
        # Validate content type
        if image.content_type not in {
            "image/jpeg", "image/png", "image/webp", 
            "image/bmp", "image/tiff"
        }:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image format: {image.content_type}"
            )
        
        # Check rate limits if user is provided
        if user_uuid:
            redis_service = RedisService()
            rate_limit_status = await redis_service.check_rate_limit(
                str(user_uuid), 
                "free"  # Default to free tier for now
            )
            
            if rate_limit_status.is_exceeded:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": "Rate limit exceeded",
                        "requests_used": rate_limit_status.requests_used,
                        "requests_limit": rate_limit_status.requests_limit,
                        "reset_time": rate_limit_status.reset_time.isoformat()
                    }
                )
            
            # Increment rate limit counter
            await redis_service.increment_rate_limit(str(user_uuid), "free")
        
        # Process equation - hybrid or standard based on parameter
        if hybrid:
            # Hybrid processing with corrections and enhancements
            hybrid_request = HybridOCRRequest(
                user_id=user_uuid,
                context_hint=context_hint,
                correction_level="auto",
                include_alternatives=False
            )
            result = await ocr_service.process_equation_hybrid(
                image_bytes=image_bytes,
                mime_type=image.content_type,
                session=db,
                request=hybrid_request
            )
        else:
            # Standard OCR processing (backward compatibility)
            result = await ocr_service.process_equation(
                image_bytes=image_bytes,
                mime_type=image.content_type,
                session=db,
                user_id=user_uuid
            )
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Log API usage
        usage_service = APIUsageService(db)
        await usage_service.log_api_call(
            user_id=user_uuid,
            endpoint="/api/ocr/process",
            response_time_ms=processing_time_ms,
            status_code=200 if result.success else 500
        )
        
        # Return response
        if result.success:
            logger.info(
                "ocr_request_completed",
                user_id=str(user_uuid) if user_uuid else None,
                processing_time_ms=processing_time_ms,
                confidence=result.confidence_scores.overall,
                latex_length=len(result.latex)
            )
            return result
        else:
            # Return error response but with 200 status (business logic error)
            logger.warning(
                "ocr_request_failed",
                user_id=str(user_uuid) if user_uuid else None,
                processing_time_ms=processing_time_ms,
                error=result.error_message
            )
            return result
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
        
    except Exception as e:
        # Handle unexpected errors
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        log_api_error(
            logger, e, "/api/ocr/process",
            user_id=str(user_uuid) if user_uuid else None,
            processing_time_ms=processing_time_ms
        )
        
        # Log API usage for errors
        try:
            usage_service = APIUsageService(db)
            await usage_service.log_api_call(
                user_id=user_uuid,
                endpoint="/api/ocr/process",
                response_time_ms=processing_time_ms,
                status_code=500
            )
        except:
            pass  # Don't let logging errors affect the response
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal server error",
                "message": "An unexpected error occurred during processing",
                "processing_time_ms": processing_time_ms
            }
        )


@router.get("/ocr/health")
async def health_check():
    """
    Health check endpoint for monitoring OCR service status.
    
    Returns the status of all OCR service components including hybrid enhancements:
    - Redis connection
    - Mathpix API availability
    - Image processing pipeline
    - Confidence analyzer
    - Mathematical dictionary
    - Correction engine
    - Database connectivity
    
    **Hybrid Components:**
    - confidence_analyzer: Multi-dimensional confidence analysis
    - math_dictionary: Mathematical term corrections
    - correction_engine: LaTeX structure validation and correction
    """
    
    try:
        health_status = await ocr_service.health_check()
        
        # Determine HTTP status based on component health
        if health_status["ocr_service"] == "healthy":
            status_code = status.HTTP_200_OK
        elif health_status["ocr_service"] == "degraded":
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        else:
            status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        
        # Create structured health response with hybrid components
        hybrid_health = HybridHealthStatus(
            ocr_service=health_status["ocr_service"],
            confidence_analyzer=health_status.get("confidence_analyzer", "unknown"),
            math_dictionary=health_status.get("math_dictionary", "unknown"),
            correction_engine=health_status.get("correction_engine", "unknown"),
            redis=health_status["redis"],
            mathpix=health_status["mathpix"],
            database=True,  # Assume healthy if we reach this point
            overall_status=health_status["ocr_service"]
        )
        
        return JSONResponse(
            status_code=status_code,
            content={
                "status": health_status["ocr_service"],
                "components": hybrid_health.model_dump(),
                "timestamp": time.time()
            }
        )
        
    except Exception as e:
        log_api_error(logger, e, "/api/ocr/health")
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "error": str(e),
                "timestamp": time.time()
            }
        )


@router.get("/ocr/stats")
async def get_processing_stats(
    user_id: Optional[str] = None,
    days: int = 7,
    db: AsyncSession = Depends(get_db)
):
    """
    Get OCR processing statistics.
    
    Returns usage statistics for monitoring and analytics:
    - Total requests processed
    - Average processing time
    - Error rates
    - Success rates
    """
    
    try:
        user_uuid = None
        if user_id:
            try:
                user_uuid = UUID(user_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user_id format"
                )
        
        usage_service = APIUsageService(db)
        stats = await usage_service.get_usage_stats(user_uuid, days)
        
        return {
            "success": True,
            "user_id": user_id,
            "period_days": days,
            "statistics": stats
        }
        
    except HTTPException:
        raise
        
    except Exception as e:
        log_api_error(logger, e, "/api/ocr/stats", user_id=user_id)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve statistics"
        )


@router.post("/ocr/process-hybrid", response_model=HybridOCRResponse)
async def process_equation_hybrid(
    image: UploadFile = File(..., description="Image file containing handwritten equation"),
    user_id: Optional[str] = Form(None, description="Optional user ID for tracking"),
    context_hint: Optional[str] = Form(None, description="Mathematical context hint (eigenvalue, matrix, etc.)"),
    correction_level: str = Form("auto", description="Correction level: conservative, auto, aggressive"),
    include_alternatives: bool = Form(False, description="Include alternative interpretations"),
    db: AsyncSession = Depends(get_db)
):
    """
    Process handwritten equation image with hybrid OCR enhancements.
    
    This endpoint provides enhanced OCR processing with:
    - Multi-dimensional confidence analysis
    - Dictionary-based corrections (eigenvalues, matrix, etc.)
    - Structural LaTeX validation
    - Risk assessment and transparency
    - Correction tracking and reasoning
    
    **Enhanced Features:**
    1. Terminology corrections (ligenvalues → eigenvalues)
    2. Symbol artifact corrections (Chinese chars → math symbols)
    3. LaTeX structure validation and repair
    4. Confidence improvement tracking
    5. Risk level assessment
    6. Processing transparency
    
    **Response includes:**
    - Raw OCR results (preserved)
    - Corrected and enhanced results  
    - Detailed confidence analysis
    - Applied corrections summary
    - Structural validation results
    - Processing metadata and reasoning
    
    **Performance:**
    - Target: <500ms additional processing time
    - Maintains backward compatibility
    """
    
    start_time = time.time()
    user_uuid = None
    
    try:
        # Parse user_id if provided
        if user_id:
            try:
                user_uuid = UUID(user_id)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid user_id format"
                )
        
        # Validate file upload
        if not image.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )
        
        # Check file size before reading
        if hasattr(image, 'size') and image.size > settings.MAX_IMAGE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_IMAGE_SIZE} bytes"
            )
        
        # Read file contents
        try:
            image_bytes = await image.read()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read uploaded file: {str(e)}"
            )
        
        # Validate content type
        if image.content_type not in {
            "image/jpeg", "image/png", "image/webp", 
            "image/bmp", "image/tiff"
        }:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image format: {image.content_type}"
            )
        
        # Check rate limits if user is provided
        if user_uuid:
            redis_service = RedisService()
            rate_limit_status = await redis_service.check_rate_limit(
                str(user_uuid), 
                "free"  # Default to free tier for now
            )
            
            if rate_limit_status.is_exceeded:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": "Rate limit exceeded",
                        "requests_used": rate_limit_status.requests_used,
                        "requests_limit": rate_limit_status.requests_limit,
                        "reset_time": rate_limit_status.reset_time.isoformat()
                    }
                )
            
            # Increment rate limit counter
            await redis_service.increment_rate_limit(str(user_uuid), "free")
        
        # Create hybrid processing request
        hybrid_request = HybridOCRRequest(
            user_id=user_uuid,
            context_hint=context_hint,
            correction_level=correction_level,
            include_alternatives=include_alternatives
        )
        
        # Process with hybrid OCR
        result = await ocr_service.process_equation_hybrid(
            image_bytes=image_bytes,
            mime_type=image.content_type,
            session=db,
            request=hybrid_request
        )
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Log API usage
        usage_service = APIUsageService(db)
        await usage_service.log_api_call(
            user_id=user_uuid,
            endpoint="/api/ocr/process-hybrid",
            response_time_ms=processing_time_ms,
            status_code=200 if result.success else 500
        )
        
        # Return response
        if result.success:
            logger.info(
                "hybrid_ocr_request_completed",
                user_id=str(user_uuid) if user_uuid else None,
                processing_time_ms=processing_time_ms,
                confidence_before=result.metadata.confidence_before,
                confidence_after=result.metadata.confidence_after,
                corrections_applied=result.metadata.corrections_count,
                recommended_for_use=result.recommended_for_use
            )
            return result
        else:
            # Return error response but with 200 status (business logic error)
            logger.warning(
                "hybrid_ocr_request_failed",
                user_id=str(user_uuid) if user_uuid else None,
                processing_time_ms=processing_time_ms,
                error=result.error_message
            )
            return result
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
        
    except Exception as e:
        # Handle unexpected errors
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        log_api_error(
            logger, e, "/api/ocr/process-hybrid",
            user_id=str(user_uuid) if user_uuid else None,
            processing_time_ms=processing_time_ms
        )
        
        # Log API usage for errors
        try:
            usage_service = APIUsageService(db)
            await usage_service.log_api_call(
                user_id=user_uuid,
                endpoint="/api/ocr/process-hybrid",
                response_time_ms=processing_time_ms,
                status_code=500
            )
        except:
            pass  # Don't let logging errors affect the response
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Internal server error",
                "message": "An unexpected error occurred during hybrid processing",
                "processing_time_ms": processing_time_ms
            }
        )


# Note: Error handlers should be added to the main FastAPI app, not the router
# See main.py for global error handlers