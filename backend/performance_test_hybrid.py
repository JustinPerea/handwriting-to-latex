#!/usr/bin/env python3
"""
Performance validation script for hybrid OCR processing.

This script benchmarks the hybrid OCR system against performance targets:
- Hybrid processing overhead < 500ms
- Memory usage stability 
- Concurrent request handling
- Database performance with correction tracking

Usage:
    python performance_test_hybrid.py
    python performance_test_hybrid.py --concurrent 10
    python performance_test_hybrid.py --profile --detailed
"""

import asyncio
import time
import statistics
import psutil
import gc
import argparse
import json
import sys
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import Mock, AsyncMock, patch

# Import application components
from app.services.ocr_service import OCRService
from app.services.correction_engine import CorrectionEngine
from app.services.confidence_analyzer import ConfidenceAnalyzer
from app.services.math_dictionary import MathematicalDictionary
from app.models.schemas import ConfidenceScores, SymbolConfidence, OCRResponse
from app.models.hybrid_schemas import HybridOCRRequest
from app.core.config import settings


@dataclass
class PerformanceResult:
    """Performance benchmark result."""
    operation: str
    avg_time_ms: float
    min_time_ms: float
    max_time_ms: float
    std_dev_ms: float
    success_rate: float
    memory_usage_mb: float
    iterations: int


@dataclass
class BenchmarkSuite:
    """Complete benchmark suite results."""
    individual_components: List[PerformanceResult]
    end_to_end: PerformanceResult
    concurrent_performance: Optional[PerformanceResult]
    memory_stability: Dict[str, Any]
    meets_targets: bool
    recommendations: List[str]


