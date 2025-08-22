#!/bin/bash

# Frontend Deployment Script for Vercel
# Usage: ./deploy.sh [preview|production]

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if we're in the frontend directory
if [ ! -f "package.json" ] || [ ! -f "vite.config.ts" ]; then
    log_error "This script must be run from the frontend directory"
    exit 1
fi

# Check if Vercel CLI is installed
if ! command -v vercel &> /dev/null; then
    log_warning "Vercel CLI not found. Installing..."
    npm install -g vercel
fi

# Determine deployment type
DEPLOYMENT_TYPE=${1:-preview}

log_info "Starting frontend deployment to Vercel..."
log_info "Deployment type: $DEPLOYMENT_TYPE"

# Pre-deployment checks
log_info "Running pre-deployment checks..."

# Check if dependencies are installed
if [ ! -d "node_modules" ]; then
    log_info "Installing dependencies..."
    npm install
fi

# Type checking
log_info "Running type check..."
if npm run type-check; then
    log_success "Type check passed"
else
    log_error "Type check failed. Please fix TypeScript errors before deploying."
    exit 1
fi

# Linting (optional, warn only)
log_info "Running linter..."
if npm run lint; then
    log_success "Linting passed"
else
    log_warning "Linting issues found. Consider fixing before deploying."
fi

# Build test
log_info "Testing build..."
if npm run build; then
    log_success "Build test passed"
    # Clean up test build
    rm -rf dist
else
    log_error "Build test failed. Please fix build errors before deploying."
    exit 1
fi

# Deploy to Vercel
log_info "Deploying to Vercel..."

if [ "$DEPLOYMENT_TYPE" = "production" ] || [ "$DEPLOYMENT_TYPE" = "prod" ]; then
    log_info "Deploying to PRODUCTION..."
    if vercel --prod; then
        log_success "Production deployment successful!"
        log_info "Your app is now live on production"
    else
        log_error "Production deployment failed"
        exit 1
    fi
else
    log_info "Deploying to PREVIEW..."
    if vercel; then
        log_success "Preview deployment successful!"
        log_info "Preview URL has been generated"
    else
        log_error "Preview deployment failed"
        exit 1
    fi
fi

# Post-deployment instructions
echo ""
log_success "🎉 Deployment completed!"
echo ""
log_info "Next steps:"
echo "  1. Test your deployed application"
echo "  2. Set up your backend API URL if not already configured"
echo "  3. Configure custom domain (optional)"
echo "  4. Set up continuous deployment via GitHub (recommended)"
echo ""
log_info "Useful commands:"
echo "  vercel domains add <domain>     - Add custom domain"
echo "  vercel env add                  - Add environment variables"
echo "  vercel logs                     - View deployment logs"
echo "  vercel ls                       - List all deployments"
echo ""

# Check if environment variables are set
log_info "Checking environment variables..."
echo "Run 'vercel env ls' to see configured environment variables"
echo "Make sure to set:"
echo "  - VITE_PROD_API_BASE_URL (your backend URL)"
echo "  - VITE_ENVIRONMENT=production"
echo "  - VITE_ENABLE_CAMERA=true"
echo "  - VITE_ENABLE_PWA=true"