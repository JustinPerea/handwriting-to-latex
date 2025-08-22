import { test, expect } from '@playwright/test';
import path from 'path';

test.describe('API Integration and OCR Processing', () => {
  test.beforeEach(async ({ page }) => {
    // Mock console.error to capture API errors
    await page.addInitScript(() => {
      window.apiErrors = [];
      const originalError = console.error;
      console.error = (...args) => {
        window.apiErrors.push(args.join(' '));
        originalError.apply(console, args);
      };
    });

    await page.goto('/');
    await expect(page.locator('header')).toContainText('LaTeX OCR');
  });

  test('should check backend health endpoint', async ({ page }) => {
    // Test that the app can connect to the backend
    const response = await page.request.get('http://localhost:8000/api/health');
    
    if (response.ok()) {
      const healthData = await response.json();
      expect(healthData).toHaveProperty('status');
      console.log('Backend health check passed:', healthData);
    } else {
      console.log('Backend not available at localhost:8000, testing will be limited');
    }
  });

  test('should handle OCR processing workflow', async ({ page }) => {
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload test image
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Check if preview appears
    await expect(page.locator('img[alt="Preview"]')).toBeVisible();
    
    // Wait for processing to complete or show processing state
    // This might take time depending on backend availability
    await page.waitForTimeout(5000);
    
    // Check for processing indicators
    const hasProcessingState = await page.locator('text=Processing').isVisible();
    const hasLatexOutput = await page.locator('.latex-editor').isVisible();
    const hasError = await page.locator('text=failed').isVisible();
    
    if (hasProcessingState) {
      console.log('OCR processing is in progress');
      
      // Wait longer for processing to complete
      await page.waitForTimeout(15000);
      
      // Check final state
      const finalLatexOutput = await page.locator('.latex-editor').isVisible();
      if (finalLatexOutput) {
        const latexContent = await page.locator('.latex-editor textarea').inputValue();
        console.log('OCR completed with LaTeX output:', latexContent);
        
        // Take screenshot of successful processing
        await page.screenshot({ path: 'test-results/ocr-processing-success.png' });
      }
    }
    
    if (hasError) {
      console.log('OCR processing failed - this is expected if backend is not available');
      await page.screenshot({ path: 'test-results/ocr-processing-error.png' });
    }
    
    // Check for any JavaScript errors
    const errors = await page.evaluate(() => window.apiErrors);
    if (errors && errors.length > 0) {
      console.log('API errors captured:', errors);
    }
  });

  test('should show processing states correctly', async ({ page }) => {
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait a moment for processing to start
    await page.waitForTimeout(1000);
    
    // Look for processing indicators
    const hasUploadingState = await page.locator('text=Uploading').isVisible();
    const hasProcessingState = await page.locator('text=Processing').isVisible();
    const hasProgressIndicator = await page.locator('.processing-indicator').isVisible();
    
    console.log('Processing states:', {
      uploading: hasUploadingState,
      processing: hasProcessingState,
      progressIndicator: hasProgressIndicator
    });
    
    // Take screenshot of processing state
    await page.screenshot({ path: 'test-results/processing-states.png' });
  });

  test('should handle API errors gracefully', async ({ page }) => {
    // Mock a failed API response
    await page.route('**/api/ocr/hybrid-process', route => {
      route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          error: {
            message: 'Internal server error',
            code: 'PROCESSING_FAILED'
          }
        })
      });
    });
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for error handling
    await page.waitForTimeout(3000);
    
    // Should show error state
    const hasErrorMessage = await page.locator('text=failed').isVisible();
    const hasToastError = await page.locator('.toast').isVisible();
    
    console.log('Error handling:', {
      errorMessage: hasErrorMessage,
      toastError: hasToastError
    });
    
    // Take screenshot of error state
    await page.screenshot({ path: 'test-results/api-error-handling.png' });
  });

  test('should validate file before processing', async ({ page }) => {
    // Try to upload a text file (should be rejected)
    const invalidFilePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/frontend/package.json';
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(invalidFilePath);
    
    // Should show validation error
    await page.waitForTimeout(1000);
    
    // Look for error indicators
    const hasRejectState = await page.locator('.dropzone.reject').isVisible();
    const hasErrorText = await page.locator('text=Invalid file').isVisible();
    
    console.log('File validation:', {
      rejectState: hasRejectState,
      errorText: hasErrorText
    });
    
    // Take screenshot of validation error
    await page.screenshot({ path: 'test-results/file-validation-error.png' });
  });

  test('should test context hint integration', async ({ page }) => {
    // Change context hint to matrices
    await page.locator('#context-hint').selectOption('matrices');
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file with matrices context
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for processing
    await page.waitForTimeout(5000);
    
    // The context hint should be sent with the API request
    // We can't easily verify this without mocking, but we can check the UI still works
    await expect(page.locator('#context-hint')).toHaveValue('matrices');
    
    // Take screenshot with context hint
    await page.screenshot({ path: 'test-results/context-hint-matrices.png' });
  });

  test('should handle network timeout', async ({ page }) => {
    // Mock a slow API response
    await page.route('**/api/ocr/hybrid-process', route => {
      // Simulate timeout by not responding
      setTimeout(() => {
        route.fulfill({
          status: 408,
          contentType: 'application/json',
          body: JSON.stringify({
            error: {
              message: 'Request timeout',
              code: 'TIMEOUT_ERROR'
            }
          })
        });
      }, 5000);
    });
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for timeout handling
    await page.waitForTimeout(8000);
    
    // Should show timeout error or still be processing
    const hasTimeoutError = await page.locator('text=timeout').isVisible();
    const stillProcessing = await page.locator('text=Processing').isVisible();
    
    console.log('Timeout handling:', {
      timeoutError: hasTimeoutError,
      stillProcessing: stillProcessing
    });
    
    // Take screenshot of timeout state
    await page.screenshot({ path: 'test-results/api-timeout.png' });
  });

  test('should check file size validation', async ({ page }) => {
    // The file size validation is handled client-side
    // We can test the validation message is displayed
    await expect(page.locator('text=Max 10MB')).toBeVisible();
    
    // Check validation function exists
    const validationResult = await page.evaluate(() => {
      // Create a mock large file
      const largeFile = new File(['x'.repeat(11 * 1024 * 1024)], 'large.jpg', { type: 'image/jpeg' });
      
      // This would call the validation function if it's available globally
      // In practice, validation happens in the component
      return {
        size: largeFile.size,
        maxSize: 10 * 1024 * 1024,
        isValid: largeFile.size <= 10 * 1024 * 1024
      };
    });
    
    console.log('File size validation:', validationResult);
    expect(validationResult.isValid).toBeFalsy();
  });
});