class HybridPerformanceBenchmark:
    """Performance benchmark for hybrid OCR components."""
    
    def __init__(self):
        self.ocr_service = OCRService()
        self.correction_engine = CorrectionEngine()
        self.confidence_analyzer = ConfidenceAnalyzer()
        self.math_dictionary = MathematicalDictionary()
        
        # Test data
        self.test_cases = [
            {
                "latex": "Find the ligenvalues of matrix A",
                "confidence": 0.7,
                "context": "eigenvalue",
                "description": "Basic eigenvalue terminology correction"
            },
            {
                "latex": "Calculate deterninant of matnx B using row reduction",
                "confidence": 0.6,
                "context": "matrix",
                "description": "Matrix terminology corrections"
            },
            {
                "latex": "The ligenvalues λ圆 = 4 of matnx A satisfy det(A一λI) = 0",
                "confidence": 0.5,
                "context": "eigenvalue",
                "description": "Mixed terminology and symbol corrections"
            },
            {
                "latex": r"\begin{bmatnx} 1 & 2 \\ 3 & 4 \end{bmatnx} has ligenvalues λ₁, λ₂",
                "confidence": 0.65,
                "context": "eigenvalue",
                "description": "LaTeX structure and terminology corrections"
            },
            {
                "latex": "Find characterstic polynomial using deterninant expansion",
                "confidence": 0.6,
                "context": "polynomial",
                "description": "Multiple terminology corrections"
            }
        ]
    
    def benchmark_confidence_analyzer(self, iterations: int = 100) -> PerformanceResult:
        """Benchmark confidence analyzer performance."""
        print(f"Benchmarking confidence analyzer ({iterations} iterations)...")
        
        times = []
        successes = 0
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        for i in range(iterations):
            test_case = self.test_cases[i % len(self.test_cases)]
            confidence_scores = ConfidenceScores(
                overall=test_case["confidence"],
                symbols=[
                    SymbolConfidence(symbol="A", confidence=0.9, position=[0, 1, 10, 15])
                ]
            )
            
            start_time = time.perf_counter()
            
            try:
                analysis = self.confidence_analyzer.analyze_ocr_result(
                    test_case["latex"], 
                    confidence_scores
                )
                
                end_time = time.perf_counter()
                times.append((end_time - start_time) * 1000)
                
                # Validate result
                if (hasattr(analysis, 'overall_confidence') and 
                    0.0 <= analysis.overall_confidence <= 1.0):
                    successes += 1
                    
            except Exception as e:
                print(f"Error in confidence analysis iteration {i}: {e}")
                times.append(float('inf'))
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Filter out failures
        valid_times = [t for t in times if t != float('inf')]
        
        return PerformanceResult(
            operation="confidence_analyzer",
            avg_time_ms=statistics.mean(valid_times) if valid_times else 0,
            min_time_ms=min(valid_times) if valid_times else 0,
            max_time_ms=max(valid_times) if valid_times else 0,
            std_dev_ms=statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
            success_rate=successes / iterations,
            memory_usage_mb=final_memory - initial_memory,
            iterations=iterations
        )
    
    def benchmark_math_dictionary(self, iterations: int = 100) -> PerformanceResult:
        """Benchmark mathematical dictionary performance."""
        print(f"Benchmarking mathematical dictionary ({iterations} iterations)...")
        
        times = []
        successes = 0
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        for i in range(iterations):
            test_case = self.test_cases[i % len(self.test_cases)]
            
            start_time = time.perf_counter()
            
            try:
                # Test both correction finding and application
                corrections = self.math_dictionary.get_corrections(
                    test_case["latex"], 
                    test_case.get("context")
                )
                result = self.math_dictionary.apply_corrections(
                    test_case["latex"], 
                    corrections
                )
                
                end_time = time.perf_counter()
                times.append((end_time - start_time) * 1000)
                
                # Validate result
                if (hasattr(result, 'corrected_text') and 
                    hasattr(result, 'corrections_applied')):
                    successes += 1
                    
            except Exception as e:
                print(f"Error in dictionary processing iteration {i}: {e}")
                times.append(float('inf'))
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        valid_times = [t for t in times if t != float('inf')]
        
        return PerformanceResult(
            operation="math_dictionary",
            avg_time_ms=statistics.mean(valid_times) if valid_times else 0,
            min_time_ms=min(valid_times) if valid_times else 0,
            max_time_ms=max(valid_times) if valid_times else 0,
            std_dev_ms=statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
            success_rate=successes / iterations,
            memory_usage_mb=final_memory - initial_memory,
            iterations=iterations
        )
    
    def benchmark_correction_engine(self, iterations: int = 100) -> PerformanceResult:
        """Benchmark correction engine performance."""
        print(f"Benchmarking correction engine ({iterations} iterations)...")
        
        times = []
        successes = 0
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        for i in range(iterations):
            test_case = self.test_cases[i % len(self.test_cases)]
            confidence_scores = ConfidenceScores(
                overall=test_case["confidence"],
                symbols=[]
            )
            
            start_time = time.perf_counter()
            
            try:
                result = self.correction_engine.process_corrections(
                    test_case["latex"],
                    confidence_scores,
                    "mathpix",
                    test_case.get("context")
                )
                
                end_time = time.perf_counter()
                times.append((end_time - start_time) * 1000)
                
                # Validate result
                if (hasattr(result, 'success') and 
                    hasattr(result, 'corrected_latex') and
                    hasattr(result, 'corrections_applied')):
                    successes += 1
                    
            except Exception as e:
                print(f"Error in correction engine iteration {i}: {e}")
                times.append(float('inf'))
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        valid_times = [t for t in times if t != float('inf')]
        
        return PerformanceResult(
            operation="correction_engine", 
            avg_time_ms=statistics.mean(valid_times) if valid_times else 0,
            min_time_ms=min(valid_times) if valid_times else 0,
            max_time_ms=max(valid_times) if valid_times else 0,
            std_dev_ms=statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
            success_rate=successes / iterations,
            memory_usage_mb=final_memory - initial_memory,
            iterations=iterations
        )
    
    async def benchmark_end_to_end_hybrid(self, iterations: int = 50) -> PerformanceResult:
        """Benchmark complete end-to-end hybrid processing."""
        print(f"Benchmarking end-to-end hybrid processing ({iterations} iterations)...")
        
        times = []
        successes = 0
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Mock database session
        mock_session = Mock()
        mock_session.add = Mock()
        mock_session.commit = AsyncMock()
        mock_session.rollback = AsyncMock()
        
        for i in range(iterations):
            test_case = self.test_cases[i % len(self.test_cases)]
            
            # Mock standard OCR result
            mock_standard_result = OCRResponse(
                success=True,
                latex=test_case["latex"],
                confidence_scores=ConfidenceScores(
                    overall=test_case["confidence"], 
                    symbols=[]
                ),
                processing_time_ms=1000,
                provider="mathpix"
            )
            
            hybrid_request = HybridOCRRequest(
                context_hint=test_case.get("context"),
                correction_level="auto"
            )
            
            start_time = time.perf_counter()
            
            try:
                with patch.object(self.ocr_service, 'process_equation', return_value=mock_standard_result):
                    result = await self.ocr_service.process_equation_hybrid(
                        b"fake_image_data",
                        "image/jpeg",
                        mock_session,
                        hybrid_request
                    )
                
                end_time = time.perf_counter()
                times.append((end_time - start_time) * 1000)
                
                # Validate result
                if (hasattr(result, 'success') and result.success and
                    hasattr(result, 'corrected_latex') and
                    hasattr(result, 'metadata')):
                    successes += 1
                    
            except Exception as e:
                print(f"Error in end-to-end processing iteration {i}: {e}")
                times.append(float('inf'))
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        valid_times = [t for t in times if t != float('inf')]
        
        return PerformanceResult(
            operation="end_to_end_hybrid",
            avg_time_ms=statistics.mean(valid_times) if valid_times else 0,
            min_time_ms=min(valid_times) if valid_times else 0,
            max_time_ms=max(valid_times) if valid_times else 0,
            std_dev_ms=statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
            success_rate=successes / iterations,
            memory_usage_mb=final_memory - initial_memory,
            iterations=iterations
        )
    
    async def benchmark_concurrent_processing(self, concurrent_requests: int = 10, iterations_per_thread: int = 10) -> PerformanceResult:
        """Benchmark concurrent hybrid processing performance."""
        print(f"Benchmarking concurrent processing ({concurrent_requests} concurrent, {iterations_per_thread} each)...")
        
        all_times = []
        total_successes = 0
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        async def process_single_request(thread_id: int) -> List[float]:
            """Process a single request thread."""
            thread_times = []
            thread_successes = 0
            
            # Mock session for this thread
            mock_session = Mock()
            mock_session.add = Mock()
            mock_session.commit = AsyncMock()
            
            for i in range(iterations_per_thread):
                test_case = self.test_cases[(thread_id * iterations_per_thread + i) % len(self.test_cases)]
                
                mock_standard = OCRResponse(
                    success=True,
                    latex=test_case["latex"],
                    confidence_scores=ConfidenceScores(overall=test_case["confidence"], symbols=[]),
                    processing_time_ms=1000,
                    provider="mathpix"
                )
                
                start_time = time.perf_counter()
                
                try:
                    with patch.object(self.ocr_service, 'process_equation', return_value=mock_standard):
                        result = await self.ocr_service.process_equation_hybrid(
                            b"fake_image_data",
                            "image/jpeg", 
                            mock_session,
                            HybridOCRRequest(context_hint=test_case.get("context"))
                        )
                    
                    end_time = time.perf_counter()
                    processing_time = (end_time - start_time) * 1000
                    thread_times.append(processing_time)
                    
                    if result.success:
                        thread_successes += 1
                        
                except Exception as e:
                    print(f"Error in concurrent thread {thread_id}, iteration {i}: {e}")
                    thread_times.append(float('inf'))
            
            return thread_times, thread_successes
        
        # Create concurrent tasks
        tasks = []
        for thread_id in range(concurrent_requests):
            task = asyncio.create_task(process_single_request(thread_id))
            tasks.append(task)
        
        # Wait for all tasks to complete
        start_time = time.perf_counter()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.perf_counter()
        
        # Collect results
        for result in results:
            if isinstance(result, Exception):
                print(f"Concurrent task failed: {result}")
                continue
                
            thread_times, thread_successes = result
            all_times.extend(thread_times)
            total_successes += thread_successes
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Filter out failures
        valid_times = [t for t in all_times if t != float('inf')]
        total_iterations = concurrent_requests * iterations_per_thread
        
        return PerformanceResult(
            operation="concurrent_hybrid",
            avg_time_ms=statistics.mean(valid_times) if valid_times else 0,
            min_time_ms=min(valid_times) if valid_times else 0,
            max_time_ms=max(valid_times) if valid_times else 0,
            std_dev_ms=statistics.stdev(valid_times) if len(valid_times) > 1 else 0,
            success_rate=total_successes / total_iterations,
            memory_usage_mb=final_memory - initial_memory,
            iterations=total_iterations
        )
    
    def benchmark_memory_stability(self, iterations: int = 200) -> Dict[str, Any]:
        """Benchmark memory stability over many iterations."""
        print(f"Benchmarking memory stability ({iterations} iterations)...")
        
        memory_samples = []
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        for i in range(iterations):
            test_case = self.test_cases[i % len(self.test_cases)]
            confidence_scores = ConfidenceScores(overall=test_case["confidence"], symbols=[])
            
            # Process correction
            try:
                result = self.correction_engine.process_corrections(
                    test_case["latex"],
                    confidence_scores,
                    "mathpix",
                    test_case.get("context")
                )
                
                # Sample memory every 20 iterations
                if i % 20 == 0:
                    current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                    memory_samples.append(current_memory - initial_memory)
                
                # Force garbage collection periodically
                if i % 50 == 0:
                    gc.collect()
                    
            except Exception as e:
                print(f"Error in memory stability test iteration {i}: {e}")
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        memory_growth = final_memory - initial_memory
        
        return {
            "initial_memory_mb": initial_memory,
            "final_memory_mb": final_memory,
            "memory_growth_mb": memory_growth,
            "memory_samples": memory_samples,
            "max_memory_growth_mb": max(memory_samples) if memory_samples else 0,
            "avg_memory_growth_mb": statistics.mean(memory_samples) if memory_samples else 0,
            "memory_stable": memory_growth < 50  # Consider stable if growth < 50MB
        }
    
    async def run_comprehensive_benchmark(
        self, 
        component_iterations: int = 100,
        e2e_iterations: int = 50,
        concurrent_requests: int = 10,
        memory_iterations: int = 200
    ) -> BenchmarkSuite:
        """Run comprehensive performance benchmark suite."""
        print("=" * 60)
        print("HYBRID OCR PERFORMANCE BENCHMARK")
        print("=" * 60)
        
        # Individual component benchmarks
        print("\n1. Individual Component Benchmarks")
        print("-" * 40)
        
        confidence_result = self.benchmark_confidence_analyzer(component_iterations)
        dictionary_result = self.benchmark_math_dictionary(component_iterations)  
        correction_result = self.benchmark_correction_engine(component_iterations)
        
        # End-to-end benchmark
        print("\n2. End-to-End Processing Benchmark")
        print("-" * 40)
        
        e2e_result = await self.benchmark_end_to_end_hybrid(e2e_iterations)
        
        # Concurrent processing benchmark
        print("\n3. Concurrent Processing Benchmark")
        print("-" * 40)
        
        concurrent_result = await self.benchmark_concurrent_processing(concurrent_requests, 10)
        
        # Memory stability benchmark
        print("\n4. Memory Stability Benchmark")
        print("-" * 40)
        
        memory_stability = self.benchmark_memory_stability(memory_iterations)
        
        # Evaluate against targets
        individual_components = [confidence_result, dictionary_result, correction_result]
        meets_targets, recommendations = self.evaluate_performance_targets(
            individual_components, e2e_result, concurrent_result, memory_stability
        )
        
        return BenchmarkSuite(
            individual_components=individual_components,
            end_to_end=e2e_result,
            concurrent_performance=concurrent_result,
            memory_stability=memory_stability,
            meets_targets=meets_targets,
            recommendations=recommendations
        )
    
    def evaluate_performance_targets(
        self,
        individual_results: List[PerformanceResult],
        e2e_result: PerformanceResult,
        concurrent_result: PerformanceResult,
        memory_stability: Dict[str, Any]
    ) -> tuple[bool, List[str]]:
        """Evaluate results against performance targets."""
        
        meets_targets = True
        recommendations = []
        
        # Target: Hybrid processing overhead < 500ms
        if e2e_result.avg_time_ms > 500:
            meets_targets = False
            recommendations.append(
                f"End-to-end processing ({e2e_result.avg_time_ms:.1f}ms) exceeds 500ms target"
            )
        
        # Target: Individual components should be fast
        component_targets = {
            "confidence_analyzer": 100,  # < 100ms
            "math_dictionary": 50,       # < 50ms  
            "correction_engine": 400     # < 400ms (allows for complex processing)
        }
        
        for result in individual_results:
            target = component_targets.get(result.operation, 100)
            if result.avg_time_ms > target:
                meets_targets = False
                recommendations.append(
                    f"{result.operation} ({result.avg_time_ms:.1f}ms) exceeds {target}ms target"
                )
        
        # Target: High success rates (>95%)
        all_results = individual_results + [e2e_result, concurrent_result]
        for result in all_results:
            if result.success_rate < 0.95:
                meets_targets = False
                recommendations.append(
                    f"{result.operation} success rate ({result.success_rate:.2%}) below 95% target"
                )
        
        # Target: Memory stability (growth < 50MB)
        if not memory_stability["memory_stable"]:
            meets_targets = False
            recommendations.append(
                f"Memory growth ({memory_stability['memory_growth_mb']:.1f}MB) indicates potential memory leak"
            )
        
        # Target: Concurrent performance should not degrade significantly
        if concurrent_result.avg_time_ms > e2e_result.avg_time_ms * 1.5:
            recommendations.append(
                f"Concurrent processing shows significant slowdown ({concurrent_result.avg_time_ms:.1f}ms vs {e2e_result.avg_time_ms:.1f}ms)"
            )
        
        # Positive recommendations
        if meets_targets:
            recommendations.append("All performance targets met successfully")
        
        if e2e_result.avg_time_ms < 300:
            recommendations.append("Excellent end-to-end performance (<300ms)")
        
        if memory_stability["memory_growth_mb"] < 10:
            recommendations.append("Excellent memory stability (<10MB growth)")
        
        return meets_targets, recommendations
    
    def print_results(self, benchmark_suite: BenchmarkSuite):
        """Print formatted benchmark results."""
        
        print("\n" + "=" * 60)
        print("PERFORMANCE BENCHMARK RESULTS")
        print("=" * 60)
        
        # Individual components
        print("\n📊 Individual Component Performance:")
        print("-" * 50)
        for result in benchmark_suite.individual_components:
            print(f"  {result.operation}:")
            print(f"    Average: {result.avg_time_ms:.1f}ms")
            print(f"    Range: {result.min_time_ms:.1f}ms - {result.max_time_ms:.1f}ms")
            print(f"    Success Rate: {result.success_rate:.1%}")
            print(f"    Memory Impact: {result.memory_usage_mb:.1f}MB")
            print()
        
        # End-to-end performance  
        print("🚀 End-to-End Hybrid Processing:")
        print("-" * 50)
        e2e = benchmark_suite.end_to_end
        print(f"  Average Processing Time: {e2e.avg_time_ms:.1f}ms")
        print(f"  Target: <500ms - {'✅ PASS' if e2e.avg_time_ms < 500 else '❌ FAIL'}")
        print(f"  Range: {e2e.min_time_ms:.1f}ms - {e2e.max_time_ms:.1f}ms")
        print(f"  Success Rate: {e2e.success_rate:.1%}")
        print()
        
        # Concurrent performance
        if benchmark_suite.concurrent_performance:
            print("⚡ Concurrent Processing Performance:")
            print("-" * 50)
            conc = benchmark_suite.concurrent_performance
            print(f"  Average Time: {conc.avg_time_ms:.1f}ms")
            print(f"  Success Rate: {conc.success_rate:.1%}")
            print(f"  Total Iterations: {conc.iterations}")
            print()
        
        # Memory stability
        print("💾 Memory Stability:")
        print("-" * 50)
        mem = benchmark_suite.memory_stability
        print(f"  Memory Growth: {mem['memory_growth_mb']:.1f}MB")
        print(f"  Stability: {'✅ STABLE' if mem['memory_stable'] else '⚠️  POTENTIAL LEAK'}")
        print(f"  Max Growth: {mem['max_memory_growth_mb']:.1f}MB")
        print()
        
        # Overall assessment
        print("📋 Performance Assessment:")
        print("-" * 50)
        if benchmark_suite.meets_targets:
            print("  ✅ ALL PERFORMANCE TARGETS MET")
        else:
            print("  ⚠️  SOME TARGETS NOT MET")
        
        print("\n💡 Recommendations:")
        for rec in benchmark_suite.recommendations:
            print(f"  • {rec}")
        
        print("\n" + "=" * 60)
    
    def save_results(self, benchmark_suite: BenchmarkSuite, filename: str = "hybrid_performance_results.json"):
        """Save benchmark results to JSON file."""
        
        # Convert to serializable format
        results_dict = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "system_info": {
                "cpu_count": psutil.cpu_count(),
                "memory_total_gb": psutil.virtual_memory().total / 1024 / 1024 / 1024,
                "python_version": sys.version
            },
            "individual_components": [
                {
                    "operation": r.operation,
                    "avg_time_ms": r.avg_time_ms,
                    "min_time_ms": r.min_time_ms,
                    "max_time_ms": r.max_time_ms,
                    "std_dev_ms": r.std_dev_ms,
                    "success_rate": r.success_rate,
                    "memory_usage_mb": r.memory_usage_mb,
                    "iterations": r.iterations
                } for r in benchmark_suite.individual_components
            ],
            "end_to_end": {
                "avg_time_ms": benchmark_suite.end_to_end.avg_time_ms,
                "success_rate": benchmark_suite.end_to_end.success_rate,
                "iterations": benchmark_suite.end_to_end.iterations,
                "meets_500ms_target": benchmark_suite.end_to_end.avg_time_ms < 500
            },
            "concurrent_performance": {
                "avg_time_ms": benchmark_suite.concurrent_performance.avg_time_ms,
                "success_rate": benchmark_suite.concurrent_performance.success_rate,
                "iterations": benchmark_suite.concurrent_performance.iterations
            } if benchmark_suite.concurrent_performance else None,
            "memory_stability": benchmark_suite.memory_stability,
            "meets_targets": benchmark_suite.meets_targets,
            "recommendations": benchmark_suite.recommendations
        }
        
        with open(filename, 'w') as f:
            json.dump(results_dict, f, indent=2)
        
        print(f"\n💾 Results saved to {filename}")


