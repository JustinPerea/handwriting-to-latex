# LaTeX Output Viewing Guide

This guide provides comprehensive instructions for viewing and analyzing LaTeX output from your hybrid OCR system. Multiple options are available for different use cases and technical levels.

## 📋 Table of Contents

1. [Quick Start Options](#quick-start-options)
2. [API Endpoints](#api-endpoints)
3. [Testing Scripts](#testing-scripts)
4. [FastAPI Interactive Documentation](#fastapi-interactive-documentation)
5. [LaTeX Output Examples](#latex-output-examples)
6. [Understanding the Results](#understanding-the-results)
7. [Troubleshooting](#troubleshooting)

## 🚀 Quick Start Options

### Option 1: Quick Test Script (Easiest)
The fastest way to see LaTeX output:

```bash
# Start the server
python main.py

# In another terminal, test with default image
python quick_latex_test.py

# Test with your own image
python quick_latex_test.py your_handwritten_equation.jpg

# Test with context hint
python quick_latex_test.py your_image.jpg eigenvalue
```

### Option 2: Comprehensive Analysis
For detailed analysis and comparison:

```bash
# Full analysis with default image
python view_latex_output.py

# Analyze your own image
python view_latex_output.py --image your_image.jpg

# Compare standard vs hybrid processing
python view_latex_output.py --image your_image.jpg --context matrix

# Save results to file
python view_latex_output.py --image your_image.jpg --output results.json
```

### Option 3: API Testing
Direct API endpoint testing:

```bash
# Test API endpoints
python view_latex_output.py --test-api

# Show example outputs
python view_latex_output.py --examples
```

## 🔗 API Endpoints

Your hybrid OCR system provides several endpoints for LaTeX processing:

### 1. Standard OCR Processing
```bash
curl -X POST http://localhost:8000/api/ocr/process \
     -F 'image=@your_image.jpg' \
     -F 'hybrid=false'
```

**Response Format:**
```json
{
  "success": true,
  "latex": "Find the eigenvalues of matrix A",
  "confidence_scores": {
    "overall": 0.85,
    "symbols": [...]
  },
  "processing_time_ms": 1200,
  "provider": "mathpix"
}
```

### 2. Hybrid OCR Processing (Recommended)
```bash
curl -X POST http://localhost:8000/api/ocr/process \
     -F 'image=@your_image.jpg' \
     -F 'hybrid=true' \
     -F 'context_hint=eigenvalue'
```

**Enhanced Response Format:**
```json
{
  "success": true,
  "recommended_for_use": true,
  "raw_latex": "Find the ligenvalues of the matnx",
  "corrected_latex": "Find the eigenvalues of the matrix",
  "enhanced_confidence_scores": {
    "overall": 0.89,
    "mathematical_validity": 0.92,
    "symbol_confidence": 0.87,
    "contextual_consistency": 0.91
  },
  "correction_summary": {
    "corrections_applied": [
      {
        "original": "ligenvalues",
        "corrected": "eigenvalues",
        "correction_type": "terminology",
        "reasoning": "Mathematical terminology correction"
      }
    ]
  },
  "confidence_analysis": {
    "risk_level": "low",
    "recommendations": ["Results are ready for use"]
  },
  "metadata": {
    "confidence_before": 0.55,
    "confidence_after": 0.89,
    "corrections_count": 2,
    "processing_time_ms": 1450
  }
}
```

### 3. Dedicated Hybrid Endpoint
```bash
curl -X POST http://localhost:8000/api/ocr/process-hybrid \
     -F 'image=@your_image.jpg' \
     -F 'context_hint=matrix' \
     -F 'correction_level=auto' \
     -F 'include_alternatives=false'
```

### 4. Health Check
```bash
curl http://localhost:8000/api/ocr/health
```

**Response:**
```json
{
  "status": "healthy",
  "components": {
    "confidence_analyzer": "healthy",
    "math_dictionary": "healthy", 
    "correction_engine": "healthy",
    "redis": true,
    "mathpix": true,
    "database": true
  }
}
```

## 🧪 Testing Scripts

### 1. `quick_latex_test.py` - Fast Testing
Perfect for quick verification:

```bash
# Test with default image
python quick_latex_test.py

# Test with your image
python quick_latex_test.py my_equation.jpg

# Test with context
python quick_latex_test.py my_equation.jpg eigenvalue
```

**What it shows:**
- Raw OCR LaTeX output
- Enhanced LaTeX output
- Confidence scores
- Applied corrections
- Processing recommendations

### 2. `view_latex_output.py` - Comprehensive Analysis
Detailed analysis with multiple viewing options:

```bash
# Full analysis
python view_latex_output.py --image my_equation.jpg

# Only hybrid processing
python view_latex_output.py --hybrid-only --image my_equation.jpg

# Only standard processing
python view_latex_output.py --standard-only --image my_equation.jpg

# With context hint
python view_latex_output.py --image my_equation.jpg --context eigenvalue

# Save results
python view_latex_output.py --image my_equation.jpg --output analysis.json
```

**What it shows:**
- Side-by-side raw vs enhanced comparison
- Detailed confidence analysis
- Correction explanations and reasoning
- Risk assessment and recommendations
- Processing transparency metadata
- Structural validation results
- Performance metrics

### 3. `test_complete_hybrid_system.py` - System Validation
Complete system testing:

```bash
# Full system validation
python test_complete_hybrid_system.py

# Test with real image
python test_complete_hybrid_system.py --real-image test_images/handwritten/matrices/IMG_1423.JPG

# Generate detailed report
python test_complete_hybrid_system.py --detailed-report --output validation_report.json
```

## 🌐 FastAPI Interactive Documentation

The easiest way to test and view LaTeX output through a web interface:

1. **Start the server:**
   ```bash
   python main.py
   ```

2. **Open the interactive docs:**
   ```
   http://localhost:8000/docs
   ```

3. **Test OCR endpoints:**
   - Click on `/api/ocr/process` or `/api/ocr/process-hybrid`
   - Click "Try it out"
   - Upload an image file
   - Set parameters (hybrid=true, context_hint, etc.)
   - Click "Execute"
   - View the formatted JSON response

**Benefits:**
- Interactive web interface
- Real-time testing
- Formatted JSON responses
- Parameter validation
- No command-line needed

## 📝 LaTeX Output Examples

### Example 1: Eigenvalue Problem Correction

**Raw OCR Output:**
```latex
Find the ligenvalues of the matnx:
\begin{bmatnx}
2 & 1 \\
1 & 2
\end{bmatnx}
```

**Enhanced Output:**
```latex
Find the eigenvalues of the matrix:
\begin{bmatrix}
2 & 1 \\
1 & 2
\end{bmatrix}
```

**Corrections Applied:**
- `ligenvalues` → `eigenvalues` (terminology correction)
- `matnx` → `matrix` (terminology correction)
- `bmatnx` → `bmatrix` (LaTeX structure correction)

**Confidence Improvement:** 0.55 → 0.89 (+62%)

### Example 2: Symbol Artifact Correction

**Raw OCR Output:**
```latex
x圆 + y一z = 0
```

**Enhanced Output:**
```latex
x² + y - z = 0
```

**Corrections Applied:**
- `圆` → `²` (symbol artifact correction)
- `一` → `-` (symbol artifact correction)

**Confidence Improvement:** 0.31 → 0.84 (+171%)

### Example 3: Complex Equation

**Raw OCR Output:**
```latex
\int_{0}^{\infty} e^{-x圆} dx = \frac{\sqrt{\pi}}{2}
```

**Enhanced Output:**
```latex
\int_{0}^{\infty} e^{-x^2} dx = \frac{\sqrt{\pi}}{2}
```

**Corrections Applied:**
- `x圆` → `x^2` (symbol artifact to LaTeX superscript)

## 🔍 Understanding the Results

### Confidence Scores

- **Overall Confidence:** General quality of OCR results (0.0-1.0)
- **Mathematical Validity:** How mathematically sound the result appears
- **Symbol Confidence:** Average confidence of individual symbols
- **Contextual Consistency:** How well symbols fit the mathematical context

**Interpretation:**
- 0.9-1.0: Excellent quality
- 0.8-0.9: Very good quality
- 0.7-0.8: Good quality
- 0.6-0.7: Fair quality
- 0.4-0.6: Poor quality
- 0.0-0.4: Very poor quality

### Risk Levels

- **🟢 Low:** Safe to use directly
- **🟡 Medium:** Review recommended
- **🟠 High:** Manual verification needed
- **🔴 Critical:** Requires careful review

### Correction Types

- **Terminology:** Mathematical term corrections (eigenvalues, matrix, etc.)
- **Symbol Artifact:** Foreign character to math symbol corrections
- **LaTeX Command:** LaTeX structure and command corrections
- **Structural:** Mathematical expression structure fixes

### Processing Metadata

- **Processing Time:** Time spent on enhancement (target: <500ms)
- **Confidence Before/After:** Improvement tracking
- **Risk Level Change:** Risk assessment improvement
- **Stages Completed:** Processing pipeline stages
- **Reasoning:** Human-readable explanations

## ❗ Troubleshooting

### Common Issues

1. **Server not running:**
   ```
   Error: Connection refused
   ```
   **Solution:** Start the server with `python main.py`

2. **Image not found:**
   ```
   Error: Image not found: path/to/image.jpg
   ```
   **Solution:** Check the image path and file exists

3. **Invalid image format:**
   ```
   Error: Unsupported image format
   ```
   **Solution:** Use JPG, PNG, BMP, TIFF, or WebP formats

4. **API credentials not configured:**
   ```
   Error: Mathpix API credentials not configured
   ```
   **Solution:** Set `MATHPIX_APP_ID` and `MATHPIX_APP_KEY` environment variables

### Debug Steps

1. **Check server health:**
   ```bash
   curl http://localhost:8000/api/ocr/health
   ```

2. **Test with simple image:**
   ```bash
   python quick_latex_test.py
   ```

3. **Validate system components:**
   ```bash
   python test_complete_hybrid_system.py
   ```

4. **Check logs:**
   ```bash
   # Server logs show detailed processing information
   python main.py
   ```

## 📚 Additional Resources

### Sample Images
Test images are provided in:
- `test_images/handwritten/matrices/IMG_1423.JPG` - Handwritten matrix eigenvalue problem
- `test_images/handwritten/basic_equations/` - Simple equations
- `test_images/handwritten/complex_equations/` - Advanced problems

### Configuration
Adjust settings in `app/core/config.py`:
- `MAX_IMAGE_SIZE`: Maximum upload size
- `MATHPIX_APP_ID/KEY`: API credentials
- `DEBUG`: Enable detailed logging

### Performance Testing
```bash
# Test hybrid processing performance
python performance_test_hybrid.py

# Compare different API endpoints
python compare_apis.py
```

## 🎯 Best Practices

1. **Use context hints** for better correction accuracy
2. **Test with high-quality images** (300+ DPI recommended)
3. **Review results** with medium or high risk levels
4. **Save results** for analysis and debugging
5. **Monitor confidence scores** to assess quality
6. **Use the interactive docs** for rapid testing

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review server logs for detailed error information
3. Test with the provided sample images
4. Validate system components with the test scripts

The hybrid OCR system provides comprehensive LaTeX output viewing options suitable for all technical levels, from quick command-line testing to detailed programmatic analysis.