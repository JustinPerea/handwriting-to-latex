#!/usr/bin/env python3
"""
Batch testing script for validating multiple handwritten mathematical equations
using the Mathpix Text API.

This script processes multiple images from a directory, generates detailed
reports, and provides performance analysis across different equation types.
"""

import asyncio
import sys
import json
import csv
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import argparse
import time

# Add the app directory to Python path
current_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(current_dir))

from app.services.mathpix_client import MathpixClient, MathpixResult
from image_processor import ImageProcessor, ImageQualityMetrics


@dataclass
class TestResult:
    """Results from testing a single image."""
    filename: str
    success: bool
    latex_output: str
    confidence_score: float
    processing_time_ms: int
    symbol_count: int
    image_quality_metrics: Optional[ImageQualityMetrics]
    expected_latex: Optional[str]
    accuracy_score: Optional[float]  # Manual verification score if available
    error_message: Optional[str]
    timestamp: str
    issues_detected: List[str]


@dataclass
class BatchTestSummary:
    """Summary of batch testing results."""
    total_images: int
    successful_tests: int
    average_confidence: float
    average_processing_time_ms: float
    high_quality_results: int  # confidence >= 0.8
    medium_quality_results: int  # confidence 0.6-0.8
    low_quality_results: int  # confidence < 0.6
    common_issues: Dict[str, int]
    test_duration_seconds: float
    timestamp: str


