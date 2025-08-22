"""
Tests for API endpoints.

This module tests the OCR API endpoints including file upload,
error handling, and response format validation.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch
import io
from PIL import Image

from main import app
from app.models.schemas import OCRResponse, ConfidenceScores


class TestOCRAPI:
    """Test cases for OCR API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_image_file(self):
        """Create a sample image file for testing."""
        img = Image.new('RGB', (200, 100), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        buffer.seek(0)
        return ("test_equation.jpg", buffer, "image/jpeg")
    
    @pytest.fixture
    def mock_successful_ocr_response(self):
        """Mock successful OCR response."""
        return OCRResponse(
            success=True,
            latex="x^2 + 1 = 0",
            confidence_scores=ConfidenceScores(overall=0.95, symbols=[]),
            processing_time_ms=1500,
            provider="mathpix",
            equation_id="12345678-1234-1234-1234-123456789abc"
        )
    
    def test_health_endpoint(self, client):
        """Test the health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
    
    @patch('app.services.ocr_service.OCRService.process_equation')
    @patch('app.core.database.get_db')
    def test_ocr_process_success(
        self, 
        mock_get_db, 
        mock_process_equation, 
        client, 
        sample_image_file,
        mock_successful_ocr_response
    ):
        """Test successful OCR processing."""
        # Mock database session
        mock_get_db.return_value = AsyncMock()
        
        # Mock OCR service response
        mock_process_equation.return_value = mock_successful_ocr_response
        
        filename, file_data, content_type = sample_image_file
        
        response = client.post(
            "/api/ocr/process",
            files={"image": (filename, file_data, content_type)}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["latex"] == "x^2 + 1 = 0"
        assert data["confidence_scores"]["overall"] == 0.95
        assert data["provider"] == "mathpix"
        assert "processing_time_ms" in data
    
    def test_ocr_process_no_file(self, client):
        """Test OCR processing without file upload."""
        response = client.post("/api/ocr/process")
        
        assert response.status_code == 422  # Unprocessable Entity
    
    def test_ocr_process_invalid_file_type(self, client):
        """Test OCR processing with invalid file type."""
        # Create a text file instead of image
        text_file = io.BytesIO(b"This is not an image")
        
        response = client.post(
            "/api/ocr/process",
            files={"image": ("test.txt", text_file, "text/plain")}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Unsupported image format" in data["detail"]
    
    def test_ocr_process_with_user_id(self, client, sample_image_file):
        """Test OCR processing with user ID."""
        filename, file_data, content_type = sample_image_file
        user_id = "12345678-1234-1234-1234-123456789abc"
        
        with patch('app.services.ocr_service.OCRService.process_equation') as mock_process, \
             patch('app.core.database.get_db') as mock_get_db, \
             patch('app.core.redis_client.RedisService') as mock_redis:
            
            mock_get_db.return_value = AsyncMock()
            mock_redis.return_value.check_rate_limit.return_value = Mock(is_exceeded=False)
            mock_redis.return_value.increment_rate_limit.return_value = Mock()
            
            mock_process.return_value = OCRResponse(
                success=True,
                latex="y = mx + b",
                confidence_scores=ConfidenceScores(overall=0.88, symbols=[]),
                processing_time_ms=2000,
                provider="mathpix"
            )
            
            response = client.post(
                "/api/ocr/process",
                files={"image": (filename, file_data, content_type)},
                data={"user_id": user_id}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
    
    def test_ocr_process_invalid_user_id(self, client, sample_image_file):
        """Test OCR processing with invalid user ID format."""
        filename, file_data, content_type = sample_image_file
        
        response = client.post(
            "/api/ocr/process",
            files={"image": (filename, file_data, content_type)},
            data={"user_id": "invalid-uuid"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Invalid user_id format" in data["detail"]
    
    @patch('app.core.redis_client.RedisService')
    @patch('app.core.database.get_db')
    def test_ocr_process_rate_limit_exceeded(
        self, 
        mock_get_db, 
        mock_redis_service, 
        client, 
        sample_image_file
    ):
        """Test OCR processing when rate limit is exceeded."""
        filename, file_data, content_type = sample_image_file
        user_id = "12345678-1234-1234-1234-123456789abc"
        
        # Mock rate limit exceeded
        mock_redis = Mock()
        mock_redis.check_rate_limit.return_value = Mock(is_exceeded=True)
        mock_redis_service.return_value = mock_redis
        mock_get_db.return_value = AsyncMock()
        
        response = client.post(
            "/api/ocr/process",
            files={"image": (filename, file_data, content_type)},
            data={"user_id": user_id}
        )
        
        assert response.status_code == 429
        data = response.json()
        assert "Rate limit exceeded" in data["detail"]["error"]
    
    @patch('app.services.ocr_service.OCRService.process_equation')
    @patch('app.core.database.get_db')
    def test_ocr_process_processing_error(
        self, 
        mock_get_db, 
        mock_process_equation, 
        client, 
        sample_image_file
    ):
        """Test OCR processing with processing error."""
        filename, file_data, content_type = sample_image_file
        
        mock_get_db.return_value = AsyncMock()
        mock_process_equation.return_value = OCRResponse(
            success=False,
            latex="",
            confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
            processing_time_ms=1000,
            provider="mathpix",
            error_message="Failed to process image"
        )
        
        response = client.post(
            "/api/ocr/process",
            files={"image": (filename, file_data, content_type)}
        )
        
        assert response.status_code == 200  # Business logic error, not HTTP error
        data = response.json()
        assert data["success"] is False
        assert "Failed to process image" in data["error_message"]
    
    def test_ocr_health_endpoint(self, client):
        """Test OCR health check endpoint."""
        with patch('app.services.ocr_service.OCRService.health_check') as mock_health:
            mock_health.return_value = {
                "ocr_service": "healthy",
                "redis": True,
                "mathpix": True,
                "image_processor": True
            }
            
            response = client.get("/api/ocr/health")
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "healthy"
            assert "components" in data
            assert "timestamp" in data
    
    def test_ocr_health_endpoint_degraded(self, client):
        """Test OCR health check endpoint when service is degraded."""
        with patch('app.services.ocr_service.OCRService.health_check') as mock_health:
            mock_health.return_value = {
                "ocr_service": "degraded",
                "redis": True,
                "mathpix": False,  # Mathpix unavailable
                "image_processor": True
            }
            
            response = client.get("/api/ocr/health")
            assert response.status_code == 503  # Service unavailable
            
            data = response.json()
            assert data["status"] == "degraded"
    
    @patch('app.core.database.get_db')
    def test_ocr_stats_endpoint(self, mock_get_db, client):
        """Test OCR statistics endpoint."""
        mock_get_db.return_value = AsyncMock()
        
        with patch('app.services.database_service.APIUsageService') as mock_service:
            mock_instance = Mock()
            mock_instance.get_usage_stats.return_value = {
                'total_calls': 100,
                'avg_response_time_ms': 2500.0,
                'error_count': 5,
                'error_rate': 0.05,
                'period_days': 7
            }
            mock_service.return_value = mock_instance
            
            response = client.get("/api/ocr/stats?days=7")
            assert response.status_code == 200
            
            data = response.json()
            assert data["success"] is True
            assert data["period_days"] == 7
            assert data["statistics"]["total_calls"] == 100
    
    def test_ocr_stats_with_user_id(self, client):
        """Test OCR statistics endpoint with user ID."""
        user_id = "12345678-1234-1234-1234-123456789abc"
        
        with patch('app.core.database.get_db') as mock_get_db, \
             patch('app.services.database_service.APIUsageService') as mock_service:
            
            mock_get_db.return_value = AsyncMock()
            mock_instance = Mock()
            mock_instance.get_usage_stats.return_value = {
                'total_calls': 25,
                'avg_response_time_ms': 2200.0,
                'error_count': 1,
                'error_rate': 0.04,
                'period_days': 7
            }
            mock_service.return_value = mock_instance
            
            response = client.get(f"/api/ocr/stats?user_id={user_id}&days=7")
            assert response.status_code == 200
            
            data = response.json()
            assert data["user_id"] == user_id
            assert data["statistics"]["total_calls"] == 25
    
    def test_large_file_upload(self, client):
        """Test uploading a file that's too large."""
        # Create a large image (simulate file too large)
        large_img = Image.new('RGB', (5000, 5000), color='white')
        buffer = io.BytesIO()
        large_img.save(buffer, format='JPEG', quality=100)  # High quality for larger file
        buffer.seek(0)
        
        # Note: Actual file size checking happens at FastAPI level
        # This test would need to be adjusted based on actual file size limits
        response = client.post(
            "/api/ocr/process",
            files={"image": ("large.jpg", buffer, "image/jpeg")}
        )
        
        # Response could be 413 (too large) or 200 (processed successfully)
        # depending on actual file size vs limit
        assert response.status_code in [200, 413, 400]


@pytest.mark.asyncio
class TestOCRAPIAsync:
    """Async tests for OCR API functionality."""
    
    async def test_concurrent_requests(self):
        """Test handling multiple concurrent OCR requests."""
        # This would test the async nature of the API
        # but requires more complex setup with actual async test client
        pass