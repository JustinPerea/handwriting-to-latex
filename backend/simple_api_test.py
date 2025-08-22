"""
Simple API validation test.

This test validates the backend API structure and core functionality
without requiring external services.
"""

import io
import sys
from PIL import Image

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.image_processor import ImageProcessor
from app.models.schemas import OCRResponse, ConfidenceScores, SymbolConfidence


def create_simple_test_image() -> bytes:
    """Create a simple test image."""
    img = Image.new('RGB', (200, 100), color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()


def test_core_services():
    """Test core services without FastAPI."""
    print("🧪 Testing core services...")
    
    try:
        # Test image processing
        test_image = create_simple_test_image()
        print(f"✓ Created test image: {len(test_image)} bytes")
        
        # Test validation
        validation = ImageProcessor.validate_image(test_image, "image/jpeg")
        if validation.is_valid:
            print("✓ Image validation works")
        else:
            print(f"❌ Image validation failed: {validation.error_message}")
            return False
        
        # Test preprocessing
        processed = ImageProcessor.preprocess_image(test_image, "image/jpeg")
        if processed.image_bytes:
            print(f"✓ Image preprocessing works: {processed.processing_time_ms}ms")
        else:
            print("❌ Image preprocessing failed")
            return False
        
        # Test hash generation
        image_hash = ImageProcessor.extract_image_hash(test_image)
        if len(image_hash) == 64:
            print(f"✓ Hash generation works: {image_hash[:16]}...")
        else:
            print("❌ Hash generation failed")
            return False
        
        # Test complexity analysis
        complexity = ImageProcessor.analyze_complexity(test_image)
        if 0.0 <= complexity <= 1.0:
            print(f"✓ Complexity analysis works: {complexity:.3f}")
        else:
            print("❌ Complexity analysis failed")
            return False
        
        print("✅ All core services working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Core services test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_pydantic_schemas():
    """Test Pydantic schema validation."""
    print("\n🧪 Testing Pydantic schemas...")
    
    try:
        # Test SymbolConfidence
        symbol = SymbolConfidence(
            symbol="x",
            confidence=0.95,
            position=[10, 15, 20, 25]
        )
        print(f"✓ SymbolConfidence: {symbol.symbol} ({symbol.confidence})")
        
        # Test ConfidenceScores
        confidence_scores = ConfidenceScores(
            overall=0.92,
            symbols=[symbol]
        )
        print(f"✓ ConfidenceScores: overall={confidence_scores.overall}")
        
        # Test OCRResponse
        ocr_response = OCRResponse(
            success=True,
            latex="x^2 + 1 = 0",
            confidence_scores=confidence_scores,
            processing_time_ms=2340,
            provider="mathpix"
        )
        print(f"✓ OCRResponse: {ocr_response.latex}")
        
        # Test serialization
        response_dict = ocr_response.model_dump()
        if "latex" in response_dict and "confidence_scores" in response_dict:
            print("✓ Schema serialization works")
        else:
            print("❌ Schema serialization failed")
            return False
        
        print("✅ All Pydantic schemas working correctly")
        return True
        
    except Exception as e:
        print(f"❌ Schema test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_fastapi_app_structure():
    """Test FastAPI app initialization."""
    print("\n🧪 Testing FastAPI app structure...")
    
    try:
        from main import app
        
        print(f"✓ FastAPI app loads: {app.title}")
        print(f"✓ Routes available: {len(app.routes)}")
        
        # Check route names
        route_paths = [route.path for route in app.routes if hasattr(route, 'path')]
        expected_paths = ['/api/ocr/process', '/api/ocr/health']
        
        for expected_path in expected_paths:
            found = any(path for path in route_paths if expected_path in path)
            if found:
                print(f"✓ Route exists: {expected_path}")
            else:
                print(f"❌ Missing route: {expected_path}")
                return False
        
        print("✅ FastAPI app structure correct")
        return True
        
    except Exception as e:
        print(f"❌ FastAPI app test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_configuration():
    """Test application configuration."""
    print("\n🧪 Testing configuration...")
    
    try:
        from app.core.config import settings
        
        print(f"✓ Debug mode: {settings.DEBUG}")
        print(f"✓ Max image size: {settings.MAX_IMAGE_SIZE:,} bytes")
        print(f"✓ Rate limits configured: Free={settings.RATE_LIMIT_FREE_TIER}")
        
        # Check critical settings exist
        critical_settings = [
            'MAX_IMAGE_SIZE', 'MAX_IMAGE_WIDTH', 'MAX_IMAGE_HEIGHT',
            'IMAGE_QUALITY', 'RATE_LIMIT_FREE_TIER', 'RATE_LIMIT_STUDENT_TIER'
        ]
        
        for setting in critical_settings:
            if hasattr(settings, setting):
                print(f"✓ Setting exists: {setting}")
            else:
                print(f"❌ Missing setting: {setting}")
                return False
        
        print("✅ Configuration correct")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {str(e)}")
        return False


def test_performance_targets():
    """Test performance against targets."""
    print("\n🧪 Testing performance targets...")
    
    try:
        import time
        
        # Test image processing speed
        test_image = create_simple_test_image()
        
        start_time = time.time()
        validation = ImageProcessor.validate_image(test_image, "image/jpeg")
        processed = ImageProcessor.preprocess_image(test_image, "image/jpeg")
        image_hash = ImageProcessor.extract_image_hash(test_image)
        complexity = ImageProcessor.analyze_complexity(test_image)
        total_time_ms = (time.time() - start_time) * 1000
        
        print(f"✓ Total processing time: {total_time_ms:.1f}ms")
        
        # Performance targets
        if total_time_ms < 500:  # Target: <500ms for image processing
            print("✅ Image processing performance target MET")
            performance_ok = True
        else:
            print("⚠️  Image processing performance target MISSED")
            performance_ok = False
        
        # Expected total time with Mathpix API would be ~2.5-3s
        expected_total_with_api = total_time_ms + 2500  # Estimated API time
        if expected_total_with_api < 3000:
            print(f"✅ Expected total with API: {expected_total_with_api:.0f}ms < 3000ms")
        else:
            print(f"⚠️  Expected total with API: {expected_total_with_api:.0f}ms >= 3000ms")
            performance_ok = False
        
        return performance_ok
        
    except Exception as e:
        print(f"❌ Performance test failed: {str(e)}")
        return False


def main():
    """Run all validation tests."""
    print("🚀 Backend API Validation Tests")
    print("="*50)
    
    test_results = []
    
    # Run validation tests
    test_results.append(("Core Services", test_core_services()))
    test_results.append(("Pydantic Schemas", test_pydantic_schemas()))
    test_results.append(("FastAPI App Structure", test_fastapi_app_structure()))
    test_results.append(("Configuration", test_configuration()))
    test_results.append(("Performance Targets", test_performance_targets()))
    
    # Summary
    print("\n" + "="*50)
    print("VALIDATION TEST SUMMARY")
    print("="*50)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:<25} {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} validation tests passed")
    
    if passed == total:
        print("\n🎉 BACKEND VALIDATION COMPLETE!")
        print("\n✅ The backend is ready for:")
        print("  • Day 2: Frontend integration")
        print("  • Production deployment")
        print("  • Real API testing with Mathpix")
        print("  • Database and Redis integration")
        
        print("\n📋 To complete full deployment:")
        print("1. Install PostgreSQL: brew install postgresql")
        print("2. Create database: createdb handwriting_latex")  
        print("3. Install Redis: brew install redis")
        print("4. Start Redis: redis-server")
        print("5. Get Mathpix API keys from mathpix.com")
        print("6. Create .env file with credentials")
        print("7. Start server: uvicorn main:app --reload")
        print("8. Test at: http://localhost:8000/docs")
        
        print("\n🚀 Ready for Week 1 Day 2: Frontend Development!")
        return True
    else:
        print(f"\n⚠️  {total - passed} validation tests failed.")
        print("Please resolve issues before proceeding.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)