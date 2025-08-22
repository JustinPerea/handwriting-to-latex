"""
Image processing pipeline for OCR preparation.

This module handles image validation, preprocessing, optimization, and hashing
to prepare images for OCR processing while minimizing API costs.
"""

import cv2
import numpy as np
from PIL import Image, ImageOps, ImageEnhance
import hashlib
import io
from typing import Tuple, Optional
from dataclasses import dataclass

from app.core.config import settings
from app.core.logging import get_logger
from app.models.schemas import ImageValidation

logger = get_logger(__name__)

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/bmp",
    "image/tiff"
}

MIME_TO_EXTENSION = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp", 
    "image/bmp": "bmp",
    "image/tiff": "tiff"
}


@dataclass
class ProcessedImage:
    """Result of image processing operation."""
    image_bytes: bytes
    mime_type: str
    width: int
    height: int
    file_size: int
    image_hash: str
    processing_time_ms: int


class ImageProcessingError(Exception):
    """Raised when image processing fails."""
    pass


class ImageProcessor:
    """Handles image validation, preprocessing and optimization for OCR."""
    
    @staticmethod
    def validate_image(image_bytes: bytes, mime_type: str) -> ImageValidation:
        """
        Validate uploaded image for processing.
        
        Args:
            image_bytes: Raw image data
            mime_type: MIME type from upload
            
        Returns:
            ImageValidation with validation results
        """
        
        # Check MIME type
        if mime_type not in ALLOWED_MIME_TYPES:
            return ImageValidation(
                is_valid=False,
                file_size=len(image_bytes),
                mime_type=mime_type,
                error_message=f"Unsupported image type: {mime_type}"
            )
        
        # Check file size
        if len(image_bytes) > settings.MAX_IMAGE_SIZE:
            return ImageValidation(
                is_valid=False,
                file_size=len(image_bytes),
                mime_type=mime_type,
                error_message=f"Image too large: {len(image_bytes)} bytes (max: {settings.MAX_IMAGE_SIZE})"
            )
        
        # Try to open image to validate format
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                width, height = img.size
                
                # Check image dimensions
                if width < 50 or height < 50:
                    return ImageValidation(
                        is_valid=False,
                        file_size=len(image_bytes),
                        mime_type=mime_type,
                        width=width,
                        height=height,
                        error_message="Image too small (minimum 50x50 pixels)"
                    )
                
                # Check if image is too large (memory concerns)
                if width * height > 10000000:  # 10 megapixels
                    return ImageValidation(
                        is_valid=False,
                        file_size=len(image_bytes),
                        mime_type=mime_type,
                        width=width,
                        height=height,
                        error_message="Image resolution too high (maximum 10 megapixels)"
                    )
                
                return ImageValidation(
                    is_valid=True,
                    file_size=len(image_bytes),
                    mime_type=mime_type,
                    width=width,
                    height=height
                )
                
        except Exception as e:
            return ImageValidation(
                is_valid=False,
                file_size=len(image_bytes),
                mime_type=mime_type,
                error_message=f"Invalid image format: {str(e)}"
            )
    
    @staticmethod
    def extract_image_hash(image_bytes: bytes) -> str:
        """
        Generate SHA-256 hash for image deduplication.
        
        Args:
            image_bytes: Raw image data
            
        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(image_bytes).hexdigest()
    
    @staticmethod
    def preprocess_image(image_bytes: bytes, mime_type: str) -> ProcessedImage:
        """
        Preprocess image for optimal OCR results.
        
        Processing steps:
        1. Resize to optimal dimensions
        2. Convert to grayscale if beneficial
        3. Enhance contrast and brightness
        4. Noise reduction
        5. Compress for API efficiency
        
        Args:
            image_bytes: Raw image data
            mime_type: Original MIME type
            
        Returns:
            ProcessedImage with optimized data
        """
        import time
        start_time = time.time()
        
        try:
            # Load image with PIL
            with Image.open(io.BytesIO(image_bytes)) as img:
                original_width, original_height = img.size
                
                # Convert to RGB if necessary (for JPEG output)
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                
                # Step 1: Resize to optimal dimensions
                img = ImageProcessor._resize_image(img)
                
                # Step 2: Convert to OpenCV for advanced processing
                cv_image = np.array(img)
                if len(cv_image.shape) == 3:
                    cv_image = cv2.cvtColor(cv_image, cv2.COLOR_RGB2BGR)
                
                # Step 3: Enhance for OCR
                cv_image = ImageProcessor._enhance_for_ocr(cv_image)
                
                # Convert back to PIL for final processing
                if len(cv_image.shape) == 3:
                    processed_img = Image.fromarray(cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB))
                else:
                    processed_img = Image.fromarray(cv_image)
                
                # Step 4: Final optimization and compression
                output_bytes, output_mime = ImageProcessor._compress_image(processed_img)
                
                # Calculate metrics
                processing_time = int((time.time() - start_time) * 1000)
                image_hash = ImageProcessor.extract_image_hash(image_bytes)
                
                return ProcessedImage(
                    image_bytes=output_bytes,
                    mime_type=output_mime,
                    width=processed_img.width,
                    height=processed_img.height,
                    file_size=len(output_bytes),
                    image_hash=image_hash,
                    processing_time_ms=processing_time
                )
                
        except Exception as e:
            logger.error("image_processing_failed", error=str(e))
            raise ImageProcessingError(f"Failed to process image: {str(e)}")
    
    @staticmethod
    def _resize_image(img: Image.Image) -> Image.Image:
        """Resize image to optimal dimensions for OCR."""
        width, height = img.size
        
        # Calculate optimal size
        max_width = settings.MAX_IMAGE_WIDTH
        max_height = settings.MAX_IMAGE_HEIGHT
        
        # Only resize if image is larger than maximum
        if width <= max_width and height <= max_height:
            return img
        
        # Calculate aspect ratio preserving resize
        aspect_ratio = width / height
        
        if width > height:
            new_width = min(width, max_width)
            new_height = int(new_width / aspect_ratio)
        else:
            new_height = min(height, max_height)
            new_width = int(new_height * aspect_ratio)
        
        # Use high-quality resampling for OCR
        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    @staticmethod
    def _enhance_for_ocr(cv_image: np.ndarray) -> np.ndarray:
        """Enhance image for better OCR recognition."""
        
        # Convert to grayscale if color doesn't add value
        if len(cv_image.shape) == 3:
            # Check if image is essentially grayscale
            b, g, r = cv2.split(cv_image)
            if np.allclose(b, g, atol=10) and np.allclose(g, r, atol=10):
                cv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        
        # Apply adaptive histogram equalization for contrast
        if len(cv_image.shape) == 2:  # Grayscale
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            cv_image = clahe.apply(cv_image)
        
        # Noise reduction
        cv_image = cv2.medianBlur(cv_image, 3)
        
        # Sharpen for better text recognition
        if len(cv_image.shape) == 2:
            kernel = np.array([[0,-1,0], [-1,5,-1], [0,-1,0]])
            cv_image = cv2.filter2D(cv_image, -1, kernel)
        
        return cv_image
    
    @staticmethod
    def _compress_image(img: Image.Image) -> Tuple[bytes, str]:
        """Compress image for API efficiency while maintaining OCR quality."""
        
        # Use JPEG for compression efficiency
        output_buffer = io.BytesIO()
        
        # Convert grayscale to RGB for JPEG
        if img.mode == 'L':
            img = img.convert('RGB')
        
        # Save with optimized quality
        img.save(
            output_buffer,
            format='JPEG',
            quality=settings.IMAGE_QUALITY,
            optimize=True,
            progressive=True
        )
        
        return output_buffer.getvalue(), "image/jpeg"
    
    @staticmethod
    def analyze_complexity(image_bytes: bytes) -> float:
        """
        Analyze image complexity to determine optimal OCR provider.
        
        Returns a complexity score (0.0 to 1.0) where:
        - 0.0-0.3: Simple (good for Google Vision)
        - 0.3-0.7: Medium (either provider)
        - 0.7-1.0: Complex (prefer Mathpix)
        
        Args:
            image_bytes: Raw image data
            
        Returns:
            Complexity score between 0.0 and 1.0
        """
        
        try:
            # Load image with OpenCV
            img_array = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_GRAYSCALE)
            
            if img is None:
                return 0.5  # Default medium complexity
            
            # Calculate various complexity metrics
            
            # 1. Edge density (more edges = more complex)
            edges = cv2.Canny(img, 50, 150)
            edge_density = np.sum(edges > 0) / (img.shape[0] * img.shape[1])
            
            # 2. Contour count (more shapes = more complex)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contour_complexity = min(len(contours) / 100, 1.0)  # Normalize
            
            # 3. Gradient magnitude variance (texture complexity)
            grad_x = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3)
            gradient_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            gradient_variance = np.var(gradient_magnitude) / 10000  # Normalize
            
            # 4. Text density estimation
            # Use morphological operations to estimate text regions
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            dilated = cv2.dilate(edges, kernel, iterations=2)
            text_regions = np.sum(dilated > 0) / (img.shape[0] * img.shape[1])
            
            # Combine metrics with weights
            complexity_score = (
                edge_density * 0.3 +
                contour_complexity * 0.2 +
                min(gradient_variance, 1.0) * 0.3 +
                text_regions * 0.2
            )
            
            # Ensure score is in valid range
            return min(max(complexity_score, 0.0), 1.0)
            
        except Exception as e:
            logger.warning("complexity_analysis_failed", error=str(e))
            return 0.5  # Default to medium complexity on error