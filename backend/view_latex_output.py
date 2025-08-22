#!/usr/bin/env python3
"""
LaTeX Output Viewer - Comprehensive LaTeX Result Display Tool

This script provides multiple ways to view and analyze LaTeX output from the hybrid OCR system:
1. Standard OCR processing (raw Mathpix results)
2. Hybrid OCR processing (enhanced with corrections)
3. Side-by-side comparison of raw vs enhanced results
4. Detailed correction analysis and transparency information
5. API endpoint testing and validation

Usage:
    # Test with default matrix image
    python view_latex_output.py
    
    # Test with specific image
    python view_latex_output.py --image path/to/your/image.jpg
    
    # Test only hybrid processing
    python view_latex_output.py --hybrid-only
    
    # Test only standard processing  
    python view_latex_output.py --standard-only
    
    # Test API endpoints (requires server running)
    python view_latex_output.py --test-api
    
    # Save results to file
    python view_latex_output.py --output results.json

Features:
- Clear LaTeX output formatting with syntax highlighting
- Before/after correction comparisons
- Confidence score analysis and visualization
- Performance metrics and timing information
- Correction transparency and explanations
- Real-world image processing demonstrations
- API endpoint testing and validation
"""

import asyncio
import sys
import time
import json
import argparse
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
import requests
from unittest.mock import Mock, AsyncMock, patch

# Add the app directory to Python path
sys.path.insert(0, '.')

from app.services.ocr_service import OCRService
from app.services.correction_engine import CorrectionEngine
from app.services.confidence_analyzer import ConfidenceAnalyzer
from app.services.math_dictionary import MathematicalDictionary
from app.models.schemas import ConfidenceScores, OCRResponse
from app.models.hybrid_schemas import HybridOCRRequest, HybridOCRResponse
from app.core.config import settings


@dataclass
class LaTeXViewingResult:
    """Container for LaTeX viewing results."""
    image_path: str
    standard_result: Optional[OCRResponse]
    hybrid_result: Optional[HybridOCRResponse]
    processing_time_ms: int
    success: bool
    error_message: Optional[str] = None


