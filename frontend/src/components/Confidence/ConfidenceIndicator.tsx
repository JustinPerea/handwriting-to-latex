import React from 'react';
import { 
  getConfidenceLevel, 
  getConfidenceColor, 
  getConfidenceDescription,
  formatConfidencePercentage,
  getConfidenceIcon
} from '../../utils/confidence';
import { ConfidenceLevel } from '../../types/api';

interface ConfidenceIndicatorProps {
  confidence: number;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'minimal' | 'detailed' | 'badge';
  showPercentage?: boolean;
  showDescription?: boolean;
  className?: string;
}

/**
 * ConfidenceIndicator Component
 * 
 * Visual indicator for confidence levels with multiple display variants
 * Follows UX research preferences for clear, accessible confidence communication
 */
const ConfidenceIndicator: React.FC<ConfidenceIndicatorProps> = ({
  confidence,
  size = 'md',
  variant = 'minimal',
  showPercentage = true,
  showDescription = false,
  className = '',
}) => {
  const level = getConfidenceLevel(confidence);
  const color = getConfidenceColor(confidence);
  const description = getConfidenceDescription(confidence);
  const percentage = formatConfidencePercentage(confidence);
  const icon = getConfidenceIcon(confidence);

  const sizeClasses = {
    sm: 'text-xs px-2 py-1',
    md: 'text-sm px-3 py-1.5',
    lg: 'text-base px-4 py-2',
  };

  const levelStyles = {
    [ConfidenceLevel.HIGH]: 'bg-green-100 text-green-800 border-green-200',
    [ConfidenceLevel.MEDIUM]: 'bg-amber-100 text-amber-800 border-amber-200', 
    [ConfidenceLevel.LOW]: 'bg-red-100 text-red-800 border-red-200',
  };

  if (variant === 'minimal') {
    return (
      <div 
        className={`inline-flex items-center gap-1 ${className}`}
        title={description}
      >
        <div
          className="w-2 h-2 rounded-full"
          style={{ backgroundColor: color }}
          aria-hidden="true"
        />
        {showPercentage && (
          <span className="text-xs font-medium text-gray-600">
            {percentage}
          </span>
        )}
        <span className="sr-only">{description}</span>
      </div>
    );
  }

  if (variant === 'badge') {
    return (
      <span
        className={`
          inline-flex items-center gap-1 rounded-full border font-medium
          ${sizeClasses[size]}
          ${levelStyles[level]}
          ${className}
        `}
        title={description}
      >
        <span aria-hidden="true">{icon}</span>
        {showPercentage && percentage}
        <span className="sr-only">{description}</span>
      </span>
    );
  }

  // Detailed variant
  return (
    <div className={`space-y-1 ${className}`}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div
            className="w-3 h-3 rounded-full"
            style={{ backgroundColor: color }}
            aria-hidden="true"
          />
          <span className="text-sm font-medium text-gray-700">
            Confidence
          </span>
        </div>
        <span className="text-sm font-semibold" style={{ color }}>
          {percentage}
        </span>
      </div>
      
      {/* Progress bar */}
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className="h-2 rounded-full transition-all duration-300"
          style={{ 
            width: `${confidence * 100}%`,
            backgroundColor: color
          }}
          aria-hidden="true"
        />
      </div>
      
      {showDescription && (
        <p className="text-xs text-gray-600">
          {description}
        </p>
      )}
      
      <span className="sr-only">{description}</span>
    </div>
  );
};

export default ConfidenceIndicator;