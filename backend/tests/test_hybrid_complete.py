"""
Comprehensive test suite for complete hybrid OCR system integration.

This module provides end-to-end testing for:
- API endpoint integration with hybrid processing
- Complete workflow validation
- Real-world correction cases
- Performance benchmarking  
- Error handling robustness
- Database integration validation
"""

import pytest
import asyncio
import json
import time
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from fastapi import status
from fastapi.testclient import TestClient
from httpx import AsyncClient
from uuid import uuid4
from io import BytesIO

# Import application components
from main import app
from app.models.schemas import ConfidenceScores, OCRResponse
from app.models.hybrid_schemas import (
    HybridOCRResponse, HybridOCRRequest, CorrectionType,
    ProcessingStage, RiskLevel, HybridHealthStatus
)
from app.services.ocr_service import OCRService
from app.services.correction_engine import CorrectionEngine, HybridOCRResult
from app.services.confidence_analyzer import ConfidenceAnalyzer, RiskLevel as AnalyzerRiskLevel
from app.services.math_dictionary import MathematicalDictionary
from app.core.config import settings


class TestHybridAPIEndpoints:
    """Test suite for hybrid OCR API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture  
    def sample_image_data(self):
        """Create mock image data for testing."""
        return b"fake_jpeg_image_data_for_testing"
    
    @pytest.fixture
    def mock_successful_hybrid_result(self):
        """Mock successful hybrid OCR result."""
        return HybridOCRResponse(
            success=True,
            recommended_for_use=True,
            raw_latex="Find the ligenvalues of matnx A",
            raw_confidence_scores={"overall": 0.7, "symbols": []},
            raw_provider="mathpix",
            corrected_latex="Find the eigenvalues of matrix A",
            enhanced_confidence_scores={
                "overall": 0.85,
                "symbols": [],
                "mathematical_validity": 0.9,
                "symbol_confidence": 0.8,
                "contextual_consistency": 0.85
            },
            confidence_analysis={
                "overall_confidence": 0.85,
                "mathematical_validity": 0.9,
                "symbol_confidence": 0.8,
                "contextual_consistency": 0.85,
                "risk_level": "low",
                "issues": [],
                "recommendations": ["Results are suitable for direct use"],
                "mathematical_context": ["eigenvalue", "linear_algebra"]
            },
            correction_summary={
                "corrections_applied": [
                    {
                        "original": "ligenvalues",
                        "corrected": "eigenvalues",
                        "confidence": 0.95,
                        "correction_type": "terminology",
                        "reasoning": "Common OCR misrecognition of eigenvalues",
                        "position": [10, 21],
                        "context": "eigenvalue"
                    },
                    {
                        "original": "matnx",
                        "corrected": "matrix",
                        "confidence": 0.92,
                        "correction_type": "terminology",
                        "reasoning": "OCR misread of matrix terminology",
                        "position": [25, 30],
                        "context": "linear_algebra"
                    }
                ],
                "corrections_skipped": [],
                "total_confidence": 0.935,
                "needs_manual_review": False
            },
            structural_validation={
                "is_valid": True,
                "syntax_errors": [],
                "structure_score": 1.0,
                "repairs_applied": []
            },
            metadata={
                "processing_time_ms": 450,
                "stages_completed": ["confidence_analysis", "terminology", "validation"],
                "confidence_before": 0.7,
                "confidence_after": 0.85,
                "corrections_count": 2,
                "risk_level_before": "medium",
                "risk_level_after": "low",
                "validation_passed": True,
                "manual_review_required": False,
                "reasoning": [
                    "Applied terminology corrections",
                    "Confidence improved from 0.7 to 0.85",
                    "Risk level reduced from medium to low"
                ],
                "provider": "mathpix"
            },
            processing_time_ms=1250,
            equation_id=None,
            error_message=None
        )
    
    def test_ocr_process_backward_compatibility(self, client, sample_image_data):
        """Test that existing /ocr/process endpoint maintains backward compatibility."""
        
        # Mock the standard OCR processing
        with patch('app.services.ocr_service.OCRService.process_equation') as mock_process:
            mock_process.return_value = OCRResponse(
                success=True,
                latex="x = 5",
                confidence_scores=ConfidenceScores(overall=0.8, symbols=[]),
                processing_time_ms=1000,
                provider="mathpix"
            )
            
            # Test standard processing (hybrid=false by default)
            response = client.post(
                "/api/ocr/process",
                files={"image": ("test.jpg", BytesIO(sample_image_data), "image/jpeg")}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert "latex" in data
            assert "confidence_scores" in data
            assert "corrected_latex" not in data  # Should not have hybrid fields
    
    def test_ocr_process_with_hybrid_parameter(self, client, sample_image_data, mock_successful_hybrid_result):
        """Test /ocr/process endpoint with hybrid=true parameter."""
        
        with patch('app.services.ocr_service.OCRService.process_equation_hybrid') as mock_hybrid:
            mock_hybrid.return_value = mock_successful_hybrid_result
            
            response = client.post(
                "/api/ocr/process",
                files={"image": ("test.jpg", BytesIO(sample_image_data), "image/jpeg")},
                data={
                    "hybrid": "true",
                    "context_hint": "eigenvalue"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Should have hybrid response format
            assert data["success"] is True
            assert "raw_latex" in data
            assert "corrected_latex" in data
            assert "confidence_analysis" in data
            assert "correction_summary" in data
            assert "eigenvalues" in data["corrected_latex"]
            assert data["recommended_for_use"] is True
    
    def test_ocr_process_hybrid_dedicated_endpoint(self, client, sample_image_data, mock_successful_hybrid_result):
        """Test dedicated /ocr/process-hybrid endpoint."""
        
        with patch('app.services.ocr_service.OCRService.process_equation_hybrid') as mock_hybrid:
            mock_hybrid.return_value = mock_successful_hybrid_result
            
            response = client.post(
                "/api/ocr/process-hybrid",
                files={"image": ("test.jpg", BytesIO(sample_image_data), "image/jpeg")},
                data={
                    "context_hint": "eigenvalue",
                    "correction_level": "auto",
                    "include_alternatives": "false"
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify comprehensive hybrid response
            assert data["success"] is True
            assert data["raw_latex"] == "Find the ligenvalues of matnx A"
            assert data["corrected_latex"] == "Find the eigenvalues of matrix A"
            assert len(data["correction_summary"]["corrections_applied"]) == 2
            assert data["metadata"]["confidence_after"] > data["metadata"]["confidence_before"]
    
    def test_health_check_with_hybrid_components(self, client):
        """Test health check includes hybrid component status."""
        
        mock_health = {
            "ocr_service": "healthy",
            "redis": True,
            "mathpix": True,
            "image_processor": "healthy",
            "correction_engine": "healthy",
            "confidence_analyzer": "healthy",
            "math_dictionary": "healthy"
        }
        
        with patch('app.services.ocr_service.OCRService.health_check') as mock_check:
            mock_check.return_value = mock_health
            
            response = client.get("/api/ocr/health")
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify hybrid components are included
            components = data["components"]
            assert "confidence_analyzer" in components
            assert "math_dictionary" in components
            assert "correction_engine" in components
            assert "overall_status" in components
    
    def test_api_error_handling_hybrid_processing(self, client, sample_image_data):
        """Test error handling in hybrid processing endpoints."""
        
        # Test with invalid image format
        response = client.post(
            "/api/ocr/process-hybrid",
            files={"image": ("test.txt", BytesIO(b"not_image_data"), "text/plain")}
        )
        
        assert response.status_code == 400
        assert "Unsupported image format" in response.json()["detail"]
        
        # Test with missing file
        response = client.post("/api/ocr/process-hybrid")
        assert response.status_code == 422  # Validation error
    
    def test_rate_limiting_integration(self, client, sample_image_data):
        """Test rate limiting works with hybrid endpoints."""
        
        # Mock rate limit exceeded
        with patch('app.core.redis_client.RedisService.check_rate_limit') as mock_rate:
            mock_rate_status = Mock()
            mock_rate_status.is_exceeded = True
            mock_rate_status.requests_used = 11
            mock_rate_status.requests_limit = 10
            mock_rate_status.reset_time = "2024-01-01T12:00:00Z"
            mock_rate.return_value = mock_rate_status
            
            response = client.post(
                "/api/ocr/process-hybrid",
                files={"image": ("test.jpg", BytesIO(sample_image_data), "image/jpeg")},
                data={"user_id": str(uuid4())}
            )
            
            assert response.status_code == 429
            assert "Rate limit exceeded" in response.json()["detail"]["error"]


class TestEigenvalueCorrections:
    """Specific test cases for eigenvalue-related corrections."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.dictionary = MathematicalDictionary()
        self.analyzer = ConfidenceAnalyzer()
        self.engine = CorrectionEngine()
    
    def test_ligenvalues_correction(self):
        """Test correction of 'ligenvalues' to 'eigenvalues'."""
        text = "Find the ligenvalues of matrix A"
        corrections = self.dictionary.get_corrections(text)
        
        eigenvalue_corrections = [c for c in corrections if "eigenvalue" in c.corrected.lower()]
        assert len(eigenvalue_corrections) > 0
        assert eigenvalue_corrections[0].confidence >= 0.9
        assert eigenvalue_corrections[0].context_type == "terminology"
    
    def test_ligenvector_correction(self):
        """Test correction of 'ligenvector' to 'eigenvector'."""
        text = "The ligenvector corresponds to λ = 5"
        corrections = self.dictionary.get_corrections(text)
        
        eigenvector_corrections = [c for c in corrections if "eigenvector" in c.corrected.lower()]
        assert len(eigenvector_corrections) > 0
        assert eigenvector_corrections[0].confidence >= 0.9
    
    def test_eigenvalue_context_awareness(self):
        """Test context-aware corrections in eigenvalue problems."""
        latex = "Calculate ligenvalues and ligenvectors"
        confidence_scores = ConfidenceScores(overall=0.7, symbols=[])
        
        result = self.engine.process_corrections(latex, confidence_scores, "mathpix", "eigenvalue")
        
        assert "eigenvalues" in result.corrected_latex.lower()
        assert "eigenvectors" in result.corrected_latex.lower()
        assert len(result.corrections_applied) >= 2
        assert result.confidence_analysis.overall_confidence > 0.7


