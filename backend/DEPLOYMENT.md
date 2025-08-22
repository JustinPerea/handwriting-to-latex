# Deployment Guide
## Handwriting-to-LaTeX Backend

Production deployment guide for the hybrid OCR processing system.

---

## 🏗️ Production Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Load Balancer │───▶│  FastAPI App     │───▶│   PostgreSQL    │
│   (nginx/proxy) │    │  (Multiple       │    │   Database      │
└─────────────────┘    │   Workers)       │    └─────────────────┘
                       └──────────────────┘              │
                                │                        │
                                ▼                        ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │  Redis Cache     │    │  File Storage   │
                       │  (Sessions)      │    │  (Images/Logs)  │
                       └──────────────────┘    └─────────────────┘
```

---

## 🐳 Docker Deployment (Recommended)

### 1. Dockerfile
Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ app/
COPY .env .env

# Create non-root user
RUN useradd --create-home --shell /bin/bash app && chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Start command
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### 2. Docker Compose (Full Stack)
Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/latex_ocr
      - REDIS_URL=redis://redis:6379
      - MATHPIX_APP_ID=${MATHPIX_APP_ID}
      - MATHPIX_APP_KEY=${MATHPIX_APP_KEY}
    depends_on:
      - db
      - redis
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=latex_ocr
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_data:
```

### 3. Nginx Configuration
Create `nginx.conf`:
```nginx
events {
    worker_connections 1024;
}

http {
    upstream fastapi {
        server app:8000;
    }

    server {
        listen 80;
        server_name your-domain.com;
        
        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        # SSL Configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        # File upload limits
        client_max_body_size 20M;

        # API routes
        location /api/ {
            proxy_pass http://fastapi;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Timeout settings for OCR processing
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Health check endpoint
        location /health {
            proxy_pass http://fastapi/api/health;
            access_log off;
        }

        # Static files (if needed)
        location /static/ {
            alias /app/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
}
```

### 4. Environment Configuration
Create `.env.production`:
```bash
# API Configuration
DEBUG=false
API_HOST=0.0.0.0
API_PORT=8000

# Database (PostgreSQL)
DATABASE_URL=postgresql://postgres:secure_password@db:5432/latex_ocr

# Redis Cache
REDIS_URL=redis://redis:6379

# Mathpix API
MATHPIX_APP_ID=papertomarkdownhelper_266e65_7ac9c2
MATHPIX_APP_KEY=476bf7c391a892f0962472ea2f24b82ef576752c6a08997a6bb5241a224c76df

# Security
SECRET_KEY=your-super-secret-key-here
API_KEY_HEADER=X-API-Key

# Monitoring
LOG_LEVEL=info
ENABLE_METRICS=true

# Rate Limiting
RATE_LIMIT_PER_MINUTE=100
RATE_LIMIT_BURST=10
```

### 5. Deploy Commands
```bash
# Build and start services
docker-compose up -d --build

# View logs
docker-compose logs -f app

# Scale application
docker-compose up -d --scale app=3

# Update application
docker-compose pull
docker-compose up -d --no-deps app
```

---

## ☁️ Cloud Deployment

### AWS ECS (Elastic Container Service)

#### 1. Task Definition
```json
{
  "family": "latex-ocr-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::ACCOUNT:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "latex-ocr-app",
      "image": "your-account.dkr.ecr.region.amazonaws.com/latex-ocr:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "DATABASE_URL", "value": "postgresql://..."},
        {"name": "REDIS_URL", "value": "redis://..."}
      ],
      "secrets": [
        {
          "name": "MATHPIX_APP_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:mathpix-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/latex-ocr",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/api/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3
      }
    }
  ]
}
```

#### 2. Service Configuration
```bash
# Create ECS service
aws ecs create-service \
  --cluster latex-ocr-cluster \
  --service-name latex-ocr-service \
  --task-definition latex-ocr-backend \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-12345],assignPublicIp=ENABLED}"
```

### Google Cloud Run
```bash
# Build and deploy
gcloud builds submit --tag gcr.io/PROJECT-ID/latex-ocr
gcloud run deploy latex-ocr \
  --image gcr.io/PROJECT-ID/latex-ocr \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --concurrency 80 \
  --max-instances 10
```

### Azure Container Instances
```bash
# Deploy to Azure
az container create \
  --resource-group latex-ocr-rg \
  --name latex-ocr-app \
  --image your-registry.azurecr.io/latex-ocr:latest \
  --cpu 2 \
  --memory 4 \
  --ports 8000 \
  --environment-variables DATABASE_URL=postgresql://... \
  --secure-environment-variables MATHPIX_APP_KEY=...
```

---

## 🗄️ Database Setup

### PostgreSQL Production Setup

#### 1. Database Initialization
```sql
-- Create database and user
CREATE DATABASE latex_ocr;
CREATE USER latex_user WITH ENCRYPTED PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE latex_ocr TO latex_user;

-- Connect to latex_ocr database
\c latex_ocr

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_ocr_results_created_at ON ocr_results(created_at);
CREATE INDEX IF NOT EXISTS idx_ocr_results_confidence ON ocr_results(confidence);
```

#### 2. Connection Pooling (SQLAlchemy)
```python
# app/database/config.py
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

DATABASE_URL = "postgresql://latex_user:password@localhost/latex_ocr"

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False  # Set to True for SQL debugging
)
```

#### 3. Backup Strategy
```bash
# Daily backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/postgresql"
DB_NAME="latex_ocr"

mkdir -p $BACKUP_DIR
pg_dump -h localhost -U latex_user $DB_NAME | gzip > $BACKUP_DIR/latex_ocr_$DATE.sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "latex_ocr_*.sql.gz" -mtime +7 -delete
```

---

## 📊 Monitoring & Logging

### 1. Health Monitoring
```python
# Enhanced health check
@app.get("/api/health")
async def health_check():
    checks = {
        "database": await check_database_health(),
        "redis": await check_redis_health(),
        "mathpix": await check_mathpix_health(),
        "disk_space": check_disk_space(),
        "memory": check_memory_usage()
    }
    
    overall_healthy = all(check["status"] == "healthy" for check in checks.values())
    
    return {
        "status": "healthy" if overall_healthy else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": checks,
        "version": "1.0.0",
        "uptime": get_uptime_seconds()
    }
```

### 2. Structured Logging
```python
# app/utils/logging.py
import structlog

logger = structlog.get_logger()

# Usage in services
logger.info(
    "OCR processing completed",
    image_size=image.size,
    processing_time_ms=processing_time,
    confidence_score=result.confidence,
    corrections_applied=len(corrections)
)
```

### 3. Prometheus Metrics
```python
# app/monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Metrics
ocr_requests_total = Counter('ocr_requests_total', 'Total OCR requests', ['provider', 'status'])
ocr_processing_duration = Histogram('ocr_processing_seconds', 'OCR processing time')
active_connections = Gauge('active_database_connections', 'Active DB connections')

# Usage
@ocr_processing_duration.time()
async def process_image(image_data):
    # ... processing logic
    ocr_requests_total.labels(provider='mathpix', status='success').inc()
```

### 4. Error Tracking (Sentry)
```python
# app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="https://your-sentry-dsn@sentry.io/project-id",
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,
    environment="production"
)
```

---

## 🔒 Security Configuration

### 1. API Authentication
```python
# app/security/auth.py
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def verify_api_key(token: str = Depends(security)):
    if token.credentials != os.getenv("API_KEY"):
        raise HTTPException(status_code=401, detail="Invalid API key")
    return token
```

### 2. Rate Limiting
```python
# app/middleware/rate_limiting.py
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/api/ocr/hybrid-process")
@limiter.limit("10/minute")
async def process_image(request: Request, ...):
    # ... processing logic
```

### 3. Input Validation
```python
# Enhanced file validation
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.pdf'}

async def validate_upload_file(file: UploadFile):
    # Check file size
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(400, "File too large")
    
    # Check file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type: {ext}")
    
    # Validate file content
    content = await file.read()
    if not is_valid_image(content):
        raise HTTPException(400, "Invalid image file")
    
    await file.seek(0)  # Reset file pointer
    return file
```

### 4. CORS Configuration
```python
# app/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend-domain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

---

## ⚡ Performance Optimization

### 1. Async Database Operations
```python
# app/database/async_session.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

async_engine = create_async_engine(
    DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    pool_size=20,
    max_overflow=30
)

async def get_async_session():
    async with AsyncSession(async_engine) as session:
        yield session
