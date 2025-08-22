#!/bin/bash

# Setup script for Mathpix testing utilities
# Makes all Python scripts executable and installs required dependencies

echo "🚀 Setting up Mathpix testing utilities..."

# Make scripts executable
chmod +x test_single_image.py
chmod +x batch_test_images.py  
chmod +x image_processor.py

echo "✅ Made scripts executable"

# Check if required Python packages are installed
echo "🔍 Checking Python dependencies..."

python3 -c "import cv2" 2>/dev/null || {
    echo "❌ OpenCV not found. Install with: pip install opencv-python"
    exit 1
}

python3 -c "import PIL" 2>/dev/null || {
    echo "❌ Pillow not found. Install with: pip install pillow"  
    exit 1
}

python3 -c "import numpy" 2>/dev/null || {
    echo "❌ NumPy not found. Install with: pip install numpy"
    exit 1
}

echo "✅ All dependencies are available"

# Create results directory if it doesn't exist
mkdir -p ../results
echo "✅ Created results directory"

# Check if we can import the main app modules
cd ../..
python3 -c "from app.services.mathpix_client import MathpixClient" 2>/dev/null || {
    echo "⚠️  Cannot import MathpixClient. Ensure you're in the correct directory and app is properly configured."
    exit 1
}

echo "✅ App modules are accessible"

cd test_images/scripts/

echo ""
echo "🎉 Setup complete! You can now use:"
echo "   ./test_single_image.py [image_path]"
echo "   ./batch_test_images.py [directory_path]"  
echo "   ./image_processor.py [command] [args]"
echo ""
echo "📖 See README.md for detailed usage instructions"