# Complete Project Context: Handwriting-to-LaTeX Converter

## Primary Documentation References
- See `docs/handwriting-latex-roadmap.md` for complete strategic overview and technical architecture
- See `docs/handwriting-latex-ux-features.md` for detailed UX patterns and learning system design

## Mission & Strategy (Summary)
Build the first student-focused handwriting-to-LaTeX converter that combines superior error correction UX with affordable pricing to capture the underserved STEM student market.

**Key Business Goals**:
- Target: 8-10M STEM students globally, starting with US universities
- Pricing: $5/month student pricing (vs Mathpix $4.99/month)
- Revenue Goal: 500+ users, $2,500+/month by Week 12
- Competitive Advantage: Conversational AI error correction + size-based confidence visualization

## Technical Architecture (Summary)
- **Backend**: FastAPI + Python 3.11, PostgreSQL, Redis for caching
- **Frontend**: React 18 + TypeScript, Tailwind CSS, Vite, PWA capabilities  
- **OCR**: Mathpix API primary ($0.002/request), Google Vision fallback
- **Deployment**: Railway for backend, Vercel/Netlify for frontend
- **Architecture Pattern**: Mobile-first PWA with microservices backend

## Current Implementation Focus
**Week 1**: Core OCR Workflow - Build and test the basic value proposition
- Camera capture → OCR processing → LaTeX display
- End-to-end workflow with basic error handling
- Mobile-responsive interface with <3 second processing time

## Key UX Implementation Requirements (CRITICAL)

### Size-Based Confidence Visualization (TOP PRIORITY)
- High confidence (85-100%): Normal text size (16px), full opacity
- Medium confidence (60-85%): 90% text size (14.4px), amber underline
- Low confidence (0-60%): 80% text size (12.8px), red dotted underline

### Mobile-First Layout Patterns
- Vertical split: LaTeX preview 40% top, editing 60% bottom
- Touch-friendly tap targets (44px minimum)
- Gesture controls: tap-to-focus, pinch-to-zoom

### Processing State UX
- Skeleton screens (NOT spinners) for 2-3 second processing
- Progressive disclosure: symbols → operators → complex notation
- Optimistic UI with shimmer effects

## Component Integration Architecture

### Backend Services (`backend/`)
- `/api/ocr/process` - Main OCR endpoint with Mathpix integration
- `/api/users` - User management and authentication (Week 4)
- `/api/equations` - Equation history and favorites (Week 5)

### Frontend Components (`frontend/`)
- Camera capture with semi-transparent equation guides
- LaTeX editor with size-based confidence highlighting
- Mobile-first responsive layout with vertical split

### Integration Platform (`integrations/`)
- Mathpix API service with error handling and fallback
- Notion API integration (Week 7-8)
- Google Docs integration (Week 7-8)

## Development Workflow

### Component Independence
Each component (backend, frontend, integrations) has:
- Dedicated task-context.md file with specific requirements
- Independent development cycles with clear interfaces
- Weekly integration points for end-to-end testing

### Quality Standards
- TypeScript for all frontend code with strict mode
- Python type hints and Pydantic models for backend
- 90%+ test coverage for critical paths
- Mobile-first responsive design patterns
- Accessibility compliance (WCAG 2.1 AA)

## Success Metrics & Monitoring

### Technical KPIs
- OCR accuracy: >90% for handwritten equations
- Processing time: <3 seconds average
- Mobile performance: Lighthouse score >90
- Uptime: >99.5%

### User Experience KPIs
- Time-to-first-result: <5 seconds from capture
- Error correction success rate: >95%
- Mobile usability score: >4.5/5
- User retention: >70% weekly active users

## Risk Management Strategy

### Technical Risks & Mitigation
- **Mathpix API limits**: Google Vision fallback implemented
- **Mobile camera issues**: File upload fallback always available
- **Performance on low-end devices**: Progressive enhancement approach

### Integration Dependencies
- All external APIs have fallback mechanisms
- Core functionality works offline with cached data
- Graceful degradation for unsupported features

This context provides the strategic foundation while detailed implementation requirements are maintained in component-specific task-context.md files and the primary documentation in docs/.