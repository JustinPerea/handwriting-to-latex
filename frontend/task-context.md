# Frontend Development Context

## Project Overview
**Primary References**: 
- `docs/handwriting-latex-roadmap.md` - Complete strategic context and business requirements
- `docs/handwriting-latex-ux-features.md` - CRITICAL UX research and implementation patterns
- `orchestrator/project-context.md` - Current implementation focus

## Technology Stack (from roadmap)
- **React 18 + TypeScript**: Strict mode enabled, modern hooks patterns
- **Tailwind CSS**: Mobile-first responsive design system
- **Vite**: Build tooling with PWA plugin for installable app
- **KaTeX**: LaTeX rendering for mathematical equations
- **React Query**: Server state management and caching

## UX Research Implementation Requirements (CRITICAL - from features doc)

### Size-Based Confidence Visualization (TOP PRIORITY)
**Research Finding**: 73% student preference for size over color indicators
**Implementation Requirements**:

```css
/* Confidence level styling - EXACT implementation required */
.confidence-high { 
  font-size: 16px; 
  opacity: 1.0; 
}
.confidence-medium { 
  font-size: 14.4px; 
  opacity: 0.9; 
  border-bottom: 2px solid #F59E0B; 
}
.confidence-low { 
  font-size: 12.8px; 
  opacity: 0.8; 
  border-bottom: 2px dotted #EF4444; 
}
```

**React Component Pattern**:
```tsx
interface ConfidenceTextProps {
  text: string;
  confidence: number;
  onClick?: () => void;
}

const ConfidenceText: React.FC<ConfidenceTextProps> = ({ 
  text, 
  confidence, 
  onClick 
}) => {
  const getConfidenceClass = (confidence: number) => {
    if (confidence >= 0.85) return 'confidence-high';
    if (confidence >= 0.60) return 'confidence-medium';
    return 'confidence-low';
  };

  return (
    <span 
      className={`cursor-pointer transition-all ${getConfidenceClass(confidence)}`}
      onClick={onClick}
      role="button"
      aria-label={`Confidence: ${Math.round(confidence * 100)}%`}
    >
      {text}
    </span>
  );
};
```

### Mobile-First Layout Patterns (from UX research)
**Research Finding**: Vertical split performs 40% better than side-by-side on mobile

**Implementation Requirements**:
```tsx
// Mobile-first responsive layout - EXACT implementation required
const MainLayout: React.FC = () => (
  <div className="flex flex-col md:flex-row h-screen">
    {/* LaTeX Preview - 40% on mobile, 50% on desktop */}
    <div className="h-2/5 md:h-full md:w-1/2 bg-gray-50 overflow-y-auto">
      <LaTeXPreview />
    </div>
    
    {/* Editing Area - 60% on mobile, 50% on desktop */}
    <div className="h-3/5 md:h-full md:w-1/2 flex flex-col">
      <div className="flex-1 p-4">
        <LaTeXEditor />
      </div>
      <div className="p-4 border-t">
        <ActionButtons />
      </div>
    </div>
  </div>
);
```

**Touch Target Requirements**:
- Minimum 44px for all interactive elements
- 8px spacing between touch targets
- Visual feedback on touch (hover/active states)

### Processing State UX (from UX research)
**Research Finding**: Skeleton screens perceived 30% faster than spinners

**Implementation Requirements**:
```tsx
// Skeleton screen component - NOT spinners
const SkeletonEquation: React.FC = () => (
  <div className="animate-pulse space-y-3 p-4">
    <div className="h-8 bg-gray-200 rounded w-3/4"></div>
    <div className="h-6 bg-gray-200 rounded w-1/2"></div>
    <div className="h-8 bg-gray-200 rounded w-2/3"></div>
  </div>
);

// Progressive disclosure pattern
const ProcessingStates = {
  UPLOADING: 'skeleton',
  PROCESSING: 'progressive',
  COMPLETE: 'result',
  ERROR: 'error'
};
```

## Camera Capture Requirements (from roadmap)

### MediaStream API Implementation
```tsx
interface CameraHookReturn {
  videoRef: React.RefObject<HTMLVideoElement>;
  canvasRef: React.RefObject<HTMLCanvasElement>;
  isStreaming: boolean;
  error: string | null;
  startCamera: () => Promise<void>;
  stopCamera: () => void;
  captureImage: () => string | null; // returns base64
}

const useCamera = (): CameraHookReturn => {
  // Implementation with ideal resolution: 1920px, max: 2560px
  const constraints = {
    video: {
      width: { ideal: 1920, max: 2560 },
      height: { ideal: 1080, max: 1440 },
      facingMode: 'environment' // Back camera preferred
    }
  };
  // ... implementation
};
```

### Camera Overlay Component (from UX research)
**Research Finding**: Semi-transparent guides increase capture success by 60%
```tsx
const CameraOverlay: React.FC = () => (
  <div className="absolute inset-0 pointer-events-none">
    {/* Equation guide frame */}
    <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 
                    border-2 border-white/50 rounded-lg w-80 h-32 bg-black/10">
      <span className="text-white/80 text-sm absolute -top-6 left-0">
        Position equation here
      </span>
    </div>
    
    {/* Focus indicator */}
    <div className="absolute top-4 right-4">
      <div className="w-6 h-6 border-2 border-white/70 rounded-full" />
    </div>
  </div>
);
```

## Component Architecture (from roadmap)

### Directory Structure
```
src/
├── components/
│   ├── Camera/
│   │   ├── CameraCapture.tsx
│   │   ├── CameraOverlay.tsx
│   │   └── FileUploadFallback.tsx
│   ├── LaTeX/
│   │   ├── LaTeXPreview.tsx
│   │   ├── LaTeXEditor.tsx
│   │   └── ConfidenceIndicator.tsx
│   ├── Processing/
│   │   ├── SkeletonLoader.tsx
│   │   ├── ProcessingState.tsx
│   │   └── ErrorMessage.tsx
│   └── Layout/
│       ├── MobileLayout.tsx
│       ├── DesktopLayout.tsx
│       └── ResponsiveContainer.tsx
├── pages/
│   ├── Home/
│   │   └── HomePage.tsx
│   ├── Capture/
│   │   └── CapturePage.tsx
│   └── Edit/
│       └── EditPage.tsx
├── hooks/
│   ├── useCamera.ts
│   ├── useOCR.ts
│   ├── useLocalStorage.ts
│   └── useResponsive.ts
├── services/
│   ├── api.ts
│   ├── mathpix.ts
│   └── storage.ts
└── utils/
    ├── image-processing.ts
    ├── latex-parsing.ts
    └── validation.ts
```

### API Integration Layer
```tsx
// API service for backend communication
interface OCRResponse {
  success: boolean;
  latex: string;
  confidence_scores: {
    overall: number;
    symbols: Array<{
      symbol: string;
      confidence: number;
      position: [number, number, number, number];
    }>;
  };
  processing_time_ms: number;
  equation_id?: string;
  error_message?: string;
}

const useOCR = () => {
  const processImage = async (imageFile: File): Promise<OCRResponse> => {
    const formData = new FormData();
    formData.append('image', imageFile);
    
    const response = await fetch('/api/ocr/process', {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return response.json();
  };

  return { processImage };
};
```

## Week 1 Implementation Plan

### Day 2: Camera Capture Component
**Target**: Complete camera interface with fallback

**Implementation Priority**:
1. **Camera Permission Handling**:
   ```tsx
   const requestCameraPermission = async (): Promise<boolean> => {
     try {
       const stream = await navigator.mediaDevices.getUserMedia({ video: true });
       stream.getTracks().forEach(track => track.stop());
       return true;
     } catch (error) {
       console.warn('Camera permission denied:', error);
       return false;
     }
   };
   ```

2. **Live Viewfinder Implementation**:
   - Video element with proper aspect ratio
   - Overlay with equation guide frames
   - Auto-focus indicators and manual controls

3. **Image Capture Logic**:
   ```tsx
   const captureImage = (): string | null => {
     if (!videoRef.current || !canvasRef.current) return null;
     
     const video = videoRef.current;
     const canvas = canvasRef.current;
     const ctx = canvas.getContext('2d');
     
     canvas.width = video.videoWidth;
     canvas.height = video.videoHeight;
     
     ctx?.drawImage(video, 0, 0);
     
     return canvas.toDataURL('image/jpeg', 0.8);
   };
   ```

4. **File Upload Fallback**:
   - Drag-and-drop interface
   - File type validation (jpg, png, webp)
   - Size validation (max 10MB)
   - Preview functionality

### Day 3: LaTeX Display Component  
**Target**: LaTeX rendering with confidence highlighting

**Implementation Priority**:
1. **KaTeX Integration**:
   ```tsx
   import 'katex/dist/katex.min.css';
   import katex from 'katex';

   const LaTeXPreview: React.FC<{ latex: string; confidence?: any }> = ({ 
     latex, 
     confidence 
   }) => {
     const [html, setHtml] = useState('');

     useEffect(() => {
       try {
         const rendered = katex.renderToString(latex, {
           throwOnError: false,
           displayMode: true
         });
         setHtml(rendered);
       } catch (error) {
         setHtml(`Error rendering LaTeX: ${error.message}`);
       }
     }, [latex]);

     return (
       <div 
         className="latex-preview p-4"
         dangerouslySetInnerHTML={{ __html: html }}
       />
     );
   };
   ```

