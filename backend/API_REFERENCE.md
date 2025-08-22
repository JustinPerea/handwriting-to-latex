# API Reference Documentation
## Handwriting-to-LaTeX Backend

### Base URL
```
http://localhost:8000/api
```

---

## 🔌 Core Endpoints

### 1. Hybrid OCR Processing (Recommended)

#### `POST /ocr/hybrid-process`

**Purpose**: Process images with enhanced mathematical intelligence and transparency

**Request Format**:
```http
POST /api/ocr/hybrid-process
Content-Type: multipart/form-data

file: [IMAGE_FILE]
context_hint: [OPTIONAL_STRING]
provider: [OPTIONAL_STRING] (default: "mathpix")
```

**Parameters**:
- `file` (required): Image file (JPG, PNG, PDF)
- `context_hint` (optional): Mathematical context ("matrix", "equations", "calculus", etc.)
- `provider` (optional): OCR provider ("mathpix")

**Response Schema**:
```json
{
  "success": boolean,
  "raw_result": {
    "latex": string,
    "confidence": number,
    "processing_time_ms": number
  },
  "enhanced_result": {
    "latex": string,
    "confidence": number,
    "processing_time_ms": number
  },
  "confidence_analysis": {
    "overall_confidence": number,
    "symbol_confidences": [
      {
        "symbol": string,
        "confidence": number,
        "position": [x1, y1, x2, y2]
      }
    ],
    "mathematical_content_score": number
  },
  "corrections_applied": [
    {
      "type": string,
      "stage": string,
      "original_text": string,
      "corrected_text": string,
      "confidence": number,
      "reasoning": string
    }
  ],
  "structural_validation": {
    "is_structurally_valid": boolean,
    "latex_validation": {
      "is_valid": boolean,
      "compilation_warnings_fixed": number,
      "fixes_applied": [string],
      "confidence_score": number
    },
    "compilation_ready": boolean
  },
  "metadata": {
    "processing_time_ms": number,
    "confidence_before": number,
    "confidence_after": number,
    "corrections_count": number,
    "stages_completed": [string],
    "reasoning": [string]
  },
  "recommended_for_use": boolean
}
```

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/ocr/hybrid-process" \
  -F "file=@matrix_example.jpg" \
  -F "context_hint=eigenvalues and matrices" \
  -F "provider=mathpix"
```

**Example Response**:
```json
{
  "success": true,
  "raw_result": {
    "latex": "\\( \\hat{A}=\\left(\\begin{array}{lll}0 & 0 & 0 \\\\ 0 & 1 & 0\\end{array}\\right) \\)",
    "confidence": 0.75,
    "processing_time_ms": 1200
  },
  "enhanced_result": {
    "latex": "\\[\n\\hat{A} = \\begin{bmatrix}0 & 0 & 0 \\\\ 0 & 1 & 0\\end{bmatrix}\n\\]",
    "confidence": 0.92,
    "processing_time_ms": 45
  },
  "corrections_applied": [
    {
      "type": "terminology_correction",
      "stage": "DICTIONARY_CORRECTIONS",
      "original_text": "Ligenvalues",
      "corrected_text": "Eigenvalues",
      "confidence": 0.98,
      "reasoning": "Mathematical term correction from dictionary"
    },
    {
      "type": "latex_post_processing",
      "stage": "LATEX_POST_PROCESSING",
      "original_text": "inline math with array",
      "corrected_text": "display math with bmatrix",
      "confidence": 0.95,
      "reasoning": "Converted to compilation-ready format"
    }
  ],
  "structural_validation": {
    "is_structurally_valid": true,
    "latex_validation": {
      "is_valid": true,
      "compilation_warnings_fixed": 3,
      "fixes_applied": [
        "Converted inline math to display math",
        "Replaced array with bmatrix environment",
        "Added proper math mode wrapping"
      ],
      "confidence_score": 0.95
    },
    "compilation_ready": true
  },
  "recommended_for_use": true
}
```

---

### 2. Standard OCR Processing

#### `POST /ocr/process-image`

**Purpose**: Basic OCR processing without enhancements

**Request Format**:
```http
POST /api/ocr/process-image
Content-Type: multipart/form-data

