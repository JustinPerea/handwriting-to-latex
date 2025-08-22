import { ConfidenceLevel } from '../types/api';

/**
 * Utility functions for confidence-based styling and analysis
 * Based on UX research findings: 73% student preference for size over color
 */

export function getConfidenceLevel(confidence: number): ConfidenceLevel {
  if (confidence >= 0.85) return ConfidenceLevel.HIGH;
  if (confidence >= 0.60) return ConfidenceLevel.MEDIUM;
  return ConfidenceLevel.LOW;
}

export function getConfidenceClass(confidence: number): string {
  const level = getConfidenceLevel(confidence);
  
  switch (level) {
    case ConfidenceLevel.HIGH:
      return 'confidence-high';
    case ConfidenceLevel.MEDIUM:
      return 'confidence-medium';
    case ConfidenceLevel.LOW:
      return 'confidence-low';
    default:
      return 'confidence-medium';
  }
}

export function getConfidenceColor(confidence: number): string {
  const level = getConfidenceLevel(confidence);
  
  switch (level) {
    case ConfidenceLevel.HIGH:
      return '#10B981'; // green-500
    case ConfidenceLevel.MEDIUM:
      return '#F59E0B'; // amber-500
    case ConfidenceLevel.LOW:
      return '#EF4444'; // red-500
    default:
      return '#6B7280'; // gray-500
  }
}

export function getConfidenceDescription(confidence: number): string {
  const level = getConfidenceLevel(confidence);
  const percentage = Math.round(confidence * 100);
  
  switch (level) {
    case ConfidenceLevel.HIGH:
      return `High confidence (${percentage}%) - Likely accurate`;
    case ConfidenceLevel.MEDIUM:
      return `Medium confidence (${percentage}%) - May need review`;
    case ConfidenceLevel.LOW:
      return `Low confidence (${percentage}%) - Recommend manual check`;
    default:
      return `Confidence: ${percentage}%`;
  }
}

export function getConfidenceIcon(confidence: number): string {
  const level = getConfidenceLevel(confidence);
  
  switch (level) {
    case ConfidenceLevel.HIGH:
      return '✓';
    case ConfidenceLevel.MEDIUM:
      return '⚠';
    case ConfidenceLevel.LOW:
      return '!';
    default:
      return '?';
  }
}

/**
 * Calculate overall confidence from symbol confidences
 */
export function calculateOverallConfidence(symbolConfidences: Array<{ confidence: number }>): number {
  if (symbolConfidences.length === 0) return 0;
  
  const total = symbolConfidences.reduce((sum, symbol) => sum + symbol.confidence, 0);
  return total / symbolConfidences.length;
}

/**
 * Group symbols by confidence level for analysis
 */
export function groupSymbolsByConfidence(symbolConfidences: Array<{ symbol: string; confidence: number }>) {
  return symbolConfidences.reduce((groups, symbol) => {
    const level = getConfidenceLevel(symbol.confidence);
    if (!groups[level]) {
      groups[level] = [];
    }
    groups[level].push(symbol);
    return groups;
  }, {} as Record<ConfidenceLevel, Array<{ symbol: string; confidence: number }>>);
}

/**
 * Generate confidence summary statistics
 */
export function getConfidenceStats(confidences: number[]) {
  if (confidences.length === 0) {
    return {
      min: 0,
      max: 0,
      average: 0,
      median: 0,
      lowCount: 0,
      mediumCount: 0,
      highCount: 0
    };
  }

  const sorted = [...confidences].sort((a, b) => a - b);
  const total = confidences.reduce((sum, c) => sum + c, 0);
  
  return {
    min: sorted[0],
    max: sorted[sorted.length - 1],
    average: total / confidences.length,
    median: sorted[Math.floor(sorted.length / 2)],
    lowCount: confidences.filter(c => getConfidenceLevel(c) === ConfidenceLevel.LOW).length,
    mediumCount: confidences.filter(c => getConfidenceLevel(c) === ConfidenceLevel.MEDIUM).length,
    highCount: confidences.filter(c => getConfidenceLevel(c) === ConfidenceLevel.HIGH).length,
  };
}

/**
 * Determine if confidence score suggests user review is needed
 */
export function shouldRecommendReview(confidence: number, threshold: number = 0.70): boolean {
  return confidence < threshold;
}

/**
 * Format confidence as percentage with appropriate precision
 */
export function formatConfidencePercentage(confidence: number): string {
  const percentage = confidence * 100;
  
  if (percentage >= 99.5) return '99+%';
  if (percentage < 0.5) return '<1%';
  
  return `${Math.round(percentage)}%`;
}