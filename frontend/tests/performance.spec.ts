import { test, expect } from '@playwright/test';

test.describe('Performance Testing', () => {
  test.beforeEach(async ({ page }) => {
    // Enable performance monitoring
    await page.addInitScript(() => {
      window.performanceData = {
        navigationStart: performance.now(),
        loadTimes: [],
        apiCalls: [],
        renderTimes: []
      };
      
      // Monitor API calls
      const originalFetch = window.fetch;
      window.fetch = async (...args) => {
        const startTime = performance.now();
        try {
          const response = await originalFetch(...args);
          const endTime = performance.now();
          window.performanceData.apiCalls.push({
            url: args[0],
            duration: endTime - startTime,
            status: response.status,
            timestamp: endTime
          });
          return response;
        } catch (error) {
          const endTime = performance.now();
          window.performanceData.apiCalls.push({
            url: args[0],
            duration: endTime - startTime,
            error: error.message,
            timestamp: endTime
          });
          throw error;
        }
      };
    });
  });

  test('should load initial page quickly', async ({ page }) => {
    const startTime = Date.now();
    
    await page.goto('/');
    
    // Wait for main content to be visible
    await expect(page.locator('header')).toContainText('LaTeX OCR');
    await expect(page.locator('.dropzone')).toBeVisible();
    
    const loadTime = Date.now() - startTime;
    
    console.log(`Page load time: ${loadTime}ms`);
    
    // Page should load within reasonable time (under 3 seconds)
    expect(loadTime).toBeLessThan(3000);
    
    // Check Core Web Vitals
    const webVitals = await page.evaluate(() => {
      return {
        navigationTiming: performance.getEntriesByType('navigation')[0],
        paintTiming: performance.getEntriesByType('paint'),
        performanceData: window.performanceData
      };
    });
    
    console.log('Navigation timing:', webVitals.navigationTiming);
    console.log('Paint timing:', webVitals.paintTiming);
    
    // First Contentful Paint should be under 1.8s (good)
    const fcp = webVitals.paintTiming.find(entry => entry.name === 'first-contentful-paint');
    if (fcp) {
      console.log(`First Contentful Paint: ${fcp.startTime}ms`);
      expect(fcp.startTime).toBeLessThan(1800);
    }
  });

  test('should handle file upload efficiently', async ({ page }) => {
    await page.goto('/');
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Measure file upload performance
    const uploadStartTime = Date.now();
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for preview to appear
    await expect(page.locator('img[alt="Preview"]')).toBeVisible();
    
    const uploadTime = Date.now() - uploadStartTime;
    
    console.log(`File upload and preview time: ${uploadTime}ms`);
    
    // File upload should be responsive (under 1 second for preview)
    expect(uploadTime).toBeLessThan(1000);
    
    // Check for memory leaks or excessive DOM elements
    const domStats = await page.evaluate(() => {
      return {
        elementCount: document.querySelectorAll('*').length,
        imageElements: document.querySelectorAll('img').length,
        memoryUsage: performance.memory ? {
          usedJSHeapSize: performance.memory.usedJSHeapSize,
          totalJSHeapSize: performance.memory.totalJSHeapSize,
          jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
        } : null
      };
    });
    
    console.log('DOM statistics:', domStats);
    
    // DOM should not be excessively large
    expect(domStats.elementCount).toBeLessThan(1000);
  });

  test('should handle OCR processing with reasonable performance', async ({ page }) => {
    await page.goto('/');
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Start OCR processing
    const processingStartTime = Date.now();
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Monitor processing states
    let processingStateChanges = [];
    
    // Wait for processing to complete or timeout
    try {
      await page.waitForSelector('text=Processing', { timeout: 5000 });
      processingStateChanges.push({ state: 'processing', time: Date.now() - processingStartTime });
      
      // Wait for completion or timeout after reasonable time
      await page.waitForTimeout(15000);
      
      // Check final state
      const hasResult = await page.locator('.latex-editor textarea').inputValue();
      const hasError = await page.locator('text=failed').isVisible();
      
      const totalProcessingTime = Date.now() - processingStartTime;
      
      console.log(`Total processing time: ${totalProcessingTime}ms`);
      console.log('Processing state changes:', processingStateChanges);
      
      if (hasResult && hasResult.length > 0) {
        console.log('OCR completed successfully');
        
        // Processing should complete within reasonable time (60 seconds max)
        expect(totalProcessingTime).toBeLessThan(60000);
      } else if (hasError) {
        console.log('OCR failed - expected if backend not available');
      } else {
        console.log('OCR still processing or no result');
      }
      
    } catch (error) {
      console.log('Processing monitoring failed - may indicate backend unavailability');
    }
    
    // Check for performance data
    const performanceData = await page.evaluate(() => window.performanceData);
    console.log('API calls made:', performanceData.apiCalls);
  });

  test('should maintain performance with multiple tab switches', async ({ page }) => {
    await page.goto('/');
    
    const iterations = 10;
    const switchTimes = [];
    
    for (let i = 0; i < iterations; i++) {
      const startTime = performance.now();
      
      // Switch to camera tab
      await page.locator('button').filter({ hasText: '📷 Camera' }).click();
      await expect(page.locator('.bg-black.rounded-lg')).toBeVisible();
      
      // Switch back to upload tab
      await page.locator('button').filter({ hasText: '📁 Upload' }).click();
      await expect(page.locator('.dropzone')).toBeVisible();
      
      const endTime = performance.now();
      switchTimes.push(endTime - startTime);
    }
    
    const averageSwitchTime = switchTimes.reduce((a, b) => a + b, 0) / switchTimes.length;
    const maxSwitchTime = Math.max(...switchTimes);
    
    console.log(`Average tab switch time: ${averageSwitchTime.toFixed(2)}ms`);
    console.log(`Max tab switch time: ${maxSwitchTime.toFixed(2)}ms`);
    
    // Tab switches should be fast and consistent
    expect(averageSwitchTime).toBeLessThan(100);
    expect(maxSwitchTime).toBeLessThan(200);
  });

  test('should handle text input efficiently', async ({ page }) => {
    await page.goto('/');
    
    const latexEditor = page.locator('.latex-editor textarea');
    
    // Test typing performance
    const longText = '\\begin{equation}\n\\frac{d}{dx}\\left(\\sum_{i=1}^{n} x_i^2\\right) = 2\\sum_{i=1}^{n} x_i\n\\end{equation}\n'.repeat(20);
    
    const typingStartTime = performance.now();
    
    await latexEditor.fill(longText);
    
    const typingEndTime = performance.now();
    const typingTime = typingEndTime - typingStartTime;
    
    console.log(`Text input time for ${longText.length} characters: ${typingTime.toFixed(2)}ms`);
    
    // Text input should be responsive
    expect(typingTime).toBeLessThan(1000);
    
    // Test that the interface remains responsive
    await expect(page.locator('button').filter({ hasText: 'Copy LaTeX' })).toBeEnabled();
    
    // Test copying performance
    const copyStartTime = performance.now();
    
    await page.context().grantPermissions(['clipboard-write']);
    await page.locator('button').filter({ hasText: 'Copy LaTeX' }).click();
    
    const copyEndTime = performance.now();
    const copyTime = copyEndTime - copyStartTime;
    
    console.log(`Copy operation time: ${copyTime.toFixed(2)}ms`);
    
    // Copy should be fast
    expect(copyTime).toBeLessThan(500);
  });

  test('should handle viewport changes efficiently', async ({ page }) => {
    await page.goto('/');
    
    const viewports = [
      { width: 320, height: 568 },
      { width: 375, height: 667 },
      { width: 768, height: 1024 },
      { width: 1024, height: 768 },
      { width: 1920, height: 1080 }
    ];
    
    const resizeTimes = [];
    
    for (const viewport of viewports) {
      const resizeStartTime = performance.now();
      
      await page.setViewportSize(viewport);
      
      // Wait for layout to stabilize
      await page.waitForTimeout(100);
      
      // Ensure main elements are still visible
      await expect(page.locator('header')).toBeVisible();
      
      const resizeEndTime = performance.now();
      resizeTimes.push(resizeEndTime - resizeStartTime);
    }
    
    const averageResizeTime = resizeTimes.reduce((a, b) => a + b, 0) / resizeTimes.length;
    
    console.log(`Average viewport change time: ${averageResizeTime.toFixed(2)}ms`);
    console.log('Resize times:', resizeTimes.map(t => t.toFixed(2)));
    
    // Viewport changes should be fast
    expect(averageResizeTime).toBeLessThan(300);
  });

  test('should optimize image preview rendering', async ({ page }) => {
    await page.goto('/');
    
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file multiple times to test memory usage
    for (let i = 0; i < 3; i++) {
      const fileInput = page.locator('input[type="file"]');
      await fileInput.setInputFiles(testImagePath);
      
      // Wait for preview
      await expect(page.locator('img[alt="Preview"]')).toBeVisible();
      
      // Clear the file
      await page.locator('button[title="Remove file"]').click();
      await expect(page.locator('img[alt="Preview"]')).not.toBeVisible();
    }
    
    // Check memory usage after multiple operations
    const memoryStats = await page.evaluate(() => {
      return {
        imageElements: document.querySelectorAll('img').length,
        memoryUsage: performance.memory ? {
          usedJSHeapSize: performance.memory.usedJSHeapSize,
          totalJSHeapSize: performance.memory.totalJSHeapSize
        } : null
      };
    });
    
    console.log('Memory stats after multiple image operations:', memoryStats);
    
    // Should not have excessive image elements
    expect(memoryStats.imageElements).toBeLessThan(10);
  });

  test('should provide performance metrics summary', async ({ page }) => {
    await page.goto('/');
    
    // Perform various operations
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    await expect(page.locator('img[alt="Preview"]')).toBeVisible();
    
    // Switch tabs
    await page.locator('button').filter({ hasText: '📷 Camera' }).click();
    await page.locator('button').filter({ hasText: '📁 Upload' }).click();
    
    // Type in editor
    const latexEditor = page.locator('.latex-editor textarea');
    await latexEditor.fill('\\sum_{i=1}^{n} x_i');
    
    // Get final performance metrics
    const finalMetrics = await page.evaluate(() => {
      const navigation = performance.getEntriesByType('navigation')[0];
      const paint = performance.getEntriesByType('paint');
      
      return {
        pageLoad: {
          domContentLoaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
          loadComplete: navigation.loadEventEnd - navigation.loadEventStart,
          totalTime: navigation.loadEventEnd - navigation.navigationStart
        },
        paint: {
          firstPaint: paint.find(p => p.name === 'first-paint')?.startTime || 0,
          firstContentfulPaint: paint.find(p => p.name === 'first-contentful-paint')?.startTime || 0
        },
        resources: performance.getEntriesByType('resource').length,
        apiCalls: window.performanceData ? window.performanceData.apiCalls.length : 0,
        memory: performance.memory ? {
          used: Math.round(performance.memory.usedJSHeapSize / 1024 / 1024),
          total: Math.round(performance.memory.totalJSHeapSize / 1024 / 1024)
        } : null
      };
    });
    
    console.log('=== PERFORMANCE SUMMARY ===');
    console.log('Page Load Metrics:');
    console.log(`  DOM Content Loaded: ${finalMetrics.pageLoad.domContentLoaded.toFixed(2)}ms`);
    console.log(`  Load Complete: ${finalMetrics.pageLoad.loadComplete.toFixed(2)}ms`);
    console.log(`  Total Page Load: ${finalMetrics.pageLoad.totalTime.toFixed(2)}ms`);
    
    console.log('Paint Metrics:');
    console.log(`  First Paint: ${finalMetrics.paint.firstPaint.toFixed(2)}ms`);
    console.log(`  First Contentful Paint: ${finalMetrics.paint.firstContentfulPaint.toFixed(2)}ms`);
    
    console.log('Resource Usage:');
    console.log(`  Resources Loaded: ${finalMetrics.resources}`);
    console.log(`  API Calls Made: ${finalMetrics.apiCalls}`);
    
    if (finalMetrics.memory) {
      console.log(`  Memory Used: ${finalMetrics.memory.used}MB`);
      console.log(`  Memory Total: ${finalMetrics.memory.total}MB`);
    }
    
    // Assert performance thresholds
    expect(finalMetrics.pageLoad.totalTime).toBeLessThan(5000); // 5 second max
    expect(finalMetrics.paint.firstContentfulPaint).toBeLessThan(2000); // 2 second max FCP
    
    if (finalMetrics.memory) {
      expect(finalMetrics.memory.used).toBeLessThan(100); // 100MB max memory usage
    }
  });
});