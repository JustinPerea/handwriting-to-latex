# Handwriting-to-LaTeX Backend

FastAPI backend service for converting handwritten mathematical equations to LaTeX format using OCR technology.

## Features

- **OCR Processing**: Mathpix API integration for accurate handwriting recognition
- **Image Processing**: Automatic image optimization and preprocessing
- **Caching**: Redis-based caching for improved performance
- **Rate Limiting**: Tier-based rate limiting (free/student/premium)
- **Database Persistence**: PostgreSQL storage for equations and analytics
- **Error Handling**: Comprehensive error handling with structured logging
- **API Documentation**: Auto-generated OpenAPI/Swagger documentation

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (recommended for easy setup)
- OR: PostgreSQL 12+, Redis 6+ (for manual setup)
- Mathpix API credentials (sign up at [mathpix.com](https://mathpix.com))

### Option 1: Docker Setup (Recommended)

1. **Clone and navigate to backend directory**
   ```bash
   cd backend/
   ```

2. **Copy environment configuration**
   ```bash
   cp .env.example .env
   # Edit .env with your Mathpix API credentials
   ```

3. **Start all services with Docker**
   ```bash
   docker-compose up -d
   ```

4. **Run database migrations**
   ```bash
   docker-compose run --rm migrate
   ```

5. **Verify the setup**
   ```bash
   python simple_api_test.py
   ```

The API will be available at `http://localhost:8000` with documentation at `http://localhost:8000/docs`.

### Option 2: Manual Setup

1. **Clone and navigate to backend directory**
   ```bash
   cd backend/
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Install and start PostgreSQL and Redis**
   ```bash
   # macOS
   brew install postgresql redis
   brew services start postgresql redis
   
   # Create database
   createdb handwriting_latex
   ```

6. **Test the setup**
   ```bash
   python simple_api_test.py
   ```

7. **Start the server**
   ```bash
   uvicorn main:app --reload
   ```

The API will be available at `http://localhost:8000` with documentation at `http://localhost:8000/docs`.

## Environment Configuration

### Required Variables

```bash
# Mathpix API (Required for OCR)
MATHPIX_APP_ID=your_app_id_here
MATHPIX_APP_KEY=your_app_key_here

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/handwriting_latex

# Redis
REDIS_URL=redis://localhost:6379/0
```

### Optional Variables

```bash
# Application
DEBUG=True
SECRET_KEY=your-secret-key
MAX_IMAGE_SIZE=10485760  # 10MB
LOG_LEVEL=INFO

# Rate Limiting
RATE_LIMIT_FREE_TIER=10      # requests per hour
RATE_LIMIT_STUDENT_TIER=1000 # requests per month

# Image Processing
MAX_IMAGE_WIDTH=2560
MAX_IMAGE_HEIGHT=1920
IMAGE_QUALITY=85

# CORS Origins
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
```

## API Endpoints

### Process Equation
```http
POST /api/ocr/process
Content-Type: multipart/form-data

Body:
- image: File (JPEG, PNG, WebP, BMP, TIFF)
- user_id: UUID (optional)
```

**Response:**
```json
{
  "success": true,
  "latex": "\\frac{x^2 + 1}{2x}",
  "confidence_scores": {
    "overall": 0.92,
    "symbols": [
      {
        "symbol": "x",
        "confidence": 0.95,
        "position": [10, 15, 20, 25]
      }
    ]
  },
  "processing_time_ms": 2340,
  "provider": "mathpix",
  "equation_id": "uuid-here"
}
```

### Health Check
```http
GET /api/ocr/health
```

### Usage Statistics
```http
GET /api/ocr/stats?user_id=uuid&days=7
```

## Performance Targets

- **API Response Time**: <3 seconds end-to-end
- **Image Processing**: <500ms for preprocessing
- **Database Operations**: <100ms for simple queries
- **Concurrent Requests**: Support 10+ simultaneous users
- **Error Rate**: <1% for valid requests

## Architecture

### Core Components

1. **FastAPI Application** (`main.py`)
   - ASGI server with async/await patterns
   - CORS middleware for frontend integration
   - Auto-generated API documentation

2. **OCR Service** (`app/services/ocr_service.py`)
   - Main orchestration service
   - Provider selection logic
   - Cache integration

3. **Image Processor** (`app/services/image_processor.py`)
   - Image validation and preprocessing
   - Complexity analysis for provider selection
   - Hash generation for deduplication

4. **Mathpix Client** (`app/services/mathpix_client.py`)
   - Async HTTP client for Mathpix API
   - Error handling and retry logic
   - Authentication management

5. **Database Service** (`app/services/database_service.py`)
   - SQLAlchemy ORM integration
   - Equation and user management
   - Usage analytics tracking

6. **Redis Client** (`app/core/redis_client.py`)
   - Caching layer for processed equations
   - Rate limiting implementation
   - Session management

### Database Schema

```sql
-- Core tables
CREATE TABLE users (
    id UUID PRIMARY KEY,
    email VARCHAR(255) UNIQUE,
    tier VARCHAR(20) DEFAULT 'free',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE equations (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    latex_content TEXT NOT NULL,
    image_hash VARCHAR(64),
    confidence_scores JSONB,
    provider VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Testing

### Run All Tests
```bash
pytest
```

### Run Specific Test Categories
```bash
pytest tests/test_image_processor.py  # Image processing tests
pytest tests/test_api.py              # API endpoint tests
pytest -m "not slow"                  # Skip slow tests
```

### Test Coverage
```bash
pytest --cov=app tests/
```

## Development

### Code Quality
```bash
# Format code
black app/ tests/

# Lint code
ruff app/ tests/

# Type checking
mypy app/
```

### Database Migrations
```bash
# Generate migration
alembic revision --autogenerate -m "Description"

# Apply migration
alembic upgrade head
```

### Monitoring

The application includes structured logging with JSON format for production monitoring:

```python
logger.info(
    "ocr_request_processed",
    user_id=user_id,
    processing_time_ms=processing_time,
    provider="mathpix",
    confidence=confidence_score
)
```

## Troubleshooting

### Common Issues

1. **Development Mode Without External Services**
   - The backend works without Redis (rate limiting disabled)
   - Uses SQLite fallback if PostgreSQL unavailable
   - Requires Mathpix API keys for OCR functionality
   - Run `python simple_api_test.py` to validate core functionality

2. **Mathpix API 401 Errors**
   - Verify `MATHPIX_APP_ID` and `MATHPIX_APP_KEY` in `.env`
   - Check API key validity at [mathpix.com](https://mathpix.com)
   - Test images should contain mathematical content

3. **Database Connection Errors**
   - Ensure PostgreSQL is running
   - Verify `DATABASE_URL` format: `postgresql://user:pass@host:port/db`
   - For development, SQLite fallback: `sqlite:///./handwriting_latex.db`

4. **Redis Connection Errors**
   - Ensure Redis is running: `redis-server`
   - Verify `REDIS_URL` format: `redis://localhost:6379/0`
   - System works without Redis (with warnings)

5. **Docker Issues**
   - Ensure Docker and Docker Compose are installed
   - Check port availability (8000, 5432, 6379)
   - Use `docker-compose logs api` to check service logs

6. **Image Processing Errors**
   - Check image file size (<10MB)
   - Verify supported formats: JPEG, PNG, WebP, BMP, TIFF
   - Ensure images contain mathematical content for best results

7. **Rate Limiting Issues**
   - Check tier limits in configuration
   - Clear rate limit: `redis-cli DEL "rate_limit:user_id:*"`
   - Development mode bypasses rate limiting when Redis unavailable

### Performance Tuning

1. **Database Performance**
   - Ensure indexes are created (see `app/models/database.py`)
   - Monitor slow queries with `log_statement = 'all'`

2. **Redis Performance**
   - Monitor memory usage: `redis-cli INFO memory`
   - Adjust `REDIS_CACHE_TTL` based on usage patterns

3. **Image Processing**
   - Adjust `IMAGE_QUALITY` (lower = faster, larger = slower)
   - Monitor `MAX_IMAGE_WIDTH/HEIGHT` for memory usage

### Deployment

For production deployment:

1. Set `DEBUG=False`
2. Use strong `SECRET_KEY`
3. Configure proper CORS origins
4. Set up database connection pooling
5. Use Redis persistence
6. Configure proper logging levels
7. Set up monitoring and alerting

## Support

For issues and questions:

1. Check the troubleshooting guide above
2. Review API documentation at `/docs` endpoint
3. Check application logs for detailed error messages
4. Verify environment configuration with `python test_setup.py`