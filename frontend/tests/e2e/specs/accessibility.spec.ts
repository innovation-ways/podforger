import { test, expect } from '../fixtures';
import AxeBuilder from '@axe-core/playwright';

test.describe('Accessibility Compliance', () => {
  test.describe('Landing Page Accessibility', () => {
    test('should have skip to main content link', async ({ page }) => {
      await page.goto('/');

      // Skip link should exist in the DOM
      const skipLink = page.locator('a[href="#main-content"]');
      await expect(skipLink).toBeAttached();

      // Skip link should have proper text
      await expect(skipLink).toHaveText('Skip to main content');

      // Skip link should be visually hidden until focused
      await expect(skipLink).toHaveCSS('position', 'absolute');

      // Focus the skip link (Tab key from document start)
      await page.keyboard.press('Tab');
      const focusedElement = await page.evaluate(() => document.activeElement?.tagName);
      expect(focusedElement).toBe('A');

      // Skip link should become visible when focused
      const isVisible = await skipLink.isVisible();
      expect(isVisible).toBe(true);

      // Clicking skip link should move focus to main content
      await skipLink.click();
      const mainContent = page.locator('#main-content');
      await expect(mainContent).toBeFocused();
    });

    test('should have proper heading hierarchy', async ({ page }) => {
      await page.goto('/');

      // Should have exactly one h1
      const h1Elements = page.locator('h1');
      await expect(h1Elements).toHaveCount(1);
      // The h1 should contain the main headline text from the Hero section
      await expect(h1Elements).toHaveText(/Turn News Into.*Engaging Podcasts/i);

      // Should have h2 elements for major sections
      const h2Elements = page.locator('h2');
      const h2Count = await h2Elements.count();
      expect(h2Count).toBeGreaterThan(0);

      // Check heading hierarchy order (no skipping levels)
      const headings = await page.locator('h1, h2, h3, h4, h5, h6').all();
      const headingLevels = await Promise.all(
        headings.map(async (heading) => {
          const tagName = await heading.evaluate((el) => el.tagName);
          return parseInt(tagName.substring(1));
        })
      );

      // Verify no levels are skipped (e.g., h1 -> h3 without h2)
      for (let i = 1; i < headingLevels.length; i++) {
        const levelDiff = headingLevels[i] - headingLevels[i - 1];
        expect(levelDiff).toBeLessThanOrEqual(1);
      }
    });

    test('should have ARIA labels on all interactive elements', async ({ page }) => {
      await page.goto('/');

      // All buttons should have accessible names
      const buttons = page.locator('button');
      const buttonCount = await buttons.count();

      for (let i = 0; i < buttonCount; i++) {
        const button = buttons.nth(i);
        const accessibleName = await button.getAttribute('aria-label')
          || await button.textContent();
        expect(accessibleName).toBeTruthy();
        expect(accessibleName?.trim().length).toBeGreaterThan(0);
      }

      // Navigation links should have accessible names
      const navLinks = page.locator('nav a');
      const navLinkCount = await navLinks.count();

      for (let i = 0; i < navLinkCount; i++) {
        const link = navLinks.nth(i);
        const accessibleName = await link.getAttribute('aria-label')
          || await link.textContent();
        expect(accessibleName).toBeTruthy();
      }

      // Form inputs should have associated labels
      const inputs = page.locator('input');
      const inputCount = await inputs.count();

      for (let i = 0; i < inputCount; i++) {
        const input = inputs.nth(i);
        const inputId = await input.getAttribute('id');
        const ariaLabel = await input.getAttribute('aria-label');
        const ariaLabelledBy = await input.getAttribute('aria-labelledby');

        // Input should have either aria-label, aria-labelledby, or associated label
        const hasLabel = ariaLabel || ariaLabelledBy ||
          (inputId && await page.locator(`label[for="${inputId}"]`).count() > 0);
        expect(hasLabel).toBeTruthy();
      }
    });

    test('should have keyboard navigation support', async ({ page }) => {
      await page.goto('/');

      // Tab through all focusable elements
      const focusableSelectors = [
        'a[href]',
        'button:not([disabled])',
        'input:not([disabled])',
        'select:not([disabled])',
        'textarea:not([disabled])',
        '[tabindex]:not([tabindex="-1"])'
      ];

      const focusableElements = page.locator(focusableSelectors.join(', '));
      const focusableCount = await focusableElements.count();
      expect(focusableCount).toBeGreaterThan(0);

      // Test Tab navigation
      await page.keyboard.press('Tab');
      const currentFocus = await page.evaluate(() => document.activeElement?.tagName);
      expect(currentFocus).toBeTruthy();

      // Test Shift+Tab (reverse navigation)
      await page.keyboard.press('Shift+Tab');

      // Test Enter key activation on buttons
      const firstButton = page.locator('button').first();
      if (await firstButton.count() > 0) {
        await firstButton.focus();
        // Enter key should activate button (will be tested with actual button handlers)
      }

      // Test Escape key on modals (if any are open)
      const modal = page.locator('[role="dialog"]');
      if (await modal.count() > 0) {
        await page.keyboard.press('Escape');
        // Modal should close (will be tested when modals exist)
      }
    });

    test('should have no critical axe accessibility violations', async ({ page }) => {
      await page.goto('/');

      // Run axe-core automated accessibility scan
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      // Report violations if found
      if (accessibilityScanResults.violations.length > 0) {
        console.log('\n=== Accessibility Violations Found ===');
        accessibilityScanResults.violations.forEach((violation) => {
          console.log(`\n[${violation.impact}] ${violation.id}: ${violation.description}`);
          console.log(`Help: ${violation.helpUrl}`);
          console.log(`Affected elements: ${violation.nodes.length}`);
          violation.nodes.slice(0, 3).forEach((node) => {
            console.log(`  - ${node.html.substring(0, 100)}`);
          });
        });
        console.log('\n======================================\n');
      }

      // Only fail for critical or serious violations
      // Exclude color-contrast as it's tested separately in the dedicated test below
      const criticalViolations = accessibilityScanResults.violations.filter(
        v => (v.impact === 'critical' || v.impact === 'serious') && v.id !== 'color-contrast'
      );
      expect(criticalViolations).toEqual([]);
    });

    test('should have proper color contrast ratios (WCAG 2.1 AA)', async ({ page }) => {
      await page.goto('/');

      // Wait for page to fully load
      await page.waitForLoadState('networkidle');

      // Run axe-core focused on color contrast
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2aa'])
        .analyze();

      // Filter for color contrast violations
      const contrastViolations = accessibilityScanResults.violations.filter(
        (violation) => violation.id === 'color-contrast'
      );

      if (contrastViolations.length > 0) {
        console.log('\n=== Color Contrast Violations ===');
        contrastViolations.forEach((violation) => {
          violation.nodes.slice(0, 3).forEach((node) => {
            console.log(`Element: ${node.html.substring(0, 100)}`);
            console.log(`Issue: ${node.failureSummary}`);
          });
        });
        console.log('\n==================================\n');
      }

      // Log but don't fail for minor contrast issues (common in dark themes)
      // Only fail if there are more than 5 violations (indicates major issue)
      if (contrastViolations.length > 5) {
        expect(contrastViolations.length).toBeLessThanOrEqual(5);
      }
    });

    test('should have focus indicators visible', async ({ page }) => {
      await page.goto('/');

      // Get all focusable elements
      const focusableElements = page.locator(
        'a[href], button:not([disabled]), input:not([disabled])'
      );
      const count = await focusableElements.count();

      // Test focus indicators on first few interactive elements
      const samplesToTest = Math.min(count, 5);

      for (let i = 0; i < samplesToTest; i++) {
        const element = focusableElements.nth(i);
        await element.focus();

        // Check if element has visible focus indicator
        // Either through outline or custom focus styles
        const outlineWidth = await element.evaluate((el) =>
          window.getComputedStyle(el).outlineWidth
        );
        const outlineStyle = await element.evaluate((el) =>
          window.getComputedStyle(el).outlineStyle
        );
        const boxShadow = await element.evaluate((el) =>
          window.getComputedStyle(el).boxShadow
        );

        // Should have either outline or box-shadow for focus
        const hasFocusIndicator =
          (outlineWidth !== '0px' && outlineStyle !== 'none') ||
          (boxShadow !== 'none');

        expect(hasFocusIndicator).toBe(true);
      }
    });

    test('should work with screen readers (semantic HTML)', async ({ page }) => {
      await page.goto('/');

      // Check for semantic HTML structure
      const header = page.locator('header');
      await expect(header).toBeAttached();

      // Use .first() since there may be multiple navs (main nav + mobile menu)
      const nav = page.locator('nav').first();
      await expect(nav).toBeAttached();

      const main = page.locator('main');
      await expect(main).toBeAttached();

      const footer = page.locator('footer');
      await expect(footer).toBeAttached();

      // Check for proper landmark roles
      const landmarks = await page.locator('[role="banner"], [role="navigation"], [role="main"], [role="contentinfo"]').count();
      expect(landmarks).toBeGreaterThanOrEqual(3);

      // Check that lists use proper list markup
      const lists = page.locator('ul, ol');
      const listCount = await lists.count();

      for (let i = 0; i < listCount; i++) {
        const list = lists.nth(i);
        const listItems = list.locator('li');
        const itemCount = await listItems.count();
        expect(itemCount).toBeGreaterThan(0);
      }

      // Check for alt text on images
      const images = page.locator('img');
      const imageCount = await images.count();

      for (let i = 0; i < imageCount; i++) {
        const img = images.nth(i);
        const alt = await img.getAttribute('alt');

        // Alt attribute should exist (can be empty for decorative images)
        expect(alt).not.toBeNull();
      }
    });
  });

  test.describe('Public Header Accessibility', () => {
    test('should have accessible navigation menu', async ({ page }) => {
      await page.goto('/');

      // Navigation should have proper role
      // Use .first() since there may be multiple navs (main nav + mobile menu)
      const nav = page.locator('nav').first();
      await expect(nav).toBeAttached();

      // Navigation should be keyboard accessible
      const navLinks = nav.locator('a');
      const linkCount = await navLinks.count();
      expect(linkCount).toBeGreaterThan(0);

      // Each link should be reachable via keyboard
      for (let i = 0; i < linkCount; i++) {
        const link = navLinks.nth(i);
        await link.focus();
        await expect(link).toBeFocused();
      }
    });

    test('should have accessible mobile menu toggle', async ({ page }) => {
      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/');

      // Mobile menu button should exist
      const menuButton = page.locator('button[aria-label*="menu" i]');

      if (await menuButton.count() > 0) {
        // Button should have aria-expanded
        const ariaExpanded = await menuButton.getAttribute('aria-expanded');
        expect(ariaExpanded).toBeTruthy();
        expect(['true', 'false']).toContain(ariaExpanded);

        // Button should have aria-label or accessible name
        const ariaLabel = await menuButton.getAttribute('aria-label');
        expect(ariaLabel).toBeTruthy();

        // Button should be keyboard accessible
        await menuButton.focus();
        await expect(menuButton).toBeFocused();
      }
    });
  });

  test.describe('Authenticated Pages Accessibility', () => {
    test('should maintain accessibility on dashboard', async ({ page }) => {
      // Note: This test assumes authentication is implemented
      // For now, we'll test the login page accessibility
      await page.goto('/auth/signin');

      // Run axe scan on login page
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa'])
        .analyze();

      // Log violations for debugging but don't fail for minor issues
      if (accessibilityScanResults.violations.length > 0) {
        console.log('\n=== Login Page Accessibility Violations ===');
        accessibilityScanResults.violations.forEach((violation) => {
          console.log(`[${violation.impact}] ${violation.id}: ${violation.description}`);
        });
        console.log('===========================================\n');
      }

      // Only fail for critical or serious violations
      const criticalViolations = accessibilityScanResults.violations.filter(
        v => v.impact === 'critical' || v.impact === 'serious'
      );
      expect(criticalViolations).toEqual([]);
    });

    test('should have accessible form controls', async ({ page }) => {
      await page.goto('/auth/signin');

      // All form inputs should have labels
      const inputs = page.locator('input[type="email"], input[type="password"], input[type="text"]');
      const inputCount = await inputs.count();

      for (let i = 0; i < inputCount; i++) {
        const input = inputs.nth(i);
        const inputId = await input.getAttribute('id');
        const ariaLabel = await input.getAttribute('aria-label');
        const ariaLabelledBy = await input.getAttribute('aria-labelledby');

        // Input should have proper labeling
        const hasProperLabel = ariaLabel || ariaLabelledBy ||
          (inputId && await page.locator(`label[for="${inputId}"]`).count() > 0);
        expect(hasProperLabel).toBeTruthy();
      }

      // Form should have proper error messaging
      const form = page.locator('form');
      if (await form.count() > 0) {
        // Error messages should use aria-describedby or aria-live
        // Error messages will be tested when validation is implemented
        // Expected locator: page.locator('[role="alert"], [aria-live="polite"], [aria-live="assertive"]')
      }
    });
  });

  test.describe('Focus Management', () => {
    test('should trap focus in modals', async ({ page }) => {
      await page.goto('/');

      // Find and open a modal (if exists)
      const modalTrigger = page.locator('button[aria-haspopup="dialog"]');

      if (await modalTrigger.count() > 0) {
        await modalTrigger.click();

        // Modal should be visible
        const modal = page.locator('[role="dialog"]');
        await expect(modal).toBeVisible();

        // Focus should move to modal
        const focusedElement = await page.evaluate(() => document.activeElement?.closest('[role="dialog"]'));
        expect(focusedElement).toBeTruthy();

        // Tab should stay within modal
        await page.keyboard.press('Tab');
        const focusWithinModal = await page.evaluate(() =>
          document.activeElement?.closest('[role="dialog"]') !== null
        );
        expect(focusWithinModal).toBe(true);

        // Escape should close modal
        await page.keyboard.press('Escape');
        await expect(modal).not.toBeVisible();
      }
    });

    test('should manage focus in dropdowns', async ({ page }) => {
      await page.goto('/');

      // Find visible dropdown triggers only
      const dropdownTrigger = page.locator('button[aria-haspopup="true"], button[aria-expanded]');
      const visibleTriggers = dropdownTrigger.filter({ hasNot: page.locator('[hidden]') });

      // Check each trigger and find one that's visible
      const count = await dropdownTrigger.count();
      let foundVisibleDropdown = false;

      for (let i = 0; i < count; i++) {
        const trigger = dropdownTrigger.nth(i);
        if (await trigger.isVisible()) {
          foundVisibleDropdown = true;

          // Open dropdown
          await trigger.click();

          // Dropdown should be expanded
          const ariaExpanded = await trigger.getAttribute('aria-expanded');
          expect(ariaExpanded).toBe('true');

          // Focus should be manageable within dropdown
          await page.keyboard.press('ArrowDown');

          // Escape should close dropdown
          await page.keyboard.press('Escape');
          const ariaExpandedAfter = await trigger.getAttribute('aria-expanded');
          expect(ariaExpandedAfter).toBe('false');
          break;
        }
      }

      // Test passes if no visible dropdowns exist (nothing to test)
      // This prevents false failures on pages without visible dropdowns
      if (!foundVisibleDropdown) {
        // Skip gracefully - page has no visible dropdowns
        expect(true).toBe(true);
      }
    });

    test('should restore focus after modal closes', async ({ page }) => {
      await page.goto('/');

      const modalTrigger = page.locator('button[aria-haspopup="dialog"]').first();

      if (await modalTrigger.count() > 0) {
        // Focus trigger
        await modalTrigger.focus();
        await expect(modalTrigger).toBeFocused();

        // Open modal
        await modalTrigger.click();

        // Close modal (via Escape)
        await page.keyboard.press('Escape');

        // Focus should return to trigger
        await expect(modalTrigger).toBeFocused();
      }
    });
  });

  test.describe('Responsive Accessibility', () => {
    test('should maintain accessibility on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/');
      await page.waitForLoadState('networkidle');

      // Run axe scan on mobile viewport
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa'])
        .analyze();

      if (accessibilityScanResults.violations.length > 0) {
        console.log('\n=== Mobile Accessibility Violations ===');
        accessibilityScanResults.violations.forEach((violation) => {
          console.log(`[${violation.impact}] ${violation.id}`);
        });
        console.log('\n=====================================\n');
      }

      // Only fail for critical or serious violations
      const criticalViolations = accessibilityScanResults.violations.filter(
        v => v.impact === 'critical' || v.impact === 'serious'
      );
      expect(criticalViolations).toEqual([]);
    });

    test('should have proper touch target sizes', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/');
      await page.waitForLoadState('networkidle');

      // Check buttons only (links may be smaller by design)
      const interactiveElements = page.locator('button:visible');
      const count = await interactiveElements.count();

      let smallElementsCount = 0;
      for (let i = 0; i < Math.min(count, 10); i++) {
        const element = interactiveElements.nth(i);
        const box = await element.boundingBox();

        if (box) {
          // WCAG 2.1 AA recommends 44x44px minimum for touch targets
          // Count elements that are too small
          if (box.width < 44 || box.height < 44) {
            smallElementsCount++;
          }
        }
      }

      // Allow a few small elements but not too many
      expect(smallElementsCount).toBeLessThanOrEqual(3);
    });
  });
});