class BatchTester:
    """Batch testing utilities for handwritten mathematical equations."""
    
    def __init__(self):
        self.image_processor = ImageProcessor()
        self.results_dir = Path(__file__).parent.parent / "results"
        self.results_dir.mkdir(exist_ok=True)
    
    async def test_directory(self, directory_path: str, 
                           assess_quality: bool = True,
                           save_detailed_results: bool = True) -> BatchTestSummary:
        """
        Test all images in a directory.
        
        Args:
            directory_path: Directory containing test images
            assess_quality: Whether to assess image quality
            save_detailed_results: Whether to save detailed JSON results
            
        Returns:
            BatchTestSummary with aggregated results
        """
        
        directory = Path(directory_path)
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        print(f"🚀 Starting batch test of directory: {directory_path}")
        print("=" * 70)
        
        start_time = time.time()
        results = []
        
        # Get all image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        image_files = [f for f in directory.iterdir() 
                      if f.suffix.lower() in image_extensions]
        
        if not image_files:
            raise ValueError(f"No image files found in directory: {directory_path}")
        
        print(f"📁 Found {len(image_files)} image files")
        
        # Test each image
        async with MathpixClient() as client:
            for i, image_file in enumerate(image_files, 1):
                print(f"\n[{i}/{len(image_files)}] Testing: {image_file.name}")
                
                try:
                    result = await self._test_single_image(
                        client, 
                        str(image_file), 
                        assess_quality
                    )
                    results.append(result)
                    
                    # Print quick summary
                    status = "✅" if result.success else "❌"
                    if result.success:
                        print(f"  {status} Confidence: {result.confidence_score:.3f}, "
                              f"Time: {result.processing_time_ms}ms")
                    else:
                        print(f"  {status} Failed: {result.error_message}")
                        
                except Exception as e:
                    print(f"  ❌ Exception: {str(e)}")
                    results.append(TestResult(
                        filename=image_file.name,
                        success=False,
                        latex_output="",
                        confidence_score=0.0,
                        processing_time_ms=0,
                        symbol_count=0,
                        image_quality_metrics=None,
                        expected_latex=None,
                        accuracy_score=None,
                        error_message=str(e),
                        timestamp=datetime.now().isoformat(),
                        issues_detected=["Exception during processing"]
                    ))
        
        # Calculate summary statistics
        end_time = time.time()
        test_duration = end_time - start_time
        
        summary = self._generate_summary(results, test_duration)
        
        # Save results
        if save_detailed_results:
            await self._save_results(results, summary, directory.name)
        
        # Print final summary
        self._print_summary(summary)
        
        return summary
    
    async def _test_single_image(self, client: MathpixClient, image_path: str, 
                                assess_quality: bool) -> TestResult:
        """Test a single image and return detailed results."""
        
        image_file = Path(image_path)
        timestamp = datetime.now().isoformat()
        
        # Load expected LaTeX if available
        expected_latex = self._load_expected_latex(image_path)
        
        # Assess image quality if requested
        quality_metrics = None
        if assess_quality:
            try:
                quality_metrics = self.image_processor.assess_image_quality(image_path)
            except Exception as e:
                print(f"    ⚠️  Quality assessment failed: {str(e)}")
        
        # Load and process image
        try:
            image_bytes = image_file.read_bytes()
            mime_type = self._get_mime_type(image_file.suffix)
            
            # Process with Mathpix
            mathpix_result = await client.process_image(image_bytes, mime_type)
            
            # Detect issues
            issues_detected = self._detect_issues(mathpix_result, quality_metrics)
            
            # Calculate accuracy score if expected LaTeX is available
            accuracy_score = None
            if expected_latex and mathpix_result.success:
                accuracy_score = self._calculate_accuracy(mathpix_result.latex, expected_latex)
            
            return TestResult(
                filename=image_file.name,
                success=mathpix_result.success,
                latex_output=mathpix_result.latex,
                confidence_score=mathpix_result.confidence_scores.overall,
                processing_time_ms=mathpix_result.processing_time_ms,
                symbol_count=len(mathpix_result.confidence_scores.symbols),
                image_quality_metrics=quality_metrics,
                expected_latex=expected_latex,
                accuracy_score=accuracy_score,
                error_message=mathpix_result.error_message,
                timestamp=timestamp,
                issues_detected=issues_detected
            )
            
        except Exception as e:
            return TestResult(
                filename=image_file.name,
                success=False,
                latex_output="",
                confidence_score=0.0,
                processing_time_ms=0,
                symbol_count=0,
                image_quality_metrics=quality_metrics,
                expected_latex=expected_latex,
                accuracy_score=None,
                error_message=str(e),
                timestamp=timestamp,
                issues_detected=["Failed to load or process image"]
            )
    
    def _load_expected_latex(self, image_path: str) -> Optional[str]:
        """Load expected LaTeX output from corresponding .txt file."""
        
        image_file = Path(image_path)
        expected_file = image_file.with_suffix('.txt')
        
        if expected_file.exists():
            try:
                return expected_file.read_text().strip()
            except Exception:
                return None
        
        return None
    
    def _get_mime_type(self, extension: str) -> str:
        """Get MIME type from file extension."""
        
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.bmp': 'image/bmp',
            '.tiff': 'image/tiff',
            '.tif': 'image/tiff'
        }
        
        return mime_types.get(extension.lower(), 'image/jpeg')
    
    def _detect_issues(self, mathpix_result: MathpixResult, 
                      quality_metrics: Optional[ImageQualityMetrics]) -> List[str]:
        """Detect common issues in OCR results."""
        
        issues = []
        
        if not mathpix_result.success:
            issues.append("OCR processing failed")
            return issues
        
        # Check for character artifacts
        chinese_chars = ['圆', '图', '四川', '回', '國', '日', '口', '中']
        if any(char in mathpix_result.latex for char in chinese_chars):
            issues.append("Chinese character artifacts detected")
        
        # Check confidence score
        if mathpix_result.confidence_scores.overall < 0.4:
            issues.append("Very low confidence score")
        elif mathpix_result.confidence_scores.overall < 0.6:
            issues.append("Low confidence score")
        
        # Check for empty or minimal output
        if len(mathpix_result.latex.strip()) < 3:
            issues.append("Minimal or empty output")
        
        # Check image quality issues
        if quality_metrics and not quality_metrics.recommended_for_ocr:
            issues.extend([f"Image quality: {issue}" for issue in quality_metrics.issues[:3]])
        
        # Check for mathematical content
        math_indicators = ['\\', '=', '+', '-', '^', '_', 'frac', 'int', 'sum']
        if not any(indicator in mathpix_result.latex for indicator in math_indicators):
            issues.append("Limited mathematical content detected")
        
        return issues
    
    def _calculate_accuracy(self, actual: str, expected: str) -> float:
        """Calculate simple accuracy score between actual and expected LaTeX."""
        
        # This is a basic implementation - could be enhanced with more sophisticated comparison
        actual_clean = actual.strip().replace(' ', '')
        expected_clean = expected.strip().replace(' ', '')
        
        if expected_clean == actual_clean:
            return 1.0
        
        # Calculate character-level similarity
        from difflib import SequenceMatcher
        matcher = SequenceMatcher(None, expected_clean, actual_clean)
        return matcher.ratio()
    
    def _generate_summary(self, results: List[TestResult], test_duration: float) -> BatchTestSummary:
        """Generate summary statistics from test results."""
        
        successful_results = [r for r in results if r.success]
        
        if not successful_results:
            return BatchTestSummary(
                total_images=len(results),
                successful_tests=0,
                average_confidence=0.0,
                average_processing_time_ms=0.0,
                high_quality_results=0,
                medium_quality_results=0,
                low_quality_results=0,
                common_issues={},
                test_duration_seconds=test_duration,
                timestamp=datetime.now().isoformat()
            )
        
        # Calculate averages
        avg_confidence = sum(r.confidence_score for r in successful_results) / len(successful_results)
        avg_processing_time = sum(r.processing_time_ms for r in successful_results) / len(successful_results)
        
        # Quality categorization
        high_quality = sum(1 for r in successful_results if r.confidence_score >= 0.8)
        medium_quality = sum(1 for r in successful_results if 0.6 <= r.confidence_score < 0.8)
        low_quality = sum(1 for r in successful_results if r.confidence_score < 0.6)
        
        # Count common issues
        issue_counts = {}
        for result in results:
            for issue in result.issues_detected:
                issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        return BatchTestSummary(
            total_images=len(results),
            successful_tests=len(successful_results),
            average_confidence=avg_confidence,
            average_processing_time_ms=avg_processing_time,
            high_quality_results=high_quality,
            medium_quality_results=medium_quality,
            low_quality_results=low_quality,
            common_issues=issue_counts,
            test_duration_seconds=test_duration,
            timestamp=datetime.now().isoformat()
        )
    
    async def _save_results(self, results: List[TestResult], summary: BatchTestSummary, 
                           directory_name: str):
        """Save detailed results and summary to files."""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = f"batch_test_{directory_name}_{timestamp}"
        
        # Save detailed results as JSON
        detailed_file = self.results_dir / f"{base_filename}_detailed.json"
        with open(detailed_file, 'w') as f:
            json.dump([asdict(result) for result in results], f, indent=2)
        
        # Save summary as JSON
        summary_file = self.results_dir / f"{base_filename}_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(asdict(summary), f, indent=2)
        
        # Save summary as CSV
        csv_file = self.results_dir / f"{base_filename}_summary.csv"
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Filename', 'Success', 'Confidence', 'Processing Time (ms)', 
                           'Symbol Count', 'Issues'])
            
            for result in results:
                writer.writerow([
                    result.filename,
                    result.success,
                    result.confidence_score,
                    result.processing_time_ms,
                    result.symbol_count,
                    '; '.join(result.issues_detected)
                ])
        
        print(f"\n💾 Results saved:")
        print(f"   📄 Detailed: {detailed_file}")
        print(f"   📊 Summary: {summary_file}")
        print(f"   📈 CSV: {csv_file}")
    
    def _print_summary(self, summary: BatchTestSummary):
        """Print formatted summary report."""
        
        print(f"\n📊 Batch Test Summary")
        print("=" * 70)
        print(f"📁 Total Images: {summary.total_images}")
        print(f"✅ Successful Tests: {summary.successful_tests}")
        print(f"📈 Success Rate: {(summary.successful_tests/summary.total_images)*100:.1f}%")
        
        if summary.successful_tests > 0:
            print(f"🎯 Average Confidence: {summary.average_confidence:.3f}")
            print(f"⏱️  Average Processing Time: {summary.average_processing_time_ms:.1f}ms")
            
            print(f"\n🏆 Quality Distribution:")
            print(f"   High Quality (≥0.8): {summary.high_quality_results}")
            print(f"   Medium Quality (0.6-0.8): {summary.medium_quality_results}")
            print(f"   Low Quality (<0.6): {summary.low_quality_results}")
        
        if summary.common_issues:
            print(f"\n⚠️  Most Common Issues:")
            sorted_issues = sorted(summary.common_issues.items(), key=lambda x: x[1], reverse=True)
            for issue, count in sorted_issues[:5]:
                print(f"   • {issue}: {count} images")
        
        print(f"\n⏰ Total Test Duration: {summary.test_duration_seconds:.1f} seconds")
        
        # Provide recommendations
        print(f"\n💡 Recommendations:")
        
        success_rate = summary.successful_tests / summary.total_images
        if success_rate >= 0.9:
            print("   ✅ Excellent success rate - continue with current image quality")
        elif success_rate >= 0.7:
            print("   ⚠️  Good success rate - consider improving image quality for failed cases")
            print("   ⚠️  Review failed images for common quality issues")
        else:
            print("   ❌ Low success rate - significant image quality improvements needed")
            print("   ❌ Consider implementing image preprocessing pipeline")
            print("   ❌ Review image capture guidelines and requirements")
        
        if summary.successful_tests > 0:
            if summary.average_confidence >= 0.8:
                print("   ✅ High average confidence - API is working well with current images")
            elif summary.average_confidence >= 0.6:
                print("   ⚠️  Moderate confidence - consider image quality improvements")
            else:
                print("   ❌ Low confidence - review image quality and capture process")


async def main():
    """Command line interface for batch testing."""
    
    parser = argparse.ArgumentParser(description="Batch test multiple images with Mathpix API")
    parser.add_argument('directory', help='Directory containing test images')
    parser.add_argument('--no-quality-check', action='store_true', 
                       help='Skip image quality assessment')
    parser.add_argument('--no-save', action='store_true', 
                       help='Skip saving detailed results')
    
    args = parser.parse_args()
    
    try:
        tester = BatchTester()
        
        summary = await tester.test_directory(
            args.directory,
            assess_quality=not args.no_quality_check,
            save_detailed_results=not args.no_save
        )
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return 1


if __name__ == "__main__":
    exit(asyncio.run(main()))