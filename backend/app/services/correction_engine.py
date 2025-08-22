"""
Contextual correction engine for hybrid OCR processing.

This module integrates confidence analysis and dictionary corrections to provide
comprehensive OCR result enhancement with transparency and validation.
"""

import re
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum

from app.services.confidence_analyzer import ConfidenceAnalyzer, ConfidenceAnalysis, RiskLevel
from app.services.math_dictionary import MathematicalDictionary, Correction, CorrectionResult
from app.services.latex_post_processor import LaTeXPostProcessor, LaTeXValidationResult
from app.models.schemas import ConfidenceScores, SymbolConfidence
from app.core.logging import get_logger

logger = get_logger(__name__)


class CorrectionStage(Enum):
    """Stages of the correction pipeline."""
    CONFIDENCE_ANALYSIS = "confidence_analysis"
    TERMINOLOGY = "terminology"
    SYMBOLS = "symbols"
    LATEX_STRUCTURE = "latex_structure"
    LATEX_POST_PROCESSING = "latex_post_processing"
    VALIDATION = "validation"
    FINALIZATION = "finalization"


@dataclass
class StructuralValidation:
    """Result of LaTeX structural validation."""
    is_valid: bool
    syntax_errors: List[str]
    structure_score: float
    repairs_applied: List[str]
    latex_validation: Optional['LaTeXValidationResult'] = None
    compilation_ready: bool = False


@dataclass
class CorrectionMetadata:
    """Metadata about the correction process."""
    processing_time_ms: int
    stages_completed: List[str]
    confidence_before: float
    confidence_after: float
    corrections_count: int
    risk_level_before: str
    risk_level_after: str
    validation_passed: bool
    manual_review_required: bool
    reasoning: List[str]


@dataclass
class HybridOCRResult:
    """Complete hybrid OCR processing result."""
    # Raw OCR results (preserved completely)
    raw_latex: str
    raw_confidence: ConfidenceScores
    raw_provider: str
    
    # Enhanced results
    corrected_latex: str
    enhanced_confidence: ConfidenceScores
    confidence_analysis: ConfidenceAnalysis
    corrections_applied: List[Correction]
    structural_validation: StructuralValidation
    
    # Processing metadata
    metadata: CorrectionMetadata
    
    # Overall results
    success: bool
    recommended_for_use: bool
    error_message: Optional[str] = None


