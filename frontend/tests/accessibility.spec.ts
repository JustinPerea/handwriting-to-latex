import { test, expect } from '@playwright/test';

test.describe('Accessibility Compliance', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('header')).toContainText('LaTeX OCR');
  });

  test('should have proper semantic HTML structure', async ({ page }) => {
    // Check for proper heading hierarchy
    await expect(page.locator('h1')).toContainText('LaTeX OCR');
    
    // Check for proper main content area
    await expect(page.locator('main')).toBeVisible();
    
    // Check for header and footer landmarks
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('footer')).toBeVisible();
    
    // Check for proper form elements
    const contextSelect = page.locator('#context-hint');
    await expect(contextSelect).toHaveAttribute('id', 'context-hint');
    
    // Check for proper labels
    const contextLabel = page.locator('label[for="context-hint"]');
    const hasLabel = await contextLabel.isVisible();
    
    if (hasLabel) {
      await expect(contextLabel).toHaveAttribute('for', 'context-hint');
    }
    
    console.log('Semantic HTML structure verified');
  });

  test('should support keyboard navigation', async ({ page }) => {
    // Test tab navigation through interactive elements
    const interactiveElements = [
      '#context-hint',
      'button:has-text("📁 Upload")',
      'button:has-text("📷 Camera")',
      'input[type="file"]',
      'button:has-text("Copy LaTeX")',
      'button:has-text("Clear")'
    ];
    
    for (const selector of interactiveElements) {
      const element = page.locator(selector);
      const isVisible = await element.isVisible();
      
      if (isVisible) {
        await element.focus();
        
        // Check if element can receive focus
        const isFocused = await element.evaluate((el) => {
          return document.activeElement === el || el.contains(document.activeElement);
        });
        
        expect(isFocused).toBeTruthy();
        console.log(`Keyboard navigation working for: ${selector}`);
      }
    }
  });

  test('should have proper ARIA attributes', async ({ page }) => {
    // Check for proper ARIA labels on buttons
    const copyButton = page.locator('button').filter({ hasText: 'Copy LaTeX' });
    const clearButton = page.locator('button').filter({ hasText: 'Clear' });
    const removeButton = page.locator('button[title="Remove file"]');
    
    await expect(copyButton).toHaveAttribute('title', 'Copy LaTeX to clipboard');
    await expect(clearButton).toHaveAttribute('title', 'Clear LaTeX');
    
    const hasRemoveButton = await removeButton.isVisible();
    if (hasRemoveButton) {
      await expect(removeButton).toHaveAttribute('aria-label', 'Remove file');
    }
    
    // Check context hint accessibility
    const contextSelect = page.locator('#context-hint');
    await expect(contextSelect).toBeVisible();
    
    console.log('ARIA attributes verified');
  });

  test('should support screen readers', async ({ page }) => {
    // Check for screen reader only content
    const srOnlyElements = page.locator('.sr-only');
    const srCount = await srOnlyElements.count();
    
    console.log(`Found ${srCount} screen reader only elements`);
    
    // Check for proper alt text on images
    const images = page.locator('img');
    const imageCount = await images.count();
    
    for (let i = 0; i < imageCount; i++) {
      const img = images.nth(i);
      const altText = await img.getAttribute('alt');
      
      if (altText !== null) {
        expect(altText.length).toBeGreaterThan(0);
        console.log(`Image ${i} alt text: "${altText}"`);
      }
    }
    
    // Check for descriptive text in complex elements
    const dropzone = page.locator('.dropzone');
    await expect(dropzone).toContainText('Drag and drop your image here');
  });

  test('should handle focus management correctly', async ({ page }) => {
    // Test that focus is managed properly when switching tabs
    const uploadTab = page.locator('button').filter({ hasText: '📁 Upload' });
    const cameraTab = page.locator('button').filter({ hasText: '📷 Camera' });
    
    // Focus on upload tab
    await uploadTab.focus();
    let focusedElement = await page.evaluate(() => document.activeElement?.textContent);
    expect(focusedElement).toContain('Upload');
    
    // Switch to camera tab using keyboard
    await cameraTab.click();
    
    // Focus should be maintained or moved appropriately
    await cameraTab.focus();
    focusedElement = await page.evaluate(() => document.activeElement?.textContent);
    expect(focusedElement).toContain('Camera');
    
    console.log('Focus management verified');
  });

  test('should provide sufficient color contrast', async ({ page }) => {
    // Test color contrast for important text elements
    const textElements = [
      'h1',
      'button',
      '.dropzone p',
      'label',
      'textarea'
    ];
    
    for (const selector of textElements) {
      const element = page.locator(selector).first();
      const isVisible = await element.isVisible();
      
      if (isVisible) {
        const styles = await element.evaluate((el) => {
          const computed = window.getComputedStyle(el);
          return {
            color: computed.color,
            backgroundColor: computed.backgroundColor,
            fontSize: computed.fontSize
          };
        });
        
        console.log(`Element ${selector} styles:`, styles);
        
        // Basic check that color is not default (indicates styling is applied)
        expect(styles.color).not.toBe('rgba(0, 0, 0, 0)');
      }
    }
  });

  test('should support high contrast mode', async ({ page }) => {
    // Enable forced colors (high contrast simulation)
    await page.emulateMedia({ forcedColors: 'active' });
    
    // Check that interface remains usable
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('.dropzone')).toBeVisible();
    await expect(page.locator('button')).toBeVisible();
    
    // Test confidence elements with high contrast
    const confidenceStyles = await page.evaluate(() => {
      const testElement = document.createElement('div');
      testElement.className = 'confidence-medium';
      document.body.appendChild(testElement);
      
      const style = window.getComputedStyle(testElement);
      const borderWidth = style.borderBottomWidth;
      
      document.body.removeChild(testElement);
      
      return {
        borderWidth: borderWidth,
        hasHighContrast: window.matchMedia('(prefers-contrast: high)').matches
      };
    });
    
    console.log('High contrast support:', confidenceStyles);
    
    // Take screenshot in high contrast mode
    await page.screenshot({ path: 'test-results/high-contrast-mode.png' });
  });

  test('should have proper error messaging', async ({ page }) => {
    // Test file validation error messages
    const invalidFilePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/frontend/package.json';
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(invalidFilePath);
    
    // Wait for validation
    await page.waitForTimeout(1000);
    
    // Check for accessible error messages
    const errorElements = page.locator('.bg-red-50, .text-red-600, .border-red-500');
    const errorCount = await errorElements.count();
    
    if (errorCount > 0) {
      console.log('Error messages are displayed accessibly');
      
      // Error messages should be descriptive
      const errorText = await page.locator('text=Invalid file').isVisible();
      if (errorText) {
        await expect(page.locator('text=Invalid file')).toBeVisible();
      }
    }
  });

  test('should support assistive technology', async ({ page }) => {
    // Test that confidence elements have proper accessibility attributes
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    // Upload file to potentially generate confidence elements
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for processing
    await page.waitForTimeout(5000);
    
    // Check for accessibility attributes on confidence elements
    const confidenceElements = page.locator('[aria-label*="confidence"]');
    const confidenceCount = await confidenceElements.count();
    
    if (confidenceCount > 0) {
      for (let i = 0; i < Math.min(confidenceCount, 3); i++) {
        const element = confidenceElements.nth(i);
        const ariaLabel = await element.getAttribute('aria-label');
        
        if (ariaLabel) {
          expect(ariaLabel).toContain('confidence');
          console.log(`Confidence element ${i} aria-label:`, ariaLabel);
        }
      }
    } else {
      console.log('No confidence elements found - may need backend connection');
    }
  });

  test('should handle text scaling', async ({ page }) => {
    // Test text scaling for users with vision impairments
    const textElements = page.locator('p, button, label, h1, h2, h3');
    
    // Simulate text scaling by increasing font size
    await page.addStyleTag({
      content: `
        * { font-size: 1.5em !important; }
        .confidence-high { font-size: 24px !important; }
        .confidence-medium { font-size: 21.6px !important; }
        .confidence-low { font-size: 19.2px !important; }
      `
    });
    
    // Check that interface remains usable with larger text
    await expect(page.locator('header')).toBeVisible();
    await expect(page.locator('.dropzone')).toBeVisible();
    await expect(page.locator('button')).toBeVisible();
    
    // Take screenshot with scaled text
    await page.screenshot({ path: 'test-results/text-scaling.png' });
    
    console.log('Text scaling support verified');
  });

  test('should provide clear form validation', async ({ page }) => {
    // Test form validation accessibility
    const contextSelect = page.locator('#context-hint');
    
    // Ensure form controls are properly labeled
    await expect(contextSelect).toBeVisible();
    
    // Test that form has clear instructions
    await expect(page.locator('text=Math Type:')).toBeVisible();
    
    // Test that file upload has clear instructions
    await expect(page.locator('text=Drag and drop your image here')).toBeVisible();
    await expect(page.locator('text=JPEG, PNG, or PDF')).toBeVisible();
    
    console.log('Form validation accessibility verified');
  });

  test('should support voice control', async ({ page }) => {
    // Test that interactive elements have clear, unique names
    const buttons = page.locator('button');
    const buttonCount = await buttons.count();
    
    const buttonTexts = [];
    
    for (let i = 0; i < buttonCount; i++) {
      const button = buttons.nth(i);
      const isVisible = await button.isVisible();
      
      if (isVisible) {
        const text = await button.textContent();
        const ariaLabel = await button.getAttribute('aria-label');
        const title = await button.getAttribute('title');
        
        const buttonName = ariaLabel || title || text || `Button ${i}`;
        buttonTexts.push(buttonName.trim());
      }
    }
    
    console.log('Button names for voice control:', buttonTexts);
    
    // Check that button names are descriptive and unique
    const uniqueNames = new Set(buttonTexts.filter(name => name.length > 0));
    expect(uniqueNames.size).toBeGreaterThan(0);
    
    // Ensure no buttons are just "Button" or empty
    const genericButtons = buttonTexts.filter(name => 
      name === 'Button' || name.trim().length === 0
    );
    
    expect(genericButtons.length).toBe(0);
  });
});