# Test Images Directory

This directory contains organized test images for validating handwritten mathematical equation recognition using the Mathpix Text API.

## Directory Structure

```
test_images/
├── README.md                          # This documentation
├── handwritten/                       # Handwritten equation images
│   ├── basic_equations/               # Simple equations (ax + b = c)
│   ├── complex_equations/             # Advanced equations (quadratics, exponentials)
│   ├── integrals/                     # Integration expressions
│   ├── derivatives/                   # Differentiation expressions
│   └── matrices/                      # Matrix and vector equations
├── printed/                           # Printed/typed equations for comparison
├── results/                           # Test results and analysis reports
└── scripts/                           # Testing and processing utilities
```

## Image Guidelines

### File Naming Convention
Use descriptive names that indicate the mathematical content:
- `linear_equation_01.jpg` - Simple linear equation
- `quadratic_formula_handwritten.jpg` - Quadratic formula
- `integral_polynomial_clear.png` - Clear polynomial integration
- `matrix_2x2_multiplication.jpg` - 2x2 matrix multiplication

### Image Quality Requirements

#### ✅ Recommended Specifications
- **Resolution**: Minimum 300 DPI, recommended 600 DPI
- **Format**: JPEG or PNG
- **Size**: 800x600 pixels minimum for handwritten content
- **File Size**: 1-5 MB (high quality, not over-compressed)
- **Background**: Clean, white or light-colored background
- **Contrast**: High contrast between ink/pencil and background

#### ✅ Photography Best Practices
1. **Lighting**: Even, bright lighting without shadows
2. **Angle**: Perpendicular to the paper (not at an angle)
3. **Focus**: Sharp focus on the mathematical content
4. **Cropping**: Include minimal background, focus on equation area
5. **Handwriting**: Clear, well-spaced mathematical expressions

#### ❌ Avoid These Issues
- Blurry or out-of-focus images
- Poor lighting with shadows
- Low contrast (light pencil on white paper)
- Skewed or angled photos
- Cluttered backgrounds
- Overlapping mathematical expressions
- Excessive JPEG compression artifacts

### Content Categories

#### Basic Equations (`handwritten/basic_equations/`)
- Linear equations: `ax + b = c`
- Simple quadratics: `x² + bx + c = 0`
- Basic fractions: `a/b + c/d`
- Simple radicals: `√x + y`

#### Complex Equations (`handwritten/complex_equations/`)
- Quadratic formula
- Exponential functions
- Logarithmic expressions
- Trigonometric equations
- Systems of equations

#### Integrals (`handwritten/integrals/`)
- Indefinite integrals: `∫ f(x) dx`
- Definite integrals: `∫[a,b] f(x) dx`
- Multiple integrals
- Integration by parts

#### Derivatives (`handwritten/derivatives/`)
- Basic derivatives: `d/dx f(x)`
- Chain rule applications
- Product rule expressions
- Partial derivatives

#### Matrices (`handwritten/matrices/`)
- 2x2 and 3x3 matrices
- Matrix multiplication
- Determinants
- Vector operations

## Adding New Test Images

### 1. Choose the Correct Directory
Place images in the appropriate subdirectory based on mathematical content type.

### 2. Follow Naming Convention
Use descriptive, consistent naming:
```bash
# Good examples
basic_linear_equation_clear.jpg
quadratic_formula_neat_handwriting.png
integral_by_parts_example_01.jpg

# Avoid
IMG_1234.jpg
equation.png
test.jpg
```

### 3. Document the Image
Create a corresponding `.txt` file with the expected LaTeX output:
```bash
# For: quadratic_formula_neat.jpg
# Create: quadratic_formula_neat.txt
# Content: x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}
```

### 4. Verify Image Quality
Before adding, ensure the image meets quality requirements:
- Check resolution and clarity
- Verify mathematical content is readable
- Test with the recognition system

## Testing Procedures

### Quick Single Image Test
```bash
python test_with_real_image.py test_images/handwritten/basic_equations/linear_01.jpg
```

### Batch Testing
```bash
python scripts/batch_test_images.py test_images/handwritten/basic_equations/
```

### Quality Assessment
```bash
python scripts/assess_image_quality.py test_images/handwritten/basic_equations/linear_01.jpg
```

## Results Documentation

### Individual Test Results
Store results in `results/` directory with matching names:
- `linear_01_result.json` - API response data
- `linear_01_analysis.txt` - Human-readable analysis

### Batch Test Results
- `batch_basic_equations_YYYY-MM-DD.json` - Batch results
- `performance_summary_YYYY-MM-DD.csv` - Performance metrics

## Performance Metrics

Track these metrics for each image:
- **Processing Time**: API response time in milliseconds
- **Overall Confidence**: Mathpix confidence score (0-1)
- **Symbol Count**: Number of recognized mathematical symbols
- **Accuracy**: Manual verification against expected LaTeX
- **Recognition Issues**: Common problems (artifacts, missing symbols)

## Best Practices for Contributors

### Image Collection
1. Use consistent handwriting style when possible
2. Write clearly with adequate spacing
3. Use dark ink/pencil for better contrast
4. Include a variety of difficulty levels
5. Test both neat and typical handwriting styles

### Documentation
1. Always include expected LaTeX output
2. Note any special characteristics (unusual handwriting, complex formatting)
3. Document known issues or edge cases
4. Include confidence scores and processing times

### Quality Control
1. Test new images before committing
2. Verify LaTeX output accuracy
3. Check for consistent file naming
4. Ensure appropriate directory placement

## Troubleshooting Common Issues

### Low Confidence Scores
- Check image resolution and clarity
- Improve contrast between writing and background
- Ensure proper lighting without shadows
- Consider re-writing with clearer handwriting

### Missing Mathematical Symbols
- Verify symbols are clearly written
- Check for sufficient spacing between elements
- Ensure special characters (∫, ∑, √) are well-formed
- Consider testing with different handwriting styles

### Character Recognition Artifacts
- Chinese characters appearing in results usually indicate poor image quality
- Improve image preprocessing and contrast enhancement
- Test with different lighting conditions

## Contact and Support

For questions about test image procedures or recognition issues:
1. Check existing results in `results/` directory
2. Review similar successful test cases
3. Consult the main project documentation
4. Contact the development team with specific examples

## Version History

- **v1.0** - Initial directory structure and documentation
- **Current** - Comprehensive testing framework with organized categories