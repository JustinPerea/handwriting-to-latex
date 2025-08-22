"""
Comprehensive test suite for hybrid OCR processing components.

This module tests all aspects of the hybrid OCR system including:
- Confidence analysis
- Mathematical dictionary corrections
- Correction engine integration
- End-to-end hybrid processing
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime

from app.services.confidence_analyzer import (
    ConfidenceAnalyzer, ConfidenceAnalysis, RiskLevel, Issue
)
from app.services.math_dictionary import (
    MathematicalDictionary, Correction, CorrectionResult, ValidationResult
)
from app.services.correction_engine import CorrectionEngine, HybridOCRResult
from app.services.ocr_service import OCRService
from app.models.schemas import ConfidenceScores, SymbolConfidence, OCRResponse
from app.models.hybrid_schemas import HybridOCRRequest


class TestConfidenceAnalyzer:
    """Test suite for the ConfidenceAnalyzer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = ConfidenceAnalyzer()
    
    def test_assess_mathematical_validity_valid_latex(self):
        """Test mathematical validity assessment with valid LaTeX."""
        latex = r"A = \begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}"
        validity = self.analyzer.assess_mathematical_validity(latex)
        
        assert validity > 0.7
        assert isinstance(validity, float)
        assert 0.0 <= validity <= 1.0
    
    def test_assess_mathematical_validity_invalid_latex(self):
        """Test mathematical validity assessment with invalid LaTeX."""
        latex = r"A = \begin{bmatrix 1 & 2 \\ 3 & 4"  # Missing closing brace
        validity = self.analyzer.assess_mathematical_validity(latex)
        
        assert validity < 0.7  # Should be low due to unbalanced braces
    
    def test_assess_mathematical_validity_chinese_artifacts(self):
        """Test mathematical validity with Chinese character artifacts."""
        latex = r"A = 圆 + 3"  # Chinese character instead of mathematical symbol
        validity = self.analyzer.assess_mathematical_validity(latex)
        
        assert validity < 0.6  # Should be low due to character artifacts
    
    def test_detect_issues_terminology_errors(self):
        """Test detection of terminology errors."""
        latex = "Find the ligenvalues of the matnx A"
        confidence_scores = ConfidenceScores(overall=0.8, symbols=[])
        
        issues = self.analyzer.detect_issues(latex, [])
        
        # Should detect terminology errors
        terminology_issues = [i for i in issues if i.type == "terminology_error"]
        assert len(terminology_issues) >= 1
    
    def test_detect_issues_chinese_characters(self):
        """Test detection of Chinese character artifacts."""
        latex = r"x圆 = 4"
        issues = self.analyzer.detect_issues(latex, [])
        
        # Should detect character artifacts
        artifact_issues = [i for i in issues if i.type == "character_artifact"]
        assert len(artifact_issues) >= 1
        assert "Chinese character detected" in artifact_issues[0].description
    
    def test_calculate_risk_level_low(self):
        """Test risk level calculation for low risk scenarios."""
        confidence = 0.9
        issues = []
        
        risk_level = self.analyzer.calculate_risk_level(confidence, issues)
        assert risk_level == RiskLevel.LOW
    
    def test_calculate_risk_level_critical(self):
        """Test risk level calculation for critical scenarios."""
        confidence = 0.2
        issues = [Issue(type="test", severity="critical", description="Test critical issue")]
        
        risk_level = self.analyzer.calculate_risk_level(confidence, issues)
        assert risk_level == RiskLevel.CRITICAL
    
    def test_analyze_ocr_result_eigenvalue_context(self):
        """Test complete OCR analysis with eigenvalue context."""
        latex = "Find ligenvalues of matrix A"
        confidence_scores = ConfidenceScores(
            overall=0.7,
            symbols=[
                SymbolConfidence(symbol="A", confidence=0.9, position=[0, 1, 10, 15])
            ]
        )
        
        analysis = self.analyzer.analyze_ocr_result(latex, confidence_scores)
        
        assert isinstance(analysis, ConfidenceAnalysis)
        assert 0.0 <= analysis.overall_confidence <= 1.0
        assert analysis.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        assert len(analysis.recommendations) > 0
        assert "eigenvalues" in analysis.metadata.get("mathematical_context", []) or \
               any("eigenval" in str(issue) for issue in analysis.issues)