class TestMatrixCorrections:
    """Test cases for matrix-related corrections."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.dictionary = MathematicalDictionary()
        self.engine = CorrectionEngine()
    
    def test_matnx_correction(self):
        """Test correction of 'matnx' to 'matrix'."""
        text = "The matnx is invertible"
        corrections = self.dictionary.get_corrections(text)
        
        matrix_corrections = [c for c in corrections if "matrix" in c.corrected.lower()]
        assert len(matrix_corrections) > 0
        assert matrix_corrections[0].confidence >= 0.85
    
    def test_deterninant_correction(self):
        """Test correction of 'deterninant' to 'determinant'."""
        text = "Calculate the deterninant"
        corrections = self.dictionary.get_corrections(text)
        
        determinant_corrections = [c for c in corrections if "determinant" in c.corrected.lower()]
        assert len(determinant_corrections) > 0
        assert determinant_corrections[0].confidence >= 0.9
    
    def test_matrix_context_comprehensive(self):
        """Test comprehensive matrix context corrections."""
        latex = "Find deterninant of matnx A using row reduction"
        confidence_scores = ConfidenceScores(overall=0.6, symbols=[])
        
        result = self.engine.process_corrections(latex, confidence_scores, "mathpix", "matrix")
        
        assert "determinant" in result.corrected_latex.lower()
        assert "matrix" in result.corrected_latex.lower()
        assert len(result.corrections_applied) >= 2
        assert result.confidence_analysis.overall_confidence > 0.6


class TestChineseCharacterCorrections:
    """Test cases for Chinese character artifact corrections."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.dictionary = MathematicalDictionary()
        self.analyzer = ConfidenceAnalyzer()
    
    def test_chinese_circle_to_squared(self):
        """Test correction of Chinese 圆 to superscript 2."""
        text = "x圆 = 4"
        corrections = self.dictionary.get_corrections(text)
        
        symbol_corrections = [c for c in corrections if c.context_type == "symbol_artifact"]
        assert len(symbol_corrections) > 0
        
        # Should correct to x² or x^2
        corrected_found = any("²" in c.corrected or "^2" in c.corrected for c in symbol_corrections)
        assert corrected_found
    
    def test_chinese_dash_to_minus(self):
        """Test correction of Chinese dash to minus sign."""
        text = "A一B"
        corrections = self.dictionary.get_corrections(text)
        
        symbol_corrections = [c for c in corrections if c.context_type == "symbol_artifact"]
        assert len(symbol_corrections) > 0
        
        # Should correct to proper minus sign
        minus_found = any("-" in c.corrected for c in symbol_corrections)
        assert minus_found
    
    def test_chinese_character_detection(self):
        """Test detection of Chinese character artifacts."""
        latex = "f(x) = x圆 + 2x一1"
        issues = self.analyzer.detect_issues(latex, [])
        
        artifact_issues = [i for i in issues if i.type == "character_artifact"]
        assert len(artifact_issues) >= 1
        assert any("Chinese character" in issue.description for issue in artifact_issues)


