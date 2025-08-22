"""
Comprehensive Mathpix API Comparison Test Script.

This script compares the performance of different Mathpix API endpoints
and our current Text API implementation with the handwritten matrix image.
"""

import asyncio
import sys
import time
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.mathpix_client import MathpixClient, MathpixResult
from app.services.convert_api_client import ConvertAPIClient, ConvertAPIResult
from app.core.config import settings


@dataclass 
class ComparisonResult:
    """Results from comparing different API approaches."""
    current_api: Optional[MathpixResult]
    convert_api_text: Optional[ConvertAPIResult] 
    convert_api_strokes: Optional[ConvertAPIResult]
    convert_api_batch: Optional[ConvertAPIResult]
    image_path: str
    image_size_bytes: int
    total_test_time_ms: int


class APIComparison:
    """Handles comparison testing between different Mathpix API implementations."""
    
    def __init__(self):
        self.handwritten_matrix_path = Path("/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG")
    
    def load_image(self, image_path: Path) -> bytes:
        """Load image file as bytes."""
        try:
            with open(image_path, 'rb') as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"Image not found: {image_path}")
        except Exception as e:
            raise Exception(f"Error loading image {image_path}: {str(e)}")
    
    async def test_current_implementation(self, image_bytes: bytes) -> Optional[MathpixResult]:
        """Test our current MathpixClient implementation."""
        print("📊 Testing Current Text API Implementation...")
        
        try:
            async with MathpixClient() as client:
                result = await client.process_image(image_bytes, "image/jpeg")
                
                if result.success:
                    print(f"✅ Current API Success")
                    print(f"   LaTeX: {result.latex[:100]}..." if len(result.latex) > 100 else f"   LaTeX: {result.latex}")
                    print(f"   Confidence: {result.confidence_scores.overall:.3f}")
                    print(f"   Symbols: {len(result.confidence_scores.symbols)}")
                    print(f"   Processing Time: {result.processing_time_ms}ms")
                else:
                    print(f"❌ Current API Failed: {result.error_message}")
                
                return result
                
        except Exception as e:
            print(f"❌ Current API Error: {str(e)}")
            return None
    
    async def test_convert_api_implementations(self, image_bytes: bytes) -> List[Optional[ConvertAPIResult]]:
        """Test various Convert API endpoint implementations."""
        print("\n🔄 Testing Convert API Endpoints...")
        
        results = []
        
        try:
            async with ConvertAPIClient() as client:
                # Test each endpoint
                endpoints_results = await client.test_all_endpoints(image_bytes, "image/jpeg")
                
                for result in endpoints_results:
                    if result.success:
                        print(f"✅ {result.api_endpoint} Success")
                        print(f"   LaTeX: {result.latex[:100]}..." if len(result.latex) > 100 else f"   LaTeX: {result.latex}")
                        print(f"   Confidence: {result.confidence_scores.overall:.3f}")
                        print(f"   Processing Time: {result.processing_time_ms}ms")
                        print(f"   Format: {result.response_format}")
                    else:
                        print(f"❌ {result.api_endpoint} Failed: {result.error_message}")
                    
                    results.append(result)
                    print()
                
        except Exception as e:
            print(f"❌ Convert API Error: {str(e)}")
            results = [None, None, None]  # text, strokes, batch
        
        # Ensure we have 3 results (pad with None if needed)
        while len(results) < 3:
            results.append(None)
        
        return results[:3]  # text, strokes, batch
    
    def analyze_results(self, comparison: ComparisonResult) -> Dict[str, Any]:
        """Analyze and compare results from different API implementations."""
        print("📈 Analyzing API Comparison Results...")
        
        analysis = {
            "summary": {},
            "confidence_comparison": {},
            "latex_comparison": {},
            "performance_comparison": {},
            "recommendations": []
        }
        
        # Collect successful results
        successful_results = []
        if comparison.current_api and comparison.current_api.success:
            successful_results.append(("Current Text API", comparison.current_api))
        
        if comparison.convert_api_text and comparison.convert_api_text.success:
            successful_results.append(("Convert Text API", comparison.convert_api_text))
        
        if comparison.convert_api_strokes and comparison.convert_api_strokes.success:
            successful_results.append(("Convert Strokes API", comparison.convert_api_strokes))
        
        if comparison.convert_api_batch and comparison.convert_api_batch.success:
            successful_results.append(("Convert Batch API", comparison.convert_api_batch))
        
        analysis["summary"]["successful_apis"] = len(successful_results)
        analysis["summary"]["total_apis_tested"] = 4
        
        if not successful_results:
            analysis["summary"]["conclusion"] = "No APIs returned successful results"
            return analysis
        
        # Confidence Analysis
        confidences = [(name, result.confidence_scores.overall) for name, result in successful_results]
        confidences.sort(key=lambda x: x[1], reverse=True)
        
        analysis["confidence_comparison"]["ranking"] = confidences
        analysis["confidence_comparison"]["highest"] = confidences[0] if confidences else None
        analysis["confidence_comparison"]["average"] = sum(conf for _, conf in confidences) / len(confidences) if confidences else 0
        
        # LaTeX Quality Analysis
        latex_outputs = [(name, result.latex, len(result.latex)) for name, result in successful_results]
        latex_outputs.sort(key=lambda x: x[2], reverse=True)  # Sort by length
        
        analysis["latex_comparison"]["outputs"] = [(name, latex[:200], length) for name, latex, length in latex_outputs]
        analysis["latex_comparison"]["longest"] = latex_outputs[0] if latex_outputs else None
        
        # Check for mathematical LaTeX elements
        math_elements = ['\\begin{', '\\matrix', '\\pmatrix', '\\bmatrix', '\\frac', '\\sum', '\\int', '^', '_', '&', '\\\\']
        for name, result in successful_results:
            math_element_count = sum(1 for element in math_elements if element in result.latex)
            analysis["latex_comparison"][f"{name}_math_elements"] = math_element_count
        
        # Performance Analysis
        processing_times = [(name, result.processing_time_ms) for name, result in successful_results]
        processing_times.sort(key=lambda x: x[1])
        
        analysis["performance_comparison"]["ranking"] = processing_times
        analysis["performance_comparison"]["fastest"] = processing_times[0] if processing_times else None
        analysis["performance_comparison"]["average"] = sum(time for _, time in processing_times) / len(processing_times) if processing_times else 0
        
        # Generate Recommendations
        if confidences:
            highest_confidence = confidences[0]
            if highest_confidence[1] >= 0.8:
                analysis["recommendations"].append(f"HIGH CONFIDENCE: {highest_confidence[0]} achieved {highest_confidence[1]:.3f} confidence")
            elif highest_confidence[1] >= 0.6:
                analysis["recommendations"].append(f"MEDIUM CONFIDENCE: Best result from {highest_confidence[0]} with {highest_confidence[1]:.3f} confidence")
            else:
                analysis["recommendations"].append(f"LOW CONFIDENCE: All APIs returned confidence below 0.6, best was {highest_confidence[0]} with {highest_confidence[1]:.3f}")
        
        # Check if there are significant differences between implementations
        if len(confidences) > 1:
            conf_diff = confidences[0][1] - confidences[-1][1]
            if conf_diff > 0.2:
                analysis["recommendations"].append(f"SIGNIFICANT DIFFERENCE: {conf_diff:.3f} confidence gap between best and worst performing APIs")
        
        # Performance recommendations
        if processing_times:
            fastest = processing_times[0]
            if fastest[1] < 2000:  # Under 2 seconds
                analysis["recommendations"].append(f"PERFORMANCE: {fastest[0]} is fastest at {fastest[1]}ms")
        
        return analysis
    
    def print_detailed_comparison(self, comparison: ComparisonResult, analysis: Dict[str, Any]):
        """Print detailed comparison results."""
        print("\n" + "="*80)
        print("DETAILED API COMPARISON RESULTS")
        print("="*80)
        
        print(f"Image: {comparison.image_path}")
        print(f"Size: {comparison.image_size_bytes:,} bytes")
        print(f"Total Test Time: {comparison.total_test_time_ms:,}ms")
        
        print(f"\nSuccessful APIs: {analysis['summary']['successful_apis']}/{analysis['summary']['total_apis_tested']}")
        
        # Confidence Rankings
        if analysis["confidence_comparison"]["ranking"]:
            print("\n🎯 CONFIDENCE RANKINGS:")
            for i, (name, confidence) in enumerate(analysis["confidence_comparison"]["ranking"], 1):
                print(f"{i}. {name}: {confidence:.3f}")
            print(f"Average Confidence: {analysis['confidence_comparison']['average']:.3f}")
        
        # Performance Rankings
        if analysis["performance_comparison"]["ranking"]:
            print("\n⚡ PERFORMANCE RANKINGS:")
            for i, (name, time_ms) in enumerate(analysis["performance_comparison"]["ranking"], 1):
                print(f"{i}. {name}: {time_ms}ms")
            print(f"Average Processing Time: {analysis['performance_comparison']['average']:.0f}ms")
        
        # LaTeX Output Comparison
        print("\n📝 LATEX OUTPUT COMPARISON:")
        for name, latex, length in analysis["latex_comparison"]["outputs"]:
            print(f"\n{name} ({length} chars):")
            print(f"  LaTeX: {latex[:150]}{'...' if length > 150 else ''}")
            
            # Show math element count
            math_elements_key = f"{name}_math_elements"
            if math_elements_key in analysis["latex_comparison"]:
                print(f"  Math Elements: {analysis['latex_comparison'][math_elements_key]}")
        
        # Recommendations
        if analysis["recommendations"]:
            print("\n💡 RECOMMENDATIONS:")
            for i, rec in enumerate(analysis["recommendations"], 1):
                print(f"{i}. {rec}")
    
    def save_results(self, comparison: ComparisonResult, analysis: Dict[str, Any], output_file: str):
        """Save comparison results to JSON file."""
        
        # Convert results to serializable format
        serializable_data = {
            "test_metadata": {
                "image_path": comparison.image_path,
                "image_size_bytes": comparison.image_size_bytes,
                "total_test_time_ms": comparison.total_test_time_ms,
                "timestamp": time.time()
            },
            "current_api_result": None,
            "convert_api_results": {},
            "analysis": analysis
        }
        
        # Serialize current API result
        if comparison.current_api:
            serializable_data["current_api_result"] = {
                "success": comparison.current_api.success,
                "latex": comparison.current_api.latex,
                "confidence": comparison.current_api.confidence_scores.overall,
                "symbol_count": len(comparison.current_api.confidence_scores.symbols),
                "processing_time_ms": comparison.current_api.processing_time_ms,
                "error_message": comparison.current_api.error_message
            }
        
        # Serialize convert API results
        convert_results = [
            ("text", comparison.convert_api_text),
            ("strokes", comparison.convert_api_strokes),
            ("batch", comparison.convert_api_batch)
        ]
        
        for endpoint_name, result in convert_results:
            if result:
                serializable_data["convert_api_results"][endpoint_name] = {
                    "success": result.success,
                    "latex": result.latex,
                    "confidence": result.confidence_scores.overall,
                    "processing_time_ms": result.processing_time_ms,
                    "api_endpoint": result.api_endpoint,
                    "response_format": result.response_format,
                    "error_message": result.error_message
                }
        
        try:
            with open(output_file, 'w') as f:
                json.dump(serializable_data, f, indent=2)
            print(f"\n💾 Results saved to: {output_file}")
        except Exception as e:
            print(f"❌ Error saving results: {str(e)}")
    
    async def run_comprehensive_comparison(self) -> ComparisonResult:
        """Run comprehensive comparison test."""
        print("🚀 Starting Comprehensive Mathpix API Comparison")
        print("="*80)
        
        # Verify image exists
        if not self.handwritten_matrix_path.exists():
            raise FileNotFoundError(f"Handwritten matrix image not found: {self.handwritten_matrix_path}")
        
        print(f"📸 Loading handwritten matrix image: {self.handwritten_matrix_path}")
        
        # Load image
        image_bytes = self.load_image(self.handwritten_matrix_path)
        image_size = len(image_bytes)
        print(f"✅ Image loaded: {image_size:,} bytes")
        
        start_time = time.time()
        
        # Test current implementation
        current_result = await self.test_current_implementation(image_bytes)
        
        # Test convert API implementations
        convert_results = await self.test_convert_api_implementations(image_bytes)
        
        end_time = time.time()
        total_test_time_ms = int((end_time - start_time) * 1000)
        
        # Create comparison result
        comparison = ComparisonResult(
            current_api=current_result,
            convert_api_text=convert_results[0] if len(convert_results) > 0 else None,
            convert_api_strokes=convert_results[1] if len(convert_results) > 1 else None,
            convert_api_batch=convert_results[2] if len(convert_results) > 2 else None,
            image_path=str(self.handwritten_matrix_path),
            image_size_bytes=image_size,
            total_test_time_ms=total_test_time_ms
        )
        
        return comparison


