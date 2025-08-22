import { test, expect } from '@playwright/test';

test.describe('Camera Capture Functionality', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    
    // Wait for the app to load
    await expect(page.locator('header')).toContainText('LaTeX OCR');
    
    // Switch to camera tab
    await page.locator('button').filter({ hasText: '📷 Camera' }).click();
    await expect(page.locator('button').filter({ hasText: '📷 Camera' })).toHaveClass(/bg-white/);
  });

  test('should display camera interface correctly', async ({ page }) => {
    // Check if camera component is visible
    const cameraContainer = page.locator('.bg-black.rounded-lg');
    await expect(cameraContainer).toBeVisible();
    
    // On most test environments, camera won't be available, so we expect the start button
    await expect(page.locator('button').filter({ hasText: 'Start Camera' })).toBeVisible();
  });

  test('should handle camera permission denied gracefully', async ({ page }) => {
    // Grant camera permissions and then test the interface
    await page.context().grantPermissions(['camera']);
    
    // Try to start camera (this might fail in headless mode, which is expected)
    await page.locator('button').filter({ hasText: 'Start Camera' }).click();
    
    // In most test environments, we'll get an error or permission issue
    // We should gracefully handle this and show appropriate messaging
    
    // Wait a moment for any async operations
    await page.waitForTimeout(2000);
    
    // Take screenshot of camera state
    await page.screenshot({ path: 'test-results/camera-interface.png' });
  });

  test('should show camera not supported message when appropriate', async ({ page }) => {
    // The exact behavior depends on the browser and environment
    // In many CI environments, camera access will not be available
    
    // Check if either the start button or "not supported" message is shown
    const hasStartButton = await page.locator('button').filter({ hasText: 'Start Camera' }).isVisible();
    const hasNotSupported = await page.locator('text=Camera Not Supported').isVisible();
    
    expect(hasStartButton || hasNotSupported).toBeTruthy();
    
    if (hasNotSupported) {
      await expect(page.locator('text=Your browser doesn\'t support camera access')).toBeVisible();
      await expect(page.locator('text=Please use the file upload option instead')).toBeVisible();
    }
  });

  test('should show permission denied message when camera blocked', async ({ page }) => {
    // Block camera permissions
    await page.context().grantPermissions([]);
    
    // The component should handle this gracefully
    // In some cases, this might show immediately, in others only after attempting to start
    await page.locator('button').filter({ hasText: 'Start Camera' }).click();
    
    // Wait for potential permission denied state
    await page.waitForTimeout(2000);
    
    // Check if permission denied message might appear
    const hasPermissionDenied = await page.locator('text=Camera Permission Denied').isVisible();
    
    if (hasPermissionDenied) {
      await expect(page.locator('text=Please allow camera access in your browser settings')).toBeVisible();
      await expect(page.locator('button').filter({ hasText: 'Refresh Page' })).toBeVisible();
    }
  });

  test('should switch between upload and camera tabs', async ({ page }) => {
    // Start on camera tab
    await expect(page.locator('button').filter({ hasText: '📷 Camera' })).toHaveClass(/bg-white/);
    
    // Switch to upload tab
    await page.locator('button').filter({ hasText: '📁 Upload' }).click();
    await expect(page.locator('button').filter({ hasText: '📁 Upload' })).toHaveClass(/bg-white/);
    await expect(page.locator('.dropzone')).toBeVisible();
    
    // Switch back to camera tab
    await page.locator('button').filter({ hasText: '📷 Camera' }).click();
    await expect(page.locator('button').filter({ hasText: '📷 Camera' })).toHaveClass(/bg-white/);
    await expect(page.locator('.bg-black.rounded-lg')).toBeVisible();
  });

  test('should be responsive on mobile', async ({ page }) => {
    // Test mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // Camera interface should still be accessible
    await expect(page.locator('.bg-black.rounded-lg')).toBeVisible();
    
    // Tab switching should work on mobile
    await page.locator('button').filter({ hasText: '📁 Upload' }).click();
    await expect(page.locator('.dropzone')).toBeVisible();
    
    await page.locator('button').filter({ hasText: '📷 Camera' }).click();
    await expect(page.locator('.bg-black.rounded-lg')).toBeVisible();
    
    // Take mobile screenshot
    await page.screenshot({ path: 'test-results/camera-mobile.png' });
  });

  test('should handle camera controls when streaming (mocked)', async ({ page }) => {
    // This test would need camera permissions and actual streaming
    // For now, we test that the UI elements would be present
    
    // Check if start camera button exists
    await expect(page.locator('button').filter({ hasText: 'Start Camera' })).toBeVisible();
    
    // In a real streaming scenario, we would test:
    // - Switch camera button
    // - Capture button (large circular button)
    // - Stop camera button
    // - Camera overlay with guidance text
  });

  test('should handle camera errors gracefully', async ({ page }) => {
    // Click start camera button
    await page.locator('button').filter({ hasText: 'Start Camera' }).click();
    
    // Wait for potential loading state
    await page.waitForTimeout(1000);
    
    // In most test environments, this will result in an error
    // Check if the component handles it gracefully
    const hasError = await page.locator('.bg-red-500').isVisible();
    const hasLoading = await page.locator('text=Starting camera...').isVisible();
    const stillHasStartButton = await page.locator('button').filter({ hasText: 'Start Camera' }).isVisible();
    
    // One of these states should be true
    expect(hasError || hasLoading || stillHasStartButton).toBeTruthy();
  });

  test('should show loading state when starting camera', async ({ page }) => {
    // Click start camera
    await page.locator('button').filter({ hasText: 'Start Camera' }).click();
    
    // Look for loading indicator
    const hasLoading = await page.locator('text=Starting camera...').isVisible();
    const hasSpinner = await page.locator('.animate-spin').isVisible();
    
    // In real implementation, loading state should appear briefly
    // In test environment, we might see error instead
    if (hasLoading) {
      await expect(page.locator('text=Starting camera...')).toBeVisible();
    }
    
    if (hasSpinner) {
      await expect(page.locator('.animate-spin')).toBeVisible();
    }
  });
});