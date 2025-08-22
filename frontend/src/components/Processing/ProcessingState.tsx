import React from 'react';
import { ProcessingState as ProcessingStateEnum } from '../../types/api';

interface ProcessingStateProps {
  state: ProcessingStateEnum;
  progress?: number;
  className?: string;
}

/**
 * ProcessingState Component
 * 
 * Shows skeleton loading and progress based on UX research:
 * Skeleton screens perceived 30% faster than spinners
 */
const ProcessingState: React.FC<ProcessingStateProps> = ({
  state,
  progress = 0,
  className = '',
}) => {
  if (state === ProcessingStateEnum.IDLE) {
    return null;
  }

  const getStateDisplay = () => {
    switch (state) {
      case ProcessingStateEnum.UPLOADING:
        return {
          title: 'Uploading Image...',
          description: 'Sending your equation to our servers',
          showProgress: true,
        };
      case ProcessingStateEnum.PROCESSING:
        return {
          title: 'Processing with AI...',
          description: 'Converting handwriting to LaTeX',
          showProgress: false,
        };
      case ProcessingStateEnum.COMPLETE:
        return {
          title: 'Complete!',
          description: 'Your LaTeX is ready',
          showProgress: false,
        };
      case ProcessingStateEnum.ERROR:
        return {
          title: 'Processing Failed',
          description: 'Something went wrong',
          showProgress: false,
        };
      default:
        return {
          title: 'Processing...',
          description: 'Please wait',
          showProgress: false,
        };
    }
  };

  const { title, description, showProgress } = getStateDisplay();

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Header */}
      <div className="text-center">
        <h3 className="text-lg font-semibold text-gray-900 mb-1">
          {title}
        </h3>
        <p className="text-sm text-gray-600">
          {description}
        </p>
      </div>

      {/* Progress bar (for upload) */}
      {showProgress && (
        <div className="space-y-2">
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-primary-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="text-center text-sm text-gray-600">
            {Math.round(progress)}%
          </div>
        </div>
      )}

      {/* Skeleton equations (during processing) */}
      {state === ProcessingStateEnum.PROCESSING && (
        <div className="space-y-3 p-4 bg-white rounded-lg border border-gray-200">
          <div className="animate-pulse space-y-3">
            {/* Main equation skeleton */}
            <div className="flex justify-center">
              <div className="h-12 bg-gray-200 rounded w-3/4" />
            </div>
            
            {/* Sub-expressions skeleton */}
            <div className="flex justify-center">
              <div className="h-6 bg-gray-200 rounded w-1/2" />
            </div>
            
            {/* Variables skeleton */}
            <div className="flex justify-center space-x-4">
              <div className="h-8 bg-gray-200 rounded w-16" />
              <div className="h-8 bg-gray-200 rounded w-20" />
              <div className="h-8 bg-gray-200 rounded w-12" />
            </div>
          </div>
          
          {/* Processing indicators */}
          <div className="flex items-center justify-center space-x-4 text-xs text-gray-500">
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-primary-600 rounded-full animate-pulse" />
              <span>Analyzing handwriting</span>
            </div>
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-primary-600 rounded-full animate-pulse animation-delay-200" />
              <span>Converting symbols</span>
            </div>
            <div className="flex items-center space-x-1">
              <div className="w-2 h-2 bg-primary-600 rounded-full animate-pulse animation-delay-400" />
              <span>Generating LaTeX</span>
            </div>
          </div>
        </div>
      )}

      {/* Success animation */}
      {state === ProcessingStateEnum.COMPLETE && (
        <div className="flex justify-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        </div>
      )}

      {/* Error state */}
      {state === ProcessingStateEnum.ERROR && (
        <div className="flex justify-center">
          <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        </div>
      )}

      {/* Processing steps indicator */}
      {state === ProcessingStateEnum.PROCESSING && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
          <div className="text-xs text-blue-800">
            <div className="font-medium mb-1">Hybrid Processing Pipeline:</div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 bg-green-500 rounded-full" />
                <span>Raw OCR extraction</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 bg-green-500 rounded-full" />
                <span>Confidence analysis</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 bg-primary-500 rounded-full animate-pulse" />
                <span>Mathematical corrections</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 bg-gray-300 rounded-full" />
                <span>LaTeX optimization</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-1.5 h-1.5 bg-gray-300 rounded-full" />
                <span>Quality validation</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProcessingState;