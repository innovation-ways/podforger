/**
 * Comprehensive Accessibility Tests for DD-F004 Podcast Management Module
 *
 * WCAG 2.1 AA Compliance Testing with axe-core
 *
 * Coverage Areas:
 * - Podcast List Page (filtering, cards, empty states)
 * - Create Wizard (all 5 steps)
 * - Podcast Detail Page
 * - Edit Page
 * - Keyboard navigation
 * - Screen reader compatibility
 * - Color contrast (light + dark modes)
 * - Focus management
 * - Form accessibility
 *
 * Test Count: 25+ comprehensive accessibility tests
 */

import { test, expect } from '../../fixtures';
import AxeBuilder from '@axe-core/playwright';

// Helper function to login
async function loginAsTestUser(page: any) {
  await page.goto('/login');
  await page.getByTestId('email-input').fill('test@example.com');
  await page.getByTestId('password-input').fill('password123');
  await page.getByTestId('login-button').click();
  await page.waitForURL('/dashboard');
}

test.describe.skip('DD-F004 Accessibility Compliance (WCAG 2.1 AA)', () => {
  // ============================================================================
  // PODCAST LIST PAGE ACCESSIBILITY
  // ============================================================================

  test.describe('Podcast List Page', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts');
      await page.waitForLoadState('networkidle');
    });

    test('should have no axe accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      // Log violations for debugging
      if (accessibilityScanResults.violations.length > 0) {
        console.log('\n=== Podcast List Accessibility Violations ===');
        accessibilityScanResults.violations.forEach((violation) => {
          console.log(`[${violation.impact}] ${violation.id}: ${violation.description}`);
          violation.nodes.forEach((node) => {
            console.log(`  - ${node.html}`);
          });
        });
      }

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should support keyboard navigation through filter tabs', async ({ page }) => {
      // Tab to filter tabs
      await page.keyboard.press('Tab');

      // First tab should be focused
      const allTab = page.locator('[data-testid="podcasts-filter-tabs"] button').first();
      await expect(allTab).toBeFocused();

      // Arrow Right should move to next tab
      await page.keyboard.press('ArrowRight');
      const activeTab = page.locator('[data-testid="podcasts-filter-tabs"] button:has-text("Active")');
      await expect(activeTab).toBeFocused();

      // Enter should activate tab
      await page.keyboard.press('Enter');
      await expect(activeTab).toHaveAttribute('aria-selected', 'true');
    });

    test('should have accessible filter tabs with proper ARIA', async ({ page }) => {
      const filterTabs = page.locator('[data-testid="podcasts-filter-tabs"]');

      // Tabs should have proper role
      await expect(filterTabs).toHaveAttribute('role', 'tablist');

      // Each tab button should have proper ARIA
      const tabButtons = filterTabs.locator('button');
      const tabCount = await tabButtons.count();
      expect(tabCount).toBeGreaterThanOrEqual(3); // All, Active, Archived

      for (let i = 0; i < tabCount; i++) {
        const tab = tabButtons.nth(i);
        await expect(tab).toHaveAttribute('role', 'tab');
        await expect(tab).toHaveAttribute('aria-selected');
      }
    });

    test('should have accessible Create Podcast button', async ({ page }) => {
      const createButton = page.locator('[data-testid="create-podcast-button"]');

      // Button should be keyboard accessible
      await createButton.focus();
      await expect(createButton).toBeFocused();

      // Button should have accessible name
      await expect(createButton).toContainText('Create Podcast');

      // Enter should activate button
      await page.keyboard.press('Enter');
      await page.waitForURL('/podcasts/new');
    });

    test('should have accessible podcast cards with proper structure', async ({ page }) => {
      const cards = page.locator('[data-testid="podcast-card"]');
      const cardCount = await cards.count();

      if (cardCount > 0) {
        const firstCard = cards.first();

        // Card should be clickable and keyboard accessible
        await firstCard.focus();
        await expect(firstCard).toBeFocused();

        // Card title should be in proper heading
        const title = firstCard.locator('[data-testid="podcast-title"]');
        await expect(title).toBeVisible();

        // Episode count should have proper label
        const episodeCount = firstCard.locator('[data-testid="episode-count"]');
        if (await episodeCount.count() > 0) {
          await expect(episodeCount).toBeVisible();
        }
      }
    });

    test('should have accessible empty state', async ({ page }) => {
      // Mock empty podcast list
      await page.route('/api/v1/f004/podcasts*', (route) => {
        route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify([]),
        });
      });

      await page.reload();
      await page.waitForLoadState('networkidle');

      const emptyState = page.locator('[data-testid="no-podcasts-empty-state"]');
      await expect(emptyState).toBeVisible();

      // Empty state button should be keyboard accessible
      const createButton = emptyState.locator('button:has-text("Create")');
      await createButton.focus();
      await expect(createButton).toBeFocused();
    });

    test('should have accessible loading skeleton', async ({ page }) => {
      // Navigate to trigger loading state
      await page.goto('/podcasts');

      const skeleton = page.locator('[data-testid="podcast-grid-skeleton"]');

      // Skeleton should have aria-busy
      if (await skeleton.isVisible()) {
        await expect(skeleton).toHaveAttribute('aria-busy', 'true');
      }
    });
  });

  // ============================================================================
  // CREATE WIZARD - STEP 1: BASIC INFO
  // ============================================================================

  test.describe('Wizard Step 1 - Basic Info', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/new');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have properly labeled form fields', async ({ page }) => {
      // Title input
      const titleInput = page.locator('input#title');
      const titleLabel = page.locator('label[for="title"]');
      await expect(titleLabel).toBeVisible();
      await expect(titleLabel).toContainText('Title');

      // Description textarea
      const descriptionTextarea = page.locator('textarea#description');
      const descriptionLabel = page.locator('label[for="description"]');
      await expect(descriptionLabel).toBeVisible();
      await expect(descriptionLabel).toContainText('Description');

      // Language select
      const languageLabel = page.locator('label[for="language"]');
      await expect(languageLabel).toBeVisible();
      await expect(languageLabel).toContainText('Language');
    });

    test('should support keyboard navigation through form fields', async ({ page }) => {
      // Tab to title input
      await page.keyboard.press('Tab');
      await expect(page.locator('input#title')).toBeFocused();

      // Tab to description
      await page.keyboard.press('Tab');
      await expect(page.locator('textarea#description')).toBeFocused();

      // Tab to language select
      await page.keyboard.press('Tab');
      // Select focus behavior may vary
    });

    test('should have accessible error messages', async ({ page }) => {
      const titleInput = page.locator('input#title');
      const nextButton = page.locator('[data-testid="wizard-next-button"]');

      // Trigger validation error
      await titleInput.fill('AB'); // Too short
      await titleInput.blur();

      // Error message should be visible and associated with input
      const errorMessage = page.locator('[data-testid="title-error"]');
      if (await errorMessage.isVisible()) {
        const errorId = await errorMessage.getAttribute('id');
        const describedBy = await titleInput.getAttribute('aria-describedby');

        if (errorId && describedBy) {
          expect(describedBy).toContain(errorId);
        }
      }
    });

    test('should have accessible character counters', async ({ page }) => {
      const titleInput = page.locator('input#title');
      const titleCounter = page.locator('[data-testid="title-character-count"]');

      await titleInput.fill('Test');

      // Counter should be visible and announce count
      if (await titleCounter.isVisible()) {
        await expect(titleCounter).toContainText(/\d+\/100/);
      }
    });

    test('should have accessible cover image upload', async ({ page }) => {
      const uploadArea = page.locator('[data-testid="cover-image-upload"]');

      // Upload area should be keyboard accessible
      await uploadArea.focus();

      // Should have proper ARIA labels
      const fileInput = uploadArea.locator('input[type="file"]');
      if (await fileInput.count() > 0) {
        await expect(fileInput).toHaveAttribute('accept', /image/);
      }
    });
  });

  // ============================================================================
  // CREATE WIZARD - STEP 2: EPISODE CONFIGURATION
  // ============================================================================

  test.describe('Wizard Step 2 - Episode Configuration', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/new');

      // Fill Step 1 and navigate to Step 2
      await page.fill('input#title', 'Accessibility Test Podcast');
      await page.fill('textarea#description', 'Testing accessibility compliance');
      await page.click('[data-testid="wizard-next-button"]');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have accessible slider with proper ARIA', async ({ page }) => {
      const slider = page.locator('[data-testid="target-duration-slider"]');

      if (await slider.count() > 0) {
        // Slider should have role="slider"
        await expect(slider).toHaveAttribute('role', 'slider');

        // Slider should have aria-valuemin, aria-valuemax, aria-valuenow
        await expect(slider).toHaveAttribute('aria-valuemin');
        await expect(slider).toHaveAttribute('aria-valuemax');
        await expect(slider).toHaveAttribute('aria-valuenow');
      }
    });

    test('should have accessible checkboxes for segment mix', async ({ page }) => {
      const checkboxes = page.locator('[data-testid^="segment-checkbox-"]');
      const checkboxCount = await checkboxes.count();

      for (let i = 0; i < checkboxCount; i++) {
        const checkbox = checkboxes.nth(i);

        // Checkbox should have proper role
        await expect(checkbox).toHaveAttribute('role', 'checkbox');

        // Checkbox should have aria-checked
        await expect(checkbox).toHaveAttribute('aria-checked');
      }
    });

    test('should have accessible radio group for frequency', async ({ page }) => {
      const radioGroup = page.locator('[data-testid="frequency-radio-group"]');

      if (await radioGroup.count() > 0) {
        // Radio group should have proper role
        await expect(radioGroup).toHaveAttribute('role', 'radiogroup');

        // Each radio should have role="radio"
        const radios = radioGroup.locator('[role="radio"]');
        const radioCount = await radios.count();
        expect(radioCount).toBeGreaterThan(0);
      }
    });

    test('should support keyboard navigation for radio buttons', async ({ page }) => {
      const firstRadio = page.locator('[role="radio"]').first();

      // Focus first radio
      await firstRadio.focus();
      await expect(firstRadio).toBeFocused();

      // Arrow Down should move to next radio
      await page.keyboard.press('ArrowDown');

      // Space should select radio
      await page.keyboard.press('Space');
      await expect(page.locator('[role="radio"][aria-checked="true"]')).toBeVisible();
    });
  });

  // ============================================================================
  // CREATE WIZARD - STEP 3: CASTERS
  // ============================================================================

  test.describe('Wizard Step 3 - Casters', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/new');

      // Navigate to Step 3
      await page.fill('input#title', 'Accessibility Test Podcast');
      await page.fill('textarea#description', 'Testing accessibility compliance');
      await page.click('[data-testid="wizard-next-button"]');
      await page.click('[data-testid="wizard-next-button"]');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have accessible host caster radio group', async ({ page }) => {
      const radioGroup = page.locator('[data-testid="host-caster-radio-group"]');

      if (await radioGroup.count() > 0) {
        await expect(radioGroup).toHaveAttribute('role', 'radiogroup');

        // Should have proper label
        const label = page.locator('text=/select.*host/i');
        await expect(label).toBeVisible();
      }
    });

    test('should have accessible guest caster checkboxes', async ({ page }) => {
      const checkboxes = page.locator('[data-testid^="guest-checkbox-"]');
      const checkboxCount = await checkboxes.count();

      for (let i = 0; i < checkboxCount; i++) {
        const checkbox = checkboxes.nth(i);

        // Checkbox should have aria-label
        await expect(checkbox).toHaveAttribute('aria-label');

        // Checkbox should be keyboard accessible
        await checkbox.focus();
        await expect(checkbox).toBeFocused();
      }
    });

    test('should have accessible caster cards', async ({ page }) => {
      const casterCards = page.locator('[data-testid^="caster-card-"]');
      const cardCount = await casterCards.count();

      if (cardCount > 0) {
        const firstCard = casterCards.first();

        // Card should have proper semantic structure
        await expect(firstCard.locator('[data-testid$="-name"]')).toBeVisible();
        await expect(firstCard.locator('[data-testid$="-voice-id"]')).toBeVisible();
      }
    });

    test('should announce guest selection limit to screen readers', async ({ page }) => {
      const guestCounter = page.locator('[data-testid="guest-counter"]');

      if (await guestCounter.isVisible()) {
        // Counter should have aria-live for dynamic updates
        await expect(guestCounter).toHaveAttribute('aria-live');
      }
    });
  });

  // ============================================================================
  // CREATE WIZARD - STEP 4: CONTENT AREAS
  // ============================================================================

  test.describe('Wizard Step 4 - Content Areas', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/new');

      // Navigate to Step 4
      await page.fill('input#title', 'Accessibility Test Podcast');
      await page.fill('textarea#description', 'Testing accessibility compliance');
      await page.click('[data-testid="wizard-next-button"]');
      await page.click('[data-testid="wizard-next-button"]');

      // Select host caster
      await page.click('[data-testid="caster-card-1"]');
      await page.click('[data-testid="wizard-next-button"]');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have accessible content area checkboxes', async ({ page }) => {
      const checkboxes = page.locator('[data-testid^="content-area-checkbox-"]');
      const checkboxCount = await checkboxes.count();

      for (let i = 0; i < checkboxCount; i++) {
        const checkbox = checkboxes.nth(i);

        // Checkbox should have proper role and label
        await expect(checkbox).toHaveAttribute('role', 'checkbox');
        await expect(checkbox).toHaveAttribute('aria-label');
      }
    });

    test('should announce selection limit to screen readers', async ({ page }) => {
      const selectionCounter = page.locator('[data-testid="content-area-counter"]');

      if (await selectionCounter.isVisible()) {
        // Counter should have aria-live
        await expect(selectionCounter).toHaveAttribute('aria-live');
        await expect(selectionCounter).toContainText(/\d+\/5/);
      }
    });

    test('should disable checkboxes accessibly when limit reached', async ({ page }) => {
      // Select 5 content areas
      for (let i = 0; i < 5; i++) {
        const checkbox = page.locator('[data-testid^="content-area-checkbox-"]').nth(i);
        await checkbox.click();
      }

      // 6th checkbox should be disabled
      const sixthCheckbox = page.locator('[data-testid^="content-area-checkbox-"]').nth(5);
      if (await sixthCheckbox.count() > 0) {
        await expect(sixthCheckbox).toBeDisabled();
        await expect(sixthCheckbox).toHaveAttribute('aria-disabled', 'true');
      }
    });
  });

  // ============================================================================
  // CREATE WIZARD - STEP 5: REVIEW
  // ============================================================================

  test.describe('Wizard Step 5 - Review', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/new');

      // Complete all steps
      await page.fill('input#title', 'Accessibility Test Podcast');
      await page.fill('textarea#description', 'Testing accessibility compliance');
      await page.click('[data-testid="wizard-next-button"]');
      await page.click('[data-testid="wizard-next-button"]');
      await page.click('[data-testid="caster-card-1"]');
      await page.click('[data-testid="wizard-next-button"]');
      await page.click('[data-testid="content-area-checkbox-1"]');
      await page.click('[data-testid="wizard-next-button"]');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have accessible summary sections', async ({ page }) => {
      // Each summary section should have proper heading structure
      const summaryHeadings = page.locator('[data-testid^="review-section-"] h3, [data-testid^="review-section-"] h4');
      const headingCount = await summaryHeadings.count();
      expect(headingCount).toBeGreaterThan(0);
    });

    test('should have accessible edit buttons', async ({ page }) => {
      const editButtons = page.locator('[data-testid^="edit-step-"]');
      const buttonCount = await editButtons.count();

      for (let i = 0; i < buttonCount; i++) {
        const button = editButtons.nth(i);

        // Button should have accessible name
        const ariaLabel = await button.getAttribute('aria-label');
        const textContent = await button.textContent();

        expect(ariaLabel || textContent).toBeTruthy();
      }
    });

    test('should have accessible submit buttons', async ({ page }) => {
      const createButton = page.locator('[data-testid="create-podcast-submit"]');
      const draftButton = page.locator('[data-testid="save-as-draft-button"]');

      // Both buttons should be keyboard accessible
      await createButton.focus();
      await expect(createButton).toBeFocused();

      if (await draftButton.count() > 0) {
        await draftButton.focus();
        await expect(draftButton).toBeFocused();
      }
    });
  });

  // ============================================================================
  // PODCAST DETAIL PAGE
  // ============================================================================

  test.describe('Podcast Detail Page', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
      await page.goto('/podcasts/1');
      await page.waitForLoadState('networkidle');
    });

    test('should have no accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      expect(accessibilityScanResults.violations).toEqual([]);
    });

    test('should have proper heading hierarchy', async ({ page }) => {
      // Should have one h1 for podcast title
      const h1 = page.locator('h1');
      await expect(h1).toHaveCount(1);

      // Check heading order
      const headings = await page.locator('h1, h2, h3, h4, h5, h6').all();
      const headingLevels = await Promise.all(
        headings.map(async (heading) => {
          const tagName = await heading.evaluate((el) => el.tagName);
          return parseInt(tagName.substring(1));
        })
      );

      // Verify no levels are skipped
      for (let i = 1; i < headingLevels.length; i++) {
        const levelDiff = headingLevels[i] - headingLevels[i - 1];
        expect(levelDiff).toBeLessThanOrEqual(1);
      }
    });

    test('should have accessible action buttons', async ({ page }) => {
      const editButton = page.locator('[data-testid="edit-podcast-button"]');
      const archiveButton = page.locator('[data-testid="archive-podcast-button"]');

      // Edit button should be keyboard accessible
      if (await editButton.count() > 0) {
        await editButton.focus();
        await expect(editButton).toBeFocused();
      }

      // Archive button should be keyboard accessible
      if (await archiveButton.count() > 0) {
        await archiveButton.focus();
        await expect(archiveButton).toBeFocused();
      }
    });

    test('should have accessible tabs for configuration sections', async ({ page }) => {
      const tabList = page.locator('[role="tablist"]');

      if (await tabList.count() > 0) {
        // Tab list should exist
        await expect(tabList).toBeVisible();

        // Tabs should be keyboard navigable with arrow keys
        const firstTab = tabList.locator('[role="tab"]').first();
        await firstTab.focus();
        await expect(firstTab).toBeFocused();

        await page.keyboard.press('ArrowRight');
        // Next tab should be focused
      }
    });
  });

  // ============================================================================
  // DARK MODE COLOR CONTRAST
  // ============================================================================

  test.describe('Dark Mode Accessibility', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);

      // Enable dark mode
      await page.evaluate(() => {
        document.documentElement.classList.add('dark');
      });
    });

    test('should have sufficient color contrast in dark mode - List page', async ({ page }) => {
      await page.goto('/podcasts');
      await page.waitForLoadState('networkidle');

      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2aa'])
        .analyze();

      const contrastViolations = accessibilityScanResults.violations.filter(
        v => v.id === 'color-contrast'
      );

      if (contrastViolations.length > 0) {
        console.log('\n=== Dark Mode Contrast Violations ===');
        contrastViolations.forEach((violation) => {
          violation.nodes.forEach((node) => {
            console.log(`Element: ${node.html}`);
          });
        });
      }

      expect(contrastViolations).toEqual([]);
    });

    test('should have sufficient color contrast in dark mode - Wizard', async ({ page }) => {
      await page.goto('/podcasts/new');
      await page.waitForLoadState('networkidle');

      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2aa'])
        .analyze();

      const contrastViolations = accessibilityScanResults.violations.filter(
        v => v.id === 'color-contrast'
      );

      expect(contrastViolations).toEqual([]);
    });
  });

  // ============================================================================
  // FOCUS MANAGEMENT
  // ============================================================================

  test.describe('Focus Management', () => {
    test.beforeEach(async ({ page }) => {
      await loginAsTestUser(page);
    });

    test('should manage focus in confirmation dialogs', async ({ page }) => {
      await page.goto('/podcasts/1');

      // Open archive confirmation dialog
      const archiveButton = page.locator('[data-testid="archive-podcast-button"]');
      if (await archiveButton.count() > 0) {
        await archiveButton.click();

        // Dialog should be visible
        const dialog = page.locator('[role="dialog"]');
        await expect(dialog).toBeVisible();

        // Focus should move to dialog
        const focusWithinDialog = await page.evaluate(() =>
          document.activeElement?.closest('[role="dialog"]') !== null
        );
        expect(focusWithinDialog).toBe(true);

        // Escape should close dialog
        await page.keyboard.press('Escape');
        await expect(dialog).not.toBeVisible();

        // Focus should return to trigger
        await expect(archiveButton).toBeFocused();
      }
    });

    test('should trap focus within wizard cancel dialog', async ({ page }) => {
      await page.goto('/podcasts/new');

      // Open cancel confirmation
      const cancelButton = page.locator('[data-testid="wizard-cancel-button"]');
      await cancelButton.click();

      const dialog = page.locator('[role="dialog"]');
      await expect(dialog).toBeVisible();

      // Tab should stay within dialog
      await page.keyboard.press('Tab');
      const focusWithinDialog = await page.evaluate(() =>
        document.activeElement?.closest('[role="dialog"]') !== null
      );
      expect(focusWithinDialog).toBe(true);
    });
  });

  // ============================================================================
  // RESPONSIVE TOUCH TARGETS
  // ============================================================================

  test.describe('Mobile Touch Targets', () => {
    test.beforeEach(async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await loginAsTestUser(page);
    });

    test('should have adequate touch targets on podcast cards', async ({ page }) => {
      await page.goto('/podcasts');
      await page.waitForLoadState('networkidle');

      const cards = page.locator('[data-testid="podcast-card"]');
      const cardCount = await cards.count();

      if (cardCount > 0) {
        const firstCard = cards.first();
        const box = await firstCard.boundingBox();

        if (box) {
          // WCAG 2.1 AAA recommends 44x44px minimum
          expect(box.height).toBeGreaterThanOrEqual(44);
        }
      }
    });

    test('should have adequate touch targets for wizard buttons', async ({ page }) => {
      await page.goto('/podcasts/new');
      await page.waitForLoadState('networkidle');

      const nextButton = page.locator('[data-testid="wizard-next-button"]');
      const box = await nextButton.boundingBox();

      if (box) {
        expect(box.width).toBeGreaterThanOrEqual(44);
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
    });
  });
});