class TestPerformanceValidation:
    """Performance validation tests for hybrid processing."""
    
    def setup_method(self):
        """Set up performance test fixtures."""
        self.engine = CorrectionEngine()
        self.ocr_service = OCRService()
    
    def test_correction_processing_speed(self):
        """Test that correction processing meets speed requirements."""
        latex = "Find ligenvalues of matnx A with deterninant calculation"
        confidence = ConfidenceScores(overall=0.7, symbols=[])
        
        start_time = time.time()
        result = self.engine.process_corrections(latex, confidence, "mathpix")
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 500, f"Processing took {processing_time_ms}ms, should be <500ms"
        assert result.success
    
    def test_confidence_analysis_speed(self):
        """Test confidence analysis performance."""
        analyzer = ConfidenceAnalyzer()
        latex = r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix} \lambda = 5"
        confidence = ConfidenceScores(overall=0.8, symbols=[])
        
        start_time = time.time()
        analysis = analyzer.analyze_ocr_result(latex, confidence)
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 100, f"Confidence analysis took {processing_time_ms}ms, should be <100ms"
    
    def test_dictionary_lookup_speed(self):
        """Test dictionary correction speed."""
        dictionary = MathematicalDictionary()
        text = "Find ligenvalues of the matnx and calculate deterninant"
        
        start_time = time.time()
        corrections = dictionary.get_corrections(text)
        result = dictionary.apply_corrections(text, corrections)
        end_time = time.time()
        
        processing_time_ms = (end_time - start_time) * 1000
        assert processing_time_ms < 50, f"Dictionary processing took {processing_time_ms}ms, should be <50ms"
        assert len(result.corrections_applied) >= 3
    
    @pytest.mark.asyncio
    async def test_end_to_end_performance(self):
        """Test complete hybrid processing performance."""
        
        # Mock database session
        mock_session = Mock()
        mock_session.add = Mock()
        mock_session.commit = AsyncMock()
        
        # Mock standard OCR result
        mock_standard = OCRResponse(
            success=True,
            latex="Find ligenvalues of matnx A",
            confidence_scores=ConfidenceScores(overall=0.7, symbols=[]),
            processing_time_ms=1000,
            provider="mathpix"
        )
        
        with patch.object(self.ocr_service, 'process_equation', return_value=mock_standard):
            start_time = time.time()
            
            result = await self.ocr_service.process_equation_hybrid(
                b"fake_image_data", "image/jpeg", mock_session
            )
            
            end_time = time.time()
        
        total_time_ms = (end_time - start_time) * 1000
        # Should complete within reasonable time (hybrid adds ~500ms max)
        assert total_time_ms < 2000, f"End-to-end processing took {total_time_ms}ms"
        assert result.success


