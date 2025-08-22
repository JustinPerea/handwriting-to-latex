#!/usr/bin/env python3
"""
Image processing utilities for optimizing handwritten mathematical equations
before OCR processing with Mathpix API.

This module provides functions to enhance image quality, assess readiness
for OCR, and prepare images for optimal recognition results.
"""

import os
import sys
from pathlib import Path
from typing import Tuple, Dict, Any, Optional
import json
from dataclasses import dataclass, asdict
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import argparse

# Add the app directory to Python path for imports
current_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(current_dir))


@dataclass
class ImageQualityMetrics:
    """Metrics for assessing image quality for OCR."""
    resolution: Tuple[int, int]
    dpi_estimate: int
    contrast_score: float
    sharpness_score: float
    brightness_score: float
    noise_level: float
    file_size_mb: float
    recommended_for_ocr: bool
    issues: list[str]
    improvements: list[str]


class ImageProcessor:
    """Utilities for processing and optimizing images for mathematical OCR."""
    
    def __init__(self):
        self.target_dpi = 300
        self.min_width = 800
        self.min_height = 600
        self.target_contrast = 0.7
        self.target_sharpness = 0.5
    
    def assess_image_quality(self, image_path: str) -> ImageQualityMetrics:
        """
        Assess image quality and suitability for OCR processing.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            ImageQualityMetrics with detailed assessment
        """
        
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Load image
        pil_image = Image.open(image_path)
        cv_image = cv2.imread(image_path)
        
        # Basic metrics
        width, height = pil_image.size
        file_size_mb = Path(image_path).stat().st_size / (1024 * 1024)
        
        # Estimate DPI (assuming standard image sizes)
        dpi_estimate = self._estimate_dpi(width, height)
        
        # Quality metrics
        contrast_score = self._calculate_contrast(cv_image)
        sharpness_score = self._calculate_sharpness(cv_image)
        brightness_score = self._calculate_brightness(cv_image)
        noise_level = self._calculate_noise(cv_image)
        
        # Assess issues and recommendations
        issues = []
        improvements = []
        
        # Resolution checks
        if width < self.min_width or height < self.min_height:
            issues.append(f"Resolution too low ({width}x{height})")
            improvements.append(f"Increase resolution to at least {self.min_width}x{self.min_height}")
        
        if dpi_estimate < 200:
            issues.append(f"DPI too low (estimated {dpi_estimate})")
            improvements.append("Scan or photograph at higher resolution (300+ DPI)")
        
        # Quality checks
        if contrast_score < 0.5:
            issues.append("Low contrast between text and background")
            improvements.append("Increase contrast or use darker writing instrument")
        
        if sharpness_score < 0.3:
            issues.append("Image appears blurry or out of focus")
            improvements.append("Ensure camera is focused and stable during capture")
        
        if brightness_score < 0.3:
            issues.append("Image is too dark")
            improvements.append("Improve lighting conditions")
        elif brightness_score > 0.9:
            issues.append("Image is overexposed")
            improvements.append("Reduce lighting or adjust camera exposure")
        
        if noise_level > 0.2:
            issues.append("High noise level detected")
            improvements.append("Use better lighting and stable camera position")
        
        # Overall recommendation
        recommended_for_ocr = (
            len(issues) <= 2 and
            contrast_score >= 0.4 and
            sharpness_score >= 0.25 and
            width >= 600 and height >= 400
        )
        
        return ImageQualityMetrics(
            resolution=(width, height),
            dpi_estimate=dpi_estimate,
            contrast_score=contrast_score,
            sharpness_score=sharpness_score,
            brightness_score=brightness_score,
            noise_level=noise_level,
            file_size_mb=file_size_mb,
            recommended_for_ocr=recommended_for_ocr,
            issues=issues,
            improvements=improvements
        )
    
    def optimize_for_ocr(self, input_path: str, output_path: str = None, 
                        aggressive: bool = False) -> str:
        """
        Optimize image for OCR processing.
        
        Args:
            input_path: Path to input image
            output_path: Path for optimized output (default: add '_optimized' suffix)
            aggressive: Whether to apply more aggressive optimization
            
        Returns:
            Path to optimized image
        """
        
        if output_path is None:
            input_file = Path(input_path)
            output_path = str(input_file.parent / f"{input_file.stem}_optimized{input_file.suffix}")
        
        # Load image
        image = cv2.imread(input_path)
        if image is None:
            raise ValueError(f"Could not load image: {input_path}")
        
        # Convert to PIL for some operations
        pil_image = Image.open(input_path)
        
        # 1. Resize if too small
        height, width = image.shape[:2]
        if width < self.min_width or height < self.min_height:
            scale_factor = max(self.min_width / width, self.min_height / height)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            pil_image = pil_image.resize((new_width, new_height), Image.LANCZOS)
        
        # 2. Convert back to PIL for enhancement operations
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        
        # 3. Enhance contrast
        enhancer = ImageEnhance.Contrast(pil_image)
        pil_image = enhancer.enhance(1.3)  # Increase contrast by 30%
        
        # 4. Enhance sharpness
        enhancer = ImageEnhance.Sharpness(pil_image)
        pil_image = enhancer.enhance(1.2)  # Increase sharpness by 20%
        
        # 5. Adjust brightness if needed
        brightness_score = self._calculate_brightness(np.array(pil_image))
        if brightness_score < 0.4:
            enhancer = ImageEnhance.Brightness(pil_image)
            pil_image = enhancer.enhance(1.2)
        elif brightness_score > 0.8:
            enhancer = ImageEnhance.Brightness(pil_image)
            pil_image = enhancer.enhance(0.9)
        
        # 6. Aggressive optimization if requested
        if aggressive:
            # Convert to grayscale and back for better contrast
            gray = pil_image.convert('L')
            
            # Apply adaptive threshold for better text separation
            gray_array = np.array(gray)
            binary = cv2.adaptiveThreshold(gray_array, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                         cv2.THRESH_BINARY, 11, 2)
            
            # Convert back to RGB
            pil_image = Image.fromarray(cv2.cvtColor(binary, cv2.COLOR_GRAY2RGB))
        
        # 7. Apply slight noise reduction
        pil_image = pil_image.filter(ImageFilter.MedianFilter(size=3))
        
        # 8. Save optimized image
        pil_image.save(output_path, quality=95, optimize=True)
        
        return output_path
    
    def batch_assess_directory(self, directory_path: str) -> Dict[str, ImageQualityMetrics]:
        """
        Assess all images in a directory.
        
        Args:
            directory_path: Path to directory containing images
            
        Returns:
            Dictionary mapping image filename to quality metrics
        """
        
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        results = {}
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        
        for image_file in directory.iterdir():
            if image_file.suffix.lower() in image_extensions:
                try:
                    metrics = self.assess_image_quality(str(image_file))
                    results[image_file.name] = metrics
                    print(f"✅ Assessed: {image_file.name}")
                except Exception as e:
                    print(f"❌ Failed to assess {image_file.name}: {str(e)}")
        
        return results
    
    def batch_optimize_directory(self, input_directory: str, output_directory: str = None,
                                aggressive: bool = False) -> Dict[str, str]:
        """
        Optimize all images in a directory.
        
        Args:
            input_directory: Input directory path
            output_directory: Output directory (default: create 'optimized' subdirectory)
            aggressive: Whether to apply aggressive optimization
            
        Returns:
            Dictionary mapping input filename to output path
        """
        
        input_dir = Path(input_directory)
        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_directory}")
        
        if output_directory is None:
            output_dir = input_dir / "optimized"
        else:
            output_dir = Path(output_directory)
        
        output_dir.mkdir(exist_ok=True)
        
        results = {}
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        
        for image_file in input_dir.iterdir():
            if image_file.suffix.lower() in image_extensions:
                try:
                    output_path = str(output_dir / image_file.name)
                    optimized_path = self.optimize_for_ocr(str(image_file), output_path, aggressive)
                    results[image_file.name] = optimized_path
                    print(f"✅ Optimized: {image_file.name}")
                except Exception as e:
                    print(f"❌ Failed to optimize {image_file.name}: {str(e)}")
        
        return results
    
    def _estimate_dpi(self, width: int, height: int) -> int:
        """Estimate DPI based on image dimensions."""
        # Assume standard paper size (8.5" x 11") for estimation
        width_dpi = width / 8.5
        height_dpi = height / 11
        return int((width_dpi + height_dpi) / 2)
    
    def _calculate_contrast(self, image: np.ndarray) -> float:
        """Calculate image contrast score (0-1)."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return np.std(gray) / 128.0
    
    def _calculate_sharpness(self, image: np.ndarray) -> float:
        """Calculate image sharpness using Laplacian variance."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        return min(laplacian_var / 1000.0, 1.0)
    
    def _calculate_brightness(self, image: np.ndarray) -> float:
        """Calculate average brightness (0-1)."""
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        return np.mean(gray) / 255.0
    
    def _calculate_noise(self, image: np.ndarray) -> float:
        """Estimate noise level in image."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        noise = cv2.medianBlur(gray, 5)
        noise_level = np.mean(np.abs(gray.astype(float) - noise.astype(float)))
        return min(noise_level / 50.0, 1.0)


def print_quality_assessment(metrics: ImageQualityMetrics, filename: str):
    """Print formatted quality assessment."""
    
    print(f"\n📊 Quality Assessment: {filename}")
    print("=" * 60)
    print(f"📐 Resolution: {metrics.resolution[0]}x{metrics.resolution[1]}")
    print(f"🔍 Estimated DPI: {metrics.dpi_estimate}")
    print(f"📊 Contrast Score: {metrics.contrast_score:.3f}")
    print(f"🎯 Sharpness Score: {metrics.sharpness_score:.3f}")
    print(f"💡 Brightness Score: {metrics.brightness_score:.3f}")
    print(f"📱 Noise Level: {metrics.noise_level:.3f}")
    print(f"💾 File Size: {metrics.file_size_mb:.2f} MB")
    
    if metrics.recommended_for_ocr:
        print("✅ RECOMMENDED for OCR processing")
    else:
        print("❌ NOT RECOMMENDED for OCR processing")
    
    if metrics.issues:
        print(f"\n⚠️  Issues Found:")
        for issue in metrics.issues:
            print(f"   • {issue}")
    
    if metrics.improvements:
        print(f"\n💡 Recommended Improvements:")
        for improvement in metrics.improvements:
            print(f"   • {improvement}")


def main():
    """Command line interface for image processing utilities."""
    
    parser = argparse.ArgumentParser(description="Image processing utilities for OCR optimization")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Assess command
    assess_parser = subparsers.add_parser('assess', help='Assess image quality')
    assess_parser.add_argument('image_path', help='Path to image file')
    assess_parser.add_argument('--save-json', help='Save results to JSON file')
    
    # Optimize command
    optimize_parser = subparsers.add_parser('optimize', help='Optimize image for OCR')
    optimize_parser.add_argument('input_path', help='Input image path')
    optimize_parser.add_argument('--output', help='Output image path')
    optimize_parser.add_argument('--aggressive', action='store_true', help='Apply aggressive optimization')
    
    # Batch assess command
    batch_assess_parser = subparsers.add_parser('batch-assess', help='Assess all images in directory')
    batch_assess_parser.add_argument('directory_path', help='Directory containing images')
    batch_assess_parser.add_argument('--save-json', help='Save results to JSON file')
    
    # Batch optimize command
    batch_optimize_parser = subparsers.add_parser('batch-optimize', help='Optimize all images in directory')
    batch_optimize_parser.add_argument('input_directory', help='Input directory')
    batch_optimize_parser.add_argument('--output-directory', help='Output directory')
    batch_optimize_parser.add_argument('--aggressive', action='store_true', help='Apply aggressive optimization')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    processor = ImageProcessor()
    
    try:
        if args.command == 'assess':
            metrics = processor.assess_image_quality(args.image_path)
            print_quality_assessment(metrics, Path(args.image_path).name)
            
            if args.save_json:
                with open(args.save_json, 'w') as f:
                    json.dump(asdict(metrics), f, indent=2)
                print(f"\n💾 Results saved to: {args.save_json}")
        
        elif args.command == 'optimize':
            output_path = processor.optimize_for_ocr(
                args.input_path, 
                args.output, 
                args.aggressive
            )
            print(f"✅ Optimized image saved to: {output_path}")
        
        elif args.command == 'batch-assess':
            results = processor.batch_assess_directory(args.directory_path)
            
            print(f"\n📊 Batch Assessment Results")
            print("=" * 60)
            
            recommended_count = sum(1 for metrics in results.values() if metrics.recommended_for_ocr)
            total_count = len(results)
            
            print(f"Total images: {total_count}")
            print(f"Recommended for OCR: {recommended_count}")
            print(f"Success rate: {(recommended_count/total_count)*100:.1f}%")
            
            print(f"\nDetailed Results:")
            for filename, metrics in results.items():
                status = "✅" if metrics.recommended_for_ocr else "❌"
                print(f"{status} {filename} - Contrast: {metrics.contrast_score:.2f}, "
                      f"Sharpness: {metrics.sharpness_score:.2f}")
            
            if args.save_json:
                json_results = {filename: asdict(metrics) for filename, metrics in results.items()}
                with open(args.save_json, 'w') as f:
                    json.dump(json_results, f, indent=2)
                print(f"\n💾 Results saved to: {args.save_json}")
        
        elif args.command == 'batch-optimize':
            results = processor.batch_optimize_directory(
                args.input_directory,
                args.output_directory,
                args.aggressive
            )
            print(f"\n✅ Optimized {len(results)} images")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())