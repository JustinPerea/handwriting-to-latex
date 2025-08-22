"""
LaTeX Post-Processor for Hybrid OCR System.

This module provides comprehensive LaTeX syntax correction and validation
to eliminate common compilation warnings and errors, specifically targeting
issues identified in Overleaf screenshots such as:
- Math mode wrapping for mathematical expressions
- Matrix environment corrections  
- Display vs inline math formatting
- LaTeX syntax validation
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum

from app.core.logging import get_logger

logger = get_logger(__name__)


class MathModeType(Enum):
    """Types of LaTeX math modes."""
    INLINE = "inline"          # $...$
    DISPLAY = "display"        # \[...\] or $$...$$
    ENVIRONMENT = "environment"  # \begin{equation}, etc.


class LaTeXIssueType(Enum):
    """Types of LaTeX syntax issues."""
    MISSING_MATH_MODE = "missing_math_mode"
    INCORRECT_MATH_MODE = "incorrect_math_mode"
    UNBALANCED_DELIMITERS = "unbalanced_delimiters"
    MATRIX_OUTSIDE_MATH = "matrix_outside_math"
    MALFORMED_COMMAND = "malformed_command"
    SPACING_ISSUE = "spacing_issue"
    ENVIRONMENT_MISMATCH = "environment_mismatch"


@dataclass
class LaTeXIssue:
    """Represents a LaTeX syntax issue and its fix."""
    issue_type: LaTeXIssueType
    position: Tuple[int, int]  # Start and end position
    description: str
    original_text: str
    suggested_fix: str
    severity: str  # "low", "medium", "high", "critical"
    auto_fixable: bool


@dataclass
class LaTeXValidationResult:
    """Result of LaTeX syntax validation."""
    is_valid: bool
    issues: List[LaTeXIssue]
    corrected_latex: str
    confidence_score: float
    compilation_warnings_fixed: int
    fixes_applied: List[str]


class LaTeXPostProcessor:
    """
    Advanced LaTeX post-processor that fixes common OCR-generated syntax issues
    to ensure clean compilation without warnings.
    """
    
    def __init__(self):
        """Initialize the LaTeX post-processor with patterns and rules."""
        
        # Mathematical content detection patterns
        self.math_indicators = {
            'symbols': r'[α-ωΑ-Ω∀∃∈∉∪∩⊂⊃≠≤≥±×÷∫∑∏√∂∇]',
            'functions': r'\\(?:sin|cos|tan|log|ln|exp|sqrt|frac|sum|int|prod|lim)',
            'operators': r'[+\-*/=<>≠≤≥±∓]',
            'delimiters': r'\\(?:left|right)\s*[()[\]{}|]',
            'matrices': r'\\begin\s*\{\s*(?:array|matrix|pmatrix|bmatrix|vmatrix|Vmatrix)',
            'equations': r'[a-zA-Z]\s*[=<>≠≤≥]\s*[a-zA-Z0-9]',
            'subscripts': r'[a-zA-Z0-9]_\{[^}]+\}',
            'superscripts': r'[a-zA-Z0-9]\^\{[^}]+\}',
            'fractions': r'\\frac\s*\{[^}]+\}\s*\{[^}]+\}',
            'vectors': r'\\(?:vec|hat|bar|tilde|dot|ddot)\s*\{[^}]+\}'
        }
        
        # Commands that require math mode
        self.math_only_commands = {
            'frac', 'sqrt', 'sum', 'int', 'prod', 'lim', 'hat', 'vec', 'bar', 'tilde',
            'dot', 'ddot', 'alpha', 'beta', 'gamma', 'delta', 'epsilon', 'lambda',
            'mu', 'nu', 'pi', 'sigma', 'tau', 'phi', 'chi', 'psi', 'omega',
            'partial', 'nabla', 'infty', 'pm', 'mp', 'times', 'div', 'cdot',
            'leq', 'geq', 'neq', 'subset', 'supset', 'subseteq', 'supseteq',
            'in', 'notin', 'cup', 'cap', 'setminus', 'emptyset', 'mathbb',
            'mathcal', 'mathfrak', 'left', 'right'
        }
        
        # Matrix environments and their preferred alternatives
        self.matrix_environments = {
            'array': 'bmatrix',      # array -> bmatrix (cleaner)
            'matrix': 'bmatrix',     # matrix -> bmatrix (with brackets)
            'pmatrix': 'pmatrix',    # keep pmatrix (parentheses)
            'bmatrix': 'bmatrix',    # keep bmatrix (square brackets)
            'vmatrix': 'vmatrix',    # keep vmatrix (determinant)
            'Vmatrix': 'Vmatrix'     # keep Vmatrix (double bars)
        }
        
        # Common OCR artifacts and their corrections
        self.ocr_artifacts = {
            r'\\1(?=\s|[a-zA-Z])': r'\\l',  # 1 -> l (common OCR error)
            r'\\O(?=\s|[a-zA-Z])': r'\\0',  # O -> 0 (zero)
            r'\\I(?=\s|[a-zA-Z])': r'\\1',  # I -> 1 (one)
            r'\\S(?=\s|[a-zA-Z])': r'\\5',  # S -> 5
            r'\\B(?=\s|[a-zA-Z])': r'\\8',  # B -> 8
            # Add more as needed based on common OCR errors
        }

    def process_latex(self, latex: str, context_hint: Optional[str] = None) -> LaTeXValidationResult:
        """
        Process LaTeX text to fix syntax issues and eliminate compilation warnings.
        
        Args:
            latex: Input LaTeX text
            context_hint: Optional hint about mathematical context
            
        Returns:
            LaTeXValidationResult with corrected LaTeX and validation info
        """
        logger.info("processing_latex", 
                   input_length=len(latex),
                   context_hint=context_hint)
        
        # Step 1: Detect issues
        issues = self._detect_latex_issues(latex)
        
        # Step 2: Apply fixes
        corrected_latex = latex
        fixes_applied = []
        
        # Fix OCR artifacts first
        corrected_latex, ocr_fixes = self._fix_ocr_artifacts(corrected_latex)
        fixes_applied.extend(ocr_fixes)
        
        # Fix math mode issues
        corrected_latex, math_fixes = self._fix_math_mode_issues(corrected_latex)
        fixes_applied.extend(math_fixes)
        
        # Fix matrix environments
        corrected_latex, matrix_fixes = self._fix_matrix_environments(corrected_latex)
        fixes_applied.extend(matrix_fixes)
        
        # Fix delimiter balancing
        corrected_latex, delimiter_fixes = self._fix_delimiter_balancing(corrected_latex)
        fixes_applied.extend(delimiter_fixes)
        
        # Fix spacing issues
        corrected_latex, spacing_fixes = self._fix_spacing_issues(corrected_latex)
        fixes_applied.extend(spacing_fixes)
        
        # Step 3: Re-validate after fixes
        remaining_issues = self._detect_latex_issues(corrected_latex)
        
        # Step 4: Calculate results
        is_valid = len(remaining_issues) == 0
        confidence_score = self._calculate_confidence_score(corrected_latex, issues, remaining_issues)
        warnings_fixed = len(issues) - len(remaining_issues)
        
        result = LaTeXValidationResult(
            is_valid=is_valid,
            issues=remaining_issues,
            corrected_latex=corrected_latex,
            confidence_score=confidence_score,
            compilation_warnings_fixed=warnings_fixed,
            fixes_applied=fixes_applied
        )
        
        logger.info("latex_processing_complete",
                   issues_found=len(issues),
                   issues_remaining=len(remaining_issues),
                   warnings_fixed=warnings_fixed,
                   confidence_score=confidence_score)
        
        return result

    def _detect_latex_issues(self, latex: str) -> List[LaTeXIssue]:
        """Detect various LaTeX syntax issues."""
        issues = []
        
        # Detect math content outside math mode
        issues.extend(self._detect_math_mode_issues(latex))
        
        # Detect matrix issues
        issues.extend(self._detect_matrix_issues(latex))
        
        # Detect delimiter issues
        issues.extend(self._detect_delimiter_issues(latex))
        
        # Detect spacing issues
        issues.extend(self._detect_spacing_issues(latex))
        
        return issues

    def _detect_math_mode_issues(self, latex: str) -> List[LaTeXIssue]:
        """Detect mathematical content not properly wrapped in math mode."""
        issues = []
        
        # Find all math environments first
        math_regions = self._find_math_regions(latex)
        
        # Check for math commands outside math mode
        for cmd in self.math_only_commands:
            pattern = r'\\' + cmd + r'(?:\s|[^a-zA-Z]|$)'
            for match in re.finditer(pattern, latex):
                start, end = match.span()
                
                # Check if this position is inside a math region
                in_math_mode = any(
                    region_start <= start < region_end 
                    for region_start, region_end, _ in math_regions
                )
                
                if not in_math_mode:
                    issues.append(LaTeXIssue(
                        issue_type=LaTeXIssueType.MISSING_MATH_MODE,
                        position=(start, end),
                        description=f"Command \\{cmd} requires math mode",
                        original_text=match.group(),
                        suggested_fix=f"${match.group()}$",
                        severity="high",
                        auto_fixable=True
                    ))
        
        # Check for mathematical symbols outside math mode
        for symbol_type, pattern in self.math_indicators.items():
            for match in re.finditer(pattern, latex):
                start, end = match.span()
                
                # Check if this position is inside a math region
                in_math_mode = any(
                    region_start <= start < region_end 
                    for region_start, region_end, _ in math_regions
                )
                
                if not in_math_mode:
                    issues.append(LaTeXIssue(
                        issue_type=LaTeXIssueType.MISSING_MATH_MODE,
                        position=(start, end),
                        description=f"Mathematical {symbol_type} outside math mode",
                        original_text=match.group(),
                        suggested_fix=f"${match.group()}$",
                        severity="medium",
                        auto_fixable=True
                    ))
        
        return issues

    def _detect_matrix_issues(self, latex: str) -> List[LaTeXIssue]:
        """Detect matrix environment issues."""
        issues = []
        
        # Find matrix environments
        matrix_pattern = r'\\begin\s*\{\s*(array|matrix|pmatrix|bmatrix|vmatrix|Vmatrix)\s*\}'
        
        for match in re.finditer(matrix_pattern, latex):
            start = match.start()
            matrix_type = match.group(1)
            
            # Check if matrix is in math mode
            math_regions = self._find_math_regions(latex)
            in_math_mode = any(
                region_start <= start < region_end 
                for region_start, region_end, _ in math_regions
            )
            
            if not in_math_mode:
                # Find the complete matrix environment
                full_match = self._find_complete_environment(latex, start, matrix_type)
                if full_match:
                    env_start, env_end = full_match
                    original_text = latex[env_start:env_end]
                    
                    issues.append(LaTeXIssue(
                        issue_type=LaTeXIssueType.MATRIX_OUTSIDE_MATH,
                        position=(env_start, env_end),
                        description=f"Matrix environment {matrix_type} not in math mode",
                        original_text=original_text,
                        suggested_fix=f"\\[{original_text}\\]",
                        severity="critical",
                        auto_fixable=True
                    ))
        
        return issues

    def _detect_delimiter_issues(self, latex: str) -> List[LaTeXIssue]:
        """Detect unbalanced delimiter issues."""
        issues = []
        
        # Check for \left without \right
        left_pattern = r'\\left\s*[()[\]{}|]'
        right_pattern = r'\\right\s*[()[\]{}|]'
        
        left_matches = list(re.finditer(left_pattern, latex))
        right_matches = list(re.finditer(right_pattern, latex))
        
        if len(left_matches) != len(right_matches):
            issues.append(LaTeXIssue(
                issue_type=LaTeXIssueType.UNBALANCED_DELIMITERS,
                position=(0, len(latex)),
                description=f"Unbalanced \\left (${len(left_matches)}) and \\right (${len(right_matches)}) commands",
                original_text="",
                suggested_fix="Balance \\left and \\right commands",
                severity="high",
                auto_fixable=True
            ))
        
        return issues

    def _detect_spacing_issues(self, latex: str) -> List[LaTeXIssue]:
        """Detect spacing issues around operators."""
        issues = []
        
        # Check for missing spaces around equals signs
        eq_pattern = r'[a-zA-Z0-9}]\s*=\s*[a-zA-Z0-9\\]'
        for match in re.finditer(eq_pattern, latex):
            if not re.match(r'[a-zA-Z0-9}]\s+=\s+[a-zA-Z0-9\\]', match.group()):
                start, end = match.span()
                issues.append(LaTeXIssue(
                    issue_type=LaTeXIssueType.SPACING_ISSUE,
                    position=(start, end),
                    description="Missing spaces around equals sign",
                    original_text=match.group(),
                    suggested_fix=re.sub(r'(\S)=(\S)', r'\1 = \2', match.group()),
                    severity="low",
                    auto_fixable=True
                ))
        
        return issues

    def _find_math_regions(self, latex: str) -> List[Tuple[int, int, str]]:
        """Find all math mode regions in the LaTeX text."""
        regions = []
        
        # Find \[ ... \] regions (display math)
        for match in re.finditer(r'\\\[(.*?)\\\]', latex, re.DOTALL):
            regions.append((match.start(), match.end(), 'display'))
        
        # Find $ ... $ regions (inline math)
        in_math = False
        math_start = 0
        i = 0
        while i < len(latex):
            if latex[i] == '$' and (i == 0 or latex[i-1] != '\\'):
                if not in_math:
                    math_start = i
                    in_math = True
                else:
                    regions.append((math_start, i + 1, 'inline'))
                    in_math = False
            i += 1
        
        # Find \( ... \) regions (inline math)
        for match in re.finditer(r'\\\((.*?)\\\)', latex, re.DOTALL):
            regions.append((match.start(), match.end(), 'inline'))
        
        # Find equation environments
        env_pattern = r'\\begin\s*\{\s*(equation|align|gather|multline)\*?\s*\}(.*?)\\end\s*\{\s*\1\*?\s*\}'
        for match in re.finditer(env_pattern, latex, re.DOTALL):
            regions.append((match.start(), match.end(), 'environment'))
        
        # Sort regions by start position
        regions.sort(key=lambda x: x[0])
        
        return regions

    def _find_complete_environment(self, latex: str, start_pos: int, env_name: str) -> Optional[Tuple[int, int]]:
        """Find the complete environment starting at the given position."""
        begin_pattern = r'\\begin\s*\{\s*' + re.escape(env_name) + r'\s*\}'
        end_pattern = r'\\end\s*\{\s*' + re.escape(env_name) + r'\s*\}'
        
        # Find the begin statement
        begin_match = re.search(begin_pattern, latex[start_pos:])
        if not begin_match:
            return None
        
        begin_pos = start_pos + begin_match.start()
        
        # Find the matching end statement
        depth = 1
        search_pos = start_pos + begin_match.end()
        
        while depth > 0 and search_pos < len(latex):
            begin_next = re.search(begin_pattern, latex[search_pos:])
            end_next = re.search(end_pattern, latex[search_pos:])
            
            if end_next and (not begin_next or end_next.start() < begin_next.start()):
                # Found an end before another begin
                depth -= 1
                if depth == 0:
                    end_pos = search_pos + end_next.end()
                    return (begin_pos, end_pos)
                search_pos += end_next.end()
            elif begin_next:
                # Found another begin
                depth += 1
                search_pos += begin_next.end()
            else:
                # No more matches
                break
        
        return None

    def _fix_ocr_artifacts(self, latex: str) -> Tuple[str, List[str]]:
        """Fix common OCR artifacts."""
        fixes_applied = []
        corrected = latex
        
        for pattern, replacement in self.ocr_artifacts.items():
            if re.search(pattern, corrected):
                corrected = re.sub(pattern, replacement, corrected)
                fixes_applied.append(f"Fixed OCR artifact: {pattern} -> {replacement}")
        
        return corrected, fixes_applied

    def _fix_math_mode_issues(self, latex: str) -> Tuple[str, List[str]]:
        """Fix math mode issues by wrapping mathematical content."""
        fixes_applied = []
        corrected = latex
        
        # 1. Convert inline math with complex expressions to display math first
        # Pattern: \( ... complex content ... \) should be \[ ... \]
        inline_matrix_pattern = r'\\\((.*?(?:matrix|array|hat|left|quad).*?)\\\)'
        matches = list(re.finditer(inline_matrix_pattern, corrected, re.DOTALL))
        
        for match in reversed(matches):  # Process in reverse to maintain positions
            expr = match.group(1).strip()
            start, end = match.span()
            replacement = f"\\[\n{expr}\n\\]"
            corrected = corrected[:start] + replacement + corrected[end:]
            fixes_applied.append("Converted inline math with matrix to display math")
        
        # 2. Fix commands that require math mode but are outside any math environment
        for cmd in self.math_only_commands:
            # Find all instances of this command
            pattern = r'\\' + cmd + r'(?:\s*\{[^}]*\})*(?:\s*\[[^\]]*\])*'
            matches = list(re.finditer(pattern, corrected))
            
            for match in reversed(matches):
                start, end = match.span()
                expr = match.group()
                
                # Check if already in math mode
                math_regions = self._find_math_regions(corrected)
                in_math = any(r_start <= start < r_end for r_start, r_end, _ in math_regions)
                
                if not in_math:
                    # Simple inline wrapping for isolated commands
                    replacement = f"${expr}$"
                    corrected = corrected[:start] + replacement + corrected[end:]
                    fixes_applied.append(f"Wrapped \\{cmd} command in math mode")
        
        return corrected, fixes_applied

    def _fix_matrix_environments(self, latex: str) -> Tuple[str, List[str]]:
        """Fix matrix environment issues."""
        fixes_applied = []
        corrected = latex
        
        # Replace array environments with bmatrix for cleaner output
        # Handle both \left( and \left\( patterns
        array_patterns = [
            r'\\left\(\\begin\{array\}\{([^}]+)\}(.*?)\\end\{array\}\\right\)',
            r'\\left\\?\(\\begin\{array\}\{([^}]+)\}(.*?)\\end\{array\}\\right\\?\)',
            r'\\begin\{array\}\{([^}]+)\}(.*?)\\end\{array\}'
        ]
        
        for pattern in array_patterns:
            matches = list(re.finditer(pattern, corrected, re.DOTALL))
            for match in reversed(matches):  # Process in reverse to maintain positions
                if len(match.groups()) >= 2:
                    column_spec = match.group(1)
                    content = match.group(2)
                else:
                    content = match.group(1) if match.groups() else ""
                
                start, end = match.span()
                
                # Convert to bmatrix (cleaner and doesn't need column specification)
                replacement = f"\\begin{{bmatrix}}{content}\\end{{bmatrix}}"
                corrected = corrected[:start] + replacement + corrected[end:]
                fixes_applied.append("Converted array environment to bmatrix")
        
        return corrected, fixes_applied

    def _fix_delimiter_balancing(self, latex: str) -> Tuple[str, List[str]]:
        """Fix unbalanced delimiters."""
        fixes_applied = []
        corrected = latex
        
        # Count \left and \right commands
        left_pattern = r'\\left\s*([()[\]{}|])'
        right_pattern = r'\\right\s*([()[\]{}|])'
        
        left_matches = list(re.finditer(left_pattern, corrected))
        right_matches = list(re.finditer(right_pattern, corrected))
        
        # Simple fix: if there are more \left than \right, add \right. at the end
        if len(left_matches) > len(right_matches):
            missing_rights = len(left_matches) - len(right_matches)
            corrected += "\\right." * missing_rights
            fixes_applied.append(f"Added {missing_rights} missing \\right commands")
        
        return corrected, fixes_applied

    def _fix_spacing_issues(self, latex: str) -> Tuple[str, List[str]]:
        """Fix spacing issues around operators."""
        fixes_applied = []
        corrected = latex
        
        # Add spaces around equals signs
        eq_fixed = re.sub(r'(\S)=(\S)', r'\1 = \2', corrected)
        if eq_fixed != corrected:
            corrected = eq_fixed
            fixes_applied.append("Added spaces around equals signs")
        
        # Add spaces around other operators
        for op in ['<', '>', '≤', '≥', '≠']:
            op_pattern = f'(\\S){re.escape(op)}(\\S)'
            op_replacement = f'\\1 {op} \\2'
            op_fixed = re.sub(op_pattern, op_replacement, corrected)
            if op_fixed != corrected:
                corrected = op_fixed
                fixes_applied.append(f"Added spaces around {op} operator")
        
        return corrected, fixes_applied

    def _calculate_confidence_score(self, 
                                  corrected_latex: str, 
                                  original_issues: List[LaTeXIssue], 
                                  remaining_issues: List[LaTeXIssue]) -> float:
        """Calculate confidence score for the corrected LaTeX."""
        
        # Start with base confidence
        base_confidence = 0.7
        
        # Penalty for remaining issues
        issue_penalty = len(remaining_issues) * 0.1
        
        # Bonus for fixes applied
        fixes_bonus = (len(original_issues) - len(remaining_issues)) * 0.05
        
        # Bonus for proper structure
        structure_bonus = 0.0
        if self._has_proper_math_mode_structure(corrected_latex):
            structure_bonus += 0.1
        
        if self._has_clean_matrix_structure(corrected_latex):
            structure_bonus += 0.1
        
        confidence = base_confidence + fixes_bonus + structure_bonus - issue_penalty
        return max(0.0, min(1.0, confidence))

    def _has_proper_math_mode_structure(self, latex: str) -> bool:
        """Check if LaTeX has proper math mode structure."""
        # Check that mathematical commands are in math mode
        math_regions = self._find_math_regions(latex)
        
        for cmd in ['frac', 'hat', 'sqrt']:
            pattern = r'\\' + cmd + r'\s*\{'
            for match in re.finditer(pattern, latex):
                start = match.start()
                in_math = any(r_start <= start < r_end for r_start, r_end, _ in math_regions)
                if not in_math:
                    return False
        
        return True

    def _has_clean_matrix_structure(self, latex: str) -> bool:
        """Check if matrices use clean structure."""
        # Prefer bmatrix over array
        if '\\begin{array}' in latex:
            return False
        
        # Check for matrix environments in math mode
        matrix_pattern = r'\\begin\{(?:bmatrix|pmatrix|vmatrix)\}'
        for match in re.finditer(matrix_pattern, latex):
            start = match.start()
            math_regions = self._find_math_regions(latex)
            in_math = any(r_start <= start < r_end for r_start, r_end, _ in math_regions)
            if not in_math:
                return False
        
        return True

    def validate_compilation_readiness(self, latex: str) -> Dict[str, bool]:
        """
        Validate that LaTeX is ready for compilation without warnings.
        
        Returns:
            Dictionary with validation checks and their status
        """
        checks = {
            'math_mode_complete': True,
            'delimiters_balanced': True,
            'matrices_in_math_mode': True,
            'no_malformed_commands': True,
            'proper_spacing': True
        }
        
        # Check math mode completeness
        issues = self._detect_math_mode_issues(latex)
        if any(issue.issue_type == LaTeXIssueType.MISSING_MATH_MODE for issue in issues):
            checks['math_mode_complete'] = False
        
        # Check delimiter balancing
        left_count = len(re.findall(r'\\left\s*[()[\]{}|]', latex))
        right_count = len(re.findall(r'\\right\s*[()[\]{}|]', latex))
        if left_count != right_count:
            checks['delimiters_balanced'] = False
        
        # Check matrices in math mode
        matrix_issues = self._detect_matrix_issues(latex)
        if any(issue.issue_type == LaTeXIssueType.MATRIX_OUTSIDE_MATH for issue in matrix_issues):
            checks['matrices_in_math_mode'] = False
        
        # Check for malformed commands (basic check)
        if re.search(r'\\[a-zA-Z]+\s+[^\\{}\[\]()$]', latex):
            checks['no_malformed_commands'] = False
        
        # Check spacing around operators
        if re.search(r'[a-zA-Z0-9}]=[a-zA-Z0-9\\]', latex):
            checks['proper_spacing'] = False
        
        return checks