#!/bin/bash

# Docker Compose Validation Script
# Tests the complete Docker setup for the handwriting-to-LaTeX backend

echo "🐳 Docker Compose Setup Validation"
echo "=================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✅ Docker is running"

# Check if docker-compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ docker-compose not found. Please install Docker Compose."
    exit 1
fi

echo "✅ Docker Compose is available"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp .env.example .env
    echo "📝 Please edit .env with your Mathpix API credentials"
fi

echo "✅ Environment configuration ready"

# Validate docker-compose.yml
echo "🧪 Validating Docker Compose configuration..."
if docker-compose config > /dev/null 2>&1; then
    echo "✅ Docker Compose configuration is valid"
else
    echo "❌ Docker Compose configuration has errors"
    docker-compose config
    exit 1
fi

# Test build
echo "🔨 Testing Docker build..."
if docker-compose build --quiet; then
    echo "✅ Docker image builds successfully"
else
    echo "❌ Docker build failed"
    exit 1
fi

echo ""
echo "🎉 Docker setup validation complete!"
echo ""
echo "📋 To start the full system:"
echo "1. Edit .env with your Mathpix API credentials"
echo "2. Run: docker-compose up -d"
echo "3. Run migrations: docker-compose run --rm migrate"
echo "4. Test: curl http://localhost:8000/api/ocr/health"
echo ""
echo "📖 Documentation: http://localhost:8000/docs"
echo "🔍 Logs: docker-compose logs -f api"
echo "🛑 Stop: docker-compose down"

exit 0