"""
Focused test for the handwritten matrix image (IMG_1423.JPG).

This script specifically tests the handwritten matrix image with our current
Text API implementation to establish a baseline before comparison testing.
"""

import asyncio
import sys
import time
import json
from pathlib import Path
from typing import Optional, Dict, Any

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.mathpix_client import MathpixClient, MathpixResult
from app.core.config import settings


class HandwrittenMatrixTester:
    """Focused testing for the handwritten matrix image."""
    
    def __init__(self):
        self.matrix_image_path = Path("/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG")
    
    def load_matrix_image(self) -> bytes:
        """Load the handwritten matrix image."""
        if not self.matrix_image_path.exists():
            raise FileNotFoundError(f"Matrix image not found: {self.matrix_image_path}")
        
        with open(self.matrix_image_path, 'rb') as f:
            return f.read()
    
    async def test_current_api(self, image_bytes: bytes) -> Optional[MathpixResult]:
        """Test current Text API implementation with the matrix image."""
        print("🔍 Testing Current Text API with Handwritten Matrix...")
        
        try:
            async with MathpixClient() as client:
                start_time = time.time()
                result = await client.process_image(image_bytes, "image/jpeg")
                end_time = time.time()
                
                processing_time = (end_time - start_time) * 1000
                
                print(f"Processing completed in {processing_time:.0f}ms")
                
                if result.success:
                    print("\n✅ SUCCESS - Matrix Recognition Results:")
                    print(f"   Overall Confidence: {result.confidence_scores.overall:.3f}")
                    print(f"   Symbol Count: {len(result.confidence_scores.symbols)}")
                    print(f"   API Processing Time: {result.processing_time_ms}ms")
                    print(f"   LaTeX Length: {len(result.latex)} characters")
                    
                    # Display LaTeX output
                    print(f"\n📝 LaTeX Output:")
                    if len(result.latex) > 200:
                        print(f"   {result.latex[:200]}...")
                        print(f"   (truncated, full output has {len(result.latex)} characters)")
                    else:
                        print(f"   {result.latex}")
                    
                    # Check for matrix-specific LaTeX elements
                    matrix_elements = [
                        'begin{pmatrix}', 'begin{bmatrix}', 'begin{matrix}',
                        'end{pmatrix}', 'end{bmatrix}', 'end{matrix}',
                        '\\\\', '&'  # Row and column separators
                    ]
                    
                    found_matrix_elements = [elem for elem in matrix_elements if elem in result.latex]
                    
                    if found_matrix_elements:
                        print(f"\n✅ Matrix Elements Found: {found_matrix_elements}")
                        print("   This indicates proper matrix structure recognition")
                    else:
                        print("\n⚠️  No standard matrix LaTeX elements found")
                        print("   The image may not contain a recognizable matrix structure")
                    
                    # Analyze confidence quality
                    if result.confidence_scores.overall >= 0.8:
                        confidence_assessment = "EXCELLENT"
                    elif result.confidence_scores.overall >= 0.6:
                        confidence_assessment = "GOOD"
                    elif result.confidence_scores.overall >= 0.4:
                        confidence_assessment = "FAIR"
                    else:
                        confidence_assessment = "POOR"
                    
                    print(f"\n🎯 Confidence Assessment: {confidence_assessment}")
                    
                    # Symbol-level analysis
                    if result.confidence_scores.symbols:
                        symbol_confidences = [s.confidence for s in result.confidence_scores.symbols]
                        avg_symbol_confidence = sum(symbol_confidences) / len(symbol_confidences)
                        min_symbol_confidence = min(symbol_confidences)
                        max_symbol_confidence = max(symbol_confidences)
                        
                        print(f"\n📊 Symbol-Level Analysis:")
                        print(f"   Average Symbol Confidence: {avg_symbol_confidence:.3f}")
                        print(f"   Min Symbol Confidence: {min_symbol_confidence:.3f}")
                        print(f"   Max Symbol Confidence: {max_symbol_confidence:.3f}")
                        
                        # Find symbols with very low confidence
                        low_confidence_symbols = [s for s in result.confidence_scores.symbols if s.confidence < 0.3]
                        if low_confidence_symbols:
                            print(f"   ⚠️  {len(low_confidence_symbols)} symbols have confidence < 0.3")
                            for symbol in low_confidence_symbols[:5]:  # Show first 5
                                print(f"      '{symbol.symbol}': {symbol.confidence:.3f}")
                    
                    return result
                    
                else:
                    print(f"\n❌ FAILURE: {result.error_message}")
                    return result
                    
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            return None
    
    def analyze_matrix_recognition(self, result: MathpixResult) -> Dict[str, Any]:
        """Analyze the quality of matrix recognition."""
        
        if not result or not result.success:
            return {
                "recognition_success": False,
                "matrix_structure": False,
                "quality_score": 0,
                "recommendations": ["API call failed - check credentials and connectivity"]
            }
        
        analysis = {
            "recognition_success": True,
            "overall_confidence": result.confidence_scores.overall,
            "latex_length": len(result.latex),
            "symbol_count": len(result.confidence_scores.symbols),
            "processing_time_ms": result.processing_time_ms
        }
        
        # Check for matrix structure
        matrix_indicators = [
            'begin{pmatrix}', 'begin{bmatrix}', 'begin{matrix}',
            'pmatrix}', 'bmatrix}', 'matrix}',
            '\\\\', '&'
        ]
        
        found_indicators = [ind for ind in matrix_indicators if ind in result.latex]
        analysis["matrix_indicators_found"] = found_indicators
        analysis["matrix_structure"] = len(found_indicators) >= 2  # Need at least 2 indicators for matrix
        
        # Calculate quality score (0-100)
        quality_score = 0
        
        # Confidence contribution (40 points)
        quality_score += min(40, result.confidence_scores.overall * 40)
        
        # Matrix structure contribution (30 points)
        if analysis["matrix_structure"]:
            quality_score += 30
        elif found_indicators:
            quality_score += 15  # Partial credit
        
        # LaTeX content contribution (20 points) 
        if len(result.latex) > 50:
            quality_score += 20
        elif len(result.latex) > 20:
            quality_score += 10
        
        # Processing time contribution (10 points)
        if result.processing_time_ms < 3000:
            quality_score += 10
        elif result.processing_time_ms < 5000:
            quality_score += 5
        
        analysis["quality_score"] = min(100, quality_score)
        
        # Generate recommendations
        recommendations = []
        
        if result.confidence_scores.overall < 0.6:
            recommendations.append("Low confidence score - consider image preprocessing")
        
        if not analysis["matrix_structure"]:
            recommendations.append("No clear matrix structure detected - verify image contains a matrix")
        
        if len(result.latex) < 20:
            recommendations.append("Very short LaTeX output - may indicate recognition failure")
        
        if result.processing_time_ms > 5000:
            recommendations.append("Slow processing time - consider image optimization")
        
        if not recommendations:
            if analysis["quality_score"] >= 80:
                recommendations.append("Excellent matrix recognition results")
            elif analysis["quality_score"] >= 60:
                recommendations.append("Good matrix recognition with room for improvement")
            else:
                recommendations.append("Matrix recognition needs improvement")
        
        analysis["recommendations"] = recommendations
        
        return analysis
    
    def print_analysis(self, analysis: Dict[str, Any]):
        """Print detailed analysis results."""
        print("\n" + "="*60)
        print("HANDWRITTEN MATRIX RECOGNITION ANALYSIS")
        print("="*60)
        
        if not analysis["recognition_success"]:
            print("❌ Recognition failed")
            for rec in analysis["recommendations"]:
                print(f"   • {rec}")
            return
        
        print(f"Overall Quality Score: {analysis['quality_score']:.0f}/100")
        print(f"Recognition Confidence: {analysis['overall_confidence']:.3f}")
        print(f"Matrix Structure Detected: {'✅ Yes' if analysis['matrix_structure'] else '❌ No'}")
        print(f"LaTeX Output Length: {analysis['latex_length']} characters")
        print(f"Processing Time: {analysis['processing_time_ms']}ms")
        
        if analysis["matrix_indicators_found"]:
            print(f"\nMatrix Indicators Found: {analysis['matrix_indicators_found']}")
        
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(analysis["recommendations"], 1):
            print(f"{i}. {rec}")
        
        # Quality assessment
        score = analysis["quality_score"]
        if score >= 80:
            print(f"\n🎉 EXCELLENT: Matrix recognition is working very well")
        elif score >= 60:
            print(f"\n✅ GOOD: Matrix recognition is functional with room for improvement")
        elif score >= 40:
            print(f"\n⚠️  FAIR: Matrix recognition needs optimization")
        else:
            print(f"\n❌ POOR: Matrix recognition needs significant improvement")
    
    def save_results(self, result: MathpixResult, analysis: Dict[str, Any]):
        """Save test results to JSON file."""
        timestamp = int(time.time())
        output_file = f"handwritten_matrix_test_results_{timestamp}.json"
        
        data = {
            "test_metadata": {
                "image_path": str(self.matrix_image_path),
                "timestamp": timestamp,
                "api_endpoint": "v3/text"
            },
            "result": {
                "success": result.success if result else False,
                "latex": result.latex if result else "",
                "confidence": result.confidence_scores.overall if result else 0,
                "symbol_count": len(result.confidence_scores.symbols) if result and result.success else 0,
                "processing_time_ms": result.processing_time_ms if result else 0,
                "error_message": result.error_message if result else "Unknown error"
            },
            "analysis": analysis
        }
        
        try:
            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"\n💾 Results saved to: {output_file}")
        except Exception as e:
            print(f"❌ Error saving results: {str(e)}")


