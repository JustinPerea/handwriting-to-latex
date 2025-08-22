import React, { useState, useEffect } from 'react';
import { useCamera } from '../../hooks/useCamera';
import CameraOverlay from './CameraOverlay';
import toast from 'react-hot-toast';

interface CameraCaptureProps {
  onCapture: (imageData: string) => void;
  onError?: (error: string) => void;
  className?: string;
  showOverlay?: boolean;
  autoStart?: boolean;
}

/**
 * CameraCapture Component
 * 
 * Full camera interface with live preview, overlay guides, and capture functionality
 * Includes permission handling and fallback for unsupported devices
 */
const CameraCapture: React.FC<CameraCaptureProps> = ({
  onCapture,
  onError,
  className = '',
  showOverlay = true,
  autoStart = false,
}) => {
  const {
    videoRef,
    canvasRef,
    isStreaming,
    isSupported,
    error,
    startCamera,
    stopCamera,
    captureImage,
    switchCamera,
    currentFacingMode,
  } = useCamera();

  const [isLoading, setIsLoading] = useState(false);
  const [permissionStatus, setPermissionStatus] = useState<'unknown' | 'granted' | 'denied'>('unknown');

  // Check permission status on mount
  useEffect(() => {
    const checkPermission = async () => {
      if (!navigator.permissions) return;
      
      try {
        const result = await navigator.permissions.query({ name: 'camera' as PermissionName });
        setPermissionStatus(result.state as 'granted' | 'denied');
        
        result.addEventListener('change', () => {
          setPermissionStatus(result.state as 'granted' | 'denied');
        });
      } catch (err) {
        // Permission API not supported or failed
        console.warn('Permission API not supported:', err);
      }
    };

    checkPermission();
  }, []);

  // Auto-start camera if requested and supported
  useEffect(() => {
    if (autoStart && isSupported && !isStreaming && permissionStatus !== 'denied') {
      handleStartCamera();
    }
  }, [autoStart, isSupported, permissionStatus]);

  // Handle camera errors
  useEffect(() => {
    if (error && onError) {
      onError(error);
    }
  }, [error, onError]);

  const handleStartCamera = async () => {
    setIsLoading(true);
    
    try {
      await startCamera();
      toast.success('Camera started successfully');
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to start camera';
      toast.error(errorMessage);
      if (onError) {
        onError(errorMessage);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleStopCamera = () => {
    stopCamera();
    toast.success('Camera stopped');
  };

  const handleCapture = () => {
    const imageData = captureImage();
    
    if (imageData) {
      onCapture(imageData);
      toast.success('Image captured successfully');
    } else {
      const errorMessage = 'Failed to capture image';
      toast.error(errorMessage);
      if (onError) {
        onError(errorMessage);
      }
    }
  };

  const handleSwitchCamera = async () => {
    try {
      await switchCamera();
      toast.success(`Switched to ${currentFacingMode === 'user' ? 'back' : 'front'} camera`);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to switch camera';
      toast.error(errorMessage);
    }
  };

  if (!isSupported) {
    return (
      <div className={`flex flex-col items-center justify-center p-8 bg-gray-100 rounded-lg ${className}`}>
        <div className="text-6xl mb-4">📷</div>
        <h3 className="text-lg font-semibold text-gray-700 mb-2">
          Camera Not Supported
        </h3>
        <p className="text-gray-600 text-center">
          Your browser doesn't support camera access. Please use the file upload option instead.
        </p>
      </div>
    );
  }

  if (permissionStatus === 'denied') {
    return (
      <div className={`flex flex-col items-center justify-center p-8 bg-red-50 rounded-lg ${className}`}>
        <div className="text-6xl mb-4">🚫</div>
        <h3 className="text-lg font-semibold text-red-700 mb-2">
          Camera Permission Denied
        </h3>
        <p className="text-red-600 text-center mb-4">
          Please allow camera access in your browser settings to use this feature.
        </p>
        <button
          onClick={() => window.location.reload()}
          className="btn-primary"
        >
          Refresh Page
        </button>
      </div>
    );
  }

  return (
    <div className={`relative bg-black rounded-lg overflow-hidden ${className}`}>
      {/* Video element */}
      <video
        ref={videoRef}
        className="w-full h-full object-cover"
        playsInline
        muted
        style={{ transform: currentFacingMode === 'user' ? 'scaleX(-1)' : 'none' }}
      />

      {/* Hidden canvas for image capture */}
      <canvas
        ref={canvasRef}
        className="hidden"
      />

      {/* Camera overlay */}
      {showOverlay && isStreaming && (
        <CameraOverlay 
          isActive={true}
          guidanceText="Position equation in frame"
        />
      )}

      {/* Loading overlay */}
      {isLoading && (
        <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
          <div className="bg-white rounded-lg p-4 flex items-center gap-3">
            <div className="w-5 h-5 border-2 border-primary-600 border-t-transparent rounded-full animate-spin" />
            <span className="text-gray-700">Starting camera...</span>
          </div>
        </div>
      )}

      {/* Error overlay */}
      {error && (
        <div className="absolute inset-0 bg-red-500/90 flex items-center justify-center text-white p-4">
          <div className="text-center">
            <div className="text-4xl mb-2">⚠️</div>
            <h3 className="text-lg font-semibold mb-2">Camera Error</h3>
            <p className="text-sm">{error}</p>
          </div>
        </div>
      )}

      {/* Camera not streaming - show start button */}
      {!isStreaming && !isLoading && !error && (
        <div className="absolute inset-0 bg-gray-800 flex items-center justify-center">
          <button
            onClick={handleStartCamera}
            className="btn-primary text-lg px-8 py-4"
            disabled={isLoading}
          >
            <span className="mr-2">📷</span>
            Start Camera
          </button>
        </div>
      )}

      {/* Camera controls */}
      {isStreaming && (
        <div className="absolute bottom-4 left-0 right-0 flex justify-center items-center gap-4 px-4">
          {/* Switch camera button */}
          <button
            onClick={handleSwitchCamera}
            className="btn-icon bg-black/50 text-white hover:bg-black/70"
            title="Switch camera"
            aria-label="Switch camera"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>

          {/* Capture button */}
          <button
            onClick={handleCapture}
            className="w-16 h-16 bg-white rounded-full border-4 border-gray-300 hover:border-primary-500 transition-colors duration-200 flex items-center justify-center shadow-lg"
            title="Capture image"
            aria-label="Capture image"
          >
            <div className="w-12 h-12 bg-primary-600 rounded-full" />
          </button>

          {/* Stop camera button */}
          <button
            onClick={handleStopCamera}
            className="btn-icon bg-black/50 text-white hover:bg-black/70"
            title="Stop camera"
            aria-label="Stop camera"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}
    </div>
  );
};

export default CameraCapture;