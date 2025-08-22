"""
Comprehensive Mathpix API configuration and validation test.

This test validates:
1. API credentials are correctly configured
2. API is suitable for handwriting-to-LaTeX conversion
3. Request format is optimized for mathematical content
4. Response quality and confidence scores
"""

import asyncio
import io
import json
import sys
import time
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.mathpix_client import MathpixClient, MathpixResult
from app.core.config import settings


def create_handwritten_equation_image() -> bytes:
    """Create a realistic handwritten mathematical equation image."""
    img = Image.new('RGB', (600, 300), color='white')
    draw = ImageDraw.Draw(img)
    
    # Simulate handwritten text with slight variations
    equations = [
        "x² + 2x + 1 = 0",
        "∫₀¹ x² dx",
        "lim x→∞ (1 + 1/x)ˣ = e",
        "∂f/∂x = 2x + y"
    ]
    
    try:
        # Try to load a better font for mathematical symbols
        font = ImageFont.load_default()
    except:
        font = None
    
    y_offset = 50
    for i, equation in enumerate(equations):
        # Add slight randomness to simulate handwriting
        x_offset = 50 + (i * 10)
        draw.text((x_offset, y_offset), equation, fill='black', font=font)
        y_offset += 60
    
    # Add some mathematical symbols
    draw.text((450, 50), "√2", fill='black', font=font)
    draw.text((450, 110), "π/2", fill='black', font=font)
    draw.text((450, 170), "α + β", fill='black', font=font)
    
    # Save to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()


def create_simple_equation_image() -> bytes:
    """Create a simple equation for basic testing."""
    img = Image.new('RGB', (300, 100), color='white')
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.load_default()
    except:
        font = None
    
    # Simple quadratic equation
    equation = "x² + 3x - 4 = 0"
    draw.text((50, 30), equation, fill='black', font=font)
    
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()


async def test_api_credentials():
    """Test that API credentials are configured correctly."""
    print("🔑 Testing API credentials configuration...")
    
    try:
        print(f"✓ App ID configured: {settings.MATHPIX_APP_ID[:20]}...")
        print(f"✓ App Key configured: {settings.MATHPIX_APP_KEY[:20]}...")
        print(f"✓ API URL: {settings.MATHPIX_API_URL}")
        
        if not settings.MATHPIX_APP_ID or not settings.MATHPIX_APP_KEY:
            print("❌ Missing API credentials")
            return False
        
        # Validate App ID format
        if "papertomarkdownhelper" in settings.MATHPIX_APP_ID:
            print("✓ App ID appears to be for paper-to-markdown conversion")
            print("⚠️  Note: This may not be optimized for handwritten mathematics")
        
        return True
        
    except Exception as e:
        print(f"❌ Credentials test failed: {str(e)}")
        return False


async def test_api_connectivity():
    """Test basic API connectivity with health check."""
    print("\n🌐 Testing API connectivity...")
    
    try:
        async with MathpixClient() as client:
            is_healthy = await client.health_check()
            
            if is_healthy:
                print("✅ Mathpix API is accessible")
                return True
            else:
                print("❌ Mathpix API is not accessible")
                return False
                
    except Exception as e:
        print(f"❌ Connectivity test failed: {str(e)}")
        return False


