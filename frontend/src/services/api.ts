import { 
  HybridOCRResponse, 
  ApiError, 
  HealthCheckResponse, 
  ContextHint 
} from '../types/api';

// Environment-based API URL configuration
const getApiBaseUrl = (): string => {
  // In development, use local backend
  if (import.meta.env.DEV) {
    return import.meta.env.VITE_API_BASE_URL || '/api';
  }
  
  // In production, use environment variable or fallback to relative URL
  return import.meta.env.VITE_PROD_API_BASE_URL || '/api';
};

const API_BASE_URL = getApiBaseUrl();

class ApiError extends Error {
  constructor(
    message: string, 
    public status: number, 
    public code?: string,
    public details?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async makeRequest<T>(
    endpoint: string, 
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    
    try {
      const response = await fetch(url, {
        ...options,
        headers: {
          ...options.headers,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        const error = data as ApiError;
        throw new ApiError(
          error.error?.message || 'API request failed',
          response.status,
          error.error?.code,
          error.error?.details
        );
      }

      return data as T;
    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }
      
      // Network or other errors
      throw new ApiError(
        'Network error or server unavailable',
        0,
        'NETWORK_ERROR'
      );
    }
  }

  /**
   * Process image using hybrid OCR with enhanced mathematical intelligence
   * This is the recommended endpoint for production use
   */
  async processImageHybrid(
    file: File, 
    contextHint?: ContextHint,
    onProgress?: (progress: number) => void
  ): Promise<HybridOCRResponse> {
    const formData = new FormData();
    formData.append('file', file);
    
    if (contextHint) {
      formData.append('context_hint', contextHint);
    }
    
    formData.append('provider', 'mathpix');

    // Create XMLHttpRequest for progress tracking
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      
      if (onProgress) {
        xhr.upload.addEventListener('progress', (event) => {
          if (event.lengthComputable) {
            const progress = (event.loaded / event.total) * 100;
            onProgress(progress);
          }
        });
      }

      xhr.addEventListener('load', () => {
        try {
          const response = JSON.parse(xhr.responseText);
          
          if (xhr.status >= 200 && xhr.status < 300) {
            resolve(response as HybridOCRResponse);
          } else {
            const error = response as ApiError;
            reject(new ApiError(
              error.error?.message || 'Processing failed',
              xhr.status,
              error.error?.code,
              error.error?.details
            ));
          }
        } catch (parseError) {
          reject(new ApiError(
            'Invalid response from server',
            xhr.status,
            'PARSE_ERROR'
          ));
        }
      });

      xhr.addEventListener('error', () => {
        reject(new ApiError(
          'Network error during upload',
          0,
          'NETWORK_ERROR'
        ));
      });

      xhr.addEventListener('timeout', () => {
        reject(new ApiError(
          'Request timeout',
          0,
          'TIMEOUT_ERROR'
        ));
      });

      xhr.open('POST', `${this.baseUrl}/ocr/hybrid-process`);
      xhr.timeout = 60000; // 60 second timeout
      xhr.send(formData);
    });
  }

  /**
   * Basic OCR processing without enhancements
   * Use for comparison or when hybrid processing is not needed
   */
  async processImageBasic(file: File): Promise<HybridOCRResponse> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('provider', 'mathpix');

    return this.makeRequest<HybridOCRResponse>('/ocr/process-image', {
      method: 'POST',
      body: formData,
    });
  }

  /**
   * Check system health and component status
   */
  async checkHealth(): Promise<HealthCheckResponse> {
    return this.makeRequest<HealthCheckResponse>('/health');
  }

  /**
   * Validate file before processing
   */
  validateFile(file: File): { valid: boolean; error?: string } {
    const maxSize = 10 * 1024 * 1024; // 10MB
    const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf'];
    
    if (file.size > maxSize) {
      return {
        valid: false,
        error: `File size must be less than ${maxSize / 1024 / 1024}MB`
      };
    }

    if (!allowedTypes.includes(file.type)) {
      return {
        valid: false,
        error: 'File must be a JPEG, PNG, or PDF'
      };
    }

    return { valid: true };
  }

  /**
   * Convert file to base64 for preview or caching
   */
  async fileToBase64(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      
      reader.onload = () => {
        if (typeof reader.result === 'string') {
          resolve(reader.result);
        } else {
          reject(new Error('Failed to convert file to base64'));
        }
      };
      
      reader.onerror = () => {
        reject(new Error('Failed to read file'));
      };
      
      reader.readAsDataURL(file);
    });
  }

  /**
   * Compress image for faster processing (optional optimization)
   */
  async compressImage(file: File, maxWidth: number = 2000): Promise<File> {
    return new Promise((resolve) => {
      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d');
      const img = new Image();
      
      img.onload = () => {
        // Calculate new dimensions
        const ratio = Math.min(maxWidth / img.width, maxWidth / img.height);
        const newWidth = img.width * ratio;
        const newHeight = img.height * ratio;
        
        canvas.width = newWidth;
        canvas.height = newHeight;
        
        // Draw and compress
        ctx?.drawImage(img, 0, 0, newWidth, newHeight);
        
        canvas.toBlob(
          (blob) => {
            if (blob) {
              const compressedFile = new File([blob], file.name, {
                type: 'image/jpeg',
                lastModified: Date.now(),
              });
              resolve(compressedFile);
            } else {
              resolve(file); // Fallback to original
            }
          },
          'image/jpeg',
          0.8 // 80% quality
        );
      };
      
      img.onerror = () => {
        resolve(file); // Fallback to original
      };
      
      img.src = URL.createObjectURL(file);
    });
  }
}

// Singleton instance
export const apiClient = new ApiClient();

// Export individual functions for easier testing
export const {
  processImageHybrid,
  processImageBasic,
  checkHealth,
  validateFile,
  fileToBase64,
  compressImage
} = apiClient;

export { ApiError };