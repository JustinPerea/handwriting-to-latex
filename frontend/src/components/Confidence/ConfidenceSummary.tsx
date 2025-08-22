import React from 'react';
import { 
  getConfidenceStats, 
  getConfidenceLevel,
  formatConfidencePercentage 
} from '../../utils/confidence';
import { SymbolConfidence, ConfidenceLevel } from '../../types/api';
import ConfidenceIndicator from './ConfidenceIndicator';

interface ConfidenceSummaryProps {
  overallConfidence: number;
  symbolConfidences: SymbolConfidence[];
  className?: string;
  showDetails?: boolean;
}

/**
 * ConfidenceSummary Component
 * 
 * Displays comprehensive confidence analysis including:
 * - Overall confidence score
 * - Symbol-level confidence breakdown
 * - Statistical summary
 * - Recommendations for user review
 */
const ConfidenceSummary: React.FC<ConfidenceSummaryProps> = ({
  overallConfidence,
  symbolConfidences,
  className = '',
  showDetails = true,
}) => {
  const confidences = symbolConfidences.map(s => s.confidence);
  const stats = getConfidenceStats(confidences);
  const overallLevel = getConfidenceLevel(overallConfidence);

  const getLevelLabel = (level: ConfidenceLevel): string => {
    switch (level) {
      case ConfidenceLevel.HIGH:
        return 'High Confidence';
      case ConfidenceLevel.MEDIUM:
        return 'Medium Confidence';
      case ConfidenceLevel.LOW:
        return 'Low Confidence';
      default:
        return 'Unknown';
    }
  };

  const getLevelDescription = (level: ConfidenceLevel): string => {
    switch (level) {
      case ConfidenceLevel.HIGH:
        return 'LaTeX is likely accurate and ready to use';
      case ConfidenceLevel.MEDIUM:
        return 'LaTeX is mostly accurate but may benefit from review';
      case ConfidenceLevel.LOW:
        return 'LaTeX should be reviewed and may need corrections';
      default:
        return 'Confidence level unknown';
    }
  };

  const shouldRecommendReview = overallConfidence < 0.7 || stats.lowCount > stats.highCount;

  return (
    <div className={`bg-white rounded-lg border border-gray-200 p-4 space-y-4 ${className}`}>
      {/* Overall Confidence */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900">
            Overall Confidence
          </h3>
          <span className="text-lg font-bold" style={{ 
            color: overallLevel === ConfidenceLevel.HIGH ? '#10B981' : 
                   overallLevel === ConfidenceLevel.MEDIUM ? '#F59E0B' : '#EF4444' 
          }}>
            {formatConfidencePercentage(overallConfidence)}
          </span>
        </div>
        
        <ConfidenceIndicator
          confidence={overallConfidence}
          variant="detailed"
          showDescription={true}
        />
        
        <div className="flex items-start gap-2 p-3 rounded-lg bg-gray-50">
          <div className="flex-shrink-0 mt-0.5">
            {overallLevel === ConfidenceLevel.HIGH && (
              <div className="w-5 h-5 rounded-full bg-green-100 flex items-center justify-center">
                <span className="text-green-600 text-xs">✓</span>
              </div>
            )}
            {overallLevel === ConfidenceLevel.MEDIUM && (
              <div className="w-5 h-5 rounded-full bg-amber-100 flex items-center justify-center">
                <span className="text-amber-600 text-xs">⚠</span>
              </div>
            )}
            {overallLevel === ConfidenceLevel.LOW && (
              <div className="w-5 h-5 rounded-full bg-red-100 flex items-center justify-center">
                <span className="text-red-600 text-xs">!</span>
              </div>
            )}
          </div>
          <div className="flex-1">
            <p className="text-sm font-medium text-gray-900">
              {getLevelLabel(overallLevel)}
            </p>
            <p className="text-sm text-gray-600">
              {getLevelDescription(overallLevel)}
            </p>
          </div>
        </div>
      </div>

      {/* Recommendation */}
      {shouldRecommendReview && (
        <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg">
          <div className="flex items-start gap-2">
            <div className="flex-shrink-0 mt-0.5">
              <span className="text-amber-600">💡</span>
            </div>
            <div>
              <p className="text-sm font-medium text-amber-800">
                Review Recommended
              </p>
              <p className="text-sm text-amber-700">
                Some symbols have low confidence. Consider reviewing the LaTeX output 
                before using in your document.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Detailed Statistics */}
      {showDetails && symbolConfidences.length > 0 && (
        <div className="space-y-3">
          <h4 className="text-sm font-semibold text-gray-900">
            Confidence Breakdown
          </h4>
          
          {/* Summary Stats */}
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="p-2 bg-green-50 rounded-lg">
              <div className="text-lg font-bold text-green-700">
                {stats.highCount}
              </div>
              <div className="text-xs text-green-600">
                High Confidence
              </div>
            </div>
            <div className="p-2 bg-amber-50 rounded-lg">
              <div className="text-lg font-bold text-amber-700">
                {stats.mediumCount}
              </div>
              <div className="text-xs text-amber-600">
                Medium Confidence
              </div>
            </div>
            <div className="p-2 bg-red-50 rounded-lg">
              <div className="text-lg font-bold text-red-700">
                {stats.lowCount}
              </div>
              <div className="text-xs text-red-600">
                Low Confidence
              </div>
            </div>
          </div>

          {/* Range Information */}
          <div className="text-xs text-gray-600 space-y-1">
            <div className="flex justify-between">
              <span>Range:</span>
              <span>
                {formatConfidencePercentage(stats.min)} - {formatConfidencePercentage(stats.max)}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Average:</span>
              <span>{formatConfidencePercentage(stats.average)}</span>
            </div>
            <div className="flex justify-between">
              <span>Total Symbols:</span>
              <span>{symbolConfidences.length}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ConfidenceSummary;