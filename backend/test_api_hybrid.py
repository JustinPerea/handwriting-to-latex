#!/usr/bin/env python3
"""
Test API hybrid processing endpoints with a real image file.
"""

import requests
import json
import time
from PIL import Image
import os

def test_hybrid_api():
    """Test hybrid API processing."""
    
    print("=== Testing Hybrid OCR API ===")
    
    base_url = "http://localhost:8000"
    
    # Create a simple test image (since we can't use IMG_1423.JPG directly without Mathpix)
    image_path = "test_images/handwritten/matrices/IMG_1423.JPG"
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return
        
    # Test 1: Regular OCR process endpoint with hybrid=false
    print("\n1. Testing regular OCR endpoint...")
    try:
        with open(image_path, 'rb') as f:
            files = {'image': ('test.jpg', f, 'image/jpeg')}
            data = {'hybrid': 'false'}
            
            response = requests.post(f"{base_url}/api/ocr/process", files=files, data=data, timeout=30)
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ Regular processing successful")
                print(f"   ✅ Has latex: {'latex' in result}")
            else:
                print(f"   ❌ Error: {response.text[:200]}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    # Test 2: OCR process endpoint with hybrid=true
    print("\n2. Testing OCR endpoint with hybrid=true...")
    try:
        with open(image_path, 'rb') as f:
            files = {'image': ('test.jpg', f, 'image/jpeg')}
            data = {
                'hybrid': 'true',
                'context_hint': 'eigenvalue',
                'correction_level': 'auto'
            }
            
            response = requests.post(f"{base_url}/api/ocr/process", files=files, data=data, timeout=30)
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ Hybrid processing successful")
                print(f"   ✅ Has raw_latex: {'raw_latex' in result}")
                print(f"   ✅ Has corrected_latex: {'corrected_latex' in result}")
                print(f"   ✅ Has corrections: {'correction_summary' in result}")
                
                if 'correction_summary' in result:
                    corrections = result['correction_summary'].get('corrections_applied', [])
                    print(f"   ✅ Corrections applied: {len(corrections)}")
                    
            else:
                print(f"   ❌ Error: {response.text[:500]}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    # Test 3: Dedicated hybrid endpoint
    print("\n3. Testing dedicated hybrid endpoint...")
    try:
        with open(image_path, 'rb') as f:
            files = {'image': ('test.jpg', f, 'image/jpeg')}
            data = {
                'context_hint': 'matrix',
                'correction_level': 'auto',
                'include_alternatives': 'false'
            }
            
            response = requests.post(f"{base_url}/api/ocr/process-hybrid", files=files, data=data, timeout=30)
            print(f"   Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"   ✅ Dedicated hybrid endpoint successful")
                print(f"   ✅ Recommended for use: {result.get('recommended_for_use')}")
                print(f"   ✅ Has metadata: {'metadata' in result}")
                
                if 'metadata' in result and 'confidence_before' in result['metadata']:
                    before = result['metadata']['confidence_before']
                    after = result['metadata']['confidence_after']
                    print(f"   ✅ Confidence: {before:.3f} → {after:.3f}")
                    
            else:
                print(f"   ❌ Error: {response.text[:500]}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    print("\n=== API Testing Complete ===")

if __name__ == "__main__":
    test_hybrid_api()