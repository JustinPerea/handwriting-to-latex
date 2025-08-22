"""
Mathpix Convert API client for comparison testing.

This module provides an alternate client implementation to test the Convert API
endpoints against our current Text API implementation for comparison purposes.
"""

import httpx
import base64
import asyncio
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from app.core.config import settings
from app.core.logging import get_logger, log_api_error
from app.models.schemas import ConfidenceScores, SymbolConfidence

logger = get_logger(__name__)


@dataclass
class ConvertAPIResult:
    """Result from Convert API processing."""
    latex: str
    confidence_scores: ConfidenceScores
    processing_time_ms: int
    success: bool
    api_endpoint: str
    response_format: str
    error_message: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None


class ConvertAPIError(Exception):
    """Base exception for Convert API errors."""
    pass


class ConvertAPIClient:
    """Client for testing various Mathpix Convert API endpoints."""
    
    def __init__(self):
        self.app_id = settings.MATHPIX_APP_ID
        self.app_key = settings.MATHPIX_APP_KEY
        self.base_url = "https://api.mathpix.com"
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
    
    def _parse_response(self, response_data: Dict[str, Any], processing_time_ms: int,
                      api_endpoint: str, response_format: str) -> ConvertAPIResult:
        """Parse API response into ConvertAPIResult."""
        
        # Extract LaTeX content with multiple fallback strategies
        latex = ""
        
        # Primary extraction methods
        if "latex_styled" in response_data:
            latex = response_data["latex_styled"]
        elif "latex" in response_data:
            latex = response_data["latex"]
        elif "text" in response_data:
            latex = response_data["text"]
        elif "mathml" in response_data:
            latex = response_data["mathml"]
        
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
        
        # Try to extract confidence from detection_list if available
        if "detection_list" in response_data and not symbols:
            for detection in response_data["detection_list"]:
                if "confidence" in detection:
                    overall_confidence = max(overall_confidence, detection.get("confidence", 0.0))
        
        confidence_scores = ConfidenceScores(
            overall=overall_confidence,
            symbols=symbols
        )
        
        return ConvertAPIResult(
            latex=latex,
            confidence_scores=confidence_scores,
            processing_time_ms=processing_time_ms,
            success=True,
            api_endpoint=api_endpoint,
            response_format=response_format,
            raw_response=response_data
        )
    
    async def process_with_text_api(self, image_bytes: bytes, mime_type: str = "image/jpeg",
                                  enable_handwriting_opts: bool = True) -> ConvertAPIResult:
        """
        Process image using v3/text endpoint with optimized handwriting parameters.
        
        Args:
            image_bytes: Raw image data
            mime_type: MIME type of the image
            enable_handwriting_opts: Enable handwriting-specific optimizations
            
        Returns:
            ConvertAPIResult with processing results
        """
        
        if not self.app_id or not self.app_key:
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                api_endpoint="v3/text",
                response_format="standard",
                error_message="API credentials not configured"
            )
        
        start_time = asyncio.get_event_loop().time()
        endpoint = f"{self.base_url}/v3/text"
        
        try:
            image_data_url = self._encode_image(image_bytes, mime_type)
            
            # Optimized payload for handwriting recognition
            payload = {
                "src": image_data_url,
                "formats": ["latex_styled", "text", "mathml"],
                "metadata": {
                    "include_geometry": True,
                    "include_confidence": True,
                    "include_line_data": True,
                    "include_word_data": True
                }
            }
            
            # Add handwriting-specific optimizations
            if enable_handwriting_opts:
                payload["data_options"] = {
                    "include_asciimath": True,
                    "include_latex": True
                }
                # Enable spell check for handwriting (if supported)
                payload["enable_spell_check"] = True
            
            response = await self._make_request(endpoint, payload)
            
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            result = self._parse_response(response, processing_time_ms, "v3/text", "optimized")
            
            logger.info(
                "convert_api_text_success",
                processing_time_ms=processing_time_ms,
                confidence=result.confidence_scores.overall,
                latex_length=len(result.latex)
            )
            
            return result
            
        except Exception as e:
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            log_api_error(logger, e, "convert_api_text", processing_time_ms=processing_time_ms)
            
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=processing_time_ms,
                success=False,
                api_endpoint="v3/text",
                response_format="optimized",
                error_message=str(e)
            )
    
    async def process_with_strokes_api(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> ConvertAPIResult:
        """
        Test processing with v3/strokes endpoint (primarily for digital ink).
        Note: This may not work well with regular images since it's designed for stroke data.
        """
        
        if not self.app_id or not self.app_key:
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                api_endpoint="v3/strokes",
                response_format="digital_ink",
                error_message="API credentials not configured"
            )
        
        start_time = asyncio.get_event_loop().time()
        endpoint = f"{self.base_url}/v3/strokes"
        
        try:
            image_data_url = self._encode_image(image_bytes, mime_type)
            
            # Note: This is primarily designed for stroke data, not images
            payload = {
                "src": image_data_url,
                "formats": ["latex_styled", "text"]
            }
            
            response = await self._make_request(endpoint, payload)
            
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            result = self._parse_response(response, processing_time_ms, "v3/strokes", "digital_ink")
            
            logger.info(
                "convert_api_strokes_success",
                processing_time_ms=processing_time_ms,
                confidence=result.confidence_scores.overall,
                latex_length=len(result.latex)
            )
            
            return result
            
        except Exception as e:
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            log_api_error(logger, e, "convert_api_strokes", processing_time_ms=processing_time_ms)
            
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=processing_time_ms,
                success=False,
                api_endpoint="v3/strokes",
                response_format="digital_ink",
                error_message=str(e)
            )
    
    async def process_with_batch_api(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> ConvertAPIResult:
        """
        Test processing with v3/batch endpoint for comparison.
        This processes multiple images but we'll test with a single image.
        """
        
        if not self.app_id or not self.app_key:
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=0,
                success=False,
                api_endpoint="v3/batch",
                response_format="batch",
                error_message="API credentials not configured"
            )
        
        start_time = asyncio.get_event_loop().time()
        endpoint = f"{self.base_url}/v3/batch"
        
        try:
            image_data_url = self._encode_image(image_bytes, mime_type)
            
            # Batch API expects a list of images
            payload = {
                "urls": [image_data_url],
                "formats": ["latex_styled", "text"],
                "metadata": {
                    "include_confidence": True
                }
            }
            
            response = await self._make_request(endpoint, payload)
            
            # Extract first result from batch response
            if isinstance(response, list) and len(response) > 0:
                response = response[0]
            elif "results" in response and len(response["results"]) > 0:
                response = response["results"][0]
            
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            result = self._parse_response(response, processing_time_ms, "v3/batch", "batch")
            
            logger.info(
                "convert_api_batch_success",
                processing_time_ms=processing_time_ms,
                confidence=result.confidence_scores.overall,
                latex_length=len(result.latex)
            )
            
            return result
            
        except Exception as e:
            end_time = asyncio.get_event_loop().time()
            processing_time_ms = int((end_time - start_time) * 1000)
            
            log_api_error(logger, e, "convert_api_batch", processing_time_ms=processing_time_ms)
            
            return ConvertAPIResult(
                latex="",
                confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
                processing_time_ms=processing_time_ms,
                success=False,
                api_endpoint="v3/batch",
                response_format="batch",
                error_message=str(e)
            )
    
    async def _make_request(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make API request with error handling."""
        
        if not self.client:
            self.client = httpx.AsyncClient(timeout=30.0)
        
        response = await self.client.post(
            url,
            json=payload,
            headers=self._get_headers()
        )
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 401:
            raise ConvertAPIError("Invalid API credentials")
        elif response.status_code == 429:
            raise ConvertAPIError("Rate limit exceeded")
        else:
            error_data = response.json() if response.content else {}
            error_message = error_data.get("error", f"HTTP {response.status_code}")
            raise ConvertAPIError(f"API error: {error_message}")
    
    async def test_all_endpoints(self, image_bytes: bytes, mime_type: str = "image/jpeg") -> List[ConvertAPIResult]:
        """Test all available endpoints with the same image for comparison."""
        
        results = []
        
        # Test standard v3/text with optimizations
        text_result = await self.process_with_text_api(image_bytes, mime_type, enable_handwriting_opts=True)
        results.append(text_result)
        
        # Test v3/strokes (may not work well with regular images)
        strokes_result = await self.process_with_strokes_api(image_bytes, mime_type)
        results.append(strokes_result)
        
        # Test v3/batch
        batch_result = await self.process_with_batch_api(image_bytes, mime_type)
        results.append(batch_result)
        
        return results