class CorrectionEngine:
    """
    Main correction engine that orchestrates the hybrid OCR processing pipeline.
    
    Integrates:
    - Confidence analysis across multiple dimensions
    - Dictionary-based terminology and symbol corrections
    - LaTeX structural validation and repair
    - Risk assessment and recommendation generation
    """
    
    def __init__(self):
        """Initialize the correction engine with its components."""
        self.confidence_analyzer = ConfidenceAnalyzer()
        self.math_dictionary = MathematicalDictionary()
        self.latex_post_processor = LaTeXPostProcessor()
        
        # LaTeX validation patterns
        self.latex_patterns = {
            'balanced_braces': r'\{[^{}]*\}',
            'valid_commands': r'\\[a-zA-Z]+(?:\[[^\]]*\])?(?:\{[^}]*\})*',
            'matrix_structure': r'\\begin\{[^}]*matrix\}.*?\\end\{[^}]*matrix\}',
            'fraction_structure': r'\\frac\{[^}]+\}\{[^}]+\}'
        }

    def process_corrections(self, 
                          raw_latex: str, 
                          raw_confidence: ConfidenceScores, 
                          provider: str,
                          context_hint: Optional[str] = None) -> HybridOCRResult:
        """
        Process OCR results through the complete correction pipeline.
        
        Args:
            raw_latex: Raw LaTeX from OCR provider
            raw_confidence: Raw confidence scores from OCR provider
            provider: OCR provider name
            context_hint: Optional hint about mathematical context
            
        Returns:
            HybridOCRResult with enhanced results and metadata
        """
        start_time = time.time()
        processing_stages = []
        
        logger.info("starting_hybrid_processing", 
                   latex_length=len(raw_latex), 
                   provider=provider,
                   context_hint=context_hint)
        
        try:
            # Stage 1: Confidence Analysis
            processing_stages.append(CorrectionStage.CONFIDENCE_ANALYSIS.value)
            confidence_analysis = self.confidence_analyzer.analyze_ocr_result(raw_latex, raw_confidence)
            
            logger.debug("confidence_analysis_complete",
                        overall_confidence=confidence_analysis.overall_confidence,
                        risk_level=confidence_analysis.risk_level.value)
            
            # Stage 2: Dictionary Corrections
            processing_stages.append(CorrectionStage.TERMINOLOGY.value)
            corrections = self.math_dictionary.get_corrections(raw_latex, context_hint)
            
            # Apply high-confidence corrections automatically
            auto_corrections = [c for c in corrections if c.confidence >= 0.8]
            manual_corrections = [c for c in corrections if c.confidence < 0.8]
            
            correction_result = self.math_dictionary.apply_corrections(raw_latex, auto_corrections)
            corrected_latex = correction_result.corrected_text
            
            processing_stages.append(CorrectionStage.SYMBOLS.value)
            # Symbol corrections are included in dictionary corrections
            
            # Stage 3: LaTeX Structure Validation and Repair
            processing_stages.append(CorrectionStage.LATEX_STRUCTURE.value)
            structural_validation = self.validate_latex_structure(corrected_latex)
            
            # Apply structural repairs if needed
            if not structural_validation.is_valid and structural_validation.repairs_applied:
                corrected_latex = self._apply_structural_repairs(corrected_latex, structural_validation.repairs_applied)
            
            # Stage 3.5: Advanced LaTeX Post-Processing (NEW)
            processing_stages.append(CorrectionStage.LATEX_POST_PROCESSING.value)
            latex_validation = self.latex_post_processor.process_latex(corrected_latex, context_hint)
            corrected_latex = latex_validation.corrected_latex
            
            # Update structural validation with LaTeX post-processing results
            structural_validation.latex_validation = latex_validation
            structural_validation.compilation_ready = latex_validation.is_valid
            if latex_validation.fixes_applied:
                structural_validation.repairs_applied.extend(latex_validation.fixes_applied)
            
            logger.debug("latex_post_processing_complete",
                        warnings_fixed=latex_validation.compilation_warnings_fixed,
                        issues_remaining=len(latex_validation.issues),
                        confidence_score=latex_validation.confidence_score)
            
            # Stage 4: Re-analyze confidence after corrections
            processing_stages.append(CorrectionStage.VALIDATION.value)
            
            # Create enhanced confidence scores
            enhanced_confidence = self._calculate_enhanced_confidence(
                corrected_latex, 
                raw_confidence, 
                correction_result,
                confidence_analysis,
                structural_validation
            )
            
            # Final confidence analysis on corrected result
            final_analysis = self.confidence_analyzer.analyze_ocr_result(corrected_latex, enhanced_confidence)
            
            # Stage 5: Final recommendations and metadata
            processing_stages.append(CorrectionStage.FINALIZATION.value)
            
            # Calculate processing metadata
            processing_time = int((time.time() - start_time) * 1000)
            
            metadata = CorrectionMetadata(
                processing_time_ms=processing_time,
                stages_completed=processing_stages,
                confidence_before=confidence_analysis.overall_confidence,
                confidence_after=final_analysis.overall_confidence,
                corrections_count=len(correction_result.corrections_applied),
                risk_level_before=confidence_analysis.risk_level.value,
                risk_level_after=final_analysis.risk_level.value,
                validation_passed=structural_validation.is_valid,
                manual_review_required=self._requires_manual_review(
                    final_analysis, correction_result, manual_corrections
                ),
                reasoning=self._generate_processing_reasoning(
                    confidence_analysis, final_analysis, correction_result, structural_validation
                )
            )
            
            # Determine overall success and recommendation
            success = final_analysis.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
            recommended_for_use = (
                final_analysis.overall_confidence >= 0.7 and 
                final_analysis.risk_level != RiskLevel.CRITICAL and
                not metadata.manual_review_required
            )
            
            result = HybridOCRResult(
                raw_latex=raw_latex,
                raw_confidence=raw_confidence,
                raw_provider=provider,
                corrected_latex=corrected_latex,
                enhanced_confidence=enhanced_confidence,
                confidence_analysis=final_analysis,
                corrections_applied=correction_result.corrections_applied,
                structural_validation=structural_validation,
                metadata=metadata,
                success=success,
                recommended_for_use=recommended_for_use
            )
            
            logger.info("hybrid_processing_complete",
                       processing_time_ms=processing_time,
                       confidence_improvement=metadata.confidence_after - metadata.confidence_before,
                       corrections_applied=metadata.corrections_count,
                       recommended_for_use=recommended_for_use)
            
            return result
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            logger.error("hybrid_processing_failed", 
                        error=str(e), 
                        processing_time_ms=processing_time,
                        stages_completed=processing_stages)
            
            # Return fallback result with raw data
            return HybridOCRResult(
                raw_latex=raw_latex,
                raw_confidence=raw_confidence,
                raw_provider=provider,
                corrected_latex=raw_latex,  # Fallback to raw
                enhanced_confidence=raw_confidence,  # Fallback to raw
                confidence_analysis=ConfidenceAnalysis(
                    overall_confidence=raw_confidence.overall,
                    mathematical_validity=0.0,
                    symbol_confidence=0.0,
                    contextual_consistency=0.0,
                    risk_level=RiskLevel.HIGH,
                    issues=[],
                    recommendations=["Processing failed - use raw results with caution"],
                    metadata={}
                ),
                corrections_applied=[],
                structural_validation=StructuralValidation(
                    is_valid=False,
                    syntax_errors=["Processing failed"],
                    structure_score=0.0,
                    repairs_applied=[]
                ),
                metadata=CorrectionMetadata(
                    processing_time_ms=processing_time,
                    stages_completed=processing_stages,
                    confidence_before=raw_confidence.overall,
                    confidence_after=raw_confidence.overall,
                    corrections_count=0,
                    risk_level_before="unknown",
                    risk_level_after="high",
                    validation_passed=False,
                    manual_review_required=True,
                    reasoning=[f"Processing error: {str(e)}"]
                ),
                success=False,
                recommended_for_use=False,
                error_message=f"Hybrid processing failed: {str(e)}"
            )

    def validate_latex_structure(self, latex: str) -> StructuralValidation:
        """
        Validate and potentially repair LaTeX structure.
        
        Args:
            latex: LaTeX string to validate
            
        Returns:
            StructuralValidation with results and any repairs applied
        """
        syntax_errors = []
        repairs_applied = []
        structure_score = 1.0
        
        # Check balanced braces
        open_braces = latex.count('{')
        close_braces = latex.count('}')
        if open_braces != close_braces:
            syntax_errors.append(f"Unbalanced braces: {open_braces} open, {close_braces} close")
            structure_score -= 0.3
            
            # Attempt repair
            if open_braces > close_braces:
                repairs_applied.append(f"add_{open_braces - close_braces}_closing_braces")
            else:
                repairs_applied.append(f"remove_{close_braces - open_braces}_closing_braces")
        
        # Check for malformed commands
        commands = re.findall(r'\\[a-zA-Z]+', latex)
        malformed_commands = []
        for cmd in commands:
            # Check if command is followed by proper structure
            cmd_pattern = re.escape(cmd) + r'(?:\s*\{[^}]*\})*'
            if not re.search(cmd_pattern, latex):
                malformed_commands.append(cmd)
        
        if malformed_commands:
            syntax_errors.append(f"Malformed commands: {malformed_commands}")
            structure_score -= 0.2 * len(malformed_commands)
            repairs_applied.append("fix_malformed_commands")
        
        # Check matrix structure if present
        if '\\begin{' in latex and 'matrix}' in latex:
            matrix_errors = self._validate_matrix_structure(latex)
            if matrix_errors:
                syntax_errors.extend(matrix_errors)
                structure_score -= 0.2
                repairs_applied.append("fix_matrix_structure")
        
        # Check for proper equation structure
        if '=' in latex and not re.search(r'\s*=\s*', latex):
            syntax_errors.append("Missing spaces around equals sign")
            structure_score -= 0.1
            repairs_applied.append("fix_equation_spacing")
        
        is_valid = len(syntax_errors) == 0
        structure_score = max(0.0, structure_score)
        
        return StructuralValidation(
            is_valid=is_valid,
            syntax_errors=syntax_errors,
            structure_score=structure_score,
            repairs_applied=repairs_applied
        )

    def _validate_matrix_structure(self, latex: str) -> List[str]:
        """Validate matrix-specific structure."""
        errors = []
        
        # Find all matrix environments
        matrix_pattern = r'\\begin\{([^}]*matrix)\}(.*?)\\end\{\1\}'
        matrices = re.finditer(matrix_pattern, latex, re.DOTALL)
        
        for matrix_match in matrices:
            matrix_type = matrix_match.group(1)
            matrix_content = matrix_match.group(2).strip()
            
            if not matrix_content:
                errors.append(f"Empty {matrix_type} environment")
                continue
            
            # Check for row separators
            if '\\\\' not in matrix_content and '\n' not in matrix_content:
                errors.append(f"{matrix_type} missing row separators")
            
            # Check for consistent column structure
            rows = re.split(r'\\\\|\n', matrix_content)
            if len(rows) > 1:
                row_lengths = []
                for row in rows:
                    if row.strip():
                        # Count elements (simplified)
                        elements = len([x for x in re.split(r'\s+|&', row.strip()) if x])
                        row_lengths.append(elements)
                
                if len(set(row_lengths)) > 1:
                    errors.append(f"{matrix_type} has inconsistent row lengths: {row_lengths}")
        
        return errors

    def _calculate_enhanced_confidence(self, 
                                     corrected_latex: str,
                                     raw_confidence: ConfidenceScores,
                                     correction_result: CorrectionResult,
                                     confidence_analysis: ConfidenceAnalysis,
                                     structural_validation: StructuralValidation) -> ConfidenceScores:
        """Calculate enhanced confidence scores after corrections."""
        
        # Base improvement from corrections
        correction_improvement = correction_result.total_confidence * 0.3
        
        # Structural improvement
        structural_improvement = structural_validation.structure_score * 0.2
        
        # LaTeX post-processing improvement
        latex_improvement = 0.0
        if structural_validation.latex_validation:
            latex_improvement = structural_validation.latex_validation.confidence_score * 0.25
        
        # Calculate new overall confidence
        enhanced_overall = min(1.0, raw_confidence.overall + correction_improvement + structural_improvement + latex_improvement)
        
        # Enhance symbol confidence scores
        enhanced_symbols = []
        for symbol in raw_confidence.symbols:
            # Check if this symbol was corrected
            was_corrected = any(
                correction.original in symbol.symbol or symbol.symbol in correction.corrected
                for correction in correction_result.corrections_applied
            )
            
            if was_corrected:
                # Boost confidence for corrected symbols
                enhanced_confidence = min(1.0, symbol.confidence + 0.2)
            else:
                enhanced_confidence = symbol.confidence
            
            enhanced_symbols.append(SymbolConfidence(
                symbol=symbol.symbol,
                confidence=enhanced_confidence,
                position=symbol.position
            ))
        
        return ConfidenceScores(
            overall=enhanced_overall,
            symbols=enhanced_symbols
        )

    def _apply_structural_repairs(self, latex: str, repairs: List[str]) -> str:
        """Apply structural repairs to LaTeX."""
        repaired_latex = latex
        
        for repair in repairs:
            if repair.startswith("add_") and repair.endswith("_closing_braces"):
                # Extract number of braces to add
                num_str = repair.replace("add_", "").replace("_closing_braces", "")
                try:
                    num_braces = int(num_str)
                    repaired_latex += "}" * num_braces
                except ValueError:
                    pass
            
            elif repair == "fix_equation_spacing":
                # Add spaces around equals signs
                repaired_latex = re.sub(r'(\S)=(\S)', r'\1 = \2', repaired_latex)
            
            elif repair == "fix_matrix_structure":
                # Basic matrix structure fixes could be added here
                pass
        
        return repaired_latex

    def _requires_manual_review(self, 
                              final_analysis: ConfidenceAnalysis,
                              correction_result: CorrectionResult,
                              manual_corrections: List[Correction]) -> bool:
        """Determine if manual review is required."""
        
        # High-risk results always need review
        if final_analysis.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            return True
        
        # Many corrections applied
        if len(correction_result.corrections_applied) > 4:
            return True
        
        # Low confidence after corrections
        if final_analysis.overall_confidence < 0.6:
            return True
        
        # Important corrections were skipped (low confidence)
        if len(manual_corrections) > 2:
            return True
        
        # Structural issues detected
        if correction_result.needs_manual_review:
            return True
        
        return False

    def _generate_processing_reasoning(self,
                                     initial_analysis: ConfidenceAnalysis,
                                     final_analysis: ConfidenceAnalysis,
                                     correction_result: CorrectionResult,
                                     structural_validation: StructuralValidation) -> List[str]:
        """Generate human-readable reasoning for the processing decisions."""
        reasoning = []
        
        # Initial assessment
        reasoning.append(f"Initial confidence: {initial_analysis.overall_confidence:.2f} ({initial_analysis.risk_level.value} risk)")
        
        # Corrections applied
        if correction_result.corrections_applied:
            terminology_fixes = [c for c in correction_result.corrections_applied if c.context_type == 'terminology']
            symbol_fixes = [c for c in correction_result.corrections_applied if c.context_type == 'symbol_artifact']
            latex_fixes = [c for c in correction_result.corrections_applied if c.context_type == 'latex_command']
            
            if terminology_fixes:
                reasoning.append(f"Applied {len(terminology_fixes)} terminology corrections")
            if symbol_fixes:
                reasoning.append(f"Fixed {len(symbol_fixes)} character artifacts")
            if latex_fixes:
                reasoning.append(f"Corrected {len(latex_fixes)} LaTeX commands")
        
        # Structural validation
        if not structural_validation.is_valid:
            reasoning.append(f"Detected {len(structural_validation.syntax_errors)} structural issues")
            if structural_validation.repairs_applied:
                reasoning.append(f"Applied {len(structural_validation.repairs_applied)} structural repairs")
        
        # LaTeX post-processing
        if structural_validation.latex_validation:
            latex_val = structural_validation.latex_validation
            if latex_val.compilation_warnings_fixed > 0:
                reasoning.append(f"Fixed {latex_val.compilation_warnings_fixed} LaTeX compilation warnings")
            if latex_val.fixes_applied:
                reasoning.append(f"Applied LaTeX post-processing: {', '.join(latex_val.fixes_applied[:3])}")
            if latex_val.is_valid:
                reasoning.append("LaTeX is now compilation-ready without warnings")
        
        # Final assessment
        confidence_change = final_analysis.overall_confidence - initial_analysis.overall_confidence
        if confidence_change > 0.1:
            reasoning.append(f"Confidence improved by {confidence_change:.2f}")
        elif confidence_change < -0.1:
            reasoning.append(f"Confidence decreased by {abs(confidence_change):.2f}")
        
        reasoning.append(f"Final confidence: {final_analysis.overall_confidence:.2f} ({final_analysis.risk_level.value} risk)")
        
        return reasoning