async def main():
    """Main function to test handwritten matrix image."""
    print("🔬 Handwritten Matrix Recognition Test")
    print("Testing IMG_1423.JPG with current Text API implementation")
    print("="*60)
    
    # Check API credentials
    if not settings.MATHPIX_APP_ID or not settings.MATHPIX_APP_KEY:
        print("❌ Mathpix API credentials not configured")
        print("Please set MATHPIX_APP_ID and MATHPIX_APP_KEY environment variables")
        return False
    
    print(f"✅ API credentials configured")
    print(f"   App ID: {settings.MATHPIX_APP_ID[:20]}...")
    print(f"   API URL: {settings.MATHPIX_API_URL}")
    
    try:
        tester = HandwrittenMatrixTester()
        
        # Load image
        print(f"\n📸 Loading matrix image...")
        image_bytes = tester.load_matrix_image()
        print(f"✅ Image loaded: {len(image_bytes):,} bytes")
        
        # Test current API
        result = await tester.test_current_api(image_bytes)
        
        # Analyze results
        analysis = tester.analyze_matrix_recognition(result)
        
        # Print detailed analysis
        tester.print_analysis(analysis)
        
        # Save results
        if result:
            tester.save_results(result, analysis)
        
        # Return success status
        return result and result.success and analysis["quality_score"] >= 40
        
    except FileNotFoundError as e:
        print(f"❌ Image file error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    print(f"\n{'✅ TEST PASSED' if success else '❌ TEST FAILED'}")
    sys.exit(0 if success else 1)