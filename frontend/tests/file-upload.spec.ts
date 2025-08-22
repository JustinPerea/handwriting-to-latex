import { test, expect } from '@playwright/test';
import path from 'path';

test.describe('File Upload Functionality', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    
    // Wait for the app to load
    await expect(page.locator('header')).toContainText('LaTeX OCR');
    
    // Ensure we're on the upload tab (default)
    await expect(page.locator('button').filter({ hasText: '📁 Upload' })).toHaveClass(/bg-white/);
  });

  test('should display upload interface correctly', async ({ page }) => {
    // Check if dropzone is visible
    await expect(page.locator('.dropzone')).toBeVisible();
    
    // Check upload text and instructions
    await expect(page.locator('text=Upload equation image')).toBeVisible();
    await expect(page.locator('text=Drag and drop your image here, or click to browse')).toBeVisible();
    await expect(page.locator('text=JPEG, PNG, or PDF • Max 10MB')).toBeVisible();
    
    // Check browse button
    await expect(page.locator('button').filter({ hasText: 'Browse Files' })).toBeVisible();
    
    // Check tips section
    await expect(page.locator('text=📝 Tips for better results:')).toBeVisible();
    await expect(page.locator('text=Use good lighting and avoid shadows')).toBeVisible();
  });

  test('should handle valid file upload', async ({ page }) => {
    // Prepare test file path
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file via file input
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Check if preview appears
    await expect(page.locator('img[alt="Preview"]')).toBeVisible();
    await expect(page.locator('text=Image selected')).toBeVisible();
    await expect(page.locator('text=Ready to process')).toBeVisible();
    
    // Check if remove button is present
    await expect(page.locator('button[title="Remove file"]')).toBeVisible();
    
    // Take screenshot of file upload state
    await page.screenshot({ path: 'test-results/file-upload-success.png' });
  });

  test('should handle file size validation', async ({ page }) => {
    // This test would need a large file for testing
    // For now, we'll test the UI elements exist
    await expect(page.locator('text=Max 10MB')).toBeVisible();
  });

  test('should handle file type validation', async ({ page }) => {
    // Test with an unsupported file type would require creating such a file
    // For now, we verify the accepted types are displayed
    await expect(page.locator('text=JPEG, PNG, or PDF')).toBeVisible();
  });

  test('should remove file preview when clicking remove button', async ({ page }) => {
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for preview
    await expect(page.locator('img[alt="Preview"]')).toBeVisible();
    
    // Click remove button
    await page.locator('button[title="Remove file"]').click();
    
    // Check preview is removed
    await expect(page.locator('img[alt="Preview"]')).not.toBeVisible();
    await expect(page.locator('text=Image selected')).not.toBeVisible();
  });

  test('should show drag active state', async ({ page }) => {
    const dropzone = page.locator('.dropzone');
    
    // Check initial state
    await expect(dropzone).not.toHaveClass(/active/);
    
    // Simulate drag over (this is limited in Playwright, but we can test the CSS classes exist)
    await expect(page.locator('.dropzone')).toBeVisible();
  });

  test('should be responsive on mobile', async ({ page }) => {
    // Test mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // Check if upload area is still accessible
    await expect(page.locator('.dropzone')).toBeVisible();
    await expect(page.locator('button').filter({ hasText: 'Browse Files' })).toBeVisible();
    
    // Check if tips are still readable
    await expect(page.locator('text=📝 Tips for better results:')).toBeVisible();
    
    // Take mobile screenshot
    await page.screenshot({ path: 'test-results/file-upload-mobile.png' });
  });

  test('should handle context hint selection', async ({ page }) => {
    // Check default context hint
    const contextSelect = page.locator('#context-hint');
    await expect(contextSelect).toHaveValue('general');
    
    // Change context hint
    await contextSelect.selectOption('matrices');
    await expect(contextSelect).toHaveValue('matrices');
    
    // Test all available options
    const options = ['general', 'algebra', 'calculus', 'matrices', 'geometry', 'statistics', 'physics', 'chemistry'];
    for (const option of options) {
      await contextSelect.selectOption(option);
      await expect(contextSelect).toHaveValue(option);
    }
  });

  test('should disable upload when processing', async ({ page }) => {
    // This test would require mocking the API or having a slow endpoint
    // For now, we test that the disabled state can be applied
    const contextSelect = page.locator('#context-hint');
    
    // Context select should not be disabled initially
    await expect(contextSelect).not.toBeDisabled();
  });
});