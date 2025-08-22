# Deploy to Vercel Guide

## 🚀 Quick Deployment Steps

### 1. Prerequisites
- Vercel account (free): https://vercel.com/signup
- Vercel CLI installed: `npm i -g vercel`
- GitHub repository (recommended for continuous deployment)

### 2. Deploy via Vercel CLI (Quick Start)

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Login to Vercel (if not already)
vercel login

# Deploy (first time)
vercel

# Follow prompts:
# ? Set up and deploy "frontend"? [Y/n] y
# ? Which scope? [Your account]
# ? Link to existing project? [Y/n] n
# ? What's your project's name? handwriting-to-latex
# ? In which directory is your code located? ./
```

### 3. Configure Environment Variables

After initial deployment, set production environment variables:

```bash
# Set API base URL for production backend
vercel env add VITE_PROD_API_BASE_URL

# When prompted, enter your backend URL:
# Value: https://your-backend-domain.com/api
# Environment: Production

# Set environment
vercel env add VITE_ENVIRONMENT
# Value: production

# Enable features for production
vercel env add VITE_ENABLE_CAMERA
# Value: true

vercel env add VITE_ENABLE_PWA
# Value: true
```

### 4. Deploy via GitHub (Recommended for Continuous Deployment)

1. **Push to GitHub:**
```bash
git add .
git commit -m "Prepare frontend for Vercel deployment"
git push origin main
```

2. **Import to Vercel:**
- Go to https://vercel.com/dashboard
- Click "Add New" → "Project"
- Import from GitHub repository
- Select your repository

3. **Configure Build Settings:**
- **Framework Preset**: Vite
- **Root Directory**: `frontend` (if deploying from subdirectory)
- **Build Command**: `npm run build`
- **Output Directory**: `dist`

4. **Add Environment Variables:**
In Vercel dashboard → Project Settings → Environment Variables:
```
VITE_PROD_API_BASE_URL=https://your-backend-url.com/api
VITE_ENVIRONMENT=production
VITE_ENABLE_CAMERA=true
VITE_ENABLE_PWA=true
VITE_ENABLE_ANALYTICS=false
```

### 5. Update Backend URL

Once you deploy your backend, update the environment variable:

```bash
# Update production API URL
vercel env rm VITE_PROD_API_BASE_URL
vercel env add VITE_PROD_API_BASE_URL
# Enter your actual backend URL

# Redeploy with new environment
vercel --prod
```

## 🔧 Configuration Details

### vercel.json Configuration
The included `vercel.json` provides:
- API proxy configuration (when needed)
- Security headers
- Build optimization

### Environment Variables
- **VITE_PROD_API_BASE_URL**: Production backend URL
- **VITE_ENVIRONMENT**: Environment identifier
- **VITE_ENABLE_CAMERA**: Enable/disable camera features
- **VITE_ENABLE_PWA**: Progressive Web App features
- **VITE_ENABLE_ANALYTICS**: Analytics integration

### Custom Domain (Optional)
1. Go to Project Settings → Domains
2. Add your custom domain
3. Configure DNS as instructed
4. SSL certificate is automatically provided

## 🧪 Testing Deployment

### 1. Local Testing
```bash
# Test production build locally
npm run build
npm run preview
```

### 2. Deployment Testing
```bash
# Deploy to preview environment
vercel

# Deploy to production
vercel --prod
```

### 3. Validate Features
- ✅ File upload functionality
- ✅ Camera capture (HTTPS required)
- ✅ API integration with backend
- ✅ Responsive design
- ✅ PWA installation
- ✅ Error handling

## 🔒 Security Considerations

### HTTPS Requirement
- Camera API requires HTTPS in production
- Vercel provides automatic HTTPS
- Custom domains get free SSL certificates

### CORS Configuration
Ensure your backend allows requests from Vercel domain:
```javascript
// Backend CORS configuration
const allowedOrigins = [
  'http://localhost:3000',
  'https://your-vercel-app.vercel.app',
  'https://your-custom-domain.com'
];
```

### Environment Variables
- Never commit API keys or secrets
- Use Vercel environment variables for sensitive data
- Separate development and production configurations

## 📊 Performance Optimization

### Build Optimization
```json
// vite.config.ts optimizations included:
{
  "build": {
    "outDir": "dist",
    "sourcemap": true,
    "rollupOptions": {
      "output": {
        "manualChunks": {
          "vendor": ["react", "react-dom"],
          "katex": ["katex"],
          "ui": ["@tanstack/react-query", "react-dropzone"]
        }
      }
    }
  }
}
```

### PWA Features
- Service worker for offline support
- App installation prompts
- Optimized caching strategy

## 🔍 Monitoring & Analytics

### Vercel Analytics
```bash
# Enable Vercel Analytics
vercel env add VITE_ENABLE_ANALYTICS
# Value: true
```

### Performance Monitoring
- Core Web Vitals tracking
- Real User Monitoring (RUM)
- Error tracking and reporting

## 🚀 Continuous Deployment

### Automatic Deployment
- **Push to main branch** → Production deployment
- **Push to other branches** → Preview deployment
- **Pull requests** → Preview deployments with unique URLs

### Deployment Hooks
```bash
# Set up deployment notifications
vercel env add WEBHOOK_URL
# Add Slack/Discord webhook for deployment notifications
```

## 📱 Mobile Testing

### Preview URLs
Each deployment gets a unique URL:
- Test on real devices
- Share with team members
- QR codes for easy mobile access

### PWA Installation
1. Open deployment URL on mobile
2. "Add to Home Screen" should appear
3. Test offline functionality
4. Verify camera permissions

## 🎯 Post-Deployment Checklist

- [ ] Verify all features work on deployment URL
- [ ] Test file upload with real images
- [ ] Confirm camera functionality (HTTPS required)
- [ ] Validate API integration with backend
- [ ] Check responsive design on various devices
- [ ] Test PWA installation
- [ ] Verify error handling
- [ ] Check performance metrics
- [ ] Confirm analytics are working (if enabled)

## 🔗 Useful Commands

```bash
# View deployment logs
vercel logs [deployment-url]

# List all deployments
vercel ls

# Remove deployment
vercel rm [deployment-url]

# View project info
vercel inspect [deployment-url]

# Set up custom domain
vercel domains add [domain-name]

# View environment variables
vercel env ls
```

---

**🎉 Once deployed, you'll have a live URL for easy development, testing, and collaboration!**

Your Vercel deployment will automatically rebuild when you push changes to GitHub, making it perfect for iterative development and team collaboration.