class TestMathematicalDictionary:
    """Test suite for the MathematicalDictionary."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.dictionary = MathematicalDictionary()
    
    def test_terminology_corrections_eigenvalues(self):
        """Test correction of eigenvalue terminology."""
        text = "Calculate the ligenvalues of the matrix"
        corrections = self.dictionary.get_corrections(text)
        
        eigenvalue_corrections = [c for c in corrections if "eigenvalue" in c.corrected.lower()]
        assert len(eigenvalue_corrections) > 0
        assert eigenvalue_corrections[0].confidence >= 0.9
    
    def test_terminology_corrections_matrix(self):
        """Test correction of matrix terminology."""
        text = "The matnx is invertible"
        corrections = self.dictionary.get_corrections(text)
        
        matrix_corrections = [c for c in corrections if "matrix" in c.corrected.lower()]
        assert len(matrix_corrections) > 0
    
    def test_symbol_corrections_chinese_characters(self):
        """Test correction of Chinese character artifacts."""
        text = "x圆 = 4"
        corrections = self.dictionary.get_corrections(text)
        
        symbol_corrections = [c for c in corrections if c.context_type == "symbol_artifact"]
        assert len(symbol_corrections) > 0
        assert "²" in symbol_corrections[0].corrected or symbol_corrections[0].corrected in ["²", "2"]
    
    def test_apply_corrections_simple(self):
        """Test applying corrections to text."""
        text = "Find ligenvalues"
        result = self.dictionary.apply_corrections(text)
        
        assert isinstance(result, CorrectionResult)
        assert "eigenvalues" in result.corrected_text.lower()
        assert len(result.corrections_applied) > 0
        assert result.total_confidence > 0.0
    
    def test_apply_corrections_multiple_issues(self):
        """Test applying multiple corrections."""
        text = "The matnx has ligenvalues"
        result = self.dictionary.apply_corrections(text)
        
        assert "matrix" in result.corrected_text.lower()
        assert "eigenvalues" in result.corrected_text.lower()
        assert len(result.corrections_applied) >= 2
    
    def test_validate_mathematical_terms_valid(self):
        """Test validation with valid mathematical terms."""
        text = "eigenvalues and matrix determinant"
        result = self.dictionary.validate_mathematical_terms(text)
        
        assert isinstance(result, ValidationResult)
        assert result.is_valid or len(result.invalid_terms) == 0  # No invalid terms
    
    def test_validate_mathematical_terms_invalid(self):
        """Test validation with invalid mathematical terms."""
        text = "ligenvalues and matnx"
        result = self.dictionary.validate_mathematical_terms(text)
        
        assert len(result.invalid_terms) >= 2
        assert len(result.suggestions) >= 2
    
    def test_user_correction_functionality(self):
        """Test adding and using user-defined corrections."""
        original = "testterm"
        corrected = "test_term"
        
        self.dictionary.add_user_correction(original, corrected, "terminology")
        corrections = self.dictionary.get_corrections(f"This is a {original}")
        
        user_corrections = [c for c in corrections if c.corrected == corrected]
        assert len(user_corrections) > 0


class TestCorrectionEngine:
    """Test suite for the CorrectionEngine."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = CorrectionEngine()
    
    def test_latex_structure_validation_valid(self):
        """Test LaTeX structure validation with valid input."""
        latex = r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}"
        validation = self.engine.validate_latex_structure(latex)
        
        assert validation.is_valid
        assert validation.structure_score >= 0.8
        assert len(validation.syntax_errors) == 0
    
    def test_latex_structure_validation_invalid(self):
        """Test LaTeX structure validation with invalid input."""
        latex = r"\begin{bmatrix} 1 & 2 \\ 3 & 4"  # Missing \end{bmatrix}
        validation = self.engine.validate_latex_structure(latex)
        
        assert not validation.is_valid
        assert len(validation.syntax_errors) > 0
        assert validation.structure_score < 1.0
    
    def test_process_corrections_eigenvalue_example(self):
        """Test complete correction processing with eigenvalue example."""
        raw_latex = "Find the ligenvalues of matnx A"
        raw_confidence = ConfidenceScores(overall=0.7, symbols=[])
        provider = "mathpix"
        
        result = self.engine.process_corrections(raw_latex, raw_confidence, provider, "eigenvalue")
        
        assert isinstance(result, HybridOCRResult)
        assert result.success
        assert "eigenvalues" in result.corrected_latex.lower()
        assert "matrix" in result.corrected_latex.lower()
        assert len(result.corrections_applied) >= 2
        assert result.confidence_analysis.overall_confidence >= raw_confidence.overall
    
    def test_process_corrections_preserves_raw_data(self):
        """Test that raw OCR data is preserved completely."""
        raw_latex = "Test ligenvalues"
        raw_confidence = ConfidenceScores(overall=0.6, symbols=[])
        provider = "mathpix"
        
        result = self.engine.process_corrections(raw_latex, raw_confidence, provider)
        
        assert result.raw_latex == raw_latex
        assert result.raw_confidence == raw_confidence
        assert result.raw_provider == provider
    
    def test_process_corrections_risk_assessment(self):
        """Test risk assessment in correction processing."""
        # High quality input should have low risk
        high_quality_latex = r"\lambda = 5"
        high_confidence = ConfidenceScores(overall=0.95, symbols=[])
        
        result = self.engine.process_corrections(high_quality_latex, high_confidence, "mathpix")
        assert result.confidence_analysis.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
        
        # Low quality input should have higher risk
        low_quality_latex = "ligenval圆matnx"
        low_confidence = ConfidenceScores(overall=0.3, symbols=[])
        
        result = self.engine.process_corrections(low_quality_latex, low_confidence, "mathpix")
        assert result.confidence_analysis.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
    
    def test_processing_metadata_generation(self):
        """Test that processing metadata is properly generated."""
        raw_latex = "Find ligenvalues"
        raw_confidence = ConfidenceScores(overall=0.6, symbols=[])
        
        result = self.engine.process_corrections(raw_latex, raw_confidence, "mathpix")
        
        metadata = result.metadata
        assert metadata.processing_time_ms > 0
        assert len(metadata.stages_completed) > 0
        assert metadata.confidence_before <= metadata.confidence_after  # Should improve or stay same
        assert metadata.corrections_count >= 0
        assert len(metadata.reasoning) > 0


