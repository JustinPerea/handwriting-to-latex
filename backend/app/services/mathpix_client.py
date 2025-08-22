"""
Mathpix API client for OCR processing.

This module provides an async HTTP client for interacting with the Mathpix API
to convert handwritten mathematical equations to LaTeX format.
"""

import httpx
import base64
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass

from app.core.config import settings
from app.core.logging import get_logger, log_api_error
from app.models.schemas import ConfidenceScores, SymbolConfidence

logger = get_logger(__name__)


@dataclass
class MathpixResult:
    """Result from Mathpix API processing."""
    latex: str
    confidence_scores: ConfidenceScores
    processing_time_ms: int
    success: bool
    error_message: Optional[str] = None


class MathpixAPIError(Exception):
    """Base exception for Mathpix API errors."""
    pass


class MathpixRateLimitError(MathpixAPIError):
    """Raised when Mathpix API rate limit is exceeded."""
    pass


class MathpixAuthenticationError(MathpixAPIError):
    """Raised when Mathpix API authentication fails."""
    pass


class MathpixClient:
    """Async client for Mathpix OCR API."""
    
    def __init__(self):
        self.app_id = settings.MATHPIX_APP_ID
        self.app_key = settings.MATHPIX_APP_KEY
        self.api_url = settings.MATHPIX_API_URL
        self.client = None
        
        if not self.app_id or not self.app_key:
            logger.warning("Mathpix credentials not configured")
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.client = httpx.AsyncClient(timeout=30.0)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.client:
            await self.client.aclose()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for Mathpix API."""
        return {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "Content-Type": "application/json"
        }
    
    def _encode_image(self, image_bytes: bytes, mime_type: str) -> str:
        """Encode image bytes to base64 data URL."""
        b64_image = base64.b64encode(image_bytes).decode('utf-8')
        return f"data:{mime_type};base64,{b64_image}"
    
    def _parse_response(self, response_data: Dict[str, Any], processing_time_ms: int) -> MathpixResult:
        """Parse Mathpix API response into MathpixResult."""
        
        # Extract LaTeX content
        latex = response_data.get("latex_styled", "")
        if not latex:
            latex = response_data.get("text", "")
        
        # Extract confidence scores
        overall_confidence = response_data.get("confidence", 0.0)
        
        # Parse symbol-level confidence if available
        symbols = []
        if "symbols" in response_data:
            for symbol_data in response_data["symbols"]:
                symbol = SymbolConfidence(
                    symbol=symbol_data.get("symbol", ""),
                    confidence=symbol_data.get("confidence", 0.0),
                    position=symbol_data.get("bbox", [0, 0, 0, 0])
                )
                symbols.append(symbol)
        
        confidence_scores = ConfidenceScores(
            overall=overall_confidence,
            symbols=symbols
        )
        
        return MathpixResult(
            latex=latex,
            confidence_scores=confidence_scores,
            processing_time_ms=processing_time_ms,
            success=True
        )
    
    async def process_image(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> MathpixResult:
        """
        Process image through Mathpix API to extract LaTeX.
        
        Args:
            image_bytes: Raw image data
            mime_type: MIME type of the image
            
        Returns:
            MathpixResult with LaTeX and confidence scores
            
        Raises:
            MathpixAPIError: If API request fails
        """
        
        if not self.app_id or not self.app_key:
            return MathpixResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                error_message="Mathpix API credentials not configured"
            )
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Prepare request payload
            image_data_url = self._encode_image(image_bytes, mime_type)
            
            payload = {
                "src": image_data_url,
                "formats": ["latex_styled", "text"],
                "metadata": {
                    "include_geometry": True,
                    "include_confidence": True
                }
            }
            
            # Make API request with retry logic
            response = await self._make_request_with_retry(payload)
            
            # Calculate processing time
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            # Parse and return result
            result = self._parse_response(response, processing_time_ms)
            
            logger.info(
                "mathpix_api_success",
                processing_time_ms=processing_time_ms,
                confidence=result.confidence_scores.overall,
                latex_length=len(result.latex)
            )
            
            return result
            
        except Exception as e:
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            log_api_error(logger, e, "mathpix_api", processing_time_ms=processing_time_ms)
            
            return MathpixResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=processing_time_ms,
                success=False,
                error_message=str(e)
            )
    
    async def _make_request_with_retry(self, payload: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """Make API request with exponential backoff retry logic."""
        
        for attempt in range(max_retries):
            try:
                if not self.client:
                    self.client = httpx.AsyncClient(timeout=30.0)
                
                response = await self.client.post(
                    self.api_url,
                    json=payload,
                    headers=self._get_headers()
                )
                
                # Handle different response status codes
                if response.status_code == 200:
                    return response.json()
                
                elif response.status_code == 401:
                    raise MathpixAuthenticationError("Invalid Mathpix API credentials")
                
                elif response.status_code == 429:
                    # Rate limit exceeded
                    retry_after = int(response.headers.get("Retry-After", 60))
                    if attempt < max_retries - 1:
                        logger.warning(
                            "mathpix_rate_limit_retry",
                            attempt=attempt + 1,
                            retry_after=retry_after
                        )
                        await asyncio.sleep(min(retry_after, 60))  # Cap at 60 seconds
                        continue
                    else:
                        raise MathpixRateLimitError("Mathpix API rate limit exceeded")
                
                elif response.status_code >= 400:
                    error_data = response.json() if response.content else {}
                    error_message = error_data.get("error", f"HTTP {response.status_code}")
                    raise MathpixAPIError(f"Mathpix API error: {error_message}")
                
            except httpx.RequestError as e:
                if attempt < max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    delay = 2 ** attempt
                    logger.warning(
                        "mathpix_request_retry",
                        attempt=attempt + 1,
                        delay=delay,
                        error=str(e)
                    )
                    await asyncio.sleep(delay)
                    continue
                else:
                    raise MathpixAPIError(f"Network error: {str(e)}")
        
        raise MathpixAPIError("Max retries exceeded")
    
    async def health_check(self) -> bool:
        """Check if Mathpix API is accessible."""
        try:
            # Create a minimal test request
            test_image = base64.b64encode(b"test").decode()
            payload = {
                "src": f"data:image/jpeg;base64,{test_image}",
                "formats": ["text"]
            }
            
            if not self.client:
                self.client = httpx.AsyncClient(timeout=10.0)
            
            response = await self.client.post(
                self.api_url,
                json=payload,
                headers=self._get_headers()
            )
            
            # Even if the request fails due to invalid image,
            # a non-401/403 response means the API is accessible
            return response.status_code not in [401, 403]
            
        except Exception as e:
            logger.error("mathpix_health_check_failed", error=str(e))
            return False