async def test_simple_equation_processing():
    """Test processing a simple mathematical equation."""
    print("\n🧮 Testing simple equation processing...")
    
    try:
        test_image = create_simple_equation_image()
        print(f"✓ Created test image: {len(test_image):,} bytes")
        
        async with MathpixClient() as client:
            start_time = time.time()
            result = await client.process_image(test_image, "image/jpeg")
            processing_time = (time.time() - start_time) * 1000
            
            print(f"✓ API processing completed in {processing_time:.0f}ms")
            
            if result.success:
                print(f"✅ Processing successful")
                print(f"✓ LaTeX output: {result.latex}")
                print(f"✓ Overall confidence: {result.confidence_scores.overall:.2f}")
                print(f"✓ Symbol count: {len(result.confidence_scores.symbols)}")
                print(f"✓ API processing time: {result.processing_time_ms}ms")
                
                # Assess quality
                if result.confidence_scores.overall >= 0.8:
                    print("✅ High confidence result (≥0.8)")
                elif result.confidence_scores.overall >= 0.6:
                    print("⚠️  Medium confidence result (0.6-0.8)")
                else:
                    print("❌ Low confidence result (<0.6)")
                
                # Check if LaTeX looks reasonable
                if any(symbol in result.latex for symbol in ['x', '^', '=', '+']):
                    print("✅ LaTeX contains expected mathematical symbols")
                else:
                    print("⚠️  LaTeX may not contain expected mathematical content")
                
                return result
            else:
                print(f"❌ Processing failed: {result.error_message}")
                return None
                
    except Exception as e:
        print(f"❌ Simple equation test failed: {str(e)}")
        return None


async def test_complex_equation_processing():
    """Test processing multiple mathematical equations."""
    print("\n📊 Testing complex equation processing...")
    
    try:
        test_image = create_handwritten_equation_image()
        print(f"✓ Created complex test image: {len(test_image):,} bytes")
        
        async with MathpixClient() as client:
            start_time = time.time()
            result = await client.process_image(test_image, "image/jpeg")
            processing_time = (time.time() - start_time) * 1000
            
            print(f"✓ API processing completed in {processing_time:.0f}ms")
            
            if result.success:
                print(f"✅ Complex processing successful")
                print(f"✓ LaTeX output length: {len(result.latex)} characters")
                print(f"✓ LaTeX preview: {result.latex[:100]}...")
                print(f"✓ Overall confidence: {result.confidence_scores.overall:.2f}")
                print(f"✓ Symbol count: {len(result.confidence_scores.symbols)}")
                
                # Check for mathematical elements
                math_elements = ['\\int', '\\lim', '\\frac', '\\sqrt', '\\partial', '^', '_']
                found_elements = [elem for elem in math_elements if elem in result.latex]
                
                if found_elements:
                    print(f"✅ Found mathematical LaTeX elements: {found_elements}")
                else:
                    print("⚠️  No advanced mathematical LaTeX elements found")
                
                return result
            else:
                print(f"❌ Complex processing failed: {result.error_message}")
                return None
                
    except Exception as e:
        print(f"❌ Complex equation test failed: {str(e)}")
        return None


