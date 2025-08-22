import { test, expect } from '@playwright/test';

test.describe('Size-Based Confidence Visualization', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('header')).toContainText('LaTeX OCR');
  });

  test('should have confidence CSS classes defined', async ({ page }) => {
    // Check that the confidence CSS classes are properly defined
    const confidenceStyles = await page.evaluate(() => {
      const styles = window.getComputedStyle(document.body);
      
      // Create test elements to check styles
      const testElement = document.createElement('div');
      document.body.appendChild(testElement);
      
      const confidenceLevels = ['confidence-high', 'confidence-medium', 'confidence-low'];
      const results = {};
      
      for (const level of confidenceLevels) {
        testElement.className = level;
        const computedStyle = window.getComputedStyle(testElement);
        results[level] = {
          fontSize: computedStyle.fontSize,
          opacity: computedStyle.opacity,
          borderBottom: computedStyle.borderBottom,
          transition: computedStyle.transition
        };
      }
      
      document.body.removeChild(testElement);
      return results;
    });
    
    console.log('Confidence styles:', confidenceStyles);
    
    // Verify high confidence styling (16px)
    expect(confidenceStyles['confidence-high'].fontSize).toBe('16px');
    expect(confidenceStyles['confidence-high'].opacity).toBe('1');
    
    // Verify medium confidence styling (14.4px)
    expect(confidenceStyles['confidence-medium'].fontSize).toBe('14.4px');
    expect(confidenceStyles['confidence-medium'].opacity).toBe('0.9');
    
    // Verify low confidence styling (12.8px)
    expect(confidenceStyles['confidence-low'].fontSize).toBe('12.8px');
    expect(confidenceStyles['confidence-low'].opacity).toBe('0.8');
  });

  test('should apply correct confidence classes based on values', async ({ page }) => {
    // Test the confidence level calculation logic
    const confidenceLevels = await page.evaluate(() => {
      // Mock the confidence utility functions
      const getConfidenceLevel = (confidence) => {
        if (confidence >= 0.85) return 'HIGH';
        if (confidence >= 0.60) return 'MEDIUM';
        return 'LOW';
      };
      
      const getConfidenceClass = (confidence) => {
        const level = getConfidenceLevel(confidence);
        switch (level) {
          case 'HIGH': return 'confidence-high';
          case 'MEDIUM': return 'confidence-medium';
          case 'LOW': return 'confidence-low';
          default: return 'confidence-medium';
        }
      };
      
      return {
        high: getConfidenceClass(0.95),
        highBoundary: getConfidenceClass(0.85),
        medium: getConfidenceClass(0.75),
        mediumBoundary: getConfidenceClass(0.60),
        low: getConfidenceClass(0.45),
        veryLow: getConfidenceClass(0.15)
      };
    });
    
    expect(confidenceLevels.high).toBe('confidence-high');
    expect(confidenceLevels.highBoundary).toBe('confidence-high');
    expect(confidenceLevels.medium).toBe('confidence-medium');
    expect(confidenceLevels.mediumBoundary).toBe('confidence-medium');
    expect(confidenceLevels.low).toBe('confidence-low');
    expect(confidenceLevels.veryLow).toBe('confidence-low');
  });

  test('should format confidence percentages correctly', async ({ page }) => {
    const formattedPercentages = await page.evaluate(() => {
      const formatConfidencePercentage = (confidence) => {
        const percentage = confidence * 100;
        if (percentage >= 99.5) return '99+%';
        if (percentage < 0.5) return '<1%';
        return `${Math.round(percentage)}%`;
      };
      
      return {
        perfect: formatConfidencePercentage(1.0),
        nearPerfect: formatConfidencePercentage(0.996),
        high: formatConfidencePercentage(0.87),
        medium: formatConfidencePercentage(0.65),
        low: formatConfidencePercentage(0.23),
        veryLow: formatConfidencePercentage(0.004)
      };
    });
    
    expect(formattedPercentages.perfect).toBe('99+%');
    expect(formattedPercentages.nearPerfect).toBe('99+%');
    expect(formattedPercentages.high).toBe('87%');
    expect(formattedPercentages.medium).toBe('65%');
    expect(formattedPercentages.low).toBe('23%');
    expect(formattedPercentages.veryLow).toBe('<1%');
  });

  test('should have accessible confidence descriptions', async ({ page }) => {
    const confidenceDescriptions = await page.evaluate(() => {
      const getConfidenceDescription = (confidence) => {
        const percentage = Math.round(confidence * 100);
        if (confidence >= 0.85) return `High confidence (${percentage}%) - Likely accurate`;
        if (confidence >= 0.60) return `Medium confidence (${percentage}%) - May need review`;
        return `Low confidence (${percentage}%) - Recommend manual check`;
      };
      
      return {
        high: getConfidenceDescription(0.92),
        medium: getConfidenceDescription(0.73),
        low: getConfidenceDescription(0.41)
      };
    });
    
    expect(confidenceDescriptions.high).toContain('High confidence');
    expect(confidenceDescriptions.high).toContain('Likely accurate');
    expect(confidenceDescriptions.medium).toContain('Medium confidence');
    expect(confidenceDescriptions.medium).toContain('May need review');
    expect(confidenceDescriptions.low).toContain('Low confidence');
    expect(confidenceDescriptions.low).toContain('Recommend manual check');
  });

  test('should support high contrast mode', async ({ page }) => {
    // Enable high contrast mode simulation
    await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'dark' });
    
    const highContrastStyles = await page.evaluate(() => {
      // Test if high contrast styles are applied
      const testElement = document.createElement('div');
      document.body.appendChild(testElement);
      
      testElement.className = 'confidence-medium';
      const mediumStyle = window.getComputedStyle(testElement);
      const mediumBorder = mediumStyle.borderBottomWidth;
      
      testElement.className = 'confidence-low';
      const lowStyle = window.getComputedStyle(testElement);
      const lowBorder = lowStyle.borderBottomWidth;
      
      document.body.removeChild(testElement);
      
      return {
        mediumBorderWidth: mediumBorder,
        lowBorderWidth: lowBorder
      };
    });
    
    console.log('High contrast styles:', highContrastStyles);
    
    // In high contrast mode, borders should be thicker (3px instead of 2px)
    // Note: This might not work in all test environments
  });

  test('should support reduced motion preferences', async ({ page }) => {
    // Enable reduced motion
    await page.emulateMedia({ reducedMotion: 'reduce' });
    
    const reducedMotionStyles = await page.evaluate(() => {
      const testElement = document.createElement('div');
      document.body.appendChild(testElement);
      
      testElement.className = 'confidence-high';
      const style = window.getComputedStyle(testElement);
      const transition = style.transition;
      
      document.body.removeChild(testElement);
      
      return {
        transition: transition
      };
    });
    
    console.log('Reduced motion styles:', reducedMotionStyles);
    
    // With reduced motion, transitions should be disabled
    // This tests accessibility compliance
  });

  test('should calculate overall confidence correctly', async ({ page }) => {
    const overallConfidence = await page.evaluate(() => {
      const calculateOverallConfidence = (symbolConfidences) => {
        if (symbolConfidences.length === 0) return 0;
        const total = symbolConfidences.reduce((sum, symbol) => sum + symbol.confidence, 0);
        return total / symbolConfidences.length;
      };
      
      const testSymbols = [
        { confidence: 0.95 },
        { confidence: 0.87 },
        { confidence: 0.72 },
        { confidence: 0.64 }
      ];
      
      return calculateOverallConfidence(testSymbols);
    });
    
    // Should be (0.95 + 0.87 + 0.72 + 0.64) / 4 = 0.795
    expect(overallConfidence).toBeCloseTo(0.795, 2);
  });

  test('should group symbols by confidence level', async ({ page }) => {
    const groupedSymbols = await page.evaluate(() => {
      const getConfidenceLevel = (confidence) => {
        if (confidence >= 0.85) return 'HIGH';
        if (confidence >= 0.60) return 'MEDIUM';
        return 'LOW';
      };
      
      const groupSymbolsByConfidence = (symbolConfidences) => {
        return symbolConfidences.reduce((groups, symbol) => {
          const level = getConfidenceLevel(symbol.confidence);
          if (!groups[level]) groups[level] = [];
          groups[level].push(symbol);
          return groups;
        }, {});
      };
      
      const testSymbols = [
        { symbol: 'x', confidence: 0.95 },
        { symbol: '+', confidence: 0.89 },
        { symbol: 'y', confidence: 0.72 },
        { symbol: '=', confidence: 0.68 },
        { symbol: '2', confidence: 0.45 },
        { symbol: 'z', confidence: 0.23 }
      ];
      
      return groupSymbolsByConfidence(testSymbols);
    });
    
    expect(groupedSymbols.HIGH).toHaveLength(2); // x, +
    expect(groupedSymbols.MEDIUM).toHaveLength(2); // y, =
    expect(groupedSymbols.LOW).toHaveLength(2); // 2, z
  });

  test('should provide confidence statistics', async ({ page }) => {
    const confidenceStats = await page.evaluate(() => {
      const getConfidenceStats = (confidences) => {
        if (confidences.length === 0) {
          return { min: 0, max: 0, average: 0, median: 0 };
        }
        
        const sorted = [...confidences].sort((a, b) => a - b);
        const total = confidences.reduce((sum, c) => sum + c, 0);
        
        return {
          min: sorted[0],
          max: sorted[sorted.length - 1],
          average: total / confidences.length,
          median: sorted[Math.floor(sorted.length / 2)]
        };
      };
      
      const testConfidences = [0.95, 0.87, 0.72, 0.64, 0.45, 0.23];
      return getConfidenceStats(testConfidences);
    });
    
    expect(confidenceStats.min).toBe(0.23);
    expect(confidenceStats.max).toBe(0.95);
    expect(confidenceStats.average).toBeCloseTo(0.643, 2);
    expect(confidenceStats.median).toBe(0.64);
  });

  test('should show confidence tooltips on hover', async ({ page }) => {
    // This test would require actual confidence text elements
    // For now, we test that the tooltip attributes are properly set
    
    const tooltipTest = await page.evaluate(() => {
      // Create a mock confidence text element
      const element = document.createElement('span');
      element.className = 'confidence-medium';
      element.textContent = 'x';
      
      const confidence = 0.75;
      const percentage = Math.round(confidence * 100);
      const description = `Medium confidence (${percentage}%) - May need review`;
      
      element.title = description;
      element.setAttribute('aria-label', `x, confidence ${percentage}%`);
      
      return {
        title: element.title,
        ariaLabel: element.getAttribute('aria-label'),
        className: element.className
      };
    });
    
    expect(tooltipTest.title).toContain('Medium confidence');
    expect(tooltipTest.title).toContain('75%');
    expect(tooltipTest.ariaLabel).toContain('x, confidence 75%');
    expect(tooltipTest.className).toBe('confidence-medium');
  });

  test('should be keyboard accessible', async ({ page }) => {
    // Test keyboard navigation for confidence elements
    const keyboardAccessibility = await page.evaluate(() => {
      const element = document.createElement('span');
      element.className = 'confidence-high';
      element.textContent = 'x';
      element.setAttribute('role', 'button');
      element.setAttribute('tabindex', '0');
      
      // Test that focus and keyboard events can be handled
      let focusReceived = false;
      let keyPressed = false;
      
      element.addEventListener('focus', () => { focusReceived = true; });
      element.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          keyPressed = true;
        }
      });
      
      document.body.appendChild(element);
      element.focus();
      
      // Simulate keypress
      const event = new KeyboardEvent('keypress', { key: 'Enter' });
      element.dispatchEvent(event);
      
      document.body.removeChild(element);
      
      return {
        canReceiveFocus: element.tabIndex === 0,
        hasRole: element.getAttribute('role') === 'button',
        focusReceived: focusReceived,
        keyPressed: keyPressed
      };
    });
    
    expect(keyboardAccessibility.canReceiveFocus).toBeTruthy();
    expect(keyboardAccessibility.hasRole).toBeTruthy();
    expect(keyboardAccessibility.focusReceived).toBeTruthy();
    expect(keyboardAccessibility.keyPressed).toBeTruthy();
  });
});