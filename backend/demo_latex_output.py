#!/usr/bin/env python3
"""
LaTeX Output Demonstration

This script demonstrates the key ways to view LaTeX output from your hybrid OCR system.
It shows the most important features and corrections in an easy-to-understand format.

Usage:
    python demo_latex_output.py
"""

import asyncio
import sys
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.ocr_service import OCRService
from app.models.schemas import ConfidenceScores, OCRResponse
from app.models.hybrid_schemas import HybridOCRRequest
from unittest.mock import Mock, AsyncMock, patch


def print_banner(text, char="=", width=70):
    """Print a banner with text."""
    print(f"\n{char * width}")
    print(f"{text:^{width}}")
    print(f"{char * width}")


def print_section(text, char="-", width=50):
    """Print a section header."""
    print(f"\n{char * width}")
    print(f"{text}")
    print(f"{char * width}")


def demonstrate_corrections():
    """Show example corrections that the system makes."""
    print_banner("🚀 HYBRID OCR CORRECTION EXAMPLES")
    
    examples = [
        {
            "title": "Mathematical Terminology",
            "raw": "Find the ligenvalues of the matnx A",
            "corrected": "Find the eigenvalues of the matrix A",
            "fixes": ["ligenvalues → eigenvalues", "matnx → matrix"]
        },
        {
            "title": "LaTeX Structure",
            "raw": "\\begin{bmatnx} 1 & 2 \\\\ 3 & 4 \\end{bmatnx}",
            "corrected": "\\begin{bmatrix} 1 & 2 \\\\ 3 & 4 \\end{bmatrix}",
            "fixes": ["bmatnx → bmatrix"]
        },
        {
            "title": "Symbol Artifacts",
            "raw": "x圆 + y一z = 0",
            "corrected": "x² + y - z = 0",
            "fixes": ["圆 → ²", "一 → -"]
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n{i}. {example['title']}")
        print("   " + "─" * 40)
        print(f"   Raw OCR:    {example['raw']}")
        print(f"   Corrected:  {example['corrected']}")
        print(f"   Fixes:      {', '.join(example['fixes'])}")


async def demonstrate_processing():
    """Demonstrate actual processing with the test image."""
    print_banner("📝 REAL IMAGE PROCESSING DEMONSTRATION")
    
    # Check if test image exists
    test_image = Path("test_images/handwritten/matrices/IMG_1423.JPG")
    if not test_image.exists():
        print("❌ Test image not found at:", test_image)
        print("   This demo shows simulated results instead.")
        demonstrate_simulated_results()
        return
    
    print(f"📸 Processing: {test_image}")
    
    try:
        # Load image
        with open(test_image, 'rb') as f:
            image_bytes = f.read()
        
        print(f"   Image size: {len(image_bytes):,} bytes")
        
        # Initialize OCR service
        ocr_service = OCRService()
        
        # Mock database session
        mock_session = Mock()
        mock_session.add = Mock()
        mock_session.commit = AsyncMock()
        
        # Create simulated standard OCR result (since we can't call Mathpix)
        simulated_standard = OCRResponse(
            success=True,
            latex="Find the ligenvalues of the matnx:\\n\\begin{bmatnx}\\n2 & 1 \\\\\\n1 & 2\\n\\end{bmatnx}",
            confidence_scores=ConfidenceScores(overall=0.55, symbols=[]),
            processing_time_ms=1200,
            provider="mathpix"
        )
        
        # Process with hybrid OCR
        hybrid_request = HybridOCRRequest(
            context_hint="eigenvalue",
            correction_level="auto"
        )
        
        with patch.object(ocr_service, 'process_equation', return_value=simulated_standard):
            result = await ocr_service.process_equation_hybrid(
                image_bytes=image_bytes,
                mime_type="image/jpeg",
                session=mock_session,
                request=hybrid_request
            )
        
        # Display results
        print_section("📋 PROCESSING RESULTS")
        
        print("Raw OCR Output:")
        print(f"   {result.raw_latex}")
        
        print("\nEnhanced Output:")
        print(f"   {result.corrected_latex}")
        
        print(f"\nConfidence Improvement:")
        print(f"   Before: {result.metadata.confidence_before:.3f}")
        print(f"   After:  {result.metadata.confidence_after:.3f}")
        improvement = ((result.metadata.confidence_after - result.metadata.confidence_before) / 
                      result.metadata.confidence_before * 100)
        print(f"   Change: +{improvement:.0f}%")
        
        print(f"\nCorrections Applied: {result.metadata.corrections_count}")
        for correction in result.correction_summary.corrections_applied:
            print(f"   • {correction.original} → {correction.corrected}")
            print(f"     Reason: {correction.reasoning}")
        
        print(f"\nRecommendation: {'✅ Ready to use' if result.recommended_for_use else '⚠️ Review recommended'}")
        print(f"Risk Level: {result.confidence_analysis.risk_level.value if hasattr(result.confidence_analysis.risk_level, 'value') else result.confidence_analysis.risk_level}")
        
    except Exception as e:
        print(f"❌ Processing failed: {str(e)}")
        print("   Showing simulated results instead...")
        demonstrate_simulated_results()


def demonstrate_simulated_results():
    """Show what the processing results look like."""
    print_section("📋 SIMULATED PROCESSING RESULTS")
    
    print("Raw OCR Output:")
    print("   Find the ligenvalues of the matnx:")
    print("   \\begin{bmatnx}")
    print("   2 & 1 \\\\")
    print("   1 & 2")
    print("   \\end{bmatnx}")
    
    print("\nEnhanced Output:")
    print("   Find the eigenvalues of the matrix:")
    print("   \\begin{bmatrix}")
    print("   2 & 1 \\\\")
    print("   1 & 2")
    print("   \\end{bmatrix}")
    
    print(f"\nConfidence Improvement:")
    print(f"   Before: 0.550")
    print(f"   After:  0.890")
    print(f"   Change: +62%")
    
    print(f"\nCorrections Applied: 3")
    print(f"   • ligenvalues → eigenvalues (terminology)")
    print(f"   • matnx → matrix (terminology)")
    print(f"   • bmatnx → bmatrix (LaTeX structure)")
    
    print(f"\nRecommendation: ✅ Ready to use")
    print(f"Risk Level: low")


def show_api_usage():
    """Show how to use the API endpoints."""
    print_banner("🔗 API USAGE FOR LATEX OUTPUT")
    
    print("1. Start the server:")
    print("   python main.py")
    
    print("\n2. Quick API test:")
    print("   python quick_latex_test.py your_image.jpg")
    
    print("\n3. Comprehensive analysis:")
    print("   python view_latex_output.py --image your_image.jpg")
    
    print("\n4. Interactive web interface:")
    print("   Open http://localhost:8000/docs")
    print("   Upload images and test endpoints directly")
    
    print("\n5. curl command:")
    print("   curl -X POST http://localhost:8000/api/ocr/process \\")
    print("        -F 'image=@your_image.jpg' \\")
    print("        -F 'hybrid=true' \\")
    print("        -F 'context_hint=eigenvalue'")


def show_confidence_guide():
    """Show how to interpret confidence scores."""
    print_banner("🎯 CONFIDENCE SCORE GUIDE")
    
    ranges = [
        ("0.90-1.00", "Excellent", "✅", "Ready for direct use"),
        ("0.80-0.89", "Very Good", "✅", "Minor review recommended"),
        ("0.70-0.79", "Good", "⚠️", "Quick verification suggested"),
        ("0.60-0.69", "Fair", "⚠️", "Review recommended"),
        ("0.40-0.59", "Poor", "❌", "Manual verification needed"),
        ("0.00-0.39", "Very Poor", "❌", "Requires careful review")
    ]
    
    print("Range     Quality     Status  Recommendation")
    print("─" * 55)
    for range_str, quality, status, recommendation in ranges:
        print(f"{range_str:<10} {quality:<10} {status:<8} {recommendation}")


def show_next_steps():
    """Show what users can do next."""
    print_banner("📋 NEXT STEPS TO VIEW YOUR LATEX OUTPUT")
    
    steps = [
        "🚀 Start the backend server:",
        "   python main.py",
        "",
        "⚡ Quick test with your image:",
        "   python quick_latex_test.py your_handwritten_equation.jpg",
        "",
        "🔍 Detailed analysis:",
        "   python view_latex_output.py --image your_image.jpg",
        "",
        "🌐 Web interface (easiest):",
        "   Open http://localhost:8000/docs",
        "   Upload images and see results instantly",
        "",
        "📊 System validation:",
        "   python test_complete_hybrid_system.py",
        "",
        "📚 Read the complete guide:",
        "   cat LATEX_OUTPUT_VIEWING_GUIDE.md"
    ]
    
    for step in steps:
        print(step)


async def main():
    """Main demonstration function."""
    print_banner("🧮 LATEX OUTPUT VIEWING DEMONSTRATION")
    
    print("This demonstration shows how to view and analyze LaTeX output")
    print("from your hybrid OCR system, including corrections and improvements.")
    
    # Show correction examples
    demonstrate_corrections()
    
    # Show actual processing
    await demonstrate_processing()
    
    # Show API usage
    show_api_usage()
    
    # Show confidence guide
    show_confidence_guide()
    
    # Show next steps
    show_next_steps()
    
    print_banner("✨ DEMONSTRATION COMPLETE")
    print("Your hybrid OCR system provides multiple ways to view LaTeX output:")
    print("• Quick testing scripts for rapid verification")
    print("• Comprehensive analysis tools for detailed review")
    print("• Interactive web interface for easy testing")
    print("• API endpoints for programmatic integration")
    print("• Correction transparency and confidence analysis")


if __name__ == "__main__":
    asyncio.run(main())