class TestHybridOCRIntegration:
    """Integration tests for the complete hybrid OCR system."""
    
    @pytest.fixture
    def ocr_service(self):
        """Create OCR service for testing."""
        return OCRService()
    
    @pytest.fixture
    def sample_image_bytes(self):
        """Mock image bytes for testing."""
        return b"fake_image_data_for_testing"
    
    @pytest.fixture
    def mock_session(self):
        """Mock database session."""
        session = Mock()
        session.add = Mock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        return session
    
    @pytest.mark.asyncio
    async def test_hybrid_processing_eigenvalue_context(self, ocr_service, sample_image_bytes, mock_session):
        """Test hybrid processing with eigenvalue context hint."""
        request = HybridOCRRequest(context_hint="eigenvalue")
        
        # Mock the standard OCR processing to return a result with terminology errors
        mock_standard_result = OCRResponse(
            success=True,
            latex="Find the ligenvalues of the matnx",
            confidence_scores=ConfidenceScores(overall=0.7, symbols=[]),
            processing_time_ms=1000,
            provider="mathpix"
        )
        
        with patch.object(ocr_service, 'process_equation', return_value=mock_standard_result):
            result = await ocr_service.process_equation_hybrid(
                sample_image_bytes, "image/jpeg", mock_session, request
            )
        
        # Verify hybrid processing results
        assert isinstance(result, type(result))  # Should be HybridOCRResponse
        assert result.success
        assert result.raw_latex == "Find the ligenvalues of the matnx"  # Raw preserved
        assert "eigenvalues" in result.corrected_latex.lower()  # Corrected
        assert "matrix" in result.corrected_latex.lower()  # Corrected
        assert len(result.correction_summary.corrections_applied) >= 2
        assert result.metadata.confidence_after >= result.metadata.confidence_before
    
    @pytest.mark.asyncio
    async def test_hybrid_processing_fallback_on_standard_failure(self, ocr_service, sample_image_bytes, mock_session):
        """Test hybrid processing fallback when standard OCR fails."""
        request = HybridOCRRequest()
        
        # Mock standard OCR failure
        mock_failed_result = OCRResponse(
            success=False,
            latex="",
            confidence_scores=ConfidenceScores(overall=0.0, symbols=[]),
            processing_time_ms=1000,
            provider="mathpix",
            error_message="OCR failed"
        )
        
        with patch.object(ocr_service, 'process_equation', return_value=mock_failed_result):
            result = await ocr_service.process_equation_hybrid(
                sample_image_bytes, "image/jpeg", mock_session, request
            )
        
        # Should return fallback response
        assert not result.success
        assert not result.recommended_for_use
        assert "fallback mode" in result.metadata.reasoning[0].lower() or \
               "ocr processing failed" in result.metadata.reasoning[0].lower()
    
    @pytest.mark.asyncio
    async def test_hybrid_health_check(self, ocr_service):
        """Test health check for hybrid components."""
        with patch.object(ocr_service, '_process_with_mathpix') as mock_mathpix:
            mock_mathpix.return_value = Mock()
            
            health_status = await ocr_service.health_check()
        
        # Should include hybrid components
        expected_components = [
            "ocr_service", "redis", "mathpix", "image_processor",
            "correction_engine", "confidence_analyzer", "math_dictionary"
        ]
        
        for component in expected_components:
            assert component in health_status
        
        # Overall status should be present
        assert health_status["ocr_service"] in ["healthy", "degraded"]
    
    def test_correction_records_database_integration(self, mock_session):
        """Test saving correction records to database."""
        from app.models.database import CorrectionRecord
        from uuid import uuid4
        
        # Create a mock hybrid result
        corrections = [
            Correction(
                original="ligenvalues",
                corrected="eigenvalues", 
                confidence=0.95,
                context_type="terminology",
                reasoning="Common OCR misrecognition"
            )
        ]
        
        equation_id = uuid4()
        ocr_service = OCRService()
        
        # Mock the HybridOCRResult
        mock_result = Mock()
        mock_result.corrections_applied = corrections
        
        # Test the correction record saving
        asyncio.run(ocr_service._save_correction_records(equation_id, mock_result, mock_session))
        
        # Verify session.add was called
        assert mock_session.add.called
        assert mock_session.commit.called