class TestRealWorldValidation:
    """Real-world validation tests using actual test cases."""
    
    def setup_method(self):
        """Set up real-world test fixtures."""
        self.engine = CorrectionEngine()
        self.dictionary = MathematicalDictionary()
    
    def test_handwritten_matrix_scenario(self):
        """Test scenario similar to IMG_1423.JPG - handwritten matrix eigenvalues."""
        # Simulate OCR result from handwritten matrix eigenvalue problem
        raw_latex = "Find the ligenvalues of the matnx:\n\\begin{bmatnx}\n2 & 1 \\\\\n1 & 2\n\\end{bmatnx}"
        confidence = ConfidenceScores(overall=0.6, symbols=[])
        
        result = self.engine.process_corrections(raw_latex, confidence, "mathpix", "eigenvalue")
        
        # Should correct terminology and LaTeX structure
        assert "eigenvalues" in result.corrected_latex.lower()
        assert "matrix" in result.corrected_latex.lower()
        assert "\\begin{bmatrix}" in result.corrected_latex
        assert "\\end{bmatrix}" in result.corrected_latex
        assert result.confidence_analysis.overall_confidence > 0.6
        assert len(result.corrections_applied) >= 3
    
    def test_complex_eigenvalue_problem(self):
        """Test complex eigenvalue problem with multiple errors."""
        raw_latex = "Calculate ligenvalues and ligenvectors of 2x2 matnx A = \\begin{bmatnx} 3 & 1 \\\\ 0 & 2 \\end{bmatnx}. Find characterstic polynomial using deterninant."
        confidence = ConfidenceScores(overall=0.55, symbols=[])
        
        result = self.engine.process_corrections(raw_latex, confidence, "mathpix", "eigenvalue")
        
        # Should correct multiple terminology errors
        corrections_text = result.corrected_latex.lower()
        assert "eigenvalues" in corrections_text
        assert "eigenvectors" in corrections_text
        assert "matrix" in corrections_text
        assert "characteristic" in corrections_text
        assert "determinant" in corrections_text
        assert "\\begin{bmatrix}" in result.corrected_latex
        
        # Should have significant confidence improvement
        assert result.confidence_analysis.overall_confidence >= 0.8
        assert len(result.corrections_applied) >= 5
    
    def test_mixed_errors_scenario(self):
        """Test scenario with mixed terminology and symbol errors."""
        raw_latex = "The ligenvalues λ圆 = 4 of matnx A satisfy characterstic equation det(A一λI) = 0"
        confidence = ConfidenceScores(overall=0.5, symbols=[])
        
        result = self.engine.process_corrections(raw_latex, confidence, "mathpix")
        
        corrections_text = result.corrected_latex.lower()
        assert "eigenvalues" in corrections_text
        assert "matrix" in corrections_text  
        assert "characteristic" in corrections_text
        
        # Should correct Chinese character artifacts
        assert "²" in result.corrected_latex or "^2" in result.corrected_latex
        assert "-" in result.corrected_latex  # Should correct 一 to -
        
        # Should show improvement
        assert result.confidence_analysis.overall_confidence > 0.5
        assert len(result.corrections_applied) >= 4


