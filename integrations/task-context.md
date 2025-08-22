# Integration Development Context

## Project Overview
**Primary References**: 
- `docs/handwriting-latex-roadmap.md` - Complete integration strategy and timeline
- `docs/handwriting-latex-ux-features.md` - Integration UX patterns and student platform priorities
- `orchestrator/project-context.md` - Current implementation focus

## Integration Priorities (from UX research)

### Week 1: Core OCR Integration
**Priority**: Mathpix API service integration with intelligent fallback system

### Weeks 7-8: Student Platform Integrations (based on platform usage)
1. **Notion API** (1M+ student users) - Top priority
2. **Google Docs** (Universal academic platform) - High priority  
3. **Overleaf** (LaTeX editor) - High priority
4. **Canvas/Blackboard LMS** - Medium priority

### Week 4+: Authentication Integration
- OAuth providers (Google, GitHub, Microsoft)
- .edu email verification for student pricing
- JWT token management

## Current Focus: Mathpix API Integration

### Mathpix Service Implementation (Week 1)

**Service Architecture**:
```python
# integrations/mathpix/client.py
import httpx
import asyncio
from typing import Optional, Dict, Any
import base64

class MathpixClient:
    def __init__(self, app_id: str, app_key: str):
        self.app_id = app_id
        self.app_key = app_key
        self.base_url = "https://api.mathpix.com/v3"
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def process_image(
        self, 
        image_bytes: bytes,
        formats: List[str] = ["latex_styled", "text"]
    ) -> Dict[str, Any]:
        """
        Process image through Mathpix API
        Returns parsed LaTeX with confidence scores
        """
        pass
        
    async def get_usage_info(self) -> Dict[str, Any]:
        """Get current API usage and limits"""
        pass
        
    def _prepare_image_data(self, image_bytes: bytes) -> str:
        """Convert image to base64 data URL"""
        pass
```

**API Request Format**:
```python
{
    "src": "data:image/jpeg;base64,{base64_image}",
    "formats": ["latex_styled", "text"],
    "metadata": {
        "include_geometry": True,
        "include_confidence": True,
        "include_line_data": True
    },
    "math_inline_delimiters": ["$", "$"],
    "math_display_delimiters": ["$$", "$$"]
}
```

**Expected Response Format**:
```python
{
    "latex_styled": "\\frac{x^2 + 1}{2x}",
    "text": "x squared plus 1 over 2 x",
    "confidence": 0.92,
    "confidence_rate": 0.89,
    "symbols": [
        {
            "symbol": "x",
            "confidence": 0.95,
            "bbox": [10, 15, 20, 25]
        },
        {
            "symbol": "^",
            "confidence": 0.88,
            "bbox": [20, 12, 25, 18]
        }
    ],
    "processing_time_ms": 2340,
    "equation_type": "fraction",
    "complexity_score": 0.3
}
```

### Error Handling and Retry Logic

**Error Types and Responses**:
```python
class MathpixError(Exception):
    pass

class RateLimitError(MathpixError):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after
        super().__init__(f"Rate limited. Retry after {retry_after} seconds")

class ImageFormatError(MathpixError):
    pass

class APIQuotaExceededError(MathpixError):
    pass

# Retry logic with exponential backoff
async def retry_with_backoff(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await func()
        except httpx.TimeoutException:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(2 ** attempt)
        except RateLimitError as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(e.retry_after)
```

### Google Vision API Fallback (Week 2)

**Fallback Trigger Conditions**:
```python
class OCRProvider:
    @staticmethod
    def should_use_fallback(error: Exception, image_complexity: float) -> bool:
        """
        Determine if Google Vision should be used instead of Mathpix
        """
        if isinstance(error, APIQuotaExceededError):
            return True
        if isinstance(error, RateLimitError) and image_complexity < 0.5:
            return True
        if isinstance(error, httpx.TimeoutException):
            return True
        return False
```