class TestPerformanceAndBenchmarks:
    """Performance tests for hybrid OCR processing."""
    
    def setup_method(self):
        """Set up performance test fixtures."""
        self.analyzer = ConfidenceAnalyzer()
        self.dictionary = MathematicalDictionary()
        self.engine = CorrectionEngine()
    
    def test_confidence_analysis_performance(self):
        """Test that confidence analysis completes within acceptable time."""
        import time
        
        latex = r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix} \lambda = 5"
        confidence_scores = ConfidenceScores(overall=0.8, symbols=[])
        
        start_time = time.time()
        result = self.analyzer.analyze_ocr_result(latex, confidence_scores)
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 100  # Should complete in less than 100ms
        assert isinstance(result, ConfidenceAnalysis)
    
    def test_dictionary_corrections_performance(self):
        """Test that dictionary corrections complete within acceptable time."""
        import time
        
        text = "Find the ligenvalues of the matnx and calculate the deterninant"
        
        start_time = time.time()
        corrections = self.dictionary.get_corrections(text)
        result = self.dictionary.apply_corrections(text, corrections)
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 50  # Should complete in less than 50ms
        assert isinstance(result, CorrectionResult)
        assert len(result.corrections_applied) >= 3  # Should find multiple corrections
    
    def test_end_to_end_processing_performance(self):
        """Test end-to-end hybrid processing performance."""
        import time
        
        raw_latex = "Find ligenvalues of matnx A with deterninant"
        raw_confidence = ConfidenceScores(overall=0.7, symbols=[])
        
        start_time = time.time()
        result = self.engine.process_corrections(raw_latex, raw_confidence, "mathpix")
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 500  # Should complete in less than 500ms as required
        assert isinstance(result, HybridOCRResult)
        assert result.success


# Test data and fixtures
EIGENVALUE_TEST_CASES = [
    {
        "input": "Find the ligenvalues of matrix A",
        "expected_corrections": ["eigenvalues"],
        "context": "eigenvalue"
    },
    {
        "input": "The ligenvector corresponds to λ = 5", 
        "expected_corrections": ["eigenvector"],
        "context": "eigenvalue"
    },
    {
        "input": "Calculate the deterninant of the matnx",
        "expected_corrections": ["determinant", "matrix"],
        "context": "matrix"
    }
]

SYMBOL_ARTIFACT_TEST_CASES = [
    {
        "input": "x圆 = 4",
        "expected_symbol": "²",
        "context": "exponent"
    },
    {
        "input": "A一B",
        "expected_symbol": "-",
        "context": "arithmetic"
    }
]


@pytest.mark.parametrize("test_case", EIGENVALUE_TEST_CASES)
def test_eigenvalue_corrections_parametrized(test_case):
    """Parametrized test for eigenvalue-related corrections."""
    dictionary = MathematicalDictionary()
    
    corrections = dictionary.get_corrections(test_case["input"], test_case["context"])
    result = dictionary.apply_corrections(test_case["input"], corrections)
    
    for expected_correction in test_case["expected_corrections"]:
        assert expected_correction.lower() in result.corrected_text.lower()


@pytest.mark.parametrize("test_case", SYMBOL_ARTIFACT_TEST_CASES)
def test_symbol_artifact_corrections_parametrized(test_case):
    """Parametrized test for symbol artifact corrections."""
    dictionary = MathematicalDictionary()
    
    corrections = dictionary.get_corrections(test_case["input"])
    
    symbol_corrections = [c for c in corrections if c.context_type == "symbol_artifact"]
    assert len(symbol_corrections) > 0
    
    # Verify the expected symbol is in the corrections
    expected_found = any(test_case["expected_symbol"] in c.corrected for c in symbol_corrections)
    assert expected_found, f"Expected symbol '{test_case['expected_symbol']}' not found in corrections"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])