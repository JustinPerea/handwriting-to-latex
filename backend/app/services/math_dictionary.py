"""
Mathematical term correction dictionary for hybrid OCR processing.

This module provides intelligent correction of common OCR misrecognitions
in mathematical content, including terminology fixes and symbol mappings.
"""

import re
import json
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class Correction:
    """Represents a single correction with metadata."""
    original: str
    corrected: str
    confidence: float
    context_type: str
    reasoning: str
    position: Optional[Tuple[int, int]] = None


@dataclass
class CorrectionResult:
    """Result of applying corrections to text."""
    corrected_text: str
    corrections_applied: List[Correction]
    total_confidence: float
    needs_manual_review: bool


@dataclass
class ValidationResult:
    """Result of mathematical term validation."""
    is_valid: bool
    invalid_terms: List[str]
    suggestions: List[Correction]
    confidence: float


class MathematicalDictionary:
    """
    Dictionary-based correction system for mathematical OCR errors.
    
    Provides context-aware corrections for:
    - Common mathematical terminology misspellings
    - Symbol character artifacts (Chinese characters → math symbols)
    - LaTeX command corrections
    - Context-specific term replacements
    """
    
    def __init__(self):
        """Initialize the mathematical dictionary with correction mappings."""
        self.terminology_corrections = self._build_terminology_dictionary()
        self.symbol_corrections = self._build_symbol_dictionary()
        self.latex_corrections = self._build_latex_dictionary()
        self.context_patterns = self._build_context_patterns()
        
        # User-defined corrections (can be expanded)
        self.user_corrections: Dict[str, Correction] = {}
        
        # Load any persistent corrections from file
        self._load_user_corrections()

    def get_corrections(self, text: str, context_type: Optional[str] = None) -> List[Correction]:
        """
        Get all applicable corrections for the given text.
        
        Args:
            text: Input text to analyze
            context_type: Optional context hint ('matrix', 'eigenvalue', etc.)
            
        Returns:
            List of suggested corrections sorted by confidence
        """
        corrections = []
        
        # Apply terminology corrections
        corrections.extend(self._apply_terminology_corrections(text, context_type))
        
        # Apply symbol corrections
        corrections.extend(self._apply_symbol_corrections(text))
        
        # Apply LaTeX corrections
        corrections.extend(self._apply_latex_corrections(text))
        
        # Apply user-defined corrections
        corrections.extend(self._apply_user_corrections(text))
        
        # Remove duplicates and sort by confidence
        corrections = self._deduplicate_corrections(corrections)
        corrections.sort(key=lambda x: x.confidence, reverse=True)
        
        logger.debug("corrections_generated", text_length=len(text), corrections_count=len(corrections))
        
        return corrections

    def apply_corrections(self, text: str, corrections: Optional[List[Correction]] = None) -> CorrectionResult:
        """
        Apply corrections to text and return the result.
        
        Args:
            text: Text to correct
            corrections: Optional specific corrections to apply. If None, all corrections are found and applied.
            
        Returns:
            CorrectionResult with corrected text and metadata
        """
        if corrections is None:
            corrections = self.get_corrections(text)
        
        corrected_text = text
        applied_corrections = []
        
        # Sort corrections by position (if available) to apply from end to start
        # This prevents position shifts from affecting later corrections
        position_corrections = [c for c in corrections if c.position]
        position_corrections.sort(key=lambda x: x.position[0], reverse=True)
        
        non_position_corrections = [c for c in corrections if not c.position]
        
        # Apply position-based corrections first
        for correction in position_corrections:
            start, end = correction.position
            if corrected_text[start:end] == correction.original:
                corrected_text = corrected_text[:start] + correction.corrected + corrected_text[end:]
                applied_corrections.append(correction)
        
        # Apply general pattern corrections
        for correction in non_position_corrections:
            if correction.original in corrected_text:
                # Use word boundaries for terminology corrections to avoid partial matches
                if correction.context_type in ['terminology', 'mathematical_term']:
                    pattern = r'\b' + re.escape(correction.original) + r'\b'
                    corrected_text = re.sub(pattern, correction.corrected, corrected_text, flags=re.IGNORECASE)
                else:
                    corrected_text = corrected_text.replace(correction.original, correction.corrected)
                applied_corrections.append(correction)
        
        # Calculate results metadata
        total_confidence = self._calculate_total_confidence(applied_corrections)
        needs_manual_review = self._needs_manual_review(applied_corrections, total_confidence)
        
        result = CorrectionResult(
            corrected_text=corrected_text,
            corrections_applied=applied_corrections,
            total_confidence=total_confidence,
            needs_manual_review=needs_manual_review
        )
        
        logger.info(
            "corrections_applied",
            original_length=len(text),
            corrected_length=len(corrected_text),
            corrections_count=len(applied_corrections),
            total_confidence=total_confidence
        )
        
        return result

    def validate_mathematical_terms(self, text: str) -> ValidationResult:
        """
        Validate mathematical terms in the text.
        
        Args:
            text: Text to validate
            
        Returns:
            ValidationResult with validation status and suggestions
        """
        invalid_terms = []
        suggestions = []
        
        # Check for common misspellings
        for original, correction_data in self.terminology_corrections.items():
            if re.search(r'\b' + re.escape(original) + r'\b', text, re.IGNORECASE):
                invalid_terms.append(original)
                suggestions.append(Correction(
                    original=original,
                    corrected=correction_data['corrected'],
                    confidence=correction_data['confidence'],
                    context_type='terminology',
                    reasoning=correction_data.get('reasoning', 'Common terminology correction')
                ))
        
        # Check for symbol artifacts
        chinese_pattern = r'[一-龯]'
        chinese_matches = re.finditer(chinese_pattern, text)
        for match in chinese_matches:
            char = match.group()
            if char in self.symbol_corrections:
                invalid_terms.append(char)
                correction_data = self.symbol_corrections[char]
                suggestions.append(Correction(
                    original=char,
                    corrected=correction_data['symbol'],
                    confidence=correction_data['confidence'],
                    context_type='symbol_artifact',
                    reasoning=correction_data.get('reasoning', 'Symbol character correction'),
                    position=(match.start(), match.end())
                ))
        
        is_valid = len(invalid_terms) == 0
        confidence = 1.0 - (len(invalid_terms) * 0.2)  # Reduce confidence for each invalid term
        
        return ValidationResult(
            is_valid=is_valid,
            invalid_terms=invalid_terms,
            suggestions=suggestions,
            confidence=max(0.0, confidence)
        )

    def add_user_correction(self, original: str, corrected: str, context: str, 
                          confidence: float = 0.9, reasoning: str = "User-defined correction") -> None:
        """
        Add a user-defined correction to the dictionary.
        
        Args:
            original: Original text to correct
            corrected: Corrected text
            context: Context type for the correction
            confidence: Confidence level (0.0 to 1.0)
            reasoning: Explanation for the correction
        """
        correction = Correction(
            original=original,
            corrected=corrected,
            confidence=confidence,
            context_type=context,
            reasoning=reasoning
        )
        
        self.user_corrections[original] = correction
        
        # Persist to file
        self._save_user_corrections()
        
        logger.info("user_correction_added", original=original, corrected=corrected)

    def _build_terminology_dictionary(self) -> Dict[str, Dict[str, any]]:
        """Build the terminology correction dictionary."""
        return {
            # Eigenvalue/eigenvector corrections
            "ligenvalues": {
                "corrected": "eigenvalues",
                "confidence": 0.95,
                "context": ["eigenvalue", "linear_algebra"],
                "reasoning": "Common OCR misrecognition of 'eigenvalues'"
            },
            "ligenvector": {
                "corrected": "eigenvector",
                "confidence": 0.95,
                "context": ["eigenvalue", "linear_algebra"],
                "reasoning": "Common OCR misrecognition of 'eigenvector'"
            },
            "eigenval": {
                "corrected": "eigenvalue",
                "confidence": 0.90,
                "context": ["eigenvalue", "linear_algebra"],
                "reasoning": "Abbreviated form should be expanded"
            },
            
            # Matrix corrections
            "matnx": {
                "corrected": "matrix",
                "confidence": 0.90,
                "context": ["matrix", "linear_algebra"],
                "reasoning": "Common OCR misrecognition of 'matrix'"
            },
            "matiix": {
                "corrected": "matrix",
                "confidence": 0.88,
                "context": ["matrix", "linear_algebra"],
                "reasoning": "OCR character confusion in 'matrix'"
            },
            
            # Determinant corrections
            "deterninant": {
                "corrected": "determinant",
                "confidence": 0.90,
                "context": ["determinant", "linear_algebra"],
                "reasoning": "Common OCR misrecognition of 'determinant'"
            },
            "deteminant": {
                "corrected": "determinant",
                "confidence": 0.88,
                "context": ["determinant", "linear_algebra"],
                "reasoning": "OCR character confusion in 'determinant'"
            },
            
            # General mathematical terms
            "charactenstic": {
                "corrected": "characteristic",
                "confidence": 0.85,
                "context": ["polynomial", "eigenvalue"],
                "reasoning": "OCR misrecognition of 'characteristic'"
            },
            "polynomlal": {
                "corrected": "polynomial",
                "confidence": 0.87,
                "context": ["polynomial", "algebra"],
                "reasoning": "OCR character confusion in 'polynomial'"
            },
            "orthogonal": {
                "corrected": "orthogonal",
                "confidence": 0.90,
                "context": ["geometry", "linear_algebra"],
                "reasoning": "Correct spelling verification"
            }
        }

    def _build_symbol_dictionary(self) -> Dict[str, Dict[str, any]]:
        """Build the symbol correction dictionary for character artifacts."""
        return {
            # Common Chinese character to mathematical symbol mappings
            "圆": {
                "symbol": "²",
                "confidence": 0.85,
                "context": ["exponent", "power"],
                "reasoning": "Chinese character often misrecognized as superscript 2"
            },
            "＝": {  # Full-width equals
                "symbol": "=",
                "confidence": 0.95,
                "context": ["equation"],
                "reasoning": "Full-width character correction"
            },
            "一": {
                "symbol": "-",
                "confidence": 0.80,
                "context": ["arithmetic", "negative"],
                "reasoning": "Chinese character often misrecognized as minus sign"
            },
            "丨": {
                "symbol": "|",
                "confidence": 0.75,
                "context": ["absolute_value", "determinant"],
                "reasoning": "Chinese character often misrecognized as vertical bar"
            },
            
            # Greek letter corrections (if misrecognized as other characters)
            "入": {
                "symbol": "λ",
                "confidence": 0.70,
                "context": ["eigenvalue", "lambda"],
                "reasoning": "Character sometimes confused with lambda"
            }
        }

    def _build_latex_dictionary(self) -> Dict[str, Dict[str, any]]:
        """Build LaTeX command correction dictionary."""
        return {
            # Common LaTeX command errors
            "\\begln": {
                "corrected": "\\begin",
                "confidence": 0.92,
                "context": ["latex_environment"],
                "reasoning": "OCR misrecognition of \\begin command"
            },
            "\\mafrix": {
                "corrected": "\\matrix",
                "confidence": 0.88,
                "context": ["matrix", "latex"],
                "reasoning": "OCR misrecognition of \\matrix command"
            },
            "\\bmatrlx": {
                "corrected": "\\bmatrix",
                "confidence": 0.90,
                "context": ["matrix", "latex"],
                "reasoning": "OCR misrecognition of \\bmatrix command"
            },
            "\\Iambda": {
                "corrected": "\\lambda",
                "confidence": 0.85,
                "context": ["eigenvalue", "greek_letter"],
                "reasoning": "OCR I/l confusion in \\lambda"
            },
            "\\fiac": {
                "corrected": "\\frac",
                "confidence": 0.87,
                "context": ["fraction", "latex"],
                "reasoning": "OCR character confusion in \\frac"
            }
        }

    def _build_context_patterns(self) -> Dict[str, List[str]]:
        """Build patterns to identify mathematical contexts."""
        return {
            "eigenvalue": [
                r"eigenval", r"characteristic.{0,20}polynomial", r"\\lambda",
                r"det\s*\(.{0,10}[-−]\s*\\lambda.{0,10}\)"
            ],
            "matrix": [
                r"\\begin\{.*matrix\}", r"\\end\{.*matrix\}",
                r"determinant", r"transpose", r"inverse"
            ],
            "calculus": [
                r"\\frac", r"\\int", r"\\sum", r"derivative",
                r"\\lim", r"\\partial"
            ],
            "geometry": [
                r"angle", r"triangle", r"circle", r"perpendicular",
                r"parallel", r"orthogonal"
            ]
        }

    def _apply_terminology_corrections(self, text: str, context_type: Optional[str] = None) -> List[Correction]:
        """Apply terminology corrections based on context."""
        corrections = []
        
        for original, correction_data in self.terminology_corrections.items():
            # Check if the term appears in the text (case-insensitive, word boundaries)
            pattern = r'\b' + re.escape(original) + r'\b'
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            
            if matches:
                # Check context relevance if context_type is provided
                confidence = correction_data['confidence']
                if context_type and context_type not in correction_data.get('context', []):
                    confidence *= 0.8  # Reduce confidence for out-of-context corrections
                
                for match in matches:
                    corrections.append(Correction(
                        original=match.group(),
                        corrected=correction_data['corrected'],
                        confidence=confidence,
                        context_type='terminology',
                        reasoning=correction_data['reasoning'],
                        position=(match.start(), match.end())
                    ))
        
        return corrections

    def _apply_symbol_corrections(self, text: str) -> List[Correction]:
        """Apply symbol character corrections."""
        corrections = []
        
        for original_char, correction_data in self.symbol_corrections.items():
            if original_char in text:
                # Find all occurrences
                for match in re.finditer(re.escape(original_char), text):
                    corrections.append(Correction(
                        original=original_char,
                        corrected=correction_data['symbol'],
                        confidence=correction_data['confidence'],
                        context_type='symbol_artifact',
                        reasoning=correction_data['reasoning'],
                        position=(match.start(), match.end())
                    ))
        
        return corrections

    def _apply_latex_corrections(self, text: str) -> List[Correction]:
        """Apply LaTeX command corrections."""
        corrections = []
        
        for original, correction_data in self.latex_corrections.items():
            if original in text:
                # Find all occurrences
                for match in re.finditer(re.escape(original), text):
                    corrections.append(Correction(
                        original=original,
                        corrected=correction_data['corrected'],
                        confidence=correction_data['confidence'],
                        context_type='latex_command',
                        reasoning=correction_data['reasoning'],
                        position=(match.start(), match.end())
                    ))
        
        return corrections

    def _apply_user_corrections(self, text: str) -> List[Correction]:
        """Apply user-defined corrections."""
        corrections = []
        
        for original, correction in self.user_corrections.items():
            if original in text:
                # Find all occurrences
                pattern = r'\b' + re.escape(original) + r'\b' if correction.context_type == 'terminology' else re.escape(original)
                for match in re.finditer(pattern, text, re.IGNORECASE if correction.context_type == 'terminology' else 0):
                    new_correction = Correction(
                        original=match.group(),
                        corrected=correction.corrected,
                        confidence=correction.confidence,
                        context_type=correction.context_type,
                        reasoning=correction.reasoning,
                        position=(match.start(), match.end())
                    )
                    corrections.append(new_correction)
        
        return corrections

    def _deduplicate_corrections(self, corrections: List[Correction]) -> List[Correction]:
        """Remove duplicate corrections, keeping the highest confidence version."""
        seen_positions = set()
        unique_corrections = []
        
        # Sort by confidence to keep highest confidence corrections
        sorted_corrections = sorted(corrections, key=lambda x: x.confidence, reverse=True)
        
        for correction in sorted_corrections:
            if correction.position:
                pos_key = (correction.position[0], correction.position[1])
                if pos_key not in seen_positions:
                    seen_positions.add(pos_key)
                    unique_corrections.append(correction)
            else:
                # For non-positioned corrections, check if we already have the same original->corrected mapping
                exists = any(
                    c.original == correction.original and c.corrected == correction.corrected
                    for c in unique_corrections
                    if not c.position
                )
                if not exists:
                    unique_corrections.append(correction)
        
        return unique_corrections

    def _calculate_total_confidence(self, corrections: List[Correction]) -> float:
        """Calculate overall confidence for applied corrections."""
        if not corrections:
            return 1.0
        
        # Use weighted average based on the impact of each correction
        total_weight = 0
        weighted_confidence = 0
        
        for correction in corrections:
            # Weight by confidence and length of correction (longer corrections have more impact)
            weight = correction.confidence * len(correction.original)
            weighted_confidence += weight * correction.confidence
            total_weight += weight
        
        return weighted_confidence / total_weight if total_weight > 0 else 0.5

    def _needs_manual_review(self, corrections: List[Correction], total_confidence: float) -> bool:
        """Determine if corrections need manual review."""
        # Require manual review if:
        # 1. Total confidence is low
        if total_confidence < 0.6:
            return True
        
        # 2. Many corrections were applied
        if len(corrections) > 5:
            return True
        
        # 3. Any critical corrections with low confidence
        critical_low_confidence = any(
            correction.confidence < 0.7 and correction.context_type in ['latex_command', 'terminology']
            for correction in corrections
        )
        if critical_low_confidence:
            return True
        
        return False

    def _load_user_corrections(self) -> None:
        """Load user-defined corrections from file."""
        try:
            corrections_file = Path("user_corrections.json")
            if corrections_file.exists():
                with open(corrections_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for original, correction_data in data.items():
                        self.user_corrections[original] = Correction(**correction_data)
                logger.info("user_corrections_loaded", count=len(self.user_corrections))
        except Exception as e:
            logger.warning("failed_to_load_user_corrections", error=str(e))

    def _save_user_corrections(self) -> None:
        """Save user-defined corrections to file."""
        try:
            corrections_file = Path("user_corrections.json")
            data = {}
            for original, correction in self.user_corrections.items():
                data[original] = {
                    'original': correction.original,
                    'corrected': correction.corrected,
                    'confidence': correction.confidence,
                    'context_type': correction.context_type,
                    'reasoning': correction.reasoning
                }
            
            with open(corrections_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info("user_corrections_saved", count=len(data))
        except Exception as e:
            logger.error("failed_to_save_user_corrections", error=str(e))