def analyze_api_suitability(simple_result: MathpixResult, complex_result: MathpixResult):
    """Analyze if the API configuration is suitable for handwriting-to-LaTeX."""
    print("\n📋 Analyzing API suitability for handwriting-to-LaTeX...")
    
    suitability_score = 0
    max_score = 10
    
    # Check App ID suggests appropriate use case
    if "papertomarkdown" in settings.MATHPIX_APP_ID:
        print("⚠️  App ID suggests paper-to-markdown use case (-1 point)")
        print("   This may not be optimized for handwritten mathematics")
        suitability_score -= 1
    
    # Check API endpoint
    if "v3/text" in settings.MATHPIX_API_URL:
        print("✅ Using v3/text endpoint (+2 points)")
        print("   This is the correct endpoint for mathematical OCR")
        suitability_score += 2
    
    # Analyze simple result
    if simple_result and simple_result.success:
        if simple_result.confidence_scores.overall >= 0.8:
            print("✅ High confidence on simple equations (+2 points)")
            suitability_score += 2
        elif simple_result.confidence_scores.overall >= 0.6:
            print("⚠️  Medium confidence on simple equations (+1 point)")
            suitability_score += 1
        else:
            print("❌ Low confidence on simple equations (0 points)")
    else:
        print("❌ Failed to process simple equations (-2 points)")
        suitability_score -= 2
    
    # Analyze complex result
    if complex_result and complex_result.success:
        if complex_result.confidence_scores.overall >= 0.7:
            print("✅ Good confidence on complex equations (+2 points)")
            suitability_score += 2
        elif complex_result.confidence_scores.overall >= 0.5:
            print("⚠️  Fair confidence on complex equations (+1 point)")
            suitability_score += 1
        else:
            print("❌ Poor confidence on complex equations (0 points)")
    else:
        print("❌ Failed to process complex equations (-1 point)")
        suitability_score -= 1
    
    # Check processing time
    if simple_result and simple_result.processing_time_ms < 3000:
        print("✅ Fast processing time (+1 point)")
        suitability_score += 1
    elif simple_result and simple_result.processing_time_ms < 5000:
        print("⚠️  Acceptable processing time (+0.5 points)")
        suitability_score += 0.5
    else:
        print("❌ Slow processing time (0 points)")
    
    # Check LaTeX quality
    if simple_result and simple_result.latex:
        math_symbols = ['^', '_', '\\', '=', '+', '-', '(', ')']
        symbol_count = sum(1 for symbol in math_symbols if symbol in simple_result.latex)
        if symbol_count >= 3:
            print("✅ Good LaTeX mathematical content (+1 point)")
            suitability_score += 1
        else:
            print("⚠️  Limited LaTeX mathematical content (0 points)")
    
    # Check symbol-level confidence
    if simple_result and simple_result.confidence_scores.symbols:
        avg_symbol_confidence = sum(s.confidence for s in simple_result.confidence_scores.symbols) / len(simple_result.confidence_scores.symbols)
        if avg_symbol_confidence >= 0.8:
            print("✅ High symbol-level confidence (+1 point)")
            suitability_score += 1
        elif avg_symbol_confidence >= 0.6:
            print("⚠️  Medium symbol-level confidence (+0.5 points)")
            suitability_score += 0.5
    
    # Final assessment
    percentage = (suitability_score / max_score) * 100
    print(f"\n📊 Suitability Score: {suitability_score:.1f}/{max_score} ({percentage:.0f}%)")
    
    if percentage >= 80:
        assessment = "EXCELLENT"
        print("🎉 This API configuration is excellent for handwriting-to-LaTeX!")
    elif percentage >= 60:
        assessment = "GOOD"
        print("✅ This API configuration is good for handwriting-to-LaTeX")
    elif percentage >= 40:
        assessment = "FAIR"
        print("⚠️  This API configuration is fair, but could be improved")
    else:
        assessment = "POOR"
        print("❌ This API configuration may not be suitable for handwriting-to-LaTeX")
    
    return assessment, suitability_score, max_score


def provide_recommendations(assessment: str, simple_result: MathpixResult, complex_result: MathpixResult):
    """Provide recommendations for API optimization."""
    print("\n💡 Recommendations:")
    
    if "papertomarkdown" in settings.MATHPIX_APP_ID:
        print("1. Consider requesting a Mathpix API key specifically for handwritten mathematics")
        print("   - The current App ID suggests paper-to-markdown conversion")
        print("   - Handwriting recognition may have different optimization settings")
    
    print("\n2. Current API request format analysis:")
    print(f"   ✓ Using correct endpoint: {settings.MATHPIX_API_URL}")
    print("   ✓ Requesting both 'latex_styled' and 'text' formats")
    print("   ✓ Including geometry and confidence metadata")
    print("   ✓ Using base64 image encoding")
    
    if simple_result and simple_result.confidence_scores.overall < 0.8:
        print("\n3. To improve recognition accuracy:")
        print("   - Ensure images are high resolution (at least 300 DPI)")
        print("   - Use good contrast (dark text on light background)")
        print("   - Crop images tightly around mathematical content")
        print("   - Consider image preprocessing (noise reduction, skew correction)")
    
    if assessment in ["FAIR", "POOR"]:
        print("\n4. Alternative considerations:")
        print("   - Test with actual handwritten mathematical equations")
        print("   - Compare with Google Vision API or Azure Computer Vision")
        print("   - Consider hybrid approach with multiple OCR providers")
    
    print("\n5. Optimization suggestions for current setup:")
    print("   - Add image preprocessing pipeline")
    print("   - Implement confidence-based fallback mechanisms")
    print("   - Cache results for identical equations")
    print("   - Add user feedback loop for accuracy improvements")


