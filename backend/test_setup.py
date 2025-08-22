"""
Quick setup verification script.

This script tests the basic functionality of the backend without requiring
external dependencies like PostgreSQL, Redis, or Mathpix API.
"""

import asyncio
import io
from PIL import Image
import sys
import traceback

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.image_processor import ImageProcessor
from app.models.schemas import ConfidenceScores, SymbolConfidence
from app.core.config import settings


def create_test_image() -> bytes:
    """Create a simple test image."""
    img = Image.new('RGB', (300, 150), color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=85)
    return buffer.getvalue()


def test_image_processor():
    """Test image processing functionality."""
    print("Testing image processor...")
    
    try:
        # Create test image
        image_bytes = create_test_image()
        print(f"✓ Created test image ({len(image_bytes)} bytes)")
        
        # Test validation
        validation = ImageProcessor.validate_image(image_bytes, "image/jpeg")
        assert validation.is_valid, f"Image validation failed: {validation.error_message}"
        print(f"✓ Image validation passed: {validation.width}x{validation.height}")
        
        # Test hash generation
        image_hash = ImageProcessor.extract_image_hash(image_bytes)
        assert len(image_hash) == 64, "Hash should be 64 characters"
        print(f"✓ Generated image hash: {image_hash[:16]}...")
        
        # Test complexity analysis
        complexity = ImageProcessor.analyze_complexity(image_bytes)
        assert 0.0 <= complexity <= 1.0, "Complexity should be between 0.0 and 1.0"
        print(f"✓ Complexity analysis: {complexity:.3f}")
        
        # Test preprocessing
        processed = ImageProcessor.preprocess_image(image_bytes, "image/jpeg")
        assert processed.image_bytes is not None
        assert processed.processing_time_ms >= 0
        print(f"✓ Image preprocessing completed in {processed.processing_time_ms}ms")
        print(f"  - Original size: {len(image_bytes)} bytes")
        print(f"  - Processed size: {processed.file_size} bytes")
        print(f"  - Dimensions: {processed.width}x{processed.height}")
        
        return True
        
    except Exception as e:
        print(f"✗ Image processor test failed: {str(e)}")
        traceback.print_exc()
        return False


def test_pydantic_models():
    """Test Pydantic model functionality."""
    print("\nTesting Pydantic models...")
    
    try:
        # Test SymbolConfidence
        symbol = SymbolConfidence(
            symbol="x",
            confidence=0.95,
            position=[10, 15, 20, 25]
        )
        print(f"✓ Created SymbolConfidence: {symbol.symbol} ({symbol.confidence})")
        
        # Test ConfidenceScores
        confidence_scores = ConfidenceScores(
            overall=0.92,
            symbols=[symbol]
        )
        print(f"✓ Created ConfidenceScores: {confidence_scores.overall}")
        
        # Test serialization
        scores_dict = confidence_scores.model_dump()
        assert "overall" in scores_dict
        assert "symbols" in scores_dict
        print("✓ Model serialization works")
        
        return True
        
    except Exception as e:
        print(f"✗ Pydantic models test failed: {str(e)}")
        traceback.print_exc()
        return False


def test_configuration():
    """Test application configuration."""
    print("\nTesting configuration...")
    
    try:
        print(f"✓ Debug mode: {settings.DEBUG}")
        print(f"✓ Max image size: {settings.MAX_IMAGE_SIZE:,} bytes")
        print(f"✓ Max image dimensions: {settings.MAX_IMAGE_WIDTH}x{settings.MAX_IMAGE_HEIGHT}")
        print(f"✓ Image quality: {settings.IMAGE_QUALITY}%")
        print(f"✓ Log level: {settings.LOG_LEVEL}")
        print(f"✓ Rate limits: Free={settings.RATE_LIMIT_FREE_TIER}, Student={settings.RATE_LIMIT_STUDENT_TIER}")
        
        # Check if API keys are configured (don't print them)
        if settings.MATHPIX_APP_ID and settings.MATHPIX_APP_KEY:
            print("✓ Mathpix API credentials configured")
        else:
            print("! Mathpix API credentials not configured (expected for development)")
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {str(e)}")
        traceback.print_exc()
        return False


def test_imports():
    """Test that all modules can be imported."""
    print("\nTesting imports...")
    
    modules_to_test = [
        "app.core.config",
        "app.core.logging", 
        "app.models.schemas",
        "app.models.database",
        "app.services.image_processor",
        "app.services.mathpix_client",
        "app.services.ocr_service",
        "app.api.routes.ocr"
    ]
    
    for module_name in modules_to_test:
        try:
            __import__(module_name)
            print(f"✓ {module_name}")
        except ImportError as e:
            print(f"✗ {module_name}: {str(e)}")
            return False
    
    return True


async def test_async_functionality():
    """Test async functionality."""
    print("\nTesting async functionality...")
    
    try:
        # Test async sleep (simple async operation)
        await asyncio.sleep(0.1)
        print("✓ Basic async operation works")
        
        # Test that we can import async components
        from app.services.mathpix_client import MathpixClient
        from app.core.redis_client import RedisService
        
        print("✓ Async service imports work")
        
        return True
        
    except Exception as e:
        print(f"✗ Async functionality test failed: {str(e)}")
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("🚀 Running backend setup verification...\n")
    
    test_results = []
    
    # Run synchronous tests
    test_results.append(("Imports", test_imports()))
    test_results.append(("Configuration", test_configuration()))
    test_results.append(("Pydantic Models", test_pydantic_models()))
    test_results.append(("Image Processor", test_image_processor()))
    
    # Run async tests
    async def run_async_tests():
        return await test_async_functionality()
    
    test_results.append(("Async Functionality", asyncio.run(run_async_tests())))
    
    # Summary
    print("\n" + "="*50)
    print("SETUP VERIFICATION SUMMARY")
    print("="*50)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:<20} {status}")
        if result:
            passed += 1
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Backend setup is working correctly.")
        print("\nNext steps:")
        print("1. Set up PostgreSQL database")
        print("2. Set up Redis server")
        print("3. Configure Mathpix API credentials in .env file")
        print("4. Run: uvicorn main:app --reload")
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()