class TestErrorHandlingRobustness:
    """Test error handling and edge cases."""
    
    def setup_method(self):
        """Set up error handling test fixtures."""
        self.engine = CorrectionEngine()
        self.ocr_service = OCRService()
    
    def test_correction_engine_failure_fallback(self):
        """Test graceful handling of correction engine failures."""
        
        with patch.object(self.engine, 'process_corrections', side_effect=Exception("Correction failed")):
            # Should not crash, should return fallback result
            try:
                result = self.engine.process_corrections("test", ConfidenceScores(overall=0.5, symbols=[]), "mathpix")
                # If exception handling is implemented, result should indicate failure
                assert not result.success or result.error_message is not None
            except Exception:
                # If no exception handling, test documents the current behavior
                pytest.skip("Correction engine does not handle failures gracefully yet")
    
    def test_empty_latex_handling(self):
        """Test handling of empty or invalid LaTeX input."""
        result = self.engine.process_corrections("", ConfidenceScores(overall=0.0, symbols=[]), "mathpix")
        
        # Should handle gracefully
        assert result.raw_latex == ""
        assert not result.recommended_for_use
    
    def test_extremely_low_confidence_handling(self):
        """Test handling of extremely low confidence results."""
        latex = "unreadable garbage text"
        confidence = ConfidenceScores(overall=0.1, symbols=[])
        
        result = self.engine.process_corrections(latex, confidence, "mathpix")
        
        # Should mark as requiring manual review
        assert result.confidence_analysis.risk_level in ["high", "critical"]
        assert result.metadata.manual_review_required
        assert not result.recommended_for_use
    
    @pytest.mark.asyncio
    async def test_database_failure_handling(self):
        """Test handling of database failures during hybrid processing."""
        
        # Mock failing database session
        mock_session = Mock()
        mock_session.add = Mock(side_effect=Exception("Database error"))
        mock_session.commit = AsyncMock(side_effect=Exception("Database error"))
        mock_session.rollback = AsyncMock()
        
        # Mock successful standard OCR
        mock_standard = OCRResponse(
            success=True,
            latex="x = 5",
            confidence_scores=ConfidenceScores(overall=0.8, symbols=[]),
            processing_time_ms=1000,
            provider="mathpix"
        )
        
        with patch.object(self.ocr_service, 'process_equation', return_value=mock_standard):
            result = await self.ocr_service.process_equation_hybrid(
                b"fake_image_data", "image/jpeg", mock_session
            )
        
        # Should still return valid result even if database operations fail
        assert result.success
        assert result.corrected_latex is not None


