import { useState, useCallback } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { processImageHybrid } from '../services/api';
import { HybridOCRResponse, ProcessingState, ContextHint } from '../types/api';
import toast from 'react-hot-toast';

interface UseOCROptions {
  onSuccess?: (result: HybridOCRResponse) => void;
  onError?: (error: Error) => void;
  onProgress?: (progress: number) => void;
}

interface UseOCRReturn {
  processImage: (file: File, contextHint?: ContextHint) => Promise<void>;
  isLoading: boolean;
  isError: boolean;
  error: Error | null;
  result: HybridOCRResponse | null;
  progress: number;
  processingState: ProcessingState;
  reset: () => void;
}

/**
 * useOCR Hook
 * 
 * Handles OCR processing with React Query integration
 * Provides loading states, error handling, and progress tracking
 */
export const useOCR = (options: UseOCROptions = {}): UseOCRReturn => {
  const { onSuccess, onError, onProgress } = options;
  const queryClient = useQueryClient();
  
  const [progress, setProgress] = useState(0);
  const [processingState, setProcessingState] = useState<ProcessingState>(ProcessingState.IDLE);
  const [result, setResult] = useState<HybridOCRResponse | null>(null);

  const mutation = useMutation({
    mutationFn: async ({ file, contextHint }: { file: File; contextHint?: ContextHint }) => {
      setProcessingState(ProcessingState.UPLOADING);
      setProgress(0);
      
      const response = await processImageHybrid(
        file, 
        contextHint,
        (uploadProgress) => {
          setProgress(uploadProgress);
          if (onProgress) {
            onProgress(uploadProgress);
          }
          
          if (uploadProgress >= 100) {
            setProcessingState(ProcessingState.PROCESSING);
          }
        }
      );
      
      return response;
    },
    onSuccess: (data) => {
      setProcessingState(ProcessingState.COMPLETE);
      setProgress(100);
      setResult(data);
      
      // Show success message
      if (data.recommended_for_use) {
        toast.success('OCR processing completed successfully!');
      } else {
        toast.success('OCR completed - review recommended');
      }
      
      if (onSuccess) {
        onSuccess(data);
      }
      
      // Invalidate any related queries
      queryClient.invalidateQueries({ queryKey: ['ocr'] });
    },
    onError: (error: Error) => {
      setProcessingState(ProcessingState.ERROR);
      setProgress(0);
      setResult(null);
      
      toast.error(error.message || 'OCR processing failed');
      
      if (onError) {
        onError(error);
      }
    },
  });

  const processImage = useCallback(async (file: File, contextHint?: ContextHint) => {
    return mutation.mutateAsync({ file, contextHint });
  }, [mutation]);

  const reset = useCallback(() => {
    setProgress(0);
    setProcessingState(ProcessingState.IDLE);
    setResult(null);
    mutation.reset();
  }, [mutation]);

  return {
    processImage,
    isLoading: mutation.isPending,
    isError: mutation.isError,
    error: mutation.error,
    result,
    progress,
    processingState,
    reset,
  };
};