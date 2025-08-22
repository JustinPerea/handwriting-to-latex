# Backend Development Context

## Project Overview
**Primary References**: 
- `docs/handwriting-latex-roadmap.md` - Complete strategic context and technical architecture
- `orchestrator/project-context.md` - Current implementation focus and integration requirements

## Current Architecture (from roadmap)
- **FastAPI + Python 3.11**: Async/await patterns, automatic OpenAPI documentation
- **PostgreSQL**: JSONB support for confidence scores, reliable persistence
- **Redis**: Caching OCR results, rate limiting, session management
- **Image Processing**: OpenCV + PIL for preprocessing, format normalization

## External APIs Integration

### Mathpix API (Primary OCR Provider)
- **Endpoint**: `https://api.mathpix.com/v3/text`
- **Authentication**: App ID + App Key (environment variables)
- **Rate Limits**: 100 requests/minute, 1000 requests/month (free tier)
- **Cost**: $0.002 per request
- **Request Format**:
```python
{
    "src": "data:image/jpeg;base64,{base64_image}",
    "formats": ["latex_styled", "text"],
    "metadata": {
        "include_geometry": True,
        "include_confidence": True
    }
}
```
- **Response Format**:
```python
{
    "latex_styled": "\\frac{x^2 + 1}{2x}",
    "confidence": 0.92,
    "symbols": [
        {"symbol": "x", "confidence": 0.95, "bbox": [10, 15, 20, 25]},
        {"symbol": "^", "confidence": 0.88, "bbox": [20, 12, 25, 18]}
    ],
    "processing_time_ms": 2340
}
```

### Google Vision API (Fallback Provider)
- **Use Case**: Simple expressions, cost optimization
- **Trigger Conditions**: Mathpix API failure, low complexity images
- **Cost**: $0.0015 per request (33% cheaper)

## Database Schema (from roadmap Phase 1)

### Core Tables for MVP
```sql
-- User management
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    tier VARCHAR(20) DEFAULT 'free',
    edu_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Equation processing history
CREATE TABLE equations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    latex_content TEXT NOT NULL,
    original_image_hash VARCHAR(64) NOT NULL,
    confidence_scores JSONB NOT NULL,
    processing_time_ms INTEGER,
    provider VARCHAR(20) NOT NULL, -- 'mathpix' or 'google'
    created_at TIMESTAMP DEFAULT NOW()
);

-- Processing sessions for rate limiting
CREATE TABLE processing_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    session_date DATE DEFAULT CURRENT_DATE,
    equations_processed INTEGER DEFAULT 0,
    UNIQUE(user_id, session_date)
);

-- API usage tracking
CREATE TABLE api_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    endpoint VARCHAR(100) NOT NULL,
    response_time_ms INTEGER,
    status_code INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Indexes for Performance
```sql
-- Query optimization indexes
CREATE INDEX idx_equations_user_created ON equations(user_id, created_at DESC);
CREATE INDEX idx_equations_image_hash ON equations(image_hash);
CREATE INDEX idx_processing_sessions_user_date ON processing_sessions(user_id, session_date);
CREATE INDEX idx_api_usage_user_created ON api_usage(user_id, created_at);
```

## API Endpoints Design

### Core OCR Processing Endpoint
```python
# POST /api/ocr/process
class OCRRequest(BaseModel):
    image: UploadFile
    user_id: Optional[UUID] = None
    options: Optional[Dict[str, Any]] = None

class OCRResponse(BaseModel):
    success: bool
    latex: str
    confidence_scores: Dict[str, Any]
    processing_time_ms: int
    provider: str
    equation_id: Optional[UUID] = None
    error_message: Optional[str] = None
```

### Error Handling Patterns
```python
class OCRError(Exception):
    pass

class RateLimitError(OCRError):
    pass

class ImageProcessingError(OCRError):
    pass

class ProviderAPIError(OCRError):
    pass
```

## Service Architecture Pattern

### OCR Service Implementation
```python
class OCRService:
    def __init__(self):
        self.mathpix_client = MathpixClient()
        self.google_client = GoogleVisionClient()
        self.redis_client = Redis()
    
    async def process_equation(
        self, 
        image: bytes, 
        user_id: Optional[UUID] = None
    ) -> OCRResult:
        # 1. Image preprocessing and validation
        # 2. Provider selection logic
        # 3. API call with retry logic
        # 4. Response processing and caching
        # 5. Database persistence
        pass
