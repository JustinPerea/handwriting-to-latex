"""
Test script for validating Mathpix API with real handwritten equation images.

Usage:
    python test_with_real_image.py [image_path]
    
If no image_path is provided, will test with a programmatically generated equation.
"""

import asyncio
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.mathpix_client import MathpixClient


def create_realistic_handwritten_equation() -> bytes:
    """Create a more realistic handwritten equation image."""
    
    # Create a larger, higher resolution image
    img = Image.new('RGB', (800, 400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a more handwriting-like approach
    try:
        # Use default font but make it larger
        font = ImageFont.load_default()
    except:
        font = None
    
    # Draw a quadratic equation with more spacing
    equation_parts = [
        ("x", 100, 150),
        ("²", 120, 130),  # Superscript position
        ("+", 150, 150),
        ("2", 180, 150),
        ("x", 200, 150),
        ("+", 230, 150),
        ("1", 260, 150),
        ("=", 300, 150),
        ("0", 330, 150)
    ]
    
    # Draw each part with slight variations to simulate handwriting
    for char, x, y in equation_parts:
        # Add small random offset to simulate handwriting variation
        offset_x = (hash(char + str(x)) % 10) - 5
        offset_y = (hash(char + str(y)) % 6) - 3
        draw.text((x + offset_x, y + offset_y), char, fill='black', font=font)
    
    # Add equation label
    draw.text((50, 50), "Quadratic Equation:", fill='black', font=font)
    
    # Add a simple integral as well
    integral_parts = [
        ("∫", 100, 250),
        ("x", 130, 270),
        ("²", 150, 250),
        ("dx", 180, 270),
        ("=", 230, 270),
        ("x", 270, 270),
        ("³", 290, 250),
        ("/", 320, 270),
        ("3", 340, 270),
        ("+", 370, 270),
        ("C", 400, 270)
    ]
    
    for char, x, y in integral_parts:
        offset_x = (hash(char + str(x)) % 8) - 4
        offset_y = (hash(char + str(y)) % 4) - 2
        draw.text((x + offset_x, y + offset_y), char, fill='black', font=font)
    
    # Save to bytes
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=95)  # Higher quality for better OCR
    return buffer.getvalue()


async def test_image_with_mathpix(image_bytes: bytes, image_name: str = "test_image") -> None:
    """Test an image with Mathpix API and provide detailed analysis."""
    
    print(f"\n🧮 Testing {image_name}")
    print("=" * 50)
    
    try:
        async with MathpixClient() as client:
            print(f"📷 Image size: {len(image_bytes):,} bytes")
            
            # Process the image
            result = await client.process_image(image_bytes, "image/jpeg")
            
            if result.success:
                print(f"✅ Processing successful!")
                print(f"⏱️  Processing time: {result.processing_time_ms}ms")
                print(f"🎯 Overall confidence: {result.confidence_scores.overall:.3f}")
                print(f"📝 LaTeX output:")
                print(f"   {result.latex}")
                print(f"📊 Symbol count: {len(result.confidence_scores.symbols)}")
                
                if result.confidence_scores.symbols:
                    print(f"🔤 Symbol details:")
                    for symbol in result.confidence_scores.symbols[:10]:  # Show first 10
                        print(f"   '{symbol.symbol}' confidence: {symbol.confidence:.3f}")
                
                # Assess quality
                print(f"\n📋 Quality Assessment:")
                if result.confidence_scores.overall >= 0.8:
                    print("   ✅ Excellent confidence (≥0.8)")
                elif result.confidence_scores.overall >= 0.6:
                    print("   ⚠️  Good confidence (0.6-0.8)")
                elif result.confidence_scores.overall >= 0.4:
                    print("   ⚠️  Fair confidence (0.4-0.6)")
                else:
                    print("   ❌ Poor confidence (<0.4)")
                
                # Check for common issues
                print(f"\n🔍 Issue Detection:")
                chinese_chars = ['圆', '图', '四川', '回', '國', '日']
                found_chinese = [char for char in chinese_chars if char in result.latex]
                if found_chinese:
                    print(f"   ⚠️  Chinese character artifacts detected: {found_chinese}")
                else:
                    print("   ✅ No obvious character artifacts")
                
                # Check mathematical content
                math_elements = ['\\', '^', '_', '=', '+', '-', 'int', 'frac', 'sqrt']
                found_math = [elem for elem in math_elements if elem in result.latex]
                if found_math:
                    print(f"   ✅ Mathematical elements found: {found_math}")
                else:
                    print("   ⚠️  Limited mathematical elements detected")
                
                return result
                
            else:
                print(f"❌ Processing failed: {result.error_message}")
                return None
                
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return None


def load_image_file(image_path: str) -> bytes:
    """Load an image file and return its bytes."""
    try:
        path = Path(image_path)
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Verify it's an image file
        valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
        if path.suffix.lower() not in valid_extensions:
            raise ValueError(f"Unsupported image format: {path.suffix}")
        
        return path.read_bytes()
        
    except Exception as e:
        print(f"❌ Failed to load image: {str(e)}")
        return None


async def run_comprehensive_test(image_path: str = None):
    """Run comprehensive testing with either provided image or generated test image."""
    
    print("🚀 Mathpix API Real Image Testing")
    print("=" * 60)
    
    if image_path:
        print(f"📁 Loading image from: {image_path}")
        image_bytes = load_image_file(image_path)
        if not image_bytes:
            return
        image_name = Path(image_path).name
    else:
        print("🎨 Generating realistic test equation...")
        image_bytes = create_realistic_handwritten_equation()
        image_name = "generated_equation"
        
        # Optionally save the generated image for inspection
        with open("/tmp/test_equation.jpg", "wb") as f:
            f.write(image_bytes)
        print(f"💾 Saved test image to: /tmp/test_equation.jpg")
    
    # Test the image
    result = await test_image_with_mathpix(image_bytes, image_name)
    
    # Provide recommendations based on results
    print(f"\n💡 Recommendations:")
    
    if result and result.success:
        if result.confidence_scores.overall >= 0.7:
            print("   ✅ This image quality works well with the current API")
            print("   ✅ Continue with similar image resolution and contrast")
        elif result.confidence_scores.overall >= 0.4:
            print("   ⚠️  Moderate success - consider image improvements:")
            print("      • Increase image resolution (minimum 300 DPI)")
            print("      • Improve contrast (darker text, whiter background)")
            print("      • Ensure clear, well-spaced handwriting")
        else:
            print("   ❌ Poor results - significant improvements needed:")
            print("      • Use higher resolution images")
            print("      • Ensure very clear handwriting")
            print("      • Consider different API configuration")
            print("      • Test with alternative OCR providers")
    
    if result and 'text' in result.latex and any(c in result.latex for c in ['圆', '图', '四川']):
        print("   🚨 Character recognition issues detected")
        print("      • This suggests the API is not optimized for handwritten math")
        print("      • Consider requesting handwriting-specific API configuration")
        print("      • Test with printed equations for comparison")
    
    print(f"\n📋 Next Steps:")
    if not image_path:
        print("   1. Test with a real handwritten equation image:")
        print("      python test_with_real_image.py /path/to/handwritten/equation.jpg")
    print("   2. Compare results with different image qualities")
    print("   3. Contact Mathpix support for handwriting optimization")
    print("   4. Consider implementing backup OCR providers")


def main():
    """Main function to handle command line arguments."""
    
    image_path = None
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        print(f"Using provided image: {image_path}")
    else:
        print("No image provided - will generate test equation")
    
    asyncio.run(run_comprehensive_test(image_path))


if __name__ == "__main__":
    main()