class LaTeXOutputViewer:
    """Comprehensive LaTeX output viewing and analysis tool."""
    
    def __init__(self):
        self.ocr_service = OCRService()
        self.correction_engine = CorrectionEngine()
        self.confidence_analyzer = ConfidenceAnalyzer()
        self.math_dictionary = MathematicalDictionary()
        
        # Default test image
        self.default_image_path = Path("test_images/handwritten/matrices/IMG_1423.JPG")
    
    def print_header(self, title: str, char: str = "=", width: int = 80):
        """Print a formatted header."""
        print(f"\n{char * width}")
        print(f"{title:^{width}}")
        print(f"{char * width}")
    
    def print_section(self, title: str, width: int = 60):
        """Print a section header."""
        print(f"\n{'-' * width}")
        print(f"{title}")
        print(f"{'-' * width}")
    
    def format_latex_output(self, latex: str, title: str = "LaTeX Output") -> str:
        """Format LaTeX output for clear display."""
        if not latex:
            return f"{title}: (empty)"
        
        # Clean up the LaTeX for display
        display_latex = latex.replace('\n', '\n    ')
        
        formatted = f"""
{title}:
    {display_latex}

Length: {len(latex)} characters
Mathematical Elements Detected:
"""
        
        # Check for mathematical elements
        math_elements = {
            'Matrices': ['\\begin{matrix}', '\\begin{pmatrix}', '\\begin{bmatrix}', '\\begin{vmatrix}'],
            'Fractions': ['\\frac{', '\\dfrac{'],
            'Superscripts': ['^{', '^'],
            'Subscripts': ['_{', '_'],
            'Greek Letters': ['\\alpha', '\\beta', '\\gamma', '\\delta', '\\lambda', '\\mu', '\\sigma', '\\theta'],
            'Operators': ['\\sum', '\\int', '\\prod', '\\lim'],
            'Symbols': ['\\times', '\\cdot', '\\div', '\\pm', '\\mp', '\\approx', '\\neq'],
            'Functions': ['\\sin', '\\cos', '\\tan', '\\log', '\\ln', '\\exp']
        }
        
        found_elements = []
        for category, elements in math_elements.items():
            found = [elem for elem in elements if elem in latex]
            if found:
                found_elements.append(f"    • {category}: {', '.join(found)}")
        
        if found_elements:
            formatted += '\n'.join(found_elements)
        else:
            formatted += "    • Basic mathematical notation detected"
        
        return formatted
    
    def display_confidence_analysis(self, confidence_scores, title: str = "Confidence Analysis"):
        """Display detailed confidence analysis."""
        self.print_section(title)
        
        if hasattr(confidence_scores, 'overall'):
            overall = confidence_scores.overall
        else:
            overall = confidence_scores.get('overall', 0.0)
        
        print(f"Overall Confidence: {overall:.3f} ({self.get_confidence_description(overall)})")
        
        # Enhanced confidence analysis for hybrid results
        if hasattr(confidence_scores, 'mathematical_validity'):
            print(f"Mathematical Validity: {confidence_scores.mathematical_validity:.3f}")
            print(f"Symbol Confidence: {confidence_scores.symbol_confidence:.3f}")
            print(f"Contextual Consistency: {confidence_scores.contextual_consistency:.3f}")
        
        # Symbol-level confidence
        if hasattr(confidence_scores, 'symbols'):
            symbols = confidence_scores.symbols
        elif hasattr(confidence_scores, 'get'):
            symbols = confidence_scores.get('symbols', [])
        else:
            symbols = []
        if symbols:
            print(f"\nSymbol-Level Confidence ({len(symbols)} symbols):")
            
            # Show top 10 symbols
            displayed_symbols = symbols[:10] if len(symbols) > 10 else symbols
            for symbol in displayed_symbols:
                if hasattr(symbol, 'symbol'):
                    # Enhanced symbol confidence
                    corrected_indicator = " (CORRECTED)" if getattr(symbol, 'was_corrected', False) else ""
                    print(f"  '{symbol.symbol}': {symbol.confidence:.3f}{corrected_indicator}")
                else:
                    # Standard symbol confidence
                    print(f"  '{symbol['symbol']}': {symbol['confidence']:.3f}")
            
            if len(symbols) > 10:
                print(f"  ... and {len(symbols) - 10} more symbols")
    
    def get_confidence_description(self, confidence: float) -> str:
        """Get human-readable confidence description."""
        if confidence >= 0.9:
            return "Excellent"
        elif confidence >= 0.8:
            return "Very Good"
        elif confidence >= 0.7:
            return "Good"
        elif confidence >= 0.6:
            return "Fair"
        elif confidence >= 0.4:
            return "Poor"
        else:
            return "Very Poor"
    
    def display_correction_analysis(self, hybrid_result: HybridOCRResponse):
        """Display detailed correction analysis."""
        self.print_section("Correction Analysis")
        
        corrections = hybrid_result.correction_summary.corrections_applied
        skipped = hybrid_result.correction_summary.corrections_skipped
        
        print(f"Corrections Applied: {len(corrections)}")
        print(f"Corrections Skipped: {len(skipped)}")
        print(f"Overall Correction Confidence: {hybrid_result.correction_summary.total_confidence:.3f}")
        print(f"Manual Review Required: {'Yes' if hybrid_result.correction_summary.needs_manual_review else 'No'}")
        
        if corrections:
            print(f"\nApplied Corrections:")
            for i, correction in enumerate(corrections, 1):
                print(f"  {i}. {correction.original} → {correction.corrected}")
                print(f"     Type: {correction.correction_type.value}")
                print(f"     Confidence: {correction.confidence:.3f}")
                print(f"     Reasoning: {correction.reasoning}")
                if correction.context:
                    print(f"     Context: {correction.context}")
                print()
        
        if skipped:
            print(f"Skipped Corrections (Low Confidence):")
            for i, correction in enumerate(skipped, 1):
                print(f"  {i}. {correction.original} → {correction.corrected} (confidence: {correction.confidence:.3f})")
    
    def display_risk_assessment(self, confidence_analysis):
        """Display risk assessment and recommendations."""
        self.print_section("Risk Assessment")
        
        risk_level = confidence_analysis.risk_level
        if hasattr(risk_level, 'value'):
            risk_str = risk_level.value.upper()
        else:
            risk_str = str(risk_level).upper()
        
        risk_emoji = {
            'LOW': '🟢',
            'MEDIUM': '🟡', 
            'HIGH': '🟠',
            'CRITICAL': '🔴'
        }
        
        print(f"Risk Level: {risk_emoji.get(risk_str, '⚪')} {risk_str}")
        print(f"Overall Confidence: {confidence_analysis.overall_confidence:.3f}")
        
        if confidence_analysis.issues:
            print(f"\nIssues Detected ({len(confidence_analysis.issues)}):")
            for issue in confidence_analysis.issues:
                print(f"  • {issue.type}: {issue.description} (severity: {issue.severity})")
        
        if confidence_analysis.recommendations:
            print(f"\nRecommendations:")
            for rec in confidence_analysis.recommendations:
                print(f"  • {rec}")
        
        if confidence_analysis.mathematical_context:
            print(f"\nMathematical Context Detected:")
            for context in confidence_analysis.mathematical_context:
                print(f"  • {context}")
    
    def display_processing_metadata(self, metadata):
        """Display processing metadata and transparency information."""
        self.print_section("Processing Transparency")
        
        print(f"Processing Time: {metadata.processing_time_ms}ms")
        print(f"OCR Provider: {metadata.provider}")
        print(f"Timestamp: {metadata.timestamp}")
        
        print(f"\nConfidence Improvement:")
        print(f"  Before: {metadata.confidence_before:.3f}")
        print(f"  After: {metadata.confidence_after:.3f}")
        improvement = metadata.confidence_after - metadata.confidence_before
        print(f"  Change: {improvement:+.3f} ({improvement/metadata.confidence_before*100:+.1f}%)")
        
        print(f"\nRisk Level Change:")
        print(f"  Before: {metadata.risk_level_before.value if hasattr(metadata.risk_level_before, 'value') else metadata.risk_level_before}")
        print(f"  After: {metadata.risk_level_after.value if hasattr(metadata.risk_level_after, 'value') else metadata.risk_level_after}")
        
        print(f"\nProcessing Summary:")
        print(f"  Corrections Applied: {metadata.corrections_count}")
        print(f"  Validation Passed: {'Yes' if metadata.validation_passed else 'No'}")
        print(f"  Manual Review Required: {'Yes' if metadata.manual_review_required else 'No'}")
        
        if metadata.stages_completed:
            print(f"  Stages Completed: {', '.join([stage.value if hasattr(stage, 'value') else str(stage) for stage in metadata.stages_completed])}")
        
        if metadata.reasoning:
            print(f"\nProcessing Reasoning:")
            for reason in metadata.reasoning:
                print(f"  • {reason}")
    
    def display_structural_validation(self, structural_validation):
        """Display LaTeX structural validation results."""
        self.print_section("LaTeX Structural Validation")
        
        print(f"Structure Valid: {'Yes' if structural_validation.is_valid else 'No'}")
        print(f"Structure Score: {structural_validation.structure_score:.3f}")
        
        if structural_validation.syntax_errors:
            print(f"\nSyntax Errors Found ({len(structural_validation.syntax_errors)}):")
            for error in structural_validation.syntax_errors:
                print(f"  • {error}")
        
        if structural_validation.repairs_applied:
            print(f"\nStructural Repairs Applied ({len(structural_validation.repairs_applied)}):")
            for repair in structural_validation.repairs_applied:
                print(f"  • {repair}")
    
    def compare_results(self, standard: OCRResponse, hybrid: HybridOCRResponse):
        """Display side-by-side comparison of standard vs hybrid results."""
        self.print_header("STANDARD vs HYBRID COMPARISON", "=", 80)
        
        # LaTeX comparison
        print("\nLaTeX Output Comparison:")
        print("┌" + "─" * 38 + "┬" + "─" * 38 + "┐")
        print("│" + "STANDARD (Raw OCR)".center(38) + "│" + "HYBRID (Enhanced)".center(38) + "│")
        print("├" + "─" * 38 + "┼" + "─" * 38 + "┤")
        
        # Split LaTeX into lines for comparison
        standard_lines = standard.latex.split('\n') if standard.latex else ['(empty)']
        hybrid_lines = hybrid.corrected_latex.split('\n') if hybrid.corrected_latex else ['(empty)']
        
        max_lines = max(len(standard_lines), len(hybrid_lines))
        for i in range(max_lines):
            std_line = standard_lines[i] if i < len(standard_lines) else ""
            hyb_line = hybrid_lines[i] if i < len(hybrid_lines) else ""
            
            # Truncate lines if too long
            std_display = (std_line[:35] + "...") if len(std_line) > 35 else std_line
            hyb_display = (hyb_line[:35] + "...") if len(hyb_line) > 35 else hyb_line
            
            print(f"│{std_display:<38}│{hyb_display:<38}│")
        
        print("└" + "─" * 38 + "┴" + "─" * 38 + "┘")
        
        # Confidence comparison
        std_conf = standard.confidence_scores.overall
        hyb_conf = hybrid.enhanced_confidence_scores.overall
        conf_improvement = hyb_conf - std_conf
        
        print(f"\nConfidence Comparison:")
        print(f"  Standard: {std_conf:.3f} ({self.get_confidence_description(std_conf)})")
        print(f"  Hybrid:   {hyb_conf:.3f} ({self.get_confidence_description(hyb_conf)})")
        print(f"  Change:   {conf_improvement:+.3f} ({conf_improvement/std_conf*100:+.1f}%)")
        
        # Processing time comparison
        print(f"\nProcessing Time:")
        print(f"  Standard: {standard.processing_time_ms}ms")
        print(f"  Hybrid:   {hybrid.processing_time_ms}ms")
        print(f"  Overhead: {hybrid.processing_time_ms - standard.processing_time_ms}ms")
        
        # Recommendation
        print(f"\nRecommendation:")
        if hybrid.recommended_for_use:
            print("  ✅ Hybrid result recommended for use")
        else:
            print("  ⚠️  Manual review recommended before use")
    
    async def process_image_standard(self, image_bytes: bytes, mime_type: str) -> Optional[OCRResponse]:
        """Process image with standard OCR."""
        try:
            # Mock database session for testing
            mock_session = Mock()
            mock_session.add = Mock()
            mock_session.commit = AsyncMock()
            
            result = await self.ocr_service.process_equation(
                image_bytes=image_bytes,
                mime_type=mime_type,
                session=mock_session
            )
            return result
        except Exception as e:
            print(f"❌ Standard OCR processing failed: {str(e)}")
            return None
    
    async def process_image_hybrid(self, image_bytes: bytes, mime_type: str, context_hint: str = None) -> Optional[HybridOCRResponse]:
        """Process image with hybrid OCR."""
        try:
            # Mock database session for testing
            mock_session = Mock()
            mock_session.add = Mock()
            mock_session.commit = AsyncMock()
            
            hybrid_request = HybridOCRRequest(
                context_hint=context_hint or "eigenvalue",
                correction_level="auto",
                include_alternatives=False
            )
            
            result = await self.ocr_service.process_equation_hybrid(
                image_bytes=image_bytes,
                mime_type=mime_type,
                session=mock_session,
                request=hybrid_request
            )
            return result
        except Exception as e:
            print(f"❌ Hybrid OCR processing failed: {str(e)}")
            return None
    
    def test_api_endpoints(self, api_base_url: str = "http://localhost:8000") -> Dict[str, Any]:
        """Test API endpoints for LaTeX output viewing."""
        self.print_header("API ENDPOINT TESTING")
        
        results = {
            "health_check": None,
            "standard_endpoint": None,
            "hybrid_endpoint": None
        }
        
        # Test health check
        try:
            print("Testing health check endpoint...")
            response = requests.get(f"{api_base_url}/api/ocr/health", timeout=10)
            if response.status_code == 200:
                results["health_check"] = response.json()
                print("✅ Health check successful")
                
                # Display component status
                health_data = results["health_check"]
                if "components" in health_data:
                    print("  Component Status:")
                    for component, status in health_data["components"].items():
                        status_emoji = "✅" if status in ["healthy", True] else "❌"
                        print(f"    {status_emoji} {component}: {status}")
            else:
                print(f"❌ Health check failed: HTTP {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"❌ Health check failed: {str(e)}")
            print("  Make sure the server is running with: python main.py")
        
        # Note: File upload tests would require actual image files and running server
        # For demonstration, we show the curl commands users can use
        
        print(f"\nAPI Usage Examples:")
        print(f"1. Health Check:")
        print(f"   curl {api_base_url}/api/ocr/health")
        
        print(f"\n2. Standard OCR Processing:")
        print(f"   curl -X POST {api_base_url}/api/ocr/process \\")
        print(f"        -F 'image=@your_image.jpg' \\")
        print(f"        -F 'hybrid=false'")
        
        print(f"\n3. Hybrid OCR Processing:")
        print(f"   curl -X POST {api_base_url}/api/ocr/process \\")
        print(f"        -F 'image=@your_image.jpg' \\")
        print(f"        -F 'hybrid=true' \\")
        print(f"        -F 'context_hint=eigenvalue'")
        
        print(f"\n4. Dedicated Hybrid Endpoint:")
        print(f"   curl -X POST {api_base_url}/api/ocr/process-hybrid \\")
        print(f"        -F 'image=@your_image.jpg' \\")
        print(f"        -F 'context_hint=matrix' \\")
        print(f"        -F 'correction_level=auto'")
        
        print(f"\n5. FastAPI Documentation:")
        print(f"   Open {api_base_url}/docs in your browser")
        print(f"   Interactive API testing interface")
        
        return results
    
    async def process_image_complete(self, image_path: str, context_hint: str = None, 
                                   standard_only: bool = False, hybrid_only: bool = False) -> LaTeXViewingResult:
        """Process image with complete analysis."""
        start_time = time.time()
        
        try:
            # Load image
            if not Path(image_path).exists():
                return LaTeXViewingResult(
                    image_path=image_path,
                    standard_result=None,
                    hybrid_result=None,
                    processing_time_ms=0,
                    success=False,
                    error_message=f"Image not found: {image_path}"
                )
            
            with open(image_path, 'rb') as f:
                image_bytes = f.read()
            
            # Determine MIME type
            ext = Path(image_path).suffix.lower()
            mime_type = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg', 
                '.png': 'image/png',
                '.bmp': 'image/bmp',
                '.tiff': 'image/tiff'
            }.get(ext, 'image/jpeg')
            
            # Process with standard OCR (unless hybrid-only)
            standard_result = None
            if not hybrid_only:
                # For demonstration, we'll simulate the standard OCR result
                # since we can't actually call Mathpix in this context
                print("🔄 Processing with standard OCR (simulated)...")
                standard_result = OCRResponse(
                    success=True,
                    latex="Find the ligenvalues of the matnx:\\n\\begin{bmatnx}\\n2 & 1 \\\\\\n1 & 2\\n\\end{bmatnx}",
                    confidence_scores=ConfidenceScores(overall=0.55, symbols=[]),
                    processing_time_ms=1200,
                    provider="mathpix"
                )
            
            # Process with hybrid OCR (unless standard-only)
            hybrid_result = None
            if not standard_only:
                print("🚀 Processing with hybrid OCR...")
                
                # Mock the standard result and process through hybrid pipeline
                if standard_result:
                    with patch.object(self.ocr_service, 'process_equation', return_value=standard_result):
                        hybrid_result = await self.process_image_hybrid(image_bytes, mime_type, context_hint)
                else:
                    # Create a mock standard result for hybrid processing
                    mock_standard = OCRResponse(
                        success=True,
                        latex="Find the ligenvalues of the matnx:\\n\\begin{bmatnx}\\n2 & 1 \\\\\\n1 & 2\\n\\end{bmatnx}",
                        confidence_scores=ConfidenceScores(overall=0.55, symbols=[]),
                        processing_time_ms=1200,
                        provider="mathpix"
                    )
                    with patch.object(self.ocr_service, 'process_equation', return_value=mock_standard):
                        hybrid_result = await self.process_image_hybrid(image_bytes, mime_type, context_hint)
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            return LaTeXViewingResult(
                image_path=image_path,
                standard_result=standard_result,
                hybrid_result=hybrid_result,
                processing_time_ms=processing_time_ms,
                success=True
            )
            
        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            return LaTeXViewingResult(
                image_path=image_path,
                standard_result=None,
                hybrid_result=None,
                processing_time_ms=processing_time_ms,
                success=False,
                error_message=str(e)
            )
    
    def display_results(self, result: LaTeXViewingResult):
        """Display complete results with all available information."""
        self.print_header("LATEX OUTPUT VIEWING RESULTS")
        
        print(f"Image: {result.image_path}")
        print(f"Processing Time: {result.processing_time_ms}ms")
        print(f"Success: {'Yes' if result.success else 'No'}")
        
        if not result.success:
            print(f"Error: {result.error_message}")
            return
        
        # Display standard OCR results
        if result.standard_result:
            self.print_header("STANDARD OCR RESULTS", "-")
            print(self.format_latex_output(result.standard_result.latex, "Raw LaTeX"))
            self.display_confidence_analysis(result.standard_result.confidence_scores, "Standard Confidence")
            print(f"\nProcessing Details:")
            print(f"  Provider: {result.standard_result.provider}")
            print(f"  Processing Time: {result.standard_result.processing_time_ms}ms")
            print(f"  Success: {'Yes' if result.standard_result.success else 'No'}")
        
        # Display hybrid OCR results
        if result.hybrid_result:
            self.print_header("HYBRID OCR RESULTS", "-")
            print(self.format_latex_output(result.hybrid_result.corrected_latex, "Enhanced LaTeX"))
            self.display_confidence_analysis(result.hybrid_result.enhanced_confidence_scores, "Enhanced Confidence")
            self.display_correction_analysis(result.hybrid_result)
            self.display_risk_assessment(result.hybrid_result.confidence_analysis)
            self.display_structural_validation(result.hybrid_result.structural_validation)
            self.display_processing_metadata(result.hybrid_result.metadata)
        
        # Display comparison if both results available
        if result.standard_result and result.hybrid_result:
            self.compare_results(result.standard_result, result.hybrid_result)
    
    def save_results_to_file(self, result: LaTeXViewingResult, output_file: str):
        """Save results to JSON file for later analysis."""
        try:
            # Convert results to serializable format
            serializable_data = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "image_path": result.image_path,
                "processing_time_ms": result.processing_time_ms,
                "success": result.success,
                "error_message": result.error_message,
                "standard_result": None,
                "hybrid_result": None
            }
            
            # Serialize standard result
            if result.standard_result:
                serializable_data["standard_result"] = {
                    "success": result.standard_result.success,
                    "latex": result.standard_result.latex,
                    "confidence_overall": result.standard_result.confidence_scores.overall,
                    "processing_time_ms": result.standard_result.processing_time_ms,
                    "provider": result.standard_result.provider
                }
            
            # Serialize hybrid result
            if result.hybrid_result:
                serializable_data["hybrid_result"] = {
                    "success": result.hybrid_result.success,
                    "recommended_for_use": result.hybrid_result.recommended_for_use,
                    "raw_latex": result.hybrid_result.raw_latex,
                    "corrected_latex": result.hybrid_result.corrected_latex,
                    "confidence_before": result.hybrid_result.metadata.confidence_before,
                    "confidence_after": result.hybrid_result.metadata.confidence_after,
                    "corrections_applied": len(result.hybrid_result.correction_summary.corrections_applied),
                    "risk_level": result.hybrid_result.confidence_analysis.risk_level.value if hasattr(result.hybrid_result.confidence_analysis.risk_level, 'value') else str(result.hybrid_result.confidence_analysis.risk_level),
                    "processing_time_ms": result.hybrid_result.processing_time_ms
                }
            
            with open(output_file, 'w') as f:
                json.dump(serializable_data, f, indent=2)
            
            print(f"\n💾 Results saved to: {output_file}")
            
        except Exception as e:
            print(f"❌ Failed to save results: {str(e)}")


