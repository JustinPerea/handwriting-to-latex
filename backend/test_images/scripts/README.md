# Test Scripts Documentation

This directory contains utilities for testing handwritten mathematical equation recognition with the Mathpix Text API.

## Available Scripts

### 1. `test_single_image.py`
Enhanced single image testing with comprehensive analysis.

#### Usage
```bash
# Basic usage
python test_single_image.py /path/to/equation.jpg

# Skip quality assessment
python test_single_image.py equation.jpg --no-quality-check

# Don't save results to file
python test_single_image.py equation.jpg --no-save

# Optimize poor quality images automatically
python test_single_image.py equation.jpg --optimize
```

#### Features
- ✅ Image quality assessment and recommendations
- ✅ Detailed OCR result analysis
- ✅ Accuracy comparison with expected LaTeX (if .txt file exists)
- ✅ Mathematical content analysis
- ✅ Issue detection and troubleshooting
- ✅ Automatic image optimization option
- ✅ Comprehensive JSON result logging

#### Expected LaTeX Files
Create a `.txt` file with the same name as your image containing the expected LaTeX:
```
equation_01.jpg     # Image file
equation_01.txt     # Expected LaTeX: x^2 + 2x + 1 = 0
```

### 2. `batch_test_images.py`
Batch testing for multiple images with performance analysis.

#### Usage
```bash
# Test all images in a directory
python batch_test_images.py /path/to/test_images/handwritten/basic_equations/

# Skip quality assessment for faster testing
python batch_test_images.py test_directory/ --no-quality-check

# Don't save detailed results
python batch_test_images.py test_directory/ --no-save
```

#### Features
- ✅ Process multiple images automatically
- ✅ Generate performance statistics and summaries
- ✅ Identify common issues across image sets
- ✅ Save detailed JSON results and CSV summaries
- ✅ Quality distribution analysis
- ✅ Batch performance recommendations

#### Output Files
Results are saved in `../results/` directory:
- `batch_test_[directory]_[timestamp]_detailed.json` - Full results
- `batch_test_[directory]_[timestamp]_summary.json` - Summary statistics
- `batch_test_[directory]_[timestamp]_summary.csv` - Spreadsheet format

### 3. `image_processor.py`
Image quality assessment and optimization utilities.

#### Usage
```bash
# Assess single image quality
python image_processor.py assess /path/to/equation.jpg

# Assess and save results to JSON
python image_processor.py assess equation.jpg --save-json results.json

# Optimize single image
python image_processor.py optimize equation.jpg --output optimized.jpg

# Aggressive optimization for very poor quality
python image_processor.py optimize equation.jpg --aggressive

# Batch assess all images in directory
python image_processor.py batch-assess /path/to/directory/

# Batch optimize all images
python image_processor.py batch-optimize input_dir/ --output-directory output_dir/
```

#### Quality Metrics
- **Resolution**: Image dimensions and estimated DPI
- **Contrast Score**: Text-background separation (0-1)
- **Sharpness Score**: Focus quality using Laplacian variance
- **Brightness Score**: Average brightness (0-1)  
- **Noise Level**: Estimated noise/artifacts (0-1)
- **OCR Recommendation**: Boolean suitability assessment

## Testing Workflow

### 1. Single Image Testing
For testing individual handwritten equations:

```bash
# Step 1: Assess image quality first
python image_processor.py assess handwritten_equation.jpg

# Step 2: Test with OCR (optimize if needed)
python test_single_image.py handwritten_equation.jpg --optimize

# Step 3: Review results and recommendations
```

### 2. Batch Testing Workflow
For testing multiple images systematically:

```bash
# Step 1: Organize images by type
# Place in appropriate subdirectories:
# - basic_equations/
# - complex_equations/
# - integrals/
# - derivatives/
# - matrices/

# Step 2: Create expected LaTeX files (.txt) for accuracy testing

# Step 3: Run batch assessment
python image_processor.py batch-assess test_images/handwritten/basic_equations/

# Step 4: Optimize poor quality images if needed
python image_processor.py batch-optimize test_images/handwritten/basic_equations/ \
  --output-directory test_images/handwritten/basic_equations/optimized/

# Step 5: Run batch OCR testing
python batch_test_images.py test_images/handwritten/basic_equations/

# Step 6: Review summary and detailed results
```