**Google Vision Implementation**:
```python
# integrations/google/vision_client.py
from google.cloud import vision

class GoogleVisionClient:
    def __init__(self, credentials_path: str):
        self.client = vision.ImageAnnotatorClient.from_service_account_file(
            credentials_path
        )
    
    async def extract_text(self, image_bytes: bytes) -> Dict[str, Any]:
        """
        Extract text using Google Vision API
        Less accurate for mathematical notation but cheaper fallback
        """
        image = vision.Image(content=image_bytes)
        response = self.client.text_detection(image=image)
        
        # Process response and attempt basic LaTeX conversion
        return self._process_vision_response(response)
    
    def _process_vision_response(self, response) -> Dict[str, Any]:
        """Convert Google Vision text response to LaTeX-like format"""
        # Basic text-to-LaTeX conversion logic
        pass
```

## Future Integrations Architecture

### Notion API Integration (Weeks 7-8)

**Student Use Cases**:
- Export equations to Notion databases/pages
- Create equation galleries in personal notes
- Integration with class note templates

```python
# integrations/notion/client.py
class NotionClient:
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.base_url = "https://api.notion.com/v1"
    
    async def create_equation_block(
        self,
        page_id: str,
        latex: str,
        image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add equation as a block to Notion page"""
        pass
    
    async def create_equation_database_entry(
        self,
        database_id: str,
        latex: str,
        subject: str,
        confidence: float
    ) -> Dict[str, Any]:
        """Add equation to a structured database"""
        pass
```

**Integration UX Pattern (from features doc)**:
```tsx
const NotionIntegration: React.FC<{ equation: string }> = ({ equation }) => (
  <div className="flex gap-2 mt-4">
    <button className="flex items-center gap-2 px-4 py-2 border rounded-lg hover:bg-gray-50">
      <NotionIcon className="w-5 h-5" />
      <span>Add to Notion</span>
    </button>
    <select className="px-3 py-2 border rounded-lg">
      <option>Choose page...</option>
      <option>Math Notes 📚</option>
      <option>Homework Problems ✏️</option>
      <option>Formula Reference 📖</option>
    </select>
  </div>
);
```

### Google Docs Integration (Weeks 7-8)

```python
# integrations/google/docs_client.py
class GoogleDocsClient:
    def __init__(self, credentials):
        self.service = build('docs', 'v1', credentials=credentials)
    
    async def insert_equation(
        self,
        document_id: str,
        latex: str,
        position: int
    ) -> Dict[str, Any]:
        """Insert equation as image or text in Google Doc"""
        pass
```

### Authentication Integration (Week 4)

**OAuth Provider Setup**:
```python
# integrations/auth/oauth_providers.py
from authlib.integrations.fastapi_oauth2 import OAuth

class OAuthManager:
    def __init__(self):
        self.oauth = OAuth()
        self._setup_providers()
    
    def _setup_providers(self):
        # Google OAuth for primary authentication
        self.oauth.register(
            name='google',
            client_id=os.getenv('GOOGLE_CLIENT_ID'),
            client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
            server_metadata_url='https://accounts.google.com/.well-known/openid_configuration',
            client_kwargs={'scope': 'openid email profile'}
        )
        
        # GitHub OAuth for developer students
        self.oauth.register(
            name='github',
            client_id=os.getenv('GITHUB_CLIENT_ID'),
            client_secret=os.getenv('GITHUB_CLIENT_SECRET'),
            access_token_url='https://github.com/login/oauth/access_token',
            authorize_url='https://github.com/login/oauth/authorize',
            api_base_url='https://api.github.com/'
        )
```

**Student Email Verification**:
```python
def verify_edu_email(email: str) -> bool:
    """
    Verify if email is from educational institution
    """
    edu_domains = [
        '.edu',          # US universities
        '.ac.uk',        # UK universities
        '.edu.au',       # Australian universities
        '.ca',           # Canadian institutions
        'student.',      # Common student subdomains
    ]
    
    return any(domain in email.lower() for domain in edu_domains)

async def send_verification_email(email: str, token: str):
    """Send email verification for .edu addresses"""
    pass
```

