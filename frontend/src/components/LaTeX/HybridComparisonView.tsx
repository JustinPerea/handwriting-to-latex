import React, { useState } from 'react';
import { HybridOCRResponse } from '../../types/api';
import LaTeXPreview from './LaTeXPreview';
import ConfidenceIndicator from '../Confidence/ConfidenceIndicator';
import ConfidenceSummary from '../Confidence/ConfidenceSummary';

interface HybridComparisonViewProps {
  result: HybridOCRResponse;
  className?: string;
  onUseResult?: (latex: string, useEnhanced: boolean) => void;
}

/**
 * HybridComparisonView Component
 * 
 * Shows side-by-side comparison of raw vs enhanced OCR results
 * Highlights improvements made by the hybrid processing system
 */
const HybridComparisonView: React.FC<HybridComparisonViewProps> = ({
  result,
  className = '',
  onUseResult,
}) => {
  const [selectedView, setSelectedView] = useState<'enhanced' | 'raw' | 'comparison'>('comparison');
  
  const {
    raw_result,
    enhanced_result,
    confidence_analysis,
    corrections_applied,
    structural_validation,
    metadata,
    recommended_for_use
  } = result;

  const handleUseRaw = () => {
    if (onUseResult) {
      onUseResult(raw_result.latex, false);
    }
  };

  const handleUseEnhanced = () => {
    if (onUseResult) {
      onUseResult(enhanced_result.latex, true);
    }
  };

  const improvementPercentage = Math.round(
    ((enhanced_result.confidence - raw_result.confidence) * 100)
  );

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Header with recommendation */}
      <div className="bg-white rounded-lg border border-gray-200 p-4">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 className="text-xl font-semibold text-gray-900 mb-1">
              OCR Processing Results
            </h2>
            <p className="text-sm text-gray-600">
              Hybrid processing with {corrections_applied.length} corrections applied
            </p>
          </div>
          
          <div className="flex items-center gap-2">
            {recommended_for_use ? (
              <div className="flex items-center gap-1 px-3 py-1 bg-green-100 text-green-800 rounded-full text-sm">
                <span>✓</span>
                <span>Recommended</span>
              </div>
            ) : (
              <div className="flex items-center gap-1 px-3 py-1 bg-amber-100 text-amber-800 rounded-full text-sm">
                <span>⚠</span>
                <span>Review Needed</span>
              </div>
            )}
          </div>
        </div>

        {/* View selector */}
        <div className="flex gap-1 bg-gray-100 rounded-lg p-1">
          <button
            onClick={() => setSelectedView('comparison')}
            className={`flex-1 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
              selectedView === 'comparison'
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Side by Side
          </button>
          <button
            onClick={() => setSelectedView('enhanced')}
            className={`flex-1 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
              selectedView === 'enhanced'
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Enhanced Only
          </button>
          <button
            onClick={() => setSelectedView('raw')}
            className={`flex-1 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
              selectedView === 'raw'
                ? 'bg-white text-gray-900 shadow-sm'
                : 'text-gray-600 hover:text-gray-900'
            }`}
          >
            Raw Only
          </button>
        </div>
      </div>

      {/* Comparison view */}
      {selectedView === 'comparison' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Raw result */}
          <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            <div className="bg-gray-50 px-4 py-3 border-b border-gray-200">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-gray-700">Raw OCR</h3>
                <ConfidenceIndicator
                  confidence={raw_result.confidence}
                  variant="badge"
                  size="sm"
                />
              </div>
            </div>
            <div className="p-4">
              <LaTeXPreview
                latex={raw_result.latex}
                confidence={raw_result.confidence}
                showConfidence={false}
              />
              <div className="mt-4">
                <button
                  onClick={handleUseRaw}
                  className="btn-secondary w-full"
                >
                  Use Raw Result
                </button>
              </div>
            </div>
          </div>

          {/* Enhanced result */}
          <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            <div className="bg-primary-50 px-4 py-3 border-b border-primary-200">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-primary-700">Enhanced OCR</h3>
                <div className="flex items-center gap-2">
                  {improvementPercentage > 0 && (
                    <span className="text-xs text-green-600 font-medium">
                      +{improvementPercentage}%
                    </span>
                  )}
                  <ConfidenceIndicator
                    confidence={enhanced_result.confidence}
                    variant="badge"
                    size="sm"
                  />
                </div>
              </div>
            </div>
            <div className="p-4">
              <LaTeXPreview
                latex={enhanced_result.latex}
                confidence={enhanced_result.confidence}
                symbolConfidences={confidence_analysis.symbol_confidences}
                showConfidence={true}
              />
              <div className="mt-4">
                <button
                  onClick={handleUseEnhanced}
                  className="btn-primary w-full"
                >
                  Use Enhanced Result {recommended_for_use && '✓'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Enhanced only view */}
      {selectedView === 'enhanced' && (
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Enhanced Result</h3>
            <ConfidenceIndicator
              confidence={enhanced_result.confidence}
              variant="detailed"
              showDescription={true}
            />
          </div>
          
          <LaTeXPreview
            latex={enhanced_result.latex}
            confidence={enhanced_result.confidence}
            symbolConfidences={confidence_analysis.symbol_confidences}
            showConfidence={true}
            className="mb-6"
          />
          
          <button
            onClick={handleUseEnhanced}
            className="btn-primary w-full"
          >
            Use This Result
          </button>
        </div>
      )}

      {/* Raw only view */}
      {selectedView === 'raw' && (
        <div className="bg-white rounded-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Raw OCR Result</h3>
            <ConfidenceIndicator
              confidence={raw_result.confidence}
              variant="detailed"
              showDescription={true}
            />
          </div>
          
          <LaTeXPreview
            latex={raw_result.latex}
            confidence={raw_result.confidence}
            showConfidence={false}
            className="mb-6"
          />
          
          <button
            onClick={handleUseRaw}
            className="btn-secondary w-full"
          >
            Use Raw Result
          </button>
        </div>
      )}

      {/* Corrections applied */}
      {corrections_applied.length > 0 && (
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h3 className="text-sm font-semibold text-gray-900 mb-3">
            Corrections Applied ({corrections_applied.length})
          </h3>
          <div className="space-y-2">
            {corrections_applied.slice(0, 5).map((correction, index) => (
              <div key={index} className="flex items-start gap-3 p-2 bg-gray-50 rounded">
                <div className="flex-shrink-0 w-2 h-2 bg-green-500 rounded-full mt-2" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-900">
                    <span className="font-medium">{correction.type}:</span> {correction.reasoning}
                  </p>
                  {correction.original_text !== correction.corrected_text && (
                    <p className="text-xs text-gray-600 mt-1">
                      "{correction.original_text}" → "{correction.corrected_text}"
                    </p>
                  )}
                </div>
              </div>
            ))}
            {corrections_applied.length > 5 && (
              <p className="text-xs text-gray-500 text-center">
                +{corrections_applied.length - 5} more corrections
              </p>
            )}
          </div>
        </div>
      )}

      {/* LaTeX validation info */}
      {structural_validation.latex_validation && (
        <div className="bg-white rounded-lg border border-gray-200 p-4">
          <h3 className="text-sm font-semibold text-gray-900 mb-3">
            LaTeX Quality
          </h3>
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Compilation Ready:</span>
              <span className={`text-sm font-medium ${
                structural_validation.compilation_ready ? 'text-green-600' : 'text-amber-600'
              }`}>
                {structural_validation.compilation_ready ? 'Yes ✓' : 'Needs Review ⚠'}
              </span>
            </div>
            
            {structural_validation.latex_validation.compilation_warnings_fixed > 0 && (
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Warnings Fixed:</span>
                <span className="text-sm font-medium text-green-600">
                  {structural_validation.latex_validation.compilation_warnings_fixed}
                </span>
              </div>
            )}
            
            {structural_validation.latex_validation.fixes_applied.length > 0 && (
              <div className="mt-2">
                <p className="text-xs font-medium text-gray-700 mb-1">LaTeX Improvements:</p>
                <ul className="text-xs text-gray-600 space-y-1">
                  {structural_validation.latex_validation.fixes_applied.map((fix, index) => (
                    <li key={index} className="flex items-start gap-1">
                      <span className="text-green-500 flex-shrink-0">•</span>
                      <span>{fix}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Confidence summary */}
      <ConfidenceSummary
        overallConfidence={enhanced_result.confidence}
        symbolConfidences={confidence_analysis.symbol_confidences}
        showDetails={true}
      />

      {/* Processing metadata */}
      <details className="bg-white rounded-lg border border-gray-200">
        <summary className="p-4 cursor-pointer hover:bg-gray-50 text-sm font-medium text-gray-700">
          Processing Details
        </summary>
        <div className="px-4 pb-4 space-y-2 text-sm text-gray-600">
          <div className="flex justify-between">
            <span>Processing Time:</span>
            <span>{metadata.processing_time_ms}ms</span>
          </div>
          <div className="flex justify-between">
            <span>Stages Completed:</span>
            <span>{metadata.stages_completed.length}</span>
          </div>
          <div className="flex justify-between">
            <span>Confidence Improvement:</span>
            <span className="text-green-600">
              +{Math.round((metadata.confidence_after - metadata.confidence_before) * 100)}%
            </span>
          </div>
        </div>
      </details>
    </div>
  );
};

export default HybridComparisonView;