file: [IMAGE_FILE]
provider: [OPTIONAL_STRING] (default: "mathpix")
```

**Response Schema**:
```json
{
  "success": boolean,
  "result": {
    "latex": string,
    "confidence": number,
    "processing_time_ms": number
  },
  "provider": string,
  "metadata": {
    "image_size": [width, height],
    "file_format": string
  }
}
```

---

### 3. Health Check

#### `GET /health`

**Purpose**: System health and component status

**Response Schema**:
```json
{
  "status": "healthy" | "degraded" | "unhealthy",
  "timestamp": "ISO_DATETIME",
  "components": {
    "database": {
      "status": "healthy" | "unhealthy",
      "response_time_ms": number
    },
    "mathpix_api": {
      "status": "healthy" | "unhealthy",
      "response_time_ms": number
    },
    "redis_cache": {
      "status": "healthy" | "unhealthy",
      "response_time_ms": number
    }
  },
  "version": string,
  "uptime_seconds": number
}
```

---

## 🔧 Error Handling

### Error Response Format
```json
{
  "success": false,
  "error": {
    "code": string,
    "message": string,
    "details": object | null
  },
  "timestamp": "ISO_DATETIME"
}
```

### Common Error Codes

#### `400 - Bad Request`
```json
{
  "success": false,
  "error": {
    "code": "INVALID_REQUEST",
    "message": "No image file provided",
    "details": null
  }
}
```

#### `413 - Payload Too Large`
```json
{
  "success": false,
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "Image file exceeds maximum size of 10MB",
    "details": {
      "max_size_mb": 10,
      "received_size_mb": 15.2
    }
  }
}
```

#### `422 - Unprocessable Entity`
```json
{
  "success": false,
  "error": {
    "code": "UNSUPPORTED_FORMAT",
    "message": "Unsupported image format",
    "details": {
      "supported_formats": ["jpg", "jpeg", "png", "pdf"],
      "received_format": "gif"
    }
  }
}
```

#### `503 - Service Unavailable`
```json
{
  "success": false,
  "error": {
    "code": "MATHPIX_UNAVAILABLE",
    "message": "OCR service temporarily unavailable",
    "details": {
      "retry_after_seconds": 30
    }
  }
}
```

---

## 📊 Processing Stages

### Stage Enumeration
```python
class ProcessingStage(str, Enum):
    CONFIDENCE_ANALYSIS = "confidence_analysis"
    DICTIONARY_CORRECTIONS = "dictionary_corrections"
    SYMBOL_CORRECTIONS = "symbol_corrections"
    LATEX_STRUCTURE_VALIDATION = "latex_structure_validation"
    LATEX_POST_PROCESSING = "latex_post_processing"
    FINAL_VALIDATION = "final_validation"
```

### Correction Types
```python
class CorrectionType(str, Enum):
    TERMINOLOGY = "terminology_correction"
    SYMBOL = "symbol_correction"
    STRUCTURE = "structure_correction"
    LATEX_SYNTAX = "latex_syntax_correction"
    MATH_MODE = "math_mode_correction"
    ENVIRONMENT = "environment_correction"
```

---

## 🎯 Context Hints

### Recommended Context Hints
- `"matrices"` - Matrix operations and eigenvalues
- `"calculus"` - Derivatives, integrals, limits
- `"algebra"` - Equations and algebraic expressions
- `"geometry"` - Geometric formulas and theorems
- `"statistics"` - Statistical notation and formulas
- `"physics"` - Physics equations and constants
- `"chemistry"` - Chemical equations and formulas

### Context Hint Impact
- **Improves accuracy** by 10-15% for domain-specific content
- **Enhances confidence scoring** for relevant mathematical terms
- **Optimizes correction algorithms** for specific notation types

---

## ⚡ Performance Characteristics

### Response Times
- **Hybrid Processing**: 25-50ms (excluding OCR API call)
- **Standard Processing**: 15-25ms (excluding OCR API call)
- **Health Check**: <5ms

### Rate Limits
- **Default**: 100 requests per minute per IP
- **Burst**: Up to 10 concurrent requests
- **Override**: Configurable via Redis

### File Limits
- **Maximum file size**: 10MB
- **Supported formats**: JPG, JPEG, PNG, PDF
- **Maximum dimensions**: 4000x4000 pixels

---

## 🔐 Authentication

### API Key Authentication (Production)
```http
Authorization: Bearer YOUR_API_KEY
```

### Development Mode
- No authentication required for localhost
- API key validation disabled in DEBUG mode

---

## 📝 Usage Examples

### Python Client Example
```python
import requests