### 3. Performance Analysis Workflow
For analyzing recognition performance across different equation types:

```bash
# Test each category separately
python batch_test_images.py test_images/handwritten/basic_equations/
python batch_test_images.py test_images/handwritten/complex_equations/
python batch_test_images.py test_images/handwritten/integrals/
python batch_test_images.py test_images/handwritten/derivatives/
python batch_test_images.py test_images/handwritten/matrices/

# Compare results across categories using the generated CSV files
```

## Understanding Results

### Success Indicators
- ✅ **High Confidence (≥0.8)**: Excellent recognition quality
- ✅ **Good Confidence (0.6-0.8)**: Acceptable results with minor issues
- ⚠️ **Fair Confidence (0.4-0.6)**: Usable but needs improvement
- ❌ **Poor Confidence (<0.4)**: Significant issues, needs attention

### Common Issues and Solutions

#### Low Confidence Scores
**Causes:**
- Poor image resolution
- Low contrast between text and background
- Blurry or out-of-focus images
- Handwriting too light or unclear

**Solutions:**
- Increase image resolution (300+ DPI recommended)
- Use darker writing instruments
- Improve lighting conditions
- Ensure camera stability and focus

#### Character Recognition Artifacts
**Symptoms:**
- Chinese characters appearing in results
- Garbled or nonsensical output
- Missing mathematical symbols

**Solutions:**
- Improve image preprocessing
- Use optimization with `--aggressive` flag
- Ensure clear, well-spaced handwriting
- Test with printed equations for comparison

#### Mathematical Content Issues
**Symptoms:**
- Missing mathematical notation
- Text-only recognition instead of math
- Incorrect symbol interpretation

**Solutions:**
- Ensure mathematical symbols are clearly written
- Use standard mathematical notation conventions
- Test with simpler equations first
- Verify handwriting follows recognizable patterns

### Quality Metrics Interpretation

#### Image Resolution
- **Excellent**: 600+ DPI equivalent
- **Good**: 300-600 DPI equivalent  
- **Poor**: <300 DPI equivalent

#### Contrast Score
- **Excellent**: 0.7-1.0
- **Good**: 0.5-0.7
- **Poor**: <0.5

#### Sharpness Score
- **Excellent**: 0.5-1.0
- **Good**: 0.3-0.5
- **Poor**: <0.3

## Troubleshooting

### Script Import Errors
If you get import errors, ensure you're running from the correct directory:
```bash
cd test_images/scripts/
python test_single_image.py ../../handwritten/basic_equations/equation.jpg
```

### Missing Dependencies
Install required packages:
```bash
pip install opencv-python pillow numpy
```

### API Credentials
Ensure your Mathpix API credentials are set in the `.env` file:
```
MATHPIX_APP_ID=your_app_id
MATHPIX_APP_KEY=your_app_key
```

### File Permissions
Make scripts executable if needed:
```bash
chmod +x *.py
```

## Best Practices

### Image Capture
1. **Use adequate lighting** - bright, even lighting without shadows
2. **Keep camera stable** - avoid blur from camera shake
3. **Fill the frame** - equation should occupy most of the image
4. **Use high resolution** - capture at maximum camera resolution
5. **Maintain perpendicular angle** - avoid skewed perspectives

### File Organization
1. **Use descriptive filenames** - indicate equation type and complexity
2. **Create expected LaTeX files** - for accuracy verification
3. **Organize by category** - separate basic and complex equations
4. **Document special cases** - note unusual handwriting or formats

### Testing Strategy
1. **Start with simple equations** - verify basic functionality first
2. **Test incrementally** - gradually increase complexity
3. **Compare similar equations** - identify pattern recognition issues
4. **Document findings** - keep notes on what works and what doesn't

## Contact and Support

For questions about the testing scripts:
1. Check the main project documentation
2. Review similar test cases in the results directory
3. Consult the Mathpix API documentation
4. Contact the development team with specific examples and error messages