async def main():
    """Main function to run API comparison."""
    print("🔬 Mathpix API Comparison Testing")
    print("Testing handwritten matrix image with multiple API endpoints")
    print("="*80)
    
    # Check API credentials
    if not settings.MATHPIX_APP_ID or not settings.MATHPIX_APP_KEY:
        print("❌ Mathpix API credentials not configured")
        print("Please set MATHPIX_APP_ID and MATHPIX_APP_KEY environment variables")
        return False
    
    try:
        # Run comparison
        comparison_tool = APIComparison()
        comparison_result = await comparison_tool.run_comprehensive_comparison()
        
        # Analyze results
        analysis = comparison_tool.analyze_results(comparison_result)
        
        # Print detailed results
        comparison_tool.print_detailed_comparison(comparison_result, analysis)
        
        # Save results
        output_file = f"api_comparison_results_{int(time.time())}.json"
        comparison_tool.save_results(comparison_result, analysis, output_file)
        
        # Final assessment
        print("\n" + "="*80)
        print("FINAL ASSESSMENT")
        print("="*80)
        
        successful_apis = analysis["summary"]["successful_apis"]
        if successful_apis == 0:
            print("❌ NO SUCCESSFUL API CALLS")
            print("Check your API credentials and network connectivity")
            return False
        
        elif successful_apis == 1:
            print("⚠️  ONLY ONE API WORKING")
            print("This may indicate API endpoint compatibility issues")
            return True
        
        else:
            print(f"✅ {successful_apis} APIs WORKING SUCCESSFULLY")
            
            # Check if there are significant differences
            if analysis["confidence_comparison"]["ranking"]:
                best_confidence = analysis["confidence_comparison"]["ranking"][0][1]
                if best_confidence >= 0.8:
                    print("🎉 HIGH QUALITY RESULTS ACHIEVED")
                elif best_confidence >= 0.6:
                    print("✅ GOOD QUALITY RESULTS")
                else:
                    print("⚠️  RESULTS NEED IMPROVEMENT")
            
            return True
    
    except Exception as e:
        print(f"❌ Comparison test failed: {str(e)}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)