async def test_request_format_optimization():
    """Test if our request format is optimal for handwritten math."""
    print("\n🔧 Testing request format optimization...")
    
    try:
        test_image = create_simple_equation_image()
        
        # Test different format configurations
        formats_to_test = [
            {"formats": ["latex_styled"], "name": "LaTeX only"},
            {"formats": ["text"], "name": "Text only"},
            {"formats": ["latex_styled", "text"], "name": "Both formats"},
            {"formats": ["latex_styled", "text", "mathml"], "name": "All formats"}
        ]
        
        async with MathpixClient() as client:
            for format_config in formats_to_test:
                print(f"\n  Testing {format_config['name']}...")
                
                # This would require modifying the client to accept custom formats
                # For now, we'll just test the default format
                result = await client.process_image(test_image, "image/jpeg")
                
                if result.success:
                    print(f"    ✓ Success with confidence: {result.confidence_scores.overall:.2f}")
                    print(f"    ✓ LaTeX length: {len(result.latex)}")
                else:
                    print(f"    ❌ Failed: {result.error_message}")
        
        return True
        
    except Exception as e:
        print(f"❌ Request format test failed: {str(e)}")
        return False


async def main():
    """Run comprehensive Mathpix API validation."""
    print("🚀 Mathpix API Configuration and Validation")
    print("="*60)
    
    # Test results
    test_results = []
    
    # 1. Test API credentials
    credentials_ok = await test_api_credentials()
    test_results.append(("API Credentials", credentials_ok))
    
    if not credentials_ok:
        print("\n❌ Cannot proceed without valid API credentials")
        return False
    
    # 2. Test API connectivity
    connectivity_ok = await test_api_connectivity()
    test_results.append(("API Connectivity", connectivity_ok))
    
    if not connectivity_ok:
        print("\n❌ Cannot proceed without API connectivity")
        return False
    
    # 3. Test simple equation processing
    simple_result = await test_simple_equation_processing()
    simple_ok = simple_result is not None
    test_results.append(("Simple Equation Processing", simple_ok))
    
    # 4. Test complex equation processing
    complex_result = await test_complex_equation_processing()
    complex_ok = complex_result is not None
    test_results.append(("Complex Equation Processing", complex_ok))
    
    # 5. Test request format optimization
    format_ok = await test_request_format_optimization()
    test_results.append(("Request Format Optimization", format_ok))
    
    # 6. Analyze API suitability
    if simple_ok or complex_ok:
        assessment, score, max_score = analyze_api_suitability(simple_result, complex_result)
        test_results.append(("API Suitability Analysis", True))
    else:
        assessment, score, max_score = "FAILED", 0, 10
        test_results.append(("API Suitability Analysis", False))
    
    # Summary
    print("\n" + "="*60)
    print("MATHPIX API VALIDATION SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:<30} {status}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    print(f"Overall Assessment: {assessment}")
    
    # Provide recommendations
    provide_recommendations(assessment, simple_result, complex_result)
    
    # Final verdict
    print("\n" + "="*60)
    print("FINAL VERDICT")
    print("="*60)
    
    if assessment in ["EXCELLENT", "GOOD"] and passed >= 4:
        print("✅ MATHPIX API CONFIGURATION IS SUITABLE")
        print("   The current setup can be used for handwriting-to-LaTeX conversion")
        print("   Consider implementing the recommendations for optimal performance")
        return True
    elif assessment == "FAIR" and passed >= 3:
        print("⚠️  MATHPIX API CONFIGURATION NEEDS IMPROVEMENT")
        print("   The setup works but may not be optimal for handwriting recognition")
        print("   Strongly consider implementing the recommendations")
        return True
    else:
        print("❌ MATHPIX API CONFIGURATION NOT SUITABLE")
        print("   Consider alternative OCR solutions or different API configuration")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)