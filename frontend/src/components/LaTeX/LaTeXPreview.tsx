import React, { useState, useEffect, useMemo } from 'react';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import { SymbolConfidence } from '../../types/api';
import ConfidenceText from '../Confidence/ConfidenceText';

interface LaTeXPreviewProps {
  latex: string;
  confidence?: number;
  symbolConfidences?: SymbolConfidence[];
  onSymbolClick?: (symbol: SymbolConfidence) => void;
  className?: string;
  showConfidence?: boolean;
  displayMode?: boolean;
  errorFallback?: React.ReactNode;
}

/**
 * LaTeXPreview Component
 * 
 * Renders LaTeX with KaTeX and applies confidence-based styling
 * Supports symbol-level confidence visualization and interaction
 */
const LaTeXPreview: React.FC<LaTeXPreviewProps> = ({
  latex,
  confidence,
  symbolConfidences = [],
  onSymbolClick,
  className = '',
  showConfidence = true,
  displayMode = true,
  errorFallback,
}) => {
  const [renderedHtml, setRenderedHtml] = useState<string>('');
  const [renderError, setRenderError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Render LaTeX with KaTeX
  useEffect(() => {
    const renderLatex = async () => {
      setIsLoading(true);
      setRenderError(null);

      if (!latex || latex.trim() === '') {
        setRenderedHtml('');
        setIsLoading(false);
        return;
      }

      try {
        const options = {
          throwOnError: false,
          displayMode,
          output: 'html' as const,
          strict: false,
          trust: false,
        };

        const rendered = katex.renderToString(latex, options);
        setRenderedHtml(rendered);
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'Failed to render LaTeX';
        setRenderError(errorMessage);
        console.error('LaTeX rendering error:', error);
      } finally {
        setIsLoading(false);
      }
    };

    renderLatex();
  }, [latex, displayMode]);

  // Apply confidence styling to rendered HTML
  const styledHtml = useMemo(() => {
    if (!showConfidence || symbolConfidences.length === 0 || !renderedHtml) {
      return renderedHtml;
    }

    // This is a simplified approach - in production, you might want more sophisticated
    // symbol mapping between the LaTeX source and the rendered DOM
    return renderedHtml;
  }, [renderedHtml, showConfidence, symbolConfidences]);

  const handleSymbolClick = (symbol: SymbolConfidence) => {
    if (onSymbolClick) {
      onSymbolClick(symbol);
    }
  };

  if (isLoading) {
    return (
      <div className={`flex items-center justify-center p-8 ${className}`}>
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
          <p className="text-sm text-gray-600">Rendering LaTeX...</p>
        </div>
      </div>
    );
  }

  if (renderError) {
    return (
      <div className={`p-4 ${className}`}>
        {errorFallback || (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <div className="flex items-start gap-3">
              <div className="flex-shrink-0 text-red-600">
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div className="flex-1">
                <h4 className="text-sm font-medium text-red-800 mb-1">
                  LaTeX Rendering Error
                </h4>
                <p className="text-sm text-red-700">{renderError}</p>
              </div>
            </div>
          </div>
        )}
      </div>
    );
  }

  if (!latex || latex.trim() === '') {
    return (
      <div className={`flex items-center justify-center p-8 text-gray-500 ${className}`}>
        <div className="text-center">
          <div className="text-4xl mb-2">📐</div>
          <p className="text-sm">LaTeX will appear here</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`latex-preview ${className}`}>
      {/* Confidence indicator for overall LaTeX */}
      {showConfidence && confidence !== undefined && (
        <div className="mb-3 flex items-center justify-between text-xs text-gray-600">
          <span>Confidence: {Math.round(confidence * 100)}%</span>
          {symbolConfidences.length > 0 && (
            <span>{symbolConfidences.length} symbols detected</span>
          )}
        </div>
      )}

      {/* Rendered LaTeX */}
      <div 
        className="katex-output text-center"
        dangerouslySetInnerHTML={{ __html: styledHtml }}
      />

      {/* Symbol confidence list (if enabled) */}
      {showConfidence && symbolConfidences.length > 0 && (
        <div className="mt-4 p-3 bg-gray-50 rounded-lg">
          <h4 className="text-xs font-medium text-gray-700 mb-2">
            Symbol Confidence
          </h4>
          <div className="flex flex-wrap gap-1">
            {symbolConfidences.map((symbol, index) => (
              <ConfidenceText
                key={`${symbol.symbol}-${index}`}
                text={symbol.symbol}
                confidence={symbol.confidence}
                onClick={() => handleSymbolClick(symbol)}
                className="px-1 py-0.5 bg-white rounded text-xs"
                showTooltip={true}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default LaTeXPreview;