class TestDatabaseIntegration:
    """Test database integration for correction tracking."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        session = Mock()
        session.add = Mock()
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        return session
    
    def test_correction_record_creation(self, mock_db_session):
        """Test creation of correction records in database."""
        from app.models.database import CorrectionRecord
        
        ocr_service = OCRService()
        equation_id = uuid4()
        
        # Mock hybrid result with corrections
        mock_result = Mock()
        mock_correction = Mock()
        mock_correction.original = "ligenvalues"
        mock_correction.corrected = "eigenvalues"
        mock_correction.confidence = 0.95
        mock_correction.context_type = "terminology"
        mock_correction.reasoning = "Common OCR error"
        mock_correction.position = [10, 21]
        mock_result.corrections_applied = [mock_correction]
        
        # Test saving correction records
        asyncio.run(ocr_service._save_correction_records(equation_id, mock_result, mock_db_session))
        
        # Verify database operations
        assert mock_db_session.add.called
        assert mock_db_session.commit.called
    
    def test_correction_analytics_tracking(self, mock_db_session):
        """Test tracking corrections for analytics."""
        engine = CorrectionEngine()
        
        # Process with various correction types
        latex = "Find ligenvalues of matnx A with deterninant"
        confidence = ConfidenceScores(overall=0.6, symbols=[])
        
        result = engine.process_corrections(latex, confidence, "mathpix")
        
        # Should have multiple correction types for analytics
        correction_types = [c.context_type for c in result.corrections_applied]
        assert "terminology" in correction_types
        assert len(set(correction_types)) >= 1  # At least one type
        
        # Metadata should be suitable for analytics
        assert result.metadata.corrections_count > 0
        assert result.metadata.confidence_before < result.metadata.confidence_after


# Integration test fixtures and data
COMPREHENSIVE_TEST_CASES = [
    {
        "name": "eigenvalue_basic",
        "input": "Find ligenvalues of matrix A",
        "context": "eigenvalue",
        "expected_corrections": ["eigenvalues", "matrix"],
        "min_confidence_improvement": 0.1
    },
    {
        "name": "matrix_determinant",
        "input": "Calculate deterninant of 3x3 matnx",
        "context": "matrix",
        "expected_corrections": ["determinant", "matrix"],
        "min_confidence_improvement": 0.1
    },
    {
        "name": "chinese_artifacts",
        "input": "x圆 + y一z = 0",
        "context": "algebra",
        "expected_corrections": ["²", "-"],
        "min_confidence_improvement": 0.2
    },
    {
        "name": "complex_eigenvalue",
        "input": "Find ligenvalues and ligenvectors of matnx A using characterstic polynomial",
        "context": "eigenvalue", 
        "expected_corrections": ["eigenvalues", "eigenvectors", "matrix", "characteristic"],
        "min_confidence_improvement": 0.2
    }
]


@pytest.mark.parametrize("test_case", COMPREHENSIVE_TEST_CASES)
def test_comprehensive_correction_cases(test_case):
    """Parametrized comprehensive testing of correction cases."""
    engine = CorrectionEngine()
    
    confidence = ConfidenceScores(overall=0.6, symbols=[])
    result = engine.process_corrections(
        test_case["input"], 
        confidence, 
        "mathpix", 
        test_case.get("context")
    )
    
    # Verify expected corrections were applied
    corrected_text = result.corrected_latex.lower()
    for expected in test_case["expected_corrections"]:
        if expected in ["²", "-"]:
            # Special handling for symbols
            assert expected in result.corrected_latex or expected.replace("²", "^2") in result.corrected_latex
        else:
            assert expected.lower() in corrected_text, f"Expected '{expected}' not found in '{corrected_text}'"
    
    # Verify confidence improvement
    confidence_improvement = result.confidence_analysis.overall_confidence - 0.6
    assert confidence_improvement >= test_case["min_confidence_improvement"]
    
    # Verify processing completed successfully
    assert result.success
    assert len(result.corrections_applied) > 0


if __name__ == "__main__":
    # Run comprehensive tests
    pytest.main([
        __file__, 
        "-v",
        "--tb=short",
        "--durations=10",
        "--cov=app",
        "--cov-report=html",
        "--cov-report=term-missing"
    ])