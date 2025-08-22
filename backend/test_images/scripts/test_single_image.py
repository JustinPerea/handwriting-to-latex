#!/usr/bin/env python3
"""
Single image testing script for handwritten mathematical equations.
Enhanced version of the original test_with_real_image.py with better analysis
and integration with the new test infrastructure.
"""

import asyncio
import sys
import json
from pathlib import Path
from typing import Optional
import argparse

# Add the app directory to Python path
current_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(current_dir))

from app.services.mathpix_client import MathpixClient, MathpixResult
from image_processor import ImageProcessor, print_quality_assessment


class SingleImageTester:
    """Enhanced single image testing with quality assessment and detailed analysis."""
    
    def __init__(self):
        self.image_processor = ImageProcessor()
        self.results_dir = Path(__file__).parent.parent / "results"
        self.results_dir.mkdir(exist_ok=True)
    
    async def test_image(self, image_path: str, 
                        assess_quality: bool = True,
                        save_results: bool = True,
                        optimize_if_needed: bool = False) -> Optional[MathpixResult]:
        """
        Test a single image with comprehensive analysis.
        
        Args:
            image_path: Path to the image file
            assess_quality: Whether to assess image quality
            save_results: Whether to save results to JSON
            optimize_if_needed: Whether to optimize low-quality images
            
        Returns:
            MathpixResult if successful, None otherwise
        """
        
        image_file = Path(image_path)
        if not image_file.exists():
            print(f"❌ Image file not found: {image_path}")
            return None
        
        print(f"🧮 Testing Image: {image_file.name}")
        print("=" * 70)
        
        # Load expected LaTeX if available
        expected_latex = self._load_expected_latex(image_path)
        if expected_latex:
            print(f"📋 Expected LaTeX: {expected_latex}")
        
        # Assess image quality
        quality_metrics = None
        if assess_quality:
            print(f"🔍 Assessing image quality...")
            try:
                quality_metrics = self.image_processor.assess_image_quality(image_path)
                print_quality_assessment(quality_metrics, image_file.name)
            except Exception as e:
                print(f"⚠️  Quality assessment failed: {str(e)}")
        
        # Optimize image if needed and requested
        original_path = image_path
        if optimize_if_needed and quality_metrics and not quality_metrics.recommended_for_ocr:
            print(f"\n🔧 Optimizing image for better OCR results...")
            try:
                optimized_path = self.image_processor.optimize_for_ocr(
                    image_path, 
                    aggressive=len(quality_metrics.issues) > 3
                )
                print(f"✅ Optimized image saved: {optimized_path}")
                
                # Re-assess optimized image
                optimized_metrics = self.image_processor.assess_image_quality(optimized_path)
                if optimized_metrics.recommended_for_ocr:
                    print(f"✅ Optimized image is now recommended for OCR")
                    image_path = optimized_path
                    quality_metrics = optimized_metrics
                else:
                    print(f"⚠️  Optimization helped but image still needs improvement")
                    
            except Exception as e:
                print(f"❌ Optimization failed: {str(e)}")
        
        # Process with Mathpix
        print(f"\n📡 Processing with Mathpix API...")
        
        try:
            async with MathpixClient() as client:
                image_bytes = Path(image_path).read_bytes()
                mime_type = self._get_mime_type(image_file.suffix)
                
                result = await client.process_image(image_bytes, mime_type)
                
                if result.success:
                    self._print_success_analysis(result, expected_latex, quality_metrics)
                else:
                    self._print_failure_analysis(result)
                
                # Save results if requested
                if save_results:
                    self._save_test_results(result, image_file.name, quality_metrics, expected_latex, original_path)
                
                # Provide recommendations
                self._print_recommendations(result, quality_metrics, expected_latex)
                
                return result
                
        except Exception as e:
            print(f"❌ API Test failed: {str(e)}")
            return None
    
    def _load_expected_latex(self, image_path: str) -> Optional[str]:
        """Load expected LaTeX from corresponding .txt file."""
        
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
    
    def _print_success_analysis(self, result: MathpixResult, expected_latex: Optional[str], 
                               quality_metrics: Optional[object]):
        """Print detailed analysis of successful OCR result."""
        
        print(f"\n✅ OCR Processing Successful!")
        print(f"⏱️  Processing Time: {result.processing_time_ms}ms")
        print(f"🎯 Overall Confidence: {result.confidence_scores.overall:.3f}")
        print(f"📝 LaTeX Output:")
        print(f"   {result.latex}")
        print(f"📊 Symbol Count: {len(result.confidence_scores.symbols)}")
        
        # Symbol-level analysis
        if result.confidence_scores.symbols:
            print(f"\n🔤 Symbol Analysis:")
            symbols = result.confidence_scores.symbols[:10]  # Show first 10
            for symbol in symbols:
                confidence_indicator = "✅" if symbol.confidence >= 0.8 else "⚠️" if symbol.confidence >= 0.6 else "❌"
                print(f"   {confidence_indicator} '{symbol.symbol}' confidence: {symbol.confidence:.3f}")
        
        # Accuracy comparison if expected LaTeX is available
        if expected_latex:
            accuracy = self._calculate_accuracy(result.latex, expected_latex)
            print(f"\n🎯 Accuracy Analysis:")
            print(f"   Expected: {expected_latex}")
            print(f"   Actual:   {result.latex}")
            print(f"   Similarity: {accuracy:.3f}")
            
            if accuracy >= 0.9:
                print("   ✅ Excellent accuracy")
            elif accuracy >= 0.7:
                print("   ⚠️  Good accuracy with minor differences")
            else:
                print("   ❌ Significant differences detected")
        
        # Quality assessment
        print(f"\n📋 Quality Assessment:")
        if result.confidence_scores.overall >= 0.8:
            print("   ✅ Excellent confidence (≥0.8)")
        elif result.confidence_scores.overall >= 0.6:
            print("   ⚠️  Good confidence (0.6-0.8)")
        elif result.confidence_scores.overall >= 0.4:
            print("   ⚠️  Fair confidence (0.4-0.6)")
        else:
            print("   ❌ Poor confidence (<0.4)")
        
        # Issue detection
        issues = self._detect_issues(result)
        if issues:
            print(f"\n⚠️  Issues Detected:")
            for issue in issues:
                print(f"   • {issue}")
        else:
            print(f"\n✅ No major issues detected")
        
        # Mathematical content analysis
        math_elements = self._analyze_mathematical_content(result.latex)
        print(f"\n🔢 Mathematical Content Analysis:")
        if math_elements:
            print(f"   ✅ Mathematical elements found: {', '.join(math_elements)}")
        else:
            print(f"   ⚠️  Limited mathematical elements detected")
    
    def _print_failure_analysis(self, result: MathpixResult):
        """Print analysis of failed OCR result."""
        
        print(f"\n❌ OCR Processing Failed")
        print(f"⏱️  Processing Time: {result.processing_time_ms}ms")
        print(f"❌ Error: {result.error_message}")
        
        print(f"\n🔍 Possible Causes:")
        print(f"   • Image quality too low for OCR")
        print(f"   • API credentials or network issues")
        print(f"   • Image format not supported")
        print(f"   • Mathematical content too complex or unclear")
    
    def _detect_issues(self, result: MathpixResult) -> list:
        """Detect common issues in OCR results."""
        
        issues = []
        
        # Check for character artifacts
        chinese_chars = ['圆', '图', '四川', '回', '國', '日', '口', '中']
        found_chinese = [char for char in chinese_chars if char in result.latex]
        if found_chinese:
            issues.append(f"Chinese character artifacts: {found_chinese}")
        
        # Check for very short output
        if len(result.latex.strip()) < 3:
            issues.append("Output is very short or empty")
        
        # Check for non-mathematical content
        if 'text{' in result.latex and '\\' not in result.latex.replace('\\text{', ''):
            issues.append("Output appears to be mostly text, not mathematics")
        
        return issues
    
    def _analyze_mathematical_content(self, latex: str) -> list:
        """Analyze mathematical elements in the LaTeX output."""
        
        elements = []
        
        # Basic operators
        if any(op in latex for op in ['=', '+', '-', '*', '/']):
            elements.append("basic operators")
        
        # Fractions
        if 'frac' in latex:
            elements.append("fractions")
        
        # Exponents and subscripts
        if '^' in latex:
            elements.append("superscripts")
        if '_' in latex:
            elements.append("subscripts")
        
        # Advanced functions
        if any(func in latex for func in ['int', 'sum', 'lim', 'log', 'sin', 'cos', 'tan']):
            elements.append("advanced functions")
        
        # Roots
        if 'sqrt' in latex:
            elements.append("square roots")
        
        # Matrices
        if any(matrix in latex for matrix in ['begin{matrix}', 'begin{pmatrix}', 'begin{bmatrix}']):
            elements.append("matrices")
        
        # Greek letters
        if any(greek in latex for greek in ['alpha', 'beta', 'gamma', 'delta', 'pi', 'theta', 'sigma']):
            elements.append("Greek letters")
        
        return elements
    
    def _calculate_accuracy(self, actual: str, expected: str) -> float:
        """Calculate similarity between actual and expected LaTeX."""
        
        # Clean and normalize both strings
        actual_clean = actual.strip().replace(' ', '').replace('\n', '')
        expected_clean = expected.strip().replace(' ', '').replace('\n', '')
        
        if expected_clean == actual_clean:
            return 1.0
        
        # Use difflib for character-level similarity
        from difflib import SequenceMatcher
        matcher = SequenceMatcher(None, expected_clean, actual_clean)
        return matcher.ratio()
    
    def _save_test_results(self, result: MathpixResult, filename: str, 
                          quality_metrics: Optional[object], expected_latex: Optional[str],
                          original_image_path: str):
        """Save test results to JSON file."""
        
        from datetime import datetime
        import json
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.results_dir / f"single_test_{Path(filename).stem}_{timestamp}.json"
        
        # Prepare data for JSON serialization
        results_data = {
            "filename": filename,
            "original_image_path": original_image_path,
            "timestamp": datetime.now().isoformat(),
            "mathpix_result": {
                "success": result.success,
                "latex": result.latex,
                "confidence_score": result.confidence_scores.overall,
                "processing_time_ms": result.processing_time_ms,
                "symbol_count": len(result.confidence_scores.symbols),
                "error_message": result.error_message
            },
            "expected_latex": expected_latex,
            "accuracy_score": self._calculate_accuracy(result.latex, expected_latex) if expected_latex and result.success else None,
            "issues_detected": self._detect_issues(result) if result.success else [],
            "mathematical_elements": self._analyze_mathematical_content(result.latex) if result.success else []
        }
        
        # Add image quality metrics if available
        if quality_metrics:
            results_data["image_quality"] = {
                "resolution": quality_metrics.resolution,
                "dpi_estimate": quality_metrics.dpi_estimate,
                "contrast_score": quality_metrics.contrast_score,
                "sharpness_score": quality_metrics.sharpness_score,
                "brightness_score": quality_metrics.brightness_score,
                "recommended_for_ocr": quality_metrics.recommended_for_ocr,
                "issues": quality_metrics.issues,
                "improvements": quality_metrics.improvements
            }
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results_data, f, indent=2)
            print(f"\n💾 Test results saved to: {results_file}")
        except Exception as e:
            print(f"⚠️  Failed to save results: {str(e)}")
    
    def _print_recommendations(self, result: MathpixResult, quality_metrics: Optional[object], 
                              expected_latex: Optional[str]):
        """Print recommendations based on test results."""
        
        print(f"\n💡 Recommendations:")
        
        if result.success:
            if result.confidence_scores.overall >= 0.8:
                print("   ✅ Excellent results - continue with similar image quality")
                print("   ✅ This image quality works well with current API configuration")
            elif result.confidence_scores.overall >= 0.6:
                print("   ⚠️  Good results but could be improved:")
                print("      • Consider higher resolution images")
                print("      • Ensure better contrast between writing and background")
                print("      • Verify handwriting is clear and well-spaced")
            else:
                print("   ❌ Poor results - significant improvements needed:")
                print("      • Use much higher resolution (600+ DPI)")
                print("      • Improve lighting and contrast")
                print("      • Consider rewriting with clearer handwriting")
                print("      • Test with printed equations for comparison")
        else:
            print("   ❌ Processing failed - check these items:")
            print("      • Verify image file is not corrupted")
            print("      • Check network connection and API credentials")
            print("      • Try with a different image format")
            print("      • Ensure image contains clear mathematical content")
        
        # Image quality recommendations
        if quality_metrics and not quality_metrics.recommended_for_ocr:
            print(f"\n📸 Image Quality Improvements:")
            for improvement in quality_metrics.improvements[:3]:
                print(f"      • {improvement}")
        
        # Accuracy recommendations if expected LaTeX available
        if expected_latex and result.success:
            accuracy = self._calculate_accuracy(result.latex, expected_latex)
            if accuracy < 0.8:
                print(f"\n🎯 Accuracy Improvements:")
                print(f"      • Review handwriting clarity for misrecognized symbols")
                print(f"      • Ensure mathematical notation follows standard conventions")
                print(f"      • Consider testing with printed version of the equation")


async def main():
    """Command line interface for single image testing."""
    
    parser = argparse.ArgumentParser(description="Test a single image with enhanced analysis")
    parser.add_argument('image_path', help='Path to image file')
    parser.add_argument('--no-quality-check', action='store_true', 
                       help='Skip image quality assessment')
    parser.add_argument('--no-save', action='store_true', 
                       help='Skip saving results')
    parser.add_argument('--optimize', action='store_true',
                       help='Optimize image if quality is poor')
    
    args = parser.parse_args()
    
    try:
        tester = SingleImageTester()
        
        result = await tester.test_image(
            args.image_path,
            assess_quality=not args.no_quality_check,
            save_results=not args.no_save,
            optimize_if_needed=args.optimize
        )
        
        return 0 if result and result.success else 1
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return 1


if __name__ == "__main__":
    exit(asyncio.run(main()))