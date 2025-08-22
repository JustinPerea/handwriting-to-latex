#!/usr/bin/env python3
"""
Quick LaTeX Test - Simple API Testing for LaTeX Output

This script provides the fastest way to test your hybrid OCR system and see LaTeX output.
Perfect for quick testing and verification.

Usage:
    # Test with default image (requires server running)
    python quick_latex_test.py

    # Test with your own image
    python quick_latex_test.py your_image.jpg
    
    # Test with context hint
    python quick_latex_test.py your_image.jpg eigenvalue
"""

import sys
import requests
import json
from pathlib import Path


def test_with_requests(image_path: str, context_hint: str = None, server_url: str = "http://localhost:8000"):
    """Test OCR using requests library."""
    
    print(f"🧮 Testing LaTeX OCR with {image_path}")
    print("=" * 60)
    
    # Check if image exists
    if not Path(image_path).exists():
        print(f"❌ Image not found: {image_path}")
        return
    
    # Test health check first
    try:
        health_response = requests.get(f"{server_url}/api/ocr/health", timeout=5)
        if health_response.status_code == 200:
            print("✅ Server is running and healthy")
        else:
            print(f"⚠️  Server health check returned {health_response.status_code}")
    except requests.exceptions.RequestException:
        print("❌ Server is not running or not accessible")
        print("   Start the server with: python main.py")
        return
    
    # Prepare the request
    files = {'image': open(image_path, 'rb')}
    data = {
        'hybrid': 'true',
        'context_hint': context_hint or 'eigenvalue'
    }
    
    try:
        print(f"🔄 Processing image with hybrid OCR...")
        response = requests.post(
            f"{server_url}/api/ocr/process",
            files=files,
            data=data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            
            print("✅ Processing successful!")
            print("\n" + "="*60)
            print("LATEX OUTPUT RESULTS")
            print("="*60)
            
            # Display raw LaTeX
            if 'raw_latex' in result:
                print(f"\n📝 Raw OCR LaTeX:")
                print(f"   {result['raw_latex']}")
            
            # Display corrected LaTeX
            if 'corrected_latex' in result:
                print(f"\n🚀 Enhanced LaTeX:")
                print(f"   {result['corrected_latex']}")
            
            # Display confidence scores
            if 'enhanced_confidence_scores' in result:
                conf = result['enhanced_confidence_scores']
                print(f"\n🎯 Confidence Analysis:")
                print(f"   Overall: {conf.get('overall', 0):.3f}")
                if 'mathematical_validity' in conf:
                    print(f"   Mathematical Validity: {conf['mathematical_validity']:.3f}")
                    print(f"   Symbol Confidence: {conf['symbol_confidence']:.3f}")
                    print(f"   Contextual Consistency: {conf['contextual_consistency']:.3f}")
            
            # Display corrections
            if 'correction_summary' in result:
                corrections = result['correction_summary'].get('corrections_applied', [])
                if corrections:
                    print(f"\n🔧 Corrections Applied ({len(corrections)}):")
                    for i, correction in enumerate(corrections[:5], 1):  # Show first 5
                        print(f"   {i}. {correction['original']} → {correction['corrected']}")
                        print(f"      Type: {correction['correction_type']}")
                        print(f"      Reasoning: {correction['reasoning']}")
                else:
                    print(f"\n✨ No corrections needed")
            
            # Display recommendation
            if 'recommended_for_use' in result:
                if result['recommended_for_use']:
                    print(f"\n✅ Result recommended for direct use")
                else:
                    print(f"\n⚠️  Manual review recommended")
            
            # Display processing metadata
            if 'metadata' in result:
                meta = result['metadata']
                print(f"\n📊 Processing Details:")
                print(f"   Processing Time: {meta.get('processing_time_ms', 0)}ms")
                print(f"   Confidence Improvement: {meta.get('confidence_before', 0):.3f} → {meta.get('confidence_after', 0):.3f}")
                print(f"   Risk Level: {meta.get('risk_level_after', 'unknown')}")
            
        else:
            print(f"❌ Request failed with status {response.status_code}")
            try:
                error_info = response.json()
                print(f"   Error: {error_info}")
            except:
                print(f"   Response: {response.text}")
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {str(e)}")
    
    finally:
        files['image'].close()


def show_api_examples():
    """Show API usage examples."""
    print("🔗 API Usage Examples")
    print("=" * 60)
    
    print("\n1. Using curl for Standard OCR:")
    print("curl -X POST http://localhost:8000/api/ocr/process \\")
    print("     -F 'image=@your_image.jpg' \\")
    print("     -F 'hybrid=false'")
    
    print("\n2. Using curl for Hybrid OCR:")
    print("curl -X POST http://localhost:8000/api/ocr/process \\")
    print("     -F 'image=@your_image.jpg' \\")
    print("     -F 'hybrid=true' \\")
    print("     -F 'context_hint=eigenvalue'")
    
    print("\n3. Using curl for Dedicated Hybrid Endpoint:")
    print("curl -X POST http://localhost:8000/api/ocr/process-hybrid \\")
    print("     -F 'image=@your_image.jpg' \\")
    print("     -F 'context_hint=matrix' \\")
    print("     -F 'correction_level=auto'")
    
    print("\n4. FastAPI Interactive Docs:")
    print("   Open http://localhost:8000/docs in your browser")
    print("   Upload images and test endpoints interactively")
    
    print("\n5. Python requests example:")
    print("import requests")
    print("files = {'image': open('your_image.jpg', 'rb')}")
    print("data = {'hybrid': 'true', 'context_hint': 'eigenvalue'}")
    print("response = requests.post('http://localhost:8000/api/ocr/process', files=files, data=data)")
    print("result = response.json()")


def main():
    """Main function to handle command line arguments."""
    
    # Default test image
    default_image = "test_images/handwritten/matrices/IMG_1423.JPG"
    
    if len(sys.argv) == 1:
        # No arguments - use default image
        image_path = default_image
        context_hint = "eigenvalue"
        
        if not Path(image_path).exists():
            print("❌ Default test image not found")
            print(f"Expected: {default_image}")
            print("\nUsage:")
            print("  python quick_latex_test.py your_image.jpg")
            print("  python quick_latex_test.py your_image.jpg matrix")
            show_api_examples()
            return
    
    elif len(sys.argv) == 2:
        # Image path provided
        if sys.argv[1] in ['-h', '--help', 'help']:
            print("Quick LaTeX Test - Test OCR and view LaTeX output")
            print("\nUsage:")
            print("  python quick_latex_test.py                    # Use default image")
            print("  python quick_latex_test.py your_image.jpg     # Use your image") 
            print("  python quick_latex_test.py your_image.jpg eigenvalue  # With context")
            show_api_examples()
            return
        
        image_path = sys.argv[1]
        context_hint = "eigenvalue"
    
    elif len(sys.argv) == 3:
        # Image path and context hint provided
        image_path = sys.argv[1]
        context_hint = sys.argv[2]
    
    else:
        print("❌ Too many arguments")
        print("Usage: python quick_latex_test.py [image_path] [context_hint]")
        return
    
    # Test with the provided or default image
    test_with_requests(image_path, context_hint)
    
    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    print("1. Try different images: python quick_latex_test.py other_image.jpg")
    print("2. Try different contexts: python quick_latex_test.py image.jpg matrix")
    print("3. Use the interactive docs: http://localhost:8000/docs")
    print("4. Run full analysis: python view_latex_output.py --image your_image.jpg")


if __name__ == "__main__":
    main()