## Integration Service Architecture

### Service Registry Pattern
```python
# integrations/registry.py
class IntegrationRegistry:
    def __init__(self):
        self._integrations = {}
    
    def register(self, name: str, integration_class):
        self._integrations[name] = integration_class
    
    def get_integration(self, name: str):
        return self._integrations.get(name)
    
    def list_available_integrations(self, user_id: str) -> List[str]:
        """Return integrations available to user based on their connections"""
        pass

# Global registry instance
integration_registry = IntegrationRegistry()
integration_registry.register('mathpix', MathpixClient)
integration_registry.register('notion', NotionClient)
integration_registry.register('google_docs', GoogleDocsClient)
```

### Webhook System for Third-Party Apps
```python
# integrations/webhooks/manager.py
class WebhookManager:
    async def register_webhook(
        self,
        user_id: str,
        integration: str,
        events: List[str],
        callback_url: str
    ):
        """Register webhook for integration events"""
        pass
    
    async def trigger_webhook(
        self,
        user_id: str,
        event_type: str,
        payload: Dict[str, Any]
    ):
        """Send webhook notification to registered endpoints"""
        pass
```

## Current State - Week 1 Implementation

### Mathpix Integration Priority Tasks
1. **HTTP Client Setup**:
   - Async HTTP client with proper timeout handling
   - Request/response models with Pydantic validation
   - Authentication header management

2. **Image Processing Pipeline**:
   ```python
   async def process_image_for_mathpix(image_bytes: bytes) -> str:
       """
       Prepare image for Mathpix API:
       - Convert to base64 data URL
       - Validate image format and size
       - Apply preprocessing if needed
       """
       pass
   ```

3. **Response Processing**:
   ```python
   def parse_mathpix_response(response: Dict[str, Any]) -> OCRResult:
       """
       Parse Mathpix API response into standardized format
       - Extract LaTeX content
       - Process confidence scores
       - Map symbol positions for frontend highlighting
       """
       pass
   ```

4. **Error Handling Integration**:
   - Rate limiting detection and backoff
   - API quota monitoring and alerts
   - Graceful failure with helpful error messages

### Success Criteria (Week 1)
- [ ] Successful Mathpix API integration with test images
- [ ] Proper error handling for common failure scenarios
- [ ] Response parsing that extracts confidence scores correctly
- [ ] Rate limiting and retry logic implemented
- [ ] Integration tests with real API calls

### Testing Strategy
```python
# tests/test_mathpix_integration.py
import pytest

@pytest.mark.asyncio
async def test_successful_ocr_processing():
    """Test successful equation processing"""
    pass

@pytest.mark.asyncio  
async def test_rate_limiting_handling():
    """Test proper handling of rate limits"""
    pass

@pytest.mark.asyncio
async def test_error_recovery():
    """Test fallback mechanisms"""
    pass
```

## Integration Monitoring and Analytics

### Usage Tracking
```python
class IntegrationAnalytics:
    async def track_api_usage(
        self,
        provider: str,
        user_id: str,
        response_time: float,
        success: bool,
        error_type: Optional[str] = None
    ):
        """Track API usage for monitoring and optimization"""
        pass
    
    async def get_usage_stats(self, timeframe: str) -> Dict[str, Any]:
        """Get usage statistics for monitoring"""
        pass
```

### Health Monitoring
```python
async def check_integration_health() -> Dict[str, bool]:
    """
    Health check for all integrations
    Returns status of each integration service
    """
    return {
        'mathpix': await check_mathpix_health(),
        'google_vision': await check_google_vision_health(),
        'notion': await check_notion_health(),
        'google_docs': await check_google_docs_health()
    }
```

This integration context provides the foundation for reliable third-party service integration while maintaining the focus on student-centric platforms and use cases identified in the UX research.