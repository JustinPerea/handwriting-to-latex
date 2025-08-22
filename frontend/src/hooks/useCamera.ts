import { useState, useRef, useCallback, useEffect } from 'react';

interface CameraConstraints {
  width: { ideal: number; max: number };
  height: { ideal: number; max: number };
  facingMode: 'user' | 'environment';
}

interface CameraHookReturn {
  videoRef: React.RefObject<HTMLVideoElement>;
  canvasRef: React.RefObject<HTMLCanvasElement>;
  isStreaming: boolean;
  isSupported: boolean;
  error: string | null;
  startCamera: () => Promise<void>;
  stopCamera: () => void;
  captureImage: () => string | null;
  switchCamera: () => Promise<void>;
  currentFacingMode: 'user' | 'environment';
}

/**
 * useCamera Hook
 * 
 * Provides camera functionality with MediaStream API
 * Includes automatic permission handling and device switching
 */
export const useCamera = (): CameraHookReturn => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  
  const [isStreaming, setIsStreaming] = useState(false);
  const [isSupported, setIsSupported] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentFacingMode, setCurrentFacingMode] = useState<'user' | 'environment'>('environment');

  // Check camera support on mount
  useEffect(() => {
    const checkSupport = () => {
      const hasMediaDevices = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
      setIsSupported(hasMediaDevices);
      
      if (!hasMediaDevices) {
        setError('Camera not supported in this browser');
      }
    };

    checkSupport();
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const getConstraints = useCallback((facingMode: 'user' | 'environment'): MediaStreamConstraints => {
    const constraints: CameraConstraints = {
      width: { ideal: 1920, max: 2560 },
      height: { ideal: 1080, max: 1440 },
      facingMode,
    };

    return {
      video: constraints,
      audio: false,
    };
  }, []);

  const startCamera = useCallback(async (): Promise<void> => {
    if (!isSupported) {
      throw new Error('Camera not supported');
    }

    try {
      setError(null);
      
      // Stop existing stream
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }

      const constraints = getConstraints(currentFacingMode);
      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      
      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        
        // Wait for video to load
        await new Promise<void>((resolve, reject) => {
          const video = videoRef.current!;
          
          const onLoadedMetadata = () => {
            video.removeEventListener('loadedmetadata', onLoadedMetadata);
            video.removeEventListener('error', onError);
            setIsStreaming(true);
            resolve();
          };

          const onError = (event: Event) => {
            video.removeEventListener('loadedmetadata', onLoadedMetadata);
            video.removeEventListener('error', onError);
            reject(new Error('Failed to load video'));
          };

          video.addEventListener('loadedmetadata', onLoadedMetadata);
          video.addEventListener('error', onError);
          
          video.play().catch(reject);
        });
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to start camera';
      setError(errorMessage);
      setIsStreaming(false);
      throw new Error(errorMessage);
    }
  }, [isSupported, currentFacingMode, getConstraints]);

  const stopCamera = useCallback((): void => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setIsStreaming(false);
    setError(null);
  }, []);

  const captureImage = useCallback((): string | null => {
    if (!isStreaming || !videoRef.current || !canvasRef.current) {
      return null;
    }

    try {
      const video = videoRef.current;
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');

      if (!ctx) {
        throw new Error('Cannot get canvas context');
      }

      // Set canvas dimensions to match video
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      // Draw video frame to canvas
      ctx.drawImage(video, 0, 0);

      // Convert to base64 JPEG with good quality
      return canvas.toDataURL('image/jpeg', 0.8);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to capture image';
      setError(errorMessage);
      return null;
    }
  }, [isStreaming]);

  const switchCamera = useCallback(async (): Promise<void> => {
    if (!isStreaming) {
      return;
    }

    try {
      const newFacingMode = currentFacingMode === 'user' ? 'environment' : 'user';
      setCurrentFacingMode(newFacingMode);
      
      // Restart camera with new facing mode
      await startCamera();
    } catch (err) {
      // If switching fails, try to restore original camera
      try {
        await startCamera();
      } catch (restoreErr) {
        const errorMessage = 'Failed to switch camera and restore original';
        setError(errorMessage);
        throw new Error(errorMessage);
      }
      
      const errorMessage = err instanceof Error ? err.message : 'Failed to switch camera';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, [isStreaming, currentFacingMode, startCamera]);

  return {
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
  };
};