```

### Image Processing Utilities
```python
class ImageProcessor:
    @staticmethod
    def preprocess_image(image: bytes) -> bytes:
        """
        - Resize to optimal dimensions (max 2560px width)
        - Normalize brightness and contrast
        - Convert to grayscale if needed
        - Compress to reduce API costs
        """
        pass
    
    @staticmethod
    def extract_image_hash(image: bytes) -> str:
        """Generate SHA-256 hash for deduplication"""
        pass
    
    @staticmethod
    def analyze_complexity(image: bytes) -> float:
        """Analyze image to determine OCR provider selection"""
        pass
```

## Current State - Week 1 Implementation

### Phase 1A: Basic OCR Service (Day 1)
**Target**: Complete working OCR endpoint

**Implementation Priority**:
1. **FastAPI Application Setup**:
   - Basic app structure with async/await
   - CORS configuration for frontend integration
   - Request/response models with Pydantic
   - Environment variable configuration

2. **Mathpix Integration**:
   - HTTP client with error handling and retries
   - Image upload and base64 encoding
   - Response parsing and validation
   - Basic rate limiting with Redis

3. **Database Integration**:
   - SQLAlchemy models matching schema design
   - Database connection with connection pooling
   - Basic CRUD operations for equations

4. **Image Processing Pipeline**:
   - File upload validation (size, format)
   - Image preprocessing and optimization
   - Hash generation for deduplication

### Success Criteria (Day 1)
- [ ] POST `/api/ocr/process` endpoint functional
- [ ] Successful Mathpix API integration with test images
- [ ] Database persistence of equations and confidence scores
- [ ] Response time <3 seconds for typical equations
- [ ] Proper error handling and logging

### Testing Strategy
```python
# Test cases to implement
def test_mathpix_integration():
    """Test successful API call to Mathpix"""
    pass

def test_image_preprocessing():
    """Test image size and format validation"""
    pass

def test_database_persistence():
    """Test equation storage and retrieval"""
    pass

def test_error_handling():
    """Test graceful failure scenarios"""
    pass
```

## Week 1 Development Environment

### Required Environment Variables
```bash
# Mathpix API credentials
MATHPIX_APP_ID=your_app_id
MATHPIX_APP_KEY=your_app_key

# Database configuration
DATABASE_URL=postgresql://user:password@localhost:5432/handwriting_latex
REDIS_URL=redis://localhost:6379/0

# Application settings
SECRET_KEY=your_secret_key
DEBUG=True
MAX_IMAGE_SIZE=10485760  # 10MB
```

### Dependencies (requirements.txt)
Core packages needed for Week 1 implementation:
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.7
redis==5.0.1
pydantic==2.4.2
httpx==0.25.1
opencv-python==4.8.1.78
pillow==10.0.1
python-multipart==0.0.6
python-dotenv==1.0.0
pytest==7.4.3
pytest-asyncio==0.21.1
```

## Integration Points

### Frontend API Contract
```typescript
// Frontend will call this endpoint
POST /api/ocr/process
Content-Type: multipart/form-data

// Expected response format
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
```

### Redis Caching Strategy
```python
# Cache processed equations by image hash
cache_key = f"equation:{image_hash}"
cache_ttl = 86400  # 24 hours

# Rate limiting per user
rate_limit_key = f"rate_limit:{user_id}:{date}"
rate_limit_max = 100  # requests per day for free tier
```

## Performance Requirements

### Week 1 Performance Targets
- **API Response Time**: <3 seconds end-to-end
- **Image Processing**: <500ms for preprocessing
- **Database Operations**: <100ms for simple queries
- **Concurrent Requests**: Support 10 simultaneous users
- **Error Rate**: <1% for valid requests

### Monitoring and Logging
```python
# Structured logging for debugging
import structlog

logger = structlog.get_logger()

# Log format for operations
logger.info(
    "ocr_request_processed",
    user_id=user_id,
    processing_time_ms=processing_time,
    provider="mathpix",
    confidence=confidence_score
)
```

## Next Development Phases (Post-Week 1)

### Week 2: Advanced Features
- Google Vision API fallback implementation
- Enhanced error correction API endpoints
- User confidence feedback collection

### Week 3: Performance Optimization
- Image processing optimization
- Database query optimization
- Redis caching enhancement
- API response compression

### Week 4: User Management
- JWT authentication implementation
- User registration and login endpoints
- Tier-based rate limiting
- Usage analytics collection

This context provides all necessary information for focused backend development while maintaining clear interfaces with frontend and integration components.