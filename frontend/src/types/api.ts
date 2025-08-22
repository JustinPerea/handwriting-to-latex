// API Types for Hybrid OCR System Integration
// Matches backend schemas from BACKEND_DOCUMENTATION.md

export interface SymbolConfidence {
  symbol: string;
  confidence: number;
  position: [number, number, number, number]; // [x1, y1, x2, y2]
}

export interface ConfidenceAnalysis {
  overall_confidence: number;
  symbol_confidences: SymbolConfidence[];
  mathematical_content_score: number;
}

export interface OCRResult {
  latex: string;
  confidence: number;
  processing_time_ms: number;
}

export interface Correction {
  type: string;
  stage: string;
  original_text: string;
  corrected_text: string;
  confidence: number;
  reasoning: string;
}

export interface LaTeXIssue {
  issue_type: string;
  position: [number, number];
  description: string;
  original_text: string;
  suggested_fix: string;
  severity: string;
  auto_fixable: boolean;
}

export interface LaTeXValidationResult {
  is_valid: boolean;
  issues: LaTeXIssue[];
  corrected_latex: string;
  confidence_score: number;
  compilation_warnings_fixed: number;
  fixes_applied: string[];
  compilation_readiness: Record<string, boolean>;
}

export interface StructuralValidation {
  is_structurally_valid: boolean;
  latex_validation?: LaTeXValidationResult;
  compilation_ready: boolean;
}

export interface ProcessingMetadata {
  processing_time_ms: number;
  confidence_before: number;
  confidence_after: number;
  corrections_count: number;
  stages_completed: string[];
  reasoning: string[];
}

export interface HybridOCRResponse {
  success: boolean;
  raw_result: OCRResult;
  enhanced_result: OCRResult;
  confidence_analysis: ConfidenceAnalysis;
  corrections_applied: Correction[];
  structural_validation: StructuralValidation;
  metadata: ProcessingMetadata;
  recommended_for_use: boolean;
}

export interface ApiError {
  success: false;
  error: {
    code: string;
    message: string;
    details?: any;
  };
  timestamp: string;
}

export interface HealthCheckResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  timestamp: string;
  components: {
    database: {
      status: 'healthy' | 'unhealthy';
      response_time_ms: number;
    };
    mathpix_api: {
      status: 'healthy' | 'unhealthy';
      response_time_ms: number;
    };
    redis_cache?: {
      status: 'healthy' | 'unhealthy';
      response_time_ms: number;
    };
  };
  version: string;
  uptime_seconds: number;
}

// Processing states for UI
export enum ProcessingState {
  IDLE = 'idle',
  UPLOADING = 'uploading',
  PROCESSING = 'processing',
  COMPLETE = 'complete',
  ERROR = 'error'
}

// Confidence levels for UI styling
export enum ConfidenceLevel {
  HIGH = 'high',
  MEDIUM = 'medium',
  LOW = 'low'
}

// Context hints for better OCR processing
export type ContextHint = 
  | 'matrices'
  | 'calculus'
  | 'algebra'
  | 'geometry'
  | 'statistics'
  | 'physics'
  | 'chemistry'
  | 'general';