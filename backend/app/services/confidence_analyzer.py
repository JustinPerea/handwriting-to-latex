"""
Confidence analysis engine for hybrid OCR processing.

This module provides multi-dimensional confidence analysis for OCR results,
including mathematical validity assessment, symbol-level analysis, and risk evaluation.
"""

import re
import math
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from app.models.schemas import ConfidenceScores, SymbolConfidence
from app.core.logging import get_logger

logger = get_logger(__name__)


class RiskLevel(Enum):
    """Risk levels for OCR results."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Issue:
    """Represents an issue found in OCR results."""
    type: str
    severity: str
    description: str
    position: Optional[List[int]] = None
    confidence_impact: float = 0.0


@dataclass
class ConfidenceAnalysis:
    """Complete confidence analysis results."""
    overall_confidence: float
    mathematical_validity: float
    symbol_confidence: float
    contextual_consistency: float
    risk_level: RiskLevel
    issues: List[Issue]
    recommendations: List[str]
    metadata: Dict[str, Any]


class ConfidenceAnalyzer:
    """
    Analyzes OCR results across multiple dimensions to assess reliability.
    
    Provides comprehensive confidence scoring including:
    - Overall confidence assessment
    - Mathematical validity scoring
    - Symbol-level confidence analysis
    - Risk level determination
    - Issue detection and reporting
    """
    
    def __init__(self):
        """Initialize the confidence analyzer with mathematical patterns."""
        self.mathematical_patterns = {
            'matrices': [
                r'\\begin\{(matrix|bmatrix|pmatrix|vmatrix)\}',
                r'\\end\{(matrix|bmatrix|pmatrix|vmatrix)\}'
            ],
            'equations': [
                r'[a-zA-Z]\s*=\s*',
                r'\\frac\{[^}]*\}\{[^}]*\}',
                r'\\sqrt\{[^}]*\}',
                r'[0-9]+\s*[a-zA-Z]'
            ],
            'eigenvalues': [
                r'\\lambda',
                r'eigenval',
                r'eigen\s*val',
                r'characteristic',
                r'det\([A-Za-z]\s*-\s*\\lambda\s*[I]\)'
            ],
            'vectors': [
                r'\\vec\{[^}]*\}',
                r'\\mathbf\{[^}]*\}',
                r'eigenvector',
                r'eigen\s*vector'
            ]
        }
        
        # Common OCR error patterns
        self.error_patterns = {
            'chinese_characters': r'[一-龯]',
            'malformed_latex': r'\\[a-zA-Z]+\{[^}]*$',  # Unclosed braces
            'symbol_confusion': [
                (r'[Il1]', 'Potential I/l/1 confusion'),
                (r'[O0]', 'Potential O/0 confusion'),
                (r'[S5]', 'Potential S/5 confusion')
            ],
            'terminology_errors': [
                (r'ligenval', 'Likely "eigenval" misspelling'),
                (r'matnx', 'Likely "matrix" misspelling'),
                (r'deterninant', 'Likely "determinant" misspelling')
            ]
        }
        
        # Critical mathematical symbols that need high accuracy
        self.critical_symbols = {
            '\\lambda', '\\mu', '\\sigma', '\\alpha', '\\beta', '\\gamma',
            '\\frac', '\\sqrt', '\\sum', '\\prod', '\\int',
            '=', '+', '-', '*', '/', '^', '_'
        }

    def analyze_ocr_result(self, latex: str, confidence_scores: ConfidenceScores) -> ConfidenceAnalysis:
        """
        Perform comprehensive confidence analysis on OCR results.
        
        Args:
            latex: The LaTeX string from OCR
            confidence_scores: Raw confidence scores from OCR provider
            
        Returns:
            ConfidenceAnalysis with multi-dimensional assessment
        """
        logger.debug("starting_confidence_analysis", latex_length=len(latex))
        
        # Calculate individual confidence dimensions
        mathematical_validity = self.assess_mathematical_validity(latex)
        symbol_confidence = self._calculate_symbol_confidence(confidence_scores.symbols)
        contextual_consistency = self._assess_contextual_consistency(latex)
        
        # Detect issues
        issues = self.detect_issues(latex, confidence_scores.symbols)
        
        # Calculate overall weighted confidence
        overall_confidence = self._calculate_weighted_confidence(
            confidence_scores.overall,
            mathematical_validity,
            symbol_confidence,
            contextual_consistency,
            len(issues)
        )
        
        # Determine risk level
        risk_level = self.calculate_risk_level(overall_confidence, issues)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(issues, overall_confidence)
        
        # Create metadata
        metadata = {
            'raw_ocr_confidence': confidence_scores.overall,
            'symbol_count': len(confidence_scores.symbols),
            'latex_length': len(latex),
            'mathematical_context': self._identify_mathematical_context(latex),
            'critical_symbols_detected': self._count_critical_symbols(latex),
            'processing_timestamp': None  # Will be set by calling service
        }
        
        analysis = ConfidenceAnalysis(
            overall_confidence=overall_confidence,
            mathematical_validity=mathematical_validity,
            symbol_confidence=symbol_confidence,
            contextual_consistency=contextual_consistency,
            risk_level=risk_level,
            issues=issues,
            recommendations=recommendations,
            metadata=metadata
        )
        
        logger.info(
            "confidence_analysis_complete",
            overall_confidence=overall_confidence,
            risk_level=risk_level.value,
            issues_count=len(issues)
        )
        
        return analysis

    def assess_mathematical_validity(self, latex: str) -> float:
        """
        Assess the mathematical validity of LaTeX content.
        
        Args:
            latex: LaTeX string to validate
            
        Returns:
            Mathematical validity score (0.0 to 1.0)
        """
        if not latex or not latex.strip():
            return 0.0
            
        validity_score = 1.0
        issues_found = 0
        
        # Check for balanced braces
        open_braces = latex.count('{')
        close_braces = latex.count('}')
        if open_braces != close_braces:
            validity_score -= 0.3
            issues_found += 1
            
        # Check for valid LaTeX commands
        latex_commands = re.findall(r'\\[a-zA-Z]+', latex)
        valid_commands = {
            'begin', 'end', 'frac', 'sqrt', 'sum', 'prod', 'int', 'lim',
            'matrix', 'bmatrix', 'pmatrix', 'vmatrix',
            'alpha', 'beta', 'gamma', 'delta', 'lambda', 'mu', 'sigma',
            'mathbf', 'vec', 'hat', 'bar', 'dot', 'cdot'
        }
        
        for command in latex_commands:
            command_name = command[1:]  # Remove backslash
            if command_name not in valid_commands:
                validity_score -= 0.1
                issues_found += 1
                
        # Check for mathematical structure coherence
        if self._has_matrix_structure(latex):
            matrix_validity = self._validate_matrix_structure(latex)
            validity_score *= matrix_validity
            
        # Penalize for obvious OCR artifacts
        if re.search(self.error_patterns['chinese_characters'], latex):
            validity_score -= 0.4
            issues_found += 1
            
        # Check for malformed LaTeX commands
        if re.search(self.error_patterns['malformed_latex'], latex):
            validity_score -= 0.2
            issues_found += 1
            
        return max(0.0, min(1.0, validity_score))

    def detect_issues(self, latex: str, symbols: List[SymbolConfidence]) -> List[Issue]:
        """
        Detect problematic patterns and symbols in OCR results.
        
        Args:
            latex: LaTeX string to analyze
            symbols: Symbol-level confidence data
            
        Returns:
            List of detected issues
        """
        issues = []
        
        # Detect Chinese character artifacts
        chinese_matches = re.finditer(self.error_patterns['chinese_characters'], latex)
        for match in chinese_matches:
            issues.append(Issue(
                type="character_artifact",
                severity="high",
                description=f"Chinese character detected: '{match.group()}'",
                position=[match.start(), match.end()],
                confidence_impact=0.3
            ))
        
        # Detect terminology errors
        for pattern, description in self.error_patterns['terminology_errors']:
            if re.search(pattern, latex, re.IGNORECASE):
                issues.append(Issue(
                    type="terminology_error",
                    severity="medium",
                    description=description,
                    confidence_impact=0.2
                ))
        
        # Detect malformed LaTeX
        if re.search(self.error_patterns['malformed_latex'], latex):
            issues.append(Issue(
                type="latex_syntax",
                severity="high",
                description="Malformed LaTeX command with unclosed braces",
                confidence_impact=0.25
            ))
        
        # Detect low-confidence critical symbols
        for symbol in symbols:
            if any(critical in symbol.symbol for critical in self.critical_symbols):
                if symbol.confidence < 0.7:
                    issues.append(Issue(
                        type="critical_symbol_low_confidence",
                        severity="high",
                        description=f"Critical symbol '{symbol.symbol}' has low confidence: {symbol.confidence:.2f}",
                        position=symbol.position,
                        confidence_impact=0.2
                    ))
        
        # Detect symbol confusion patterns
        for pattern, description in self.error_patterns['symbol_confusion']:
            matches = re.finditer(pattern, latex)
            for match in matches:
                # Only flag if it's in a mathematical context
                if self._is_in_mathematical_context(latex, match.start()):
                    issues.append(Issue(
                        type="symbol_confusion",
                        severity="medium",
                        description=description,
                        position=[match.start(), match.end()],
                        confidence_impact=0.15
                    ))
        
        return issues

    def calculate_risk_level(self, confidence: float, issues: List[Issue]) -> RiskLevel:
        """
        Calculate overall risk level for OCR results.
        
        Args:
            confidence: Overall confidence score
            issues: List of detected issues
            
        Returns:
            RiskLevel enum value
        """
        critical_issues = sum(1 for issue in issues if issue.severity == "critical")
        high_issues = sum(1 for issue in issues if issue.severity == "high")
        medium_issues = sum(1 for issue in issues if issue.severity == "medium")
        
        # Critical risk conditions
        if critical_issues > 0 or confidence < 0.3:
            return RiskLevel.CRITICAL
            
        # High risk conditions
        if high_issues >= 2 or confidence < 0.5:
            return RiskLevel.HIGH
            
        # Medium risk conditions
        if high_issues >= 1 or medium_issues >= 3 or confidence < 0.7:
            return RiskLevel.MEDIUM
            
        # Low risk (default)
        return RiskLevel.LOW

    def _calculate_symbol_confidence(self, symbols: List[SymbolConfidence]) -> float:
        """Calculate average symbol confidence."""
        if not symbols:
            return 0.0
            
        total_confidence = sum(symbol.confidence for symbol in symbols)
        return total_confidence / len(symbols)

    def _assess_contextual_consistency(self, latex: str) -> float:
        """Assess consistency of mathematical context."""
        if not latex:
            return 0.0
            
        consistency_score = 1.0
        
        # Check if mathematical terms are used consistently
        context = self._identify_mathematical_context(latex)
        
        if 'eigenvalues' in context:
            # Eigenvalue problems should have consistent terminology
            if 'matrix' not in latex.lower() and 'lambda' not in latex:
                consistency_score -= 0.2
                
        if 'matrices' in context:
            # Matrix operations should have proper structure
            if not self._has_proper_matrix_syntax(latex):
                consistency_score -= 0.3
                
        return max(0.0, consistency_score)

    def _calculate_weighted_confidence(self, raw_confidence: float, math_validity: float,
                                     symbol_confidence: float, contextual_consistency: float,
                                     issue_count: int) -> float:
        """Calculate weighted overall confidence score."""
        
        # Base weights for different factors
        weights = {
            'raw': 0.3,
            'mathematical': 0.25,
            'symbols': 0.25,
            'context': 0.2
        }
        
        # Calculate base weighted score
        weighted_score = (
            raw_confidence * weights['raw'] +
            math_validity * weights['mathematical'] +
            symbol_confidence * weights['symbols'] +
            contextual_consistency * weights['context']
        )
        
        # Apply issue penalty
        issue_penalty = min(0.4, issue_count * 0.1)
        final_score = max(0.0, weighted_score - issue_penalty)
        
        return min(1.0, final_score)

    def _generate_recommendations(self, issues: List[Issue], confidence: float) -> List[str]:
        """Generate actionable recommendations based on analysis."""
        recommendations = []
        
        if confidence < 0.5:
            recommendations.append("Consider manual verification due to low overall confidence")
            
        if any(issue.type == "character_artifact" for issue in issues):
            recommendations.append("Review and replace non-mathematical character artifacts")
            
        if any(issue.type == "terminology_error" for issue in issues):
            recommendations.append("Apply terminology corrections for mathematical terms")
            
        if any(issue.type == "latex_syntax" for issue in issues):
            recommendations.append("Validate and repair LaTeX syntax errors")
            
        if any(issue.type == "critical_symbol_low_confidence" for issue in issues):
            recommendations.append("Verify accuracy of critical mathematical symbols")
            
        if not recommendations:
            recommendations.append("Results appear reliable for direct use")
            
        return recommendations

    def _identify_mathematical_context(self, latex: str) -> List[str]:
        """Identify the type of mathematical content."""
        contexts = []
        
        for context_type, patterns in self.mathematical_patterns.items():
            for pattern in patterns:
                if re.search(pattern, latex, re.IGNORECASE):
                    contexts.append(context_type)
                    break
                    
        return contexts

    def _count_critical_symbols(self, latex: str) -> int:
        """Count critical mathematical symbols in the text."""
        count = 0
        for symbol in self.critical_symbols:
            count += latex.count(symbol)
        return count

    def _has_matrix_structure(self, latex: str) -> bool:
        """Check if the LaTeX contains matrix structures."""
        matrix_patterns = self.mathematical_patterns['matrices']
        return any(re.search(pattern, latex) for pattern in matrix_patterns)

    def _validate_matrix_structure(self, latex: str) -> float:
        """Validate the structure of matrix notation."""
        # Basic matrix structure validation
        begin_count = len(re.findall(r'\\begin\{[^}]*matrix\}', latex))
        end_count = len(re.findall(r'\\end\{[^}]*matrix\}', latex))
        
        if begin_count == 0 and end_count == 0:
            return 1.0  # No matrices to validate
            
        if begin_count != end_count:
            return 0.5  # Unmatched begin/end
            
        # Could add more sophisticated matrix validation here
        return 0.9

    def _has_proper_matrix_syntax(self, latex: str) -> bool:
        """Check if matrix syntax is properly formed."""
        if not self._has_matrix_structure(latex):
            return True  # No matrices to check
            
        # Basic check for proper matrix delimiters
        return '\\\\' in latex  # Matrices should have row separators

    def _is_in_mathematical_context(self, latex: str, position: int) -> bool:
        """Check if a position in the string is within mathematical context."""
        # Simple check - could be made more sophisticated
        before = latex[:position]
        after = latex[position:]
        
        # Check if we're inside a mathematical expression
        math_indicators = ['$', '\\', '=', '+', '-', '^', '_']
        nearby_range = 10
        
        start = max(0, position - nearby_range)
        end = min(len(latex), position + nearby_range)
        context = latex[start:end]
        
        return any(indicator in context for indicator in math_indicators)