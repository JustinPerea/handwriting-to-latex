"""
Tests for image processing functionality.

This module tests image validation, preprocessing, and optimization
to ensure proper handling of various image formats and edge cases.
"""

import pytest
import io
from PIL import Image
import numpy as np

from app.services.image_processor import ImageProcessor, ImageProcessingError
from app.models.schemas import ImageValidation


class TestImageProcessor:
    """Test cases for ImageProcessor class."""
    
    @pytest.fixture
    def sample_image_bytes(self):
        """Create a sample image for testing."""
        # Create a simple 100x100 RGB image
        img = Image.new('RGB', (100, 100), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        return buffer.getvalue()
    
    @pytest.fixture
    def large_image_bytes(self):
        """Create a large image for size testing."""
        # Create a 3000x3000 image (larger than max dimensions)
        img = Image.new('RGB', (3000, 3000), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        return buffer.getvalue()
    
    @pytest.fixture
    def small_image_bytes(self):
        """Create a too-small image for validation testing."""
        # Create a 30x30 image (smaller than minimum)
        img = Image.new('RGB', (30, 30), color='white')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        return buffer.getvalue()
    
    def test_validate_image_success(self, sample_image_bytes):
        """Test successful image validation."""
        validation = ImageProcessor.validate_image(sample_image_bytes, "image/jpeg")
        
        assert validation.is_valid
        assert validation.mime_type == "image/jpeg"
        assert validation.width == 100
        assert validation.height == 100
        assert validation.error_message is None
    
    def test_validate_image_unsupported_format(self, sample_image_bytes):
        """Test validation with unsupported MIME type."""
        validation = ImageProcessor.validate_image(sample_image_bytes, "image/gif")
        
        assert not validation.is_valid
        assert "Unsupported image type" in validation.error_message
    
    def test_validate_image_too_small(self, small_image_bytes):
        """Test validation with image too small."""
        validation = ImageProcessor.validate_image(small_image_bytes, "image/jpeg")
        
        assert not validation.is_valid
        assert "too small" in validation.error_message
    
    def test_validate_image_invalid_data(self):
        """Test validation with invalid image data."""
        validation = ImageProcessor.validate_image(b"invalid image data", "image/jpeg")
        
        assert not validation.is_valid
        assert "Invalid image format" in validation.error_message
    
    def test_extract_image_hash(self, sample_image_bytes):
        """Test image hash generation."""
        hash1 = ImageProcessor.extract_image_hash(sample_image_bytes)
        hash2 = ImageProcessor.extract_image_hash(sample_image_bytes)
        
        # Same image should produce same hash
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 hex string length
        
        # Different image should produce different hash
        different_img = Image.new('RGB', (100, 100), color='black')
        buffer = io.BytesIO()
        different_img.save(buffer, format='JPEG')
        different_bytes = buffer.getvalue()
        
        hash3 = ImageProcessor.extract_image_hash(different_bytes)
        assert hash1 != hash3
    
    def test_preprocess_image_success(self, sample_image_bytes):
        """Test successful image preprocessing."""
        result = ImageProcessor.preprocess_image(sample_image_bytes, "image/jpeg")
        
        assert result.image_bytes is not None
        assert result.mime_type == "image/jpeg"
        assert result.width > 0
        assert result.height > 0
        assert result.file_size > 0
        assert len(result.image_hash) == 64
        assert result.processing_time_ms >= 0
    
    def test_preprocess_image_resize(self, large_image_bytes):
        """Test image resizing during preprocessing."""
        result = ImageProcessor.preprocess_image(large_image_bytes, "image/jpeg")
        
        # Image should be resized to within max dimensions
        assert result.width <= 2560
        assert result.height <= 1920
        
        # Should maintain aspect ratio
        original_img = Image.open(io.BytesIO(large_image_bytes))
        original_ratio = original_img.width / original_img.height
        processed_ratio = result.width / result.height
        
        # Allow small difference due to rounding
        assert abs(original_ratio - processed_ratio) < 0.01
    
    def test_analyze_complexity(self, sample_image_bytes):
        """Test complexity analysis."""
        complexity = ImageProcessor.analyze_complexity(sample_image_bytes)
        
        assert 0.0 <= complexity <= 1.0
        assert isinstance(complexity, float)
    
    def test_analyze_complexity_with_text(self):
        """Test complexity analysis with text-like content."""
        # Create an image with text-like features (high contrast lines)
        img_array = np.ones((200, 200), dtype=np.uint8) * 255  # White background
        
        # Add some black horizontal lines (text-like)
        img_array[50:60, :] = 0
        img_array[80:90, :] = 0
        img_array[110:120, :] = 0
        
        img = Image.fromarray(img_array, mode='L')
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        text_image_bytes = buffer.getvalue()
        
        complexity = ImageProcessor.analyze_complexity(text_image_bytes)
        
        # Text-like content should have some complexity
        assert complexity > 0.1
    
    def test_preprocess_image_invalid_data(self):
        """Test preprocessing with invalid image data."""
        with pytest.raises(ImageProcessingError):
            ImageProcessor.preprocess_image(b"invalid data", "image/jpeg")
    
    def test_supported_formats(self, sample_image_bytes):
        """Test all supported image formats."""
        # Test different supported MIME types
        supported_formats = [
            "image/jpeg",
            "image/png", 
            "image/webp",
            "image/bmp",
            "image/tiff"
        ]
        
        for mime_type in supported_formats:
            validation = ImageProcessor.validate_image(sample_image_bytes, mime_type)
            # Note: validation might fail for format mismatch, but shouldn't crash
            assert isinstance(validation, ImageValidation)


@pytest.mark.asyncio
class TestImageProcessorAsync:
    """Async tests for image processing operations."""
    
    async def test_concurrent_processing(self):
        """Test that image processing works correctly with concurrent requests."""
        # Create multiple test images
        images = []
        for i in range(5):
            img = Image.new('RGB', (100 + i * 10, 100 + i * 10), color=(i * 50, i * 50, i * 50))
            buffer = io.BytesIO()
            img.save(buffer, format='JPEG')
            images.append(buffer.getvalue())
        
        # Process all images concurrently (simulate with sync calls)
        results = []
        for img_bytes in images:
            result = ImageProcessor.preprocess_image(img_bytes, "image/jpeg")
            results.append(result)
        
        # Verify all processed successfully
        assert len(results) == 5
        
        # Verify each has unique hash
        hashes = [result.image_hash for result in results]
        assert len(set(hashes)) == 5  # All unique
        
        # Verify processing times are reasonable
        for result in results:
            assert result.processing_time_ms < 5000  # Under 5 seconds