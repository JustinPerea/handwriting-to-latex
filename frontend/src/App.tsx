import React, { useState, useCallback } from 'react';
import { Routes, Route } from 'react-router-dom';
import CameraCapture from './components/Camera/CameraCapture';
import FileUpload from './components/Upload/FileUpload';
import LaTeXEditor from './components/LaTeX/LaTeXEditor';
import HybridComparisonView from './components/LaTeX/HybridComparisonView';
import ProcessingState from './components/Processing/ProcessingState';
import { useOCR } from './hooks/useOCR';
import { HybridOCRResponse, ContextHint } from './types/api';
import { fileToBase64 } from './services/api';

/**
 * Main App Component
 * 
 * Implements mobile-first layout with vertical split based on UX research:
 * - 40% preview, 60% editing on mobile
 * - 50/50 split on desktop
 * - Size-based confidence visualization throughout
 */
function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [latexContent, setLatexContent] = useState<string>('');
  const [contextHint, setContextHint] = useState<ContextHint>('general');
  const [showCamera, setShowCamera] = useState(false);
  const [ocrResult, setOcrResult] = useState<HybridOCRResponse | null>(null);

  const { processImage, isLoading, processingState, progress, reset } = useOCR({
    onSuccess: (result) => {
      setOcrResult(result);
      // Use enhanced result by default if recommended
      if (result.recommended_for_use) {
        setLatexContent(result.enhanced_result.latex);
      } else {
        setLatexContent(result.raw_result.latex);
      }
    },
  });

  const handleFileSelect = useCallback(async (file: File) => {
    setSelectedFile(file);
    setOcrResult(null);
    reset();
    
    try {
      await processImage(file, contextHint);
    } catch (error) {
      console.error('Processing failed:', error);
    }
  }, [processImage, contextHint, reset]);

  const handleImageCapture = useCallback(async (imageData: string) => {
    setCapturedImage(imageData);
    setOcrResult(null);
    reset();
    
    try {
      // Convert base64 to File for processing
      const response = await fetch(imageData);
      const blob = await response.blob();
      const file = new File([blob], 'captured-image.jpg', { type: 'image/jpeg' });
      
      setSelectedFile(file);
      await processImage(file, contextHint);
    } catch (error) {
      console.error('Processing failed:', error);
    }
  }, [processImage, contextHint, reset]);

  const handleUseResult = useCallback((latex: string, useEnhanced: boolean) => {
    setLatexContent(latex);
    // Optionally show toast indicating which result was used
  }, []);

  const handleReset = useCallback(() => {
    setSelectedFile(null);
    setCapturedImage(null);
    setLatexContent('');
    setOcrResult(null);
    reset();
  }, [reset]);

  const contextHints: { value: ContextHint; label: string }[] = [
    { value: 'general', label: 'General Math' },
    { value: 'algebra', label: 'Algebra' },
    { value: 'calculus', label: 'Calculus' },
    { value: 'matrices', label: 'Linear Algebra' },
    { value: 'geometry', label: 'Geometry' },
    { value: 'statistics', label: 'Statistics' },
    { value: 'physics', label: 'Physics' },
    { value: 'chemistry', label: 'Chemistry' },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 safe-top">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">Σ</span>
              </div>
              <h1 className="text-xl font-semibold text-gray-900">
                LaTeX OCR
              </h1>
            </div>
            
            {/* Context hint selector */}
            <div className="flex items-center gap-2">
              <label htmlFor="context-hint" className="text-sm text-gray-600 hidden sm:block">
                Math Type:
              </label>
              <select
                id="context-hint"
                value={contextHint}
                onChange={(e) => setContextHint(e.target.value as ContextHint)}
                className="text-sm border border-gray-300 rounded-md px-2 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
                disabled={isLoading}
              >
                {contextHints.map((hint) => (
                  <option key={hint.value} value={hint.value}>
                    {hint.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </header>

      {/* Main content - Mobile-first responsive layout */}
      <main className="flex flex-col md:flex-row h-screen-safe">
        {/* LaTeX Preview - 40% on mobile, 50% on desktop */}
        <div className="h-2/5 md:h-full md:w-1/2 bg-white border-r border-gray-200 overflow-y-auto">
          <div className="p-4 h-full">
            {ocrResult ? (
              <HybridComparisonView
                result={ocrResult}
                onUseResult={handleUseResult}
                className="h-full"
              />
            ) : isLoading ? (
              <ProcessingState 
                state={processingState}
                progress={progress}
                className="h-full flex flex-col justify-center"
              />
            ) : (
              <div className="h-full flex flex-col justify-center items-center text-gray-500">
                <div className="text-6xl mb-4">📐</div>
                <h2 className="text-lg font-medium text-gray-700 mb-2">
                  Ready to Convert
                </h2>
                <p className="text-center text-gray-600">
                  Upload an image or use your camera to convert handwritten equations to LaTeX
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Input and Editing Area - 60% on mobile, 50% on desktop */}
        <div className="h-3/5 md:h-full md:w-1/2 flex flex-col">
          {/* Input methods */}
          <div className="p-4 border-b border-gray-200">
            {/* Input method tabs */}
            <div className="flex gap-1 bg-gray-100 rounded-lg p-1 mb-4">
              <button
                onClick={() => setShowCamera(false)}
                className={`flex-1 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  !showCamera
                    ? 'bg-white text-gray-900 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                📁 Upload
              </button>
              <button
                onClick={() => setShowCamera(true)}
                className={`flex-1 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  showCamera
                    ? 'bg-white text-gray-900 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                📷 Camera
              </button>
            </div>

            {/* Input interface */}
            <div className="h-64">
              {showCamera ? (
                <CameraCapture
                  onCapture={handleImageCapture}
                  className="w-full h-full"
                  showOverlay={true}
                  autoStart={false}
                />
              ) : (
                <FileUpload
                  onFileSelect={handleFileSelect}
                  className="w-full h-full"
                  disabled={isLoading}
                />
              )}
            </div>
          </div>

          {/* LaTeX Editor */}
          <div className="flex-1 p-4">
            <div className="h-full">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-gray-900">
                  LaTeX Output
                </h3>
                {(selectedFile || capturedImage) && (
                  <button
                    onClick={handleReset}
                    className="text-sm text-gray-600 hover:text-gray-900 transition-colors"
                    disabled={isLoading}
                  >
                    🗑️ Clear
                  </button>
                )}
              </div>
              
              <LaTeXEditor
                value={latexContent}
                onChange={setLatexContent}
                className="h-full"
                readonly={isLoading}
                showActions={true}
                placeholder={
                  isLoading 
                    ? 'Processing your equation...' 
                    : 'LaTeX will appear here after processing your image'
                }
              />
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 safe-bottom">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-col sm:flex-row items-center justify-between text-sm text-gray-600">
            <div className="mb-2 sm:mb-0">
              Powered by hybrid OCR with mathematical intelligence
            </div>
            <div className="flex items-center gap-4">
              <span>✓ Overleaf compatible</span>
              <span>✓ High accuracy</span>
              <span>✓ Fast processing</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;