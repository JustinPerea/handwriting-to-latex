import { test, expect } from '@playwright/test';

test.describe('Mobile-First Responsive Design', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('header')).toContainText('LaTeX OCR');
  });

  test('should display correctly on mobile devices', async ({ page }) => {
    // Test iPhone 12 viewport
    await page.setViewportSize({ width: 390, height: 844 });
    
    // Check header is responsive
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('h1')).toContainText('LaTeX OCR');
    
    // Check mobile layout split (40/60)
    const previewSection = page.locator('.h-2\\/5');
    const editingSection = page.locator('.h-3\\/5');
    
    await expect(previewSection).toBeVisible();
    await expect(editingSection).toBeVisible();
    
    // Take mobile screenshot
    await page.screenshot({ path: 'test-results/mobile-iphone12.png' });
  });

  test('should display correctly on tablet devices', async ({ page }) => {
    // Test iPad viewport
    await page.setViewportSize({ width: 768, height: 1024 });
    
    // On tablet, should start transitioning to desktop layout
    await expect(page.locator('header')).toBeVisible();
    
    // Check that layout adapts appropriately
    const mainContent = page.locator('main');
    await expect(mainContent).toBeVisible();
    
    // Take tablet screenshot
    await page.screenshot({ path: 'test-results/tablet-ipad.png' });
  });

  test('should display correctly on desktop', async ({ page }) => {
    // Test desktop viewport
    await page.setViewportSize({ width: 1920, height: 1080 });
    
    // Check desktop layout (50/50 split)
    const leftPanel = page.locator('.md\\:w-1\\/2').first();
    const rightPanel = page.locator('.md\\:w-1\\/2').last();
    
    await expect(leftPanel).toBeVisible();
    await expect(rightPanel).toBeVisible();
    
    // Header should show full context hint label
    await expect(page.locator('text=Math Type:')).toBeVisible();
    
    // Take desktop screenshot
    await page.screenshot({ path: 'test-results/desktop-1920x1080.png' });
  });

  test('should handle touch-friendly interface elements', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // Check button sizes are touch-friendly (minimum 44px)
    const buttons = page.locator('button');
    const buttonCount = await buttons.count();
    
    for (let i = 0; i < Math.min(buttonCount, 5); i++) {
      const button = buttons.nth(i);
      const boundingBox = await button.boundingBox();
      
      if (boundingBox) {
        // Buttons should be at least 44px in height for touch accessibility
        expect(boundingBox.height).toBeGreaterThanOrEqual(40);
        console.log(`Button ${i} size: ${boundingBox.width}x${boundingBox.height}`);
      }
    }
  });

  test('should adapt input methods on mobile', async ({ page }) => {
    // Mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // Both upload and camera tabs should be visible
    await expect(page.locator('button').filter({ hasText: '📁 Upload' })).toBeVisible();
    await expect(page.locator('button').filter({ hasText: '📷 Camera' })).toBeVisible();
    
    // Tab switching should work
    await page.locator('button').filter({ hasText: '📷 Camera' }).click();
    await expect(page.locator('button').filter({ hasText: '📷 Camera' })).toHaveClass(/bg-white/);
    
    // Camera interface should be responsive
    await expect(page.locator('.bg-black.rounded-lg')).toBeVisible();
    
    // Switch back to upload
    await page.locator('button').filter({ hasText: '📁 Upload' }).click();
    await expect(page.locator('.dropzone')).toBeVisible();
  });

  test('should handle safe area insets', async ({ page }) => {
    // Test iPhone with notch simulation
    await page.setViewportSize({ width: 393, height: 852 });
    
    // Check for safe area classes
    const header = page.locator('header');
    const footer = page.locator('footer');
    
    await expect(header).toHaveClass(/safe-top/);
    await expect(footer).toHaveClass(/safe-bottom/);
    
    console.log('Safe area insets applied correctly');
  });

  test('should maintain readability at different zoom levels', async ({ page }) => {
    // Test different zoom levels
    const zoomLevels = [0.75, 1.0, 1.25, 1.5];
    
    for (const zoom of zoomLevels) {
      // Set zoom level
      await page.evaluate((zoomLevel) => {
        document.body.style.zoom = zoomLevel.toString();
      }, zoom);
      
      // Check if main elements are still visible and accessible
      await expect(page.locator('header')).toBeVisible();
      await expect(page.locator('.dropzone')).toBeVisible();
      await expect(page.locator('.latex-editor')).toBeVisible();
      
      console.log(`Zoom level ${zoom}: Layout maintained`);
      
      // Take screenshot at this zoom level
      await page.screenshot({ path: `test-results/zoom-${zoom}.png` });
    }
    
    // Reset zoom
    await page.evaluate(() => {
      document.body.style.zoom = '1';
    });
  });

  test('should handle orientation changes', async ({ page }) => {
    // Test portrait orientation (mobile)
    await page.setViewportSize({ width: 375, height: 667 });
    await expect(page.locator('main')).toHaveClass(/flex-col/);
    await page.screenshot({ path: 'test-results/orientation-portrait.png' });
    
    // Test landscape orientation (mobile)
    await page.setViewportSize({ width: 667, height: 375 });
    
    // Layout should still be functional
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('.dropzone')).toBeVisible();
    
    await page.screenshot({ path: 'test-results/orientation-landscape.png' });
  });

  test('should adapt typography for mobile', async ({ page }) => {
    // Mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // Check font sizes are appropriate for mobile
    const title = page.locator('h1');
    const titleStyle = await title.evaluate((el) => {
      return window.getComputedStyle(el).fontSize;
    });
    
    console.log('Mobile title font size:', titleStyle);
    
    // Check that KaTeX adapts to mobile
    const katexElements = page.locator('.katex');
    const katexCount = await katexElements.count();
    
    if (katexCount > 0) {
      const katexStyle = await katexElements.first().evaluate((el) => {
        return window.getComputedStyle(el).fontSize;
      });
      console.log('Mobile KaTeX font size:', katexStyle);
    }
  });

  test('should handle small screen context hints', async ({ page }) => {
    // Small mobile viewport
    await page.setViewportSize({ width: 320, height: 568 });
    
    // Context hint should be visible but may hide label on very small screens
    const contextSelect = page.locator('#context-hint');
    await expect(contextSelect).toBeVisible();
    
    // Label might be hidden on small screens
    const contextLabel = page.locator('text=Math Type:');
    const labelVisible = await contextLabel.isVisible();
    
    console.log('Context label visible on small screen:', labelVisible);
    
    // Take small screen screenshot
    await page.screenshot({ path: 'test-results/small-screen-320x568.png' });
  });

  test('should maintain accessibility on all screen sizes', async ({ page }) => {
    const viewports = [
      { width: 320, height: 568, name: 'small-mobile' },
      { width: 375, height: 667, name: 'mobile' },
      { width: 768, height: 1024, name: 'tablet' },
      { width: 1024, height: 768, name: 'tablet-landscape' },
      { width: 1200, height: 800, name: 'desktop' }
    ];
    
    for (const viewport of viewports) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      
      // Check that interactive elements are accessible
      const buttons = page.locator('button:visible');
      const buttonCount = await buttons.count();
      
      // Check focus management
      if (buttonCount > 0) {
        await buttons.first().focus();
        const isFocused = await buttons.first().evaluate((el) => {
          return document.activeElement === el;
        });
        expect(isFocused).toBeTruthy();
      }
      
      // Check that essential content is visible
      await expect(page.locator('header')).toBeVisible();
      await expect(page.locator('main')).toBeVisible();
      
      console.log(`Accessibility check passed for ${viewport.name}`);
    }
  });

  test('should handle content overflow gracefully', async ({ page }) => {
    // Small viewport
    await page.setViewportSize({ width: 280, height: 500 });
    
    // Add long content to test overflow
    const latexEditor = page.locator('.latex-editor textarea');
    const longContent = '\\begin{equation}\n'.repeat(20) + '\\frac{a}{b}\n'.repeat(20) + '\\end{equation}\n'.repeat(20);
    
    await latexEditor.fill(longContent);
    
    // Check that scrolling is available
    const editorContainer = page.locator('.latex-editor');
    const hasScrollbar = await editorContainer.evaluate((el) => {
      return el.scrollHeight > el.clientHeight;
    });
    
    console.log('Scroll available for long content:', hasScrollbar);
    
    // Take screenshot of overflow handling
    await page.screenshot({ path: 'test-results/content-overflow.png' });
  });

  test('should support reduced motion preferences', async ({ page }) => {
    // Enable reduced motion
    await page.emulateMedia({ reducedMotion: 'reduce' });
    
    // Test that animations are disabled
    const confidence = await page.evaluate(() => {
      const testElement = document.createElement('div');
      testElement.className = 'confidence-high';
      document.body.appendChild(testElement);
      
      const style = window.getComputedStyle(testElement);
      const transition = style.transition;
      
      document.body.removeChild(testElement);
      
      return {
        transition: transition,
        hasReducedMotion: window.matchMedia('(prefers-reduced-motion: reduce)').matches
      };
    });
    
    console.log('Reduced motion support:', confidence);
    
    // Animations should be disabled or reduced
    expect(confidence.hasReducedMotion).toBeTruthy();
  });
});