```

### 2. Redis Caching
```python
# app/cache/redis_cache.py
import redis.asyncio as redis
import json

class OCRCache:
    def __init__(self):
        self.redis = redis.from_url(os.getenv("REDIS_URL"))
    
    async def get_cached_result(self, image_hash: str):
        cached = await self.redis.get(f"ocr:{image_hash}")
        return json.loads(cached) if cached else None
    
    async def cache_result(self, image_hash: str, result: dict, ttl: int = 3600):
        await self.redis.setex(
            f"ocr:{image_hash}", 
            ttl, 
            json.dumps(result)
        )
```

### 3. Background Tasks
```python
# app/tasks/background.py
from fastapi import BackgroundTasks

async def log_processing_metrics(result: dict):
    # Log metrics without blocking response
    await store_processing_metrics(result)

@app.post("/api/ocr/hybrid-process")
async def process_image(
    file: UploadFile,
    background_tasks: BackgroundTasks
):
    result = await process_ocr(file)
    background_tasks.add_task(log_processing_metrics, result)
    return result
```

---

## 📈 Scaling Strategies

### 1. Horizontal Scaling
```yaml
# docker-compose.scale.yml
version: '3.8'
services:
  app:
    deploy:
      replicas: 4
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
```

### 2. Load Balancing
```nginx
upstream fastapi_backend {
    least_conn;
    server app1:8000 weight=3;
    server app2:8000 weight=3;
    server app3:8000 weight=2;
    server app4:8000 weight=2 backup;
}
```

### 3. Auto-scaling (Kubernetes)
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: latex-ocr-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: latex-ocr-deployment
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

---

## 🔧 Maintenance

### 1. Database Migrations
```python
# migrations/001_initial_schema.py
from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table(
        'ocr_results',
        sa.Column('id', sa.UUID(), primary_key=True),
        sa.Column('latex', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False)
    )

def downgrade():
    op.drop_table('ocr_results')
```

### 2. Zero-Downtime Deployment
```bash
#!/bin/bash
# Blue-green deployment script

# Build new image
docker build -t latex-ocr:blue .

# Start new containers
docker-compose -f docker-compose.blue.yml up -d

# Health check
until curl -f http://blue-app:8000/api/health; do
    echo "Waiting for blue deployment..."
    sleep 5
done

# Switch traffic
nginx -s reload  # Load new upstream config

# Stop old containers
docker-compose -f docker-compose.green.yml down

echo "Deployment complete!"
```

### 3. Backup & Recovery
```bash
# Complete backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)

# Database backup
pg_dump -h $DB_HOST -U $DB_USER $DB_NAME | gzip > db_backup_$DATE.sql.gz

# Application state backup
docker exec latex-ocr-app tar czf - /app/logs /app/data > app_backup_$DATE.tar.gz

# Upload to S3
aws s3 cp db_backup_$DATE.sql.gz s3://backup-bucket/database/
aws s3 cp app_backup_$DATE.tar.gz s3://backup-bucket/application/
```

---

## 📋 Deployment Checklist

### Pre-Deployment
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] SSL certificates installed
- [ ] Monitoring setup configured
- [ ] Backup strategy implemented
- [ ] Security scan completed

### Deployment
- [ ] Health checks passing
- [ ] Load balancer configured
- [ ] Auto-scaling rules set
- [ ] Logging aggregation working
- [ ] Error tracking enabled
- [ ] Performance monitoring active

### Post-Deployment
- [ ] Smoke tests completed
- [ ] Performance benchmarks met
- [ ] Error rates within acceptable limits
- [ ] Documentation updated
- [ ] Team notified of deployment
- [ ] Rollback plan ready

---

## 🎯 Production Performance Targets

### Response Times
- **API Health Check**: < 100ms
- **Hybrid OCR Processing**: < 2s (including Mathpix API)
- **Database Queries**: < 50ms
- **Cache Operations**: < 10ms

### Availability
- **Uptime Target**: 99.9% (8.77 hours downtime/year)
- **Error Rate**: < 0.1%
- **Recovery Time**: < 5 minutes

### Scalability
- **Concurrent Users**: 1000+
- **Requests/Second**: 100+
- **File Processing**: 50MB/minute
- **Database Connections**: 200+

---

**🚀 Your production deployment is ready to handle real-world handwriting-to-LaTeX conversion at scale!**