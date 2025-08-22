import React from 'react';
import { getConfidenceClass, getConfidenceDescription, formatConfidencePercentage } from '../../utils/confidence';

interface ConfidenceTextProps {
  text: string;
  confidence: number;
  onClick?: () => void;
  className?: string;
  showTooltip?: boolean;
  'aria-label'?: string;
}

/**
 * ConfidenceText Component
 * 
 * Implements size-based confidence visualization based on UX research:
 * - 73% student preference for size over color indicators
 * - Exact implementation from task-context.md requirements
 */
const ConfidenceText: React.FC<ConfidenceTextProps> = ({
  text,
  confidence,
  onClick,
  className = '',
  showTooltip = true,
  'aria-label': ariaLabel,
  ...props
}) => {
  const confidenceClass = getConfidenceClass(confidence);
  const description = getConfidenceDescription(confidence);
  const percentage = formatConfidencePercentage(confidence);

  const handleClick = () => {
    if (onClick) {
      onClick();
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if ((event.key === 'Enter' || event.key === ' ') && onClick) {
      event.preventDefault();
      onClick();
    }
  };

  return (
    <span
      className={`
        ${confidenceClass}
        ${onClick ? 'cursor-pointer hover:scale-105' : ''}
        ${className}
      `}
      onClick={handleClick}
      onKeyPress={handleKeyPress}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      aria-label={ariaLabel || `${text}, confidence ${percentage}`}
      title={showTooltip ? description : undefined}
      {...props}
    >
      {text}
    </span>
  );
};

export default ConfidenceText;