def process_handwritten_math(image_path, context=None):
    url = "http://localhost:8000/api/ocr/hybrid-process"
    
    with open(image_path, 'rb') as f:
        files = {'file': f}
        data = {'context_hint': context} if context else {}
        
        response = requests.post(url, files=files, data=data)
        return response.json()

# Usage
result = process_handwritten_math(
    'matrix_homework.jpg', 
    context='eigenvalues and matrices'
)

print(f"LaTeX: {result['enhanced_result']['latex']}")
print(f"Confidence: {result['enhanced_result']['confidence']}")
print(f"Compilation Ready: {result['structural_validation']['compilation_ready']}")
```

### JavaScript Client Example
```javascript
async function processImage(file, contextHint = null) {
    const formData = new FormData();
    formData.append('file', file);
    if (contextHint) {
        formData.append('context_hint', contextHint);
    }
    
    const response = await fetch('http://localhost:8000/api/ocr/hybrid-process', {
        method: 'POST',
        body: formData
    });
    
    return await response.json();
}

// Usage
const fileInput = document.getElementById('imageInput');
const file = fileInput.files[0];

processImage(file, 'matrices')
    .then(result => {
        console.log('Enhanced LaTeX:', result.enhanced_result.latex);
        console.log('Corrections applied:', result.corrections_applied.length);
    })
    .catch(error => console.error('Error:', error));
```

### cURL Examples

#### Basic Image Processing
```bash
curl -X POST "http://localhost:8000/api/ocr/hybrid-process" \
  -F "file=@homework.jpg"
```

#### With Context Hint
```bash
curl -X POST "http://localhost:8000/api/ocr/hybrid-process" \
  -F "file=@matrix_problem.jpg" \
  -F "context_hint=linear algebra matrices"
```

#### Health Check
```bash
curl -X GET "http://localhost:8000/api/health" | jq '.'
```

---

## 🧪 Testing Endpoints

### Test Image Processing
```bash
# Test with provided handwritten matrix sample
curl -X POST "http://localhost:8000/api/ocr/hybrid-process" \
  -F "file=@/path/to/backend/test_images/handwritten/matrices/IMG_1423.JPG" \
  -F "context_hint=matrix eigenvalues"
```

### Validate LaTeX Output
The enhanced result should:
- ✅ Use display math `\[ \]` for complex expressions
- ✅ Convert `array` environments to `bmatrix`
- ✅ Properly balance delimiters
- ✅ Compile without warnings in Overleaf

---

## 📚 Response Field Definitions

### Confidence Scores
- **0.0-0.4**: Low confidence, manual review recommended
- **0.4-0.7**: Medium confidence, minor corrections possible
- **0.7-0.9**: High confidence, likely accurate
- **0.9-1.0**: Very high confidence, highly reliable

### Processing Metadata
- `processing_time_ms`: Time spent in hybrid processing (excludes OCR API)
- `confidence_before`: Initial OCR confidence
- `confidence_after`: Final confidence after enhancements
- `corrections_count`: Number of corrections applied
- `stages_completed`: List of processing stages completed

### LaTeX Validation
- `compilation_warnings_fixed`: Number of Overleaf warnings eliminated
- `fixes_applied`: Human-readable list of LaTeX improvements
- `compilation_ready`: Boolean indicating Overleaf compatibility

---

**🎯 This API provides transparent, intelligent handwriting-to-LaTeX conversion with publication-ready output quality.**