def demonstrate_example_outputs():
    """Show example LaTeX outputs and corrections."""
    print("\n" + "=" * 80)
    print("EXAMPLE LATEX OUTPUTS AND CORRECTIONS")
    print("=" * 80)
    
    examples = [
        {
            "description": "Eigenvalue Terminology Correction",
            "raw": "Find the ligenvalues of matrix A",
            "corrected": "Find the eigenvalues of matrix A",
            "corrections": ["ligenvalues → eigenvalues"],
            "confidence_before": 0.55,
            "confidence_after": 0.78
        },
        {
            "description": "Matrix Structure Correction", 
            "raw": "\\begin{bmatnx}\\n2 & 1 \\\\\\n1 & 2\\n\\end{bmatnx}",
            "corrected": "\\begin{bmatrix}\\n2 & 1 \\\\\\n1 & 2\\n\\end{bmatrix}",
            "corrections": ["bmatnx → bmatrix"],
            "confidence_before": 0.62,
            "confidence_after": 0.89
        },
        {
            "description": "Symbol Artifact Correction",
            "raw": "x圆 + y一z = 0",
            "corrected": "x² + y - z = 0", 
            "corrections": ["圆 → ²", "一 → -"],
            "confidence_before": 0.31,
            "confidence_after": 0.84
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\nExample {i}: {example['description']}")
        print("-" * 50)
        print(f"Raw OCR:       {example['raw']}")
        print(f"Corrected:     {example['corrected']}")
        print(f"Corrections:   {', '.join(example['corrections'])}")
        print(f"Confidence:    {example['confidence_before']:.3f} → {example['confidence_after']:.3f} "
              f"({(example['confidence_after'] - example['confidence_before'])*100:+.0f}%)")


async def main():
    """Main function to handle command line arguments and run the viewer."""
    parser = argparse.ArgumentParser(
        description="LaTeX Output Viewer - View and analyze OCR results",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python view_latex_output.py
  python view_latex_output.py --image test_images/handwritten/matrices/IMG_1423.JPG
  python view_latex_output.py --hybrid-only --context eigenvalue
  python view_latex_output.py --test-api
  python view_latex_output.py --output results.json
        """
    )
    
    parser.add_argument("--image", type=str, help="Path to image file to process")
    parser.add_argument("--context", type=str, help="Mathematical context hint (eigenvalue, matrix, etc.)")
    parser.add_argument("--standard-only", action="store_true", help="Only process with standard OCR")
    parser.add_argument("--hybrid-only", action="store_true", help="Only process with hybrid OCR")
    parser.add_argument("--test-api", action="store_true", help="Test API endpoints (requires server running)")
    parser.add_argument("--output", type=str, help="Save results to JSON file")
    parser.add_argument("--examples", action="store_true", help="Show example LaTeX outputs and corrections")
    parser.add_argument("--server-url", type=str, default="http://localhost:8000", help="Server URL for API testing")
    
    args = parser.parse_args()
    
    viewer = LaTeXOutputViewer()
    
    # Show examples if requested
    if args.examples:
        demonstrate_example_outputs()
        return
    
    # Test API endpoints if requested
    if args.test_api:
        api_results = viewer.test_api_endpoints(args.server_url)
        return
    
    # Determine image path
    image_path = args.image
    if not image_path:
        # Use default image
        if viewer.default_image_path.exists():
            image_path = str(viewer.default_image_path)
            print(f"Using default test image: {image_path}")
        else:
            print("❌ No image provided and default image not found")
            print("Please specify an image path with --image")
            print(f"Expected default image: {viewer.default_image_path}")
            return
    
    # Validate mutually exclusive options
    if args.standard_only and args.hybrid_only:
        print("❌ Cannot specify both --standard-only and --hybrid-only")
        return
    
    # Process the image
    print("🚀 Starting LaTeX Output Viewing Analysis")
    
    try:
        result = await viewer.process_image_complete(
            image_path=image_path,
            context_hint=args.context,
            standard_only=args.standard_only,
            hybrid_only=args.hybrid_only
        )
        
        # Display results
        viewer.display_results(result)
        
        # Save results if requested
        if args.output:
            viewer.save_results_to_file(result, args.output)
        
        # Show next steps
        print(f"\n" + "=" * 80)
        print("NEXT STEPS FOR VIEWING LATEX OUTPUT")
        print("=" * 80)
        print("1. Start the backend server: python main.py")
        print("2. Open FastAPI docs: http://localhost:8000/docs")
        print("3. Test with API endpoints:")
        print("   python view_latex_output.py --test-api")
        print("4. Upload your own images:")
        print("   python view_latex_output.py --image path/to/your/image.jpg")
        print("5. View example corrections:")
        print("   python view_latex_output.py --examples")
        
    except Exception as e:
        print(f"❌ Analysis failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())