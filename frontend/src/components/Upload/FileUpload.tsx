import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { validateFile } from '../../services/api';
import toast from 'react-hot-toast';

interface FileUploadProps {
  onFileSelect: (file: File) => void;
  onError?: (error: string) => void;
  className?: string;
  accept?: string[];
  maxSize?: number;
  multiple?: boolean;
  disabled?: boolean;
}

/**
 * FileUpload Component
 * 
 * Drag-and-drop file upload with validation and preview
 * Serves as fallback for devices without camera support
 */
const FileUpload: React.FC<FileUploadProps> = ({
  onFileSelect,
  onError,
  className = '',
  accept = ['image/jpeg', 'image/jpg', 'image/png', 'application/pdf'],
  maxSize = 10 * 1024 * 1024, // 10MB
  multiple = false,
  disabled = false,
}) => {
  const [preview, setPreview] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
    // Handle rejected files
    if (rejectedFiles.length > 0) {
      const rejection = rejectedFiles[0];
      let errorMessage = 'Invalid file';
      
      if (rejection.errors.some((e: any) => e.code === 'file-too-large')) {
        errorMessage = `File too large. Maximum size is ${maxSize / 1024 / 1024}MB`;
      } else if (rejection.errors.some((e: any) => e.code === 'file-invalid-type')) {
        errorMessage = 'Invalid file type. Please use JPEG, PNG, or PDF files';
      }
      
      toast.error(errorMessage);
      if (onError) {
        onError(errorMessage);
      }
      return;
    }

    // Handle accepted files
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      
      // Additional validation
      const validation = validateFile(file);
      if (!validation.valid) {
        toast.error(validation.error || 'Invalid file');
        if (onError) {
          onError(validation.error || 'Invalid file');
        }
        return;
      }

      // Create preview for images
      if (file.type.startsWith('image/')) {
        const previewUrl = URL.createObjectURL(file);
        setPreview(previewUrl);
      } else {
        setPreview(null);
      }

      onFileSelect(file);
      toast.success('File selected successfully');
    }
  }, [maxSize, onFileSelect, onError]);

  const {
    getRootProps,
    getInputProps,
    isDragActive,
    isDragAccept,
    isDragReject,
  } = useDropzone({
    onDrop,
    accept: accept.reduce((acc, type) => ({ ...acc, [type]: [] }), {}),
    maxSize,
    multiple,
    disabled,
    onDragEnter: () => setDragActive(true),
    onDragLeave: () => setDragActive(false),
  });

  const clearPreview = () => {
    if (preview) {
      URL.revokeObjectURL(preview);
      setPreview(null);
    }
  };

  const getDropzoneClass = () => {
    let classes = 'dropzone';
    
    if (isDragActive || dragActive) {
      classes += ' active';
    }
    
    if (isDragReject) {
      classes += ' reject';
    }
    
    if (disabled) {
      classes += ' opacity-50 cursor-not-allowed';
    }
    
    return classes;
  };

  return (
    <div className={`space-y-4 ${className}`}>
      {/* Main dropzone */}
      <div
        {...getRootProps()}
        className={`${getDropzoneClass()} p-8 text-center cursor-pointer transition-all duration-200`}
      >
        <input {...getInputProps()} />
        
        <div className="space-y-4">
          {/* Upload icon */}
          <div className="flex justify-center">
            {isDragActive ? (
              <div className="w-16 h-16 text-primary-500">
                <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
              </div>
            ) : (
              <div className="w-16 h-16 text-gray-400">
                <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
              </div>
            )}
          </div>
          
          {/* Upload text */}
          <div>
            <h3 className="text-lg font-semibold text-gray-700 mb-2">
              {isDragActive ? 'Drop your file here' : 'Upload equation image'}
            </h3>
            <p className="text-gray-600 mb-1">
              Drag and drop your image here, or click to browse
            </p>
            <p className="text-sm text-gray-500">
              JPEG, PNG, or PDF • Max {maxSize / 1024 / 1024}MB
            </p>
          </div>
          
          {/* Browse button */}
          {!isDragActive && (
            <button
              type="button"
              className="btn-primary"
              disabled={disabled}
            >
              Browse Files
            </button>
          )}
        </div>
      </div>

      {/* File preview */}
      {preview && (
        <div className="relative bg-white border border-gray-200 rounded-lg p-4">
          <div className="flex items-start gap-4">
            {/* Image preview */}
            <div className="flex-shrink-0">
              <img
                src={preview}
                alt="Preview"
                className="w-20 h-20 object-cover rounded-lg border border-gray-200"
              />
            </div>
            
            {/* File info */}
            <div className="flex-1 min-w-0">
              <h4 className="text-sm font-medium text-gray-900 truncate">
                Image selected
              </h4>
              <p className="text-sm text-gray-600">
                Ready to process
              </p>
            </div>
            
            {/* Remove button */}
            <button
              onClick={clearPreview}
              className="flex-shrink-0 p-1 text-gray-400 hover:text-red-500 transition-colors"
              title="Remove file"
              aria-label="Remove file"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* Upload tips */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h4 className="text-sm font-medium text-blue-800 mb-2">
          📝 Tips for better results:
        </h4>
        <ul className="text-sm text-blue-700 space-y-1">
          <li>• Use good lighting and avoid shadows</li>
          <li>• Keep equations clear and well-spaced</li>
          <li>• Avoid blurry or tilted images</li>
          <li>• Crop to focus on the equation area</li>
        </ul>
      </div>

      {/* Error state */}
      {isDragReject && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
          <div className="text-red-600">
            <svg className="w-8 h-8 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-sm font-medium">Invalid file type or size</p>
            <p className="text-xs">Please use JPEG, PNG, or PDF files under {maxSize / 1024 / 1024}MB</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default FileUpload;