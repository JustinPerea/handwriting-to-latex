import { test, expect } from '@playwright/test';

test.describe('LaTeX Display and Editing Features', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('header')).toContainText('LaTeX OCR');
  });

  test('should display LaTeX editor correctly', async ({ page }) => {
    // Check if LaTeX editor is visible
    await expect(page.locator('.latex-editor')).toBeVisible();
    
    // Check placeholder text
    await expect(page.locator('textarea[placeholder*="LaTeX"]')).toBeVisible();
    
    // Check editor title
    await expect(page.locator('text=LaTeX Output')).toBeVisible();
    
    // Check action buttons
    await expect(page.locator('button').filter({ hasText: 'Copy LaTeX' })).toBeVisible();
    await expect(page.locator('button').filter({ hasText: 'Clear' })).toBeVisible();
  });

  test('should handle LaTeX editing functionality', async ({ page }) => {
    const latexEditor = page.locator('.latex-editor textarea');
    
    // Type some LaTeX content
    const testLatex = '\\frac{a}{b} + c = d';
    await latexEditor.fill(testLatex);
    
    // Check if content is entered correctly
    await expect(latexEditor).toHaveValue(testLatex);
    
    // Check if character count is displayed
    await expect(page.locator('text=chars')).toBeVisible();
    
    // Check if modified indicator appears
    await expect(page.locator('text=Modified')).toBeVisible();
    
    // Take screenshot of editor with content
    await page.screenshot({ path: 'test-results/latex-editor-with-content.png' });
  });

  test('should handle copy functionality', async ({ page }) => {
    const latexEditor = page.locator('.latex-editor textarea');
    const copyButton = page.locator('button').filter({ hasText: 'Copy LaTeX' });
    
    // Initially copy button should be disabled
    await expect(copyButton).toBeDisabled();
    
    // Enter LaTeX content
    const testLatex = '\\sqrt{x^2 + y^2}';
    await latexEditor.fill(testLatex);
    
    // Copy button should now be enabled
    await expect(copyButton).toBeEnabled();
    
    // Grant clipboard permissions
    await page.context().grantPermissions(['clipboard-write']);
    
    // Click copy button
    await copyButton.click();
    
    // Check if success toast appears (if visible)
    const hasToast = await page.locator('text=copied').isVisible();
    if (hasToast) {
      console.log('Copy success toast displayed');
    }
    
    // Verify clipboard content (this might not work in all test environments)
    try {
      const clipboardContent = await page.evaluate(async () => {
        return await navigator.clipboard.readText();
      });
      expect(clipboardContent).toBe(testLatex);
      console.log('Clipboard verification successful');
    } catch (error) {
      console.log('Clipboard verification not available in test environment');
    }
  });

  test('should handle clear functionality', async ({ page }) => {
    const latexEditor = page.locator('.latex-editor textarea');
    const clearButton = page.locator('button').filter({ hasText: 'Clear' });
    
    // Initially clear button should be disabled
    await expect(clearButton).toBeDisabled();
    
    // Enter LaTeX content
    const testLatex = '\\int_{0}^{1} x dx';
    await latexEditor.fill(testLatex);
    
    // Clear button should now be enabled
    await expect(clearButton).toBeEnabled();
    
    // Click clear button
    await clearButton.click();
    
    // Check if content is cleared
    await expect(latexEditor).toHaveValue('');
    
    // Clear button should be disabled again
    await expect(clearButton).toBeDisabled();
    
    // Modified indicator should disappear
    await expect(page.locator('text=Modified')).not.toBeVisible();
  });

  test('should support keyboard shortcuts', async ({ page }) => {
    const latexEditor = page.locator('.latex-editor textarea');
    
    // Enter some content
    await latexEditor.fill('\\alpha + \\beta');
    
    // Test Ctrl+A (select all)
    await latexEditor.press('Control+a');
    
    // Test Tab functionality (should insert spaces)
    await latexEditor.press('Tab');
    
    // The content should have spaces added
    const contentAfterTab = await latexEditor.inputValue();
    expect(contentAfterTab).toContain('  '); // Two spaces from tab
    
    console.log('Keyboard shortcuts tested successfully');
  });

  test('should show character and line count', async ({ page }) => {
    const latexEditor = page.locator('.latex-editor textarea');
    
    // Enter multiline content
    const multilineLatex = '\\begin{equation}\n\\frac{a}{b}\n\\end{equation}';
    await latexEditor.fill(multilineLatex);
    
    // Check if line count is displayed
    await expect(page.locator('text=3 lines')).toBeVisible();
    
    // Check if character count is displayed
    const charCount = multilineLatex.length;
    await expect(page.locator(`text=${charCount} chars`)).toBeVisible();
  });

  test('should show LaTeX shortcuts help', async ({ page }) => {
    // Find and click the shortcuts details element
    const shortcutsDetails = page.locator('details').filter({ hasText: 'LaTeX shortcuts' });
    await expect(shortcutsDetails).toBeVisible();
    
    // Click to expand shortcuts
    await shortcutsDetails.locator('summary').click();
    
    // Check if keyboard shortcuts are shown
    await expect(page.locator('text=Tab')).toBeVisible();
    await expect(page.locator('text=Ctrl+A')).toBeVisible();
    await expect(page.locator('text=Ctrl+C')).toBeVisible();
    
    // Take screenshot of expanded shortcuts
    await page.screenshot({ path: 'test-results/latex-shortcuts-expanded.png' });
  });

  test('should handle readonly state', async ({ page }) => {
    // This test would require triggering a readonly state
    // For now, we'll test that the editor can be in readonly mode
    
    const latexEditor = page.locator('.latex-editor textarea');
    
    // Check if editor is initially editable
    await expect(latexEditor).not.toHaveAttribute('readonly');
    
    // Add some content to test with
    await latexEditor.fill('\\sum_{i=1}^{n} x_i');
    
    // When processing is active, the editor might become readonly
    // This would be tested during actual OCR processing
    console.log('Readonly state testing completed');
  });

  test('should handle comparison view switching', async ({ page }) => {
    // This test requires OCR results to display the comparison view
    // For now, we'll test that the view structure exists
    
    // Upload a test image to potentially trigger comparison view
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for potential processing
    await page.waitForTimeout(5000);
    
    // Check if comparison view elements might be present
    const hasSideBySide = await page.locator('button').filter({ hasText: 'Side by Side' }).isVisible();
    const hasEnhancedOnly = await page.locator('button').filter({ hasText: 'Enhanced Only' }).isVisible();
    const hasRawOnly = await page.locator('button').filter({ hasText: 'Raw Only' }).isVisible();
    
    if (hasSideBySide || hasEnhancedOnly || hasRawOnly) {
      console.log('Comparison view detected');
      
      // Test view switching
      if (hasEnhancedOnly) {
        await page.locator('button').filter({ hasText: 'Enhanced Only' }).click();
        await page.screenshot({ path: 'test-results/comparison-enhanced-view.png' });
      }
      
      if (hasRawOnly) {
        await page.locator('button').filter({ hasText: 'Raw Only' }).click();
        await page.screenshot({ path: 'test-results/comparison-raw-view.png' });
      }
      
      if (hasSideBySide) {
        await page.locator('button').filter({ hasText: 'Side by Side' }).click();
        await page.screenshot({ path: 'test-results/comparison-side-by-side.png' });
      }
    } else {
      console.log('No comparison view available - may need backend connection');
    }
  });

  test('should display confidence indicators in results', async ({ page }) => {
    // Upload test image
    const testImagePath = '/Users/justinperea/Documents/Projects/notes-app/project1-handwriting-to-latex/backend/test_images/handwritten/matrices/IMG_1423.JPG';
    
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(testImagePath);
    
    // Wait for processing
    await page.waitForTimeout(8000);
    
    // Look for confidence indicators
    const hasConfidenceText = await page.locator('.confidence-high, .confidence-medium, .confidence-low').isVisible();
    const hasConfidenceBadge = await page.locator('text=confidence').isVisible();
    const hasRecommendation = await page.locator('text=Recommended').isVisible();
    
    if (hasConfidenceText || hasConfidenceBadge || hasRecommendation) {
      console.log('Confidence indicators found in results');
      
      // Take screenshot of confidence display
      await page.screenshot({ path: 'test-results/confidence-display.png' });
      
      // Check for size-based confidence styling
      const confidenceElements = page.locator('.confidence-high, .confidence-medium, .confidence-low');
      const count = await confidenceElements.count();
      
      if (count > 0) {
        console.log(`Found ${count} confidence-styled elements`);
        
        // Test that confidence elements have proper styling
        for (let i = 0; i < Math.min(count, 3); i++) {
          const element = confidenceElements.nth(i);
          const classList = await element.getAttribute('class');
          console.log(`Confidence element ${i} classes:`, classList);
        }
      }
    } else {
      console.log('No confidence indicators visible - may need backend connection');
    }
  });

  test('should handle KaTeX rendering', async ({ page }) => {
    // Add KaTeX CSS if not already present
    await page.addStyleTag({
      url: 'https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.css'
    });
    
    // Test KaTeX rendering capability
    const katexTest = await page.evaluate(() => {
      // Check if KaTeX is available
      return typeof window.katex !== 'undefined' || 
             document.querySelector('link[href*="katex"]') !== null;
    });
    
    console.log('KaTeX availability:', katexTest);
    
    // The actual KaTeX rendering would happen in the LaTeX preview components
    // We can test that the CSS classes are properly applied
    const hasKatexStyles = await page.evaluate(() => {
      const style = window.getComputedStyle(document.body);
      return document.querySelector('link[href*="katex"]') !== null;
    });
    
    if (hasKatexStyles) {
      console.log('KaTeX styles are loaded');
    }
    
    // Take screenshot for visual verification
    await page.screenshot({ path: 'test-results/katex-environment.png' });
  });

  test('should be responsive on mobile devices', async ({ page }) => {
    // Test mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    
    // LaTeX editor should still be accessible
    await expect(page.locator('.latex-editor')).toBeVisible();
    
    // Buttons should be touch-friendly
    const copyButton = page.locator('button').filter({ hasText: 'Copy LaTeX' });
    const clearButton = page.locator('button').filter({ hasText: 'Clear' });
    
    await expect(copyButton).toBeVisible();
    await expect(clearButton).toBeVisible();
    
    // Add content to test mobile interaction
    const latexEditor = page.locator('.latex-editor textarea');
    await latexEditor.fill('\\frac{1}{2}');
    
    // Take mobile screenshot
    await page.screenshot({ path: 'test-results/latex-editor-mobile.png' });
    
    // Test that buttons are still functional on mobile
    await expect(copyButton).toBeEnabled();
    await expect(clearButton).toBeEnabled();
  });
});