async def main():
    """Main benchmark execution function."""
    parser = argparse.ArgumentParser(description="Hybrid OCR Performance Benchmark")
    parser.add_argument("--iterations", type=int, default=100, help="Iterations for component tests")
    parser.add_argument("--e2e-iterations", type=int, default=50, help="Iterations for end-to-end tests")
    parser.add_argument("--concurrent", type=int, default=10, help="Concurrent requests for concurrency test")
    parser.add_argument("--memory-iterations", type=int, default=200, help="Iterations for memory stability test")
    parser.add_argument("--profile", action="store_true", help="Enable detailed profiling")
    parser.add_argument("--output", type=str, help="Output filename for results JSON")
    
    args = parser.parse_args()
    
    benchmark = HybridPerformanceBenchmark()
    
    try:
        # Run comprehensive benchmark
        results = await benchmark.run_comprehensive_benchmark(
            component_iterations=args.iterations,
            e2e_iterations=args.e2e_iterations, 
            concurrent_requests=args.concurrent,
            memory_iterations=args.memory_iterations
        )
        
        # Display results
        benchmark.print_results(results)
        
        # Save results
        output_file = args.output or f"hybrid_performance_{int(time.time())}.json"
        benchmark.save_results(results, output_file)
        
        # Exit with appropriate code
        sys.exit(0 if results.meets_targets else 1)
        
    except Exception as e:
        print(f"❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(2)


if __name__ == "__main__":
    asyncio.run(main())