2. **Confidence Overlay System**:
   - Parse confidence scores from API response
   - Map symbol positions to DOM elements
   - Apply size-based styling dynamically
   - Handle click events for error correction

3. **Editable LaTeX Text Area**:
   ```tsx
   const LaTeXEditor: React.FC = () => {
     const [latex, setLatex] = useState('');
     const [isDirty, setIsDirty] = useState(false);

     return (
       <div className="flex flex-col h-full">
         <textarea
           value={latex}
           onChange={(e) => {
             setLatex(e.target.value);
             setIsDirty(true);
           }}
           className="flex-1 p-3 border rounded-lg font-mono text-sm resize-none"
           placeholder="LaTeX will appear here..."
         />
         <div className="flex gap-2 mt-3">
           <button className="px-4 py-2 bg-blue-500 text-white rounded-lg">
             Copy LaTeX
           </button>
           <button className="px-4 py-2 border rounded-lg">
             Reset
           </button>
         </div>
       </div>
     );
   };
   ```

4. **Copy to Clipboard Functionality**:
   ```tsx
   const copyToClipboard = async (text: string) => {
     try {
       await navigator.clipboard.writeText(text);
       // Show toast notification
     } catch (error) {
       // Fallback for older browsers
       const textArea = document.createElement('textarea');
       textArea.value = text;
       document.body.appendChild(textArea);
       textArea.select();
       document.execCommand('copy');
       document.body.removeChild(textArea);
     }
   };
   ```

## Current State - Week 1 Focus

### Success Criteria (Days 2-3)
- [ ] Camera capture working on mobile and desktop browsers
- [ ] File upload fallback for unsupported devices
- [ ] KaTeX integration rendering mathematical equations correctly
- [ ] Size-based confidence visualization implemented exactly per UX research
- [ ] Mobile-responsive layout with vertical split on mobile
- [ ] Copy to clipboard functionality working
- [ ] Error handling for unsupported browsers/devices

### Performance Requirements
- **Initial Load Time**: <2 seconds on 3G
- **Camera Permission Request**: <1 second response
- **Image Capture**: <500ms from tap to capture
- **LaTeX Rendering**: <300ms for typical equations
- **Confidence Highlighting**: <100ms to apply after API response

### Browser Compatibility
- **Primary Targets**: Chrome 90+, Safari 14+, Firefox 88+
- **Mobile**: iOS Safari 14+, Chrome Mobile 90+
- **Fallbacks**: File upload for camera API limitations
- **Progressive Enhancement**: Core functionality works without camera

### Accessibility Requirements
```tsx
// Screen reader support for confidence levels
const ConfidenceText: React.FC = ({ text, confidence }) => (
  <span
    aria-label={`${text}, confidence ${Math.round(confidence * 100)} percent`}
    role="button"
    tabIndex={0}
  >
    {text}
  </span>
);

// Keyboard navigation support
const handleKeyPress = (e: KeyboardEvent) => {
  if (e.key === 'Enter' || e.key === ' ') {
    handleClick();
  }
};
```

## Integration with Backend

### API Contract (matching backend task-context.md)
```typescript
// Request to POST /api/ocr/process
const processEquation = async (imageFile: File) => {
  const formData = new FormData();
  formData.append('image', imageFile);
  
  const response = await fetch('/api/ocr/process', {
    method: 'POST',
    body: formData,
  });
  
  return response.json() as OCRResponse;
};
```

### Error Handling Strategy
```tsx
const OCRErrorBoundary: React.FC = ({ children }) => {
  return (
    <ErrorBoundary
      fallback={({ error, resetErrorBoundary }) => (
        <div className="text-center p-8">
          <h2 className="text-xl font-semibold text-red-600 mb-4">
            Processing Error
          </h2>
          <p className="text-gray-600 mb-4">
            {error.message || 'Something went wrong processing your equation.'}
          </p>
          <button
            onClick={resetErrorBoundary}
            className="px-4 py-2 bg-blue-500 text-white rounded-lg"
          >
            Try Again
          </button>
        </div>
      )}
    >
      {children}
    </ErrorBoundary>
  );
};
```

This frontend context provides all necessary UX research implementation details and technical specifications for building the student-focused interface that differentiates our product from competitors.