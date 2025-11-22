/**
 * F058: Enhanced Podcast View - E2E Tests
 *
 * End-to-end tests for the Spotify-inspired master-detail interface.
 * Tests the complete podcast edit flow including:
 * - Navigation to podcast detail
 * - Editing podcast configuration
 * - Schedule selector behavior
 * - Content area selection (max 5 enforcement)
 * - Saving changes
 */

import { test, expect } from '../fixtures';

test.describe.skip('F058: Podcast Edit Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login (assuming authentication is already set up)
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();

    // Wait for dashboard
    await expect(page).toHaveURL(/dashboard/);
  });

  test('should navigate to podcast detail and enter edit mode', async ({ page }) => {
    // Navigate to podcasts page
    await page.goto('/dashboard/podcasts');

    // Wait for sidebar to load
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).toBeVisible();

    // Click on first podcast in sidebar
    await page.click('[data-testid="podcast-list-item"]:first-child');

    // Verify podcast detail is displayed
    await expect(page.locator('[data-testid="podcast-header"]')).toBeVisible();

    // Click Edit button
    await page.click('button:has-text("Edit")');

    // Verify edit mode is active
    await expect(page.locator('[data-testid="podcast-edit-form"]')).toBeVisible();
  });

  test('should change schedule frequency and see dynamic fields', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Wait for form to load
    await expect(page.locator('[data-testid="podcast-edit-form"]')).toBeVisible();

    // Initially frequency is "daily" - day selector should NOT be visible
    await expect(page.locator('label:has-text("Day of Week")')).not.toBeVisible();

    // Change frequency to "weekly"
    await page.click('[aria-label="Episode Generation Frequency"]');
    await page.click('text=Weekly');

    // Day selector should now be visible
    await expect(page.locator('label:has-text("Day of Week")')).toBeVisible();
    await expect(page.locator('label:has-text("Time of Day")')).toBeVisible();

    // Change frequency to "manual"
    await page.click('[aria-label="Episode Generation Frequency"]');
    await page.click('text=Manual');

    // Both day and time selectors should be hidden
    await expect(page.locator('label:has-text("Day of Week")')).not.toBeVisible();
    await expect(page.locator('label:has-text("Time of Day")')).not.toBeVisible();

    // Schedule summary should update
    await expect(page.locator('text=Episodes will be generated manually')).toBeVisible();
  });

  test('should enforce max 5 content areas selection', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Wait for content area selector
    await expect(page.locator('h4:has-text("Selected Content Areas")')).toBeVisible();

    // Initially, assume 2 content areas are selected
    await expect(page.locator('text=/2\\/5 selected/')).toBeVisible();

    // Add 3 more content areas (total = 5)
    const availableChips = page.locator('[aria-label^="Add"]');
    await availableChips.nth(0).click();
    await availableChips.nth(1).click();
    await availableChips.nth(2).click();

    // Counter should show 5/5
    await expect(page.locator('text=/5\\/5 selected/')).toBeVisible();

    // Try to add a 6th content area - should be disabled
    const sixthChip = availableChips.nth(3);
    await expect(sixthChip).toBeDisabled();

    // Hover over disabled chip to see tooltip
    await sixthChip.hover();
    await expect(page.locator('text=Maximum 5 content areas allowed')).toBeVisible();

    // Remove one content area
    const removeButtons = page.locator('[aria-label^="Remove"]');
    await removeButtons.first().click();

    // Counter should show 4/5
    await expect(page.locator('text=/4\\/5 selected/')).toBeVisible();

    // Now the 6th chip should be enabled again
    await expect(sixthChip).not.toBeDisabled();
  });

  test('should save podcast changes successfully', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Wait for form
    await expect(page.locator('[data-testid="podcast-edit-form"]')).toBeVisible();

    // Change title
    await page.fill('input[name="title"]', 'Updated Podcast Title');

    // Change description
    await page.fill('textarea[name="description"]', 'Updated podcast description');

    // Change frequency to weekly
    await page.click('[aria-label="Episode Generation Frequency"]');
    await page.click('text=Weekly');

    // Select day of week (Wednesday)
    await page.click('[aria-label="Day of Week"]');
    await page.click('text=Wednesday');

    // Click Save button
    await page.click('button:has-text("Save Changes")');

    // Verify success toast
    await expect(page.locator('.toast:has-text("Podcast updated successfully")')).toBeVisible();

    // Verify we're back in view mode (not edit mode)
    await expect(page.locator('[data-testid="podcast-edit-form"]')).not.toBeVisible();

    // Verify changes are reflected
    await expect(page.locator('h1:has-text("Updated Podcast Title")')).toBeVisible();
  });

  test('should handle validation errors gracefully', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Clear title (required field)
    await page.fill('input[name="title"]', '');

    // Try to save
    await page.click('button:has-text("Save Changes")');

    // Verify validation error is shown
    await expect(page.locator('text=Title is required')).toBeVisible();

    // Verify form is still in edit mode (not saved)
    await expect(page.locator('[data-testid="podcast-edit-form"]')).toBeVisible();

    // Fill title with valid value
    await page.fill('input[name="title"]', 'Valid Title');

    // Validation error should disappear
    await expect(page.locator('text=Title is required')).not.toBeVisible();
  });

  test('should cancel edit and discard changes', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Get original title
    const originalTitle = await page.locator('input[name="title"]').inputValue();

    // Change title
    await page.fill('input[name="title"]', 'Changed Title');

    // Click Cancel button
    await page.click('button:has-text("Cancel")');

    // Verify confirmation dialog appears
    await expect(page.locator('text=Discard changes?')).toBeVisible();

    // Confirm discard
    await page.click('button:has-text("Discard")');

    // Verify we're back in view mode
    await expect(page.locator('[data-testid="podcast-edit-form"]')).not.toBeVisible();

    // Verify original title is still shown (changes discarded)
    await expect(page.locator(`h1:has-text("${originalTitle}")`)).toBeVisible();
  });
});

test.describe.skip('F058: Responsive Behavior', () => {
  test('should display sidebar on desktop', async ({ page, viewport }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Navigate to podcasts page
    await page.goto('/dashboard/podcasts');

    // Sidebar should be visible
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).toBeVisible();

    // Sidebar should be in sidebar position (left side)
    const sidebar = page.locator('[data-testid="podcast-list-sidebar"]');
    const box = await sidebar.boundingBox();
    expect(box?.x).toBeLessThan(350); // Should be on left side
  });

  test('should hide sidebar on mobile and show hamburger menu', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    // Navigate to podcasts page
    await page.goto('/dashboard/podcasts');

    // Sidebar should be hidden by default
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).not.toBeVisible();

    // Hamburger menu button should be visible
    await expect(page.locator('button[aria-label="Open menu"]')).toBeVisible();

    // Click hamburger to open sidebar
    await page.click('button[aria-label="Open menu"]');

    // Sidebar should now be visible (overlay)
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).toBeVisible();

    // Click backdrop to close
    await page.click('[data-testid="sidebar-backdrop"]');

    // Sidebar should be hidden again
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).not.toBeVisible();
  });

  test('should stack layout on tablet', async ({ page }) => {
    // Set tablet viewport
    await page.setViewportSize({ width: 768, height: 1024 });

    // Navigate to podcast detail page
    await page.goto('/dashboard/podcasts/1');

    // Both sidebar and detail should be visible
    await expect(page.locator('[data-testid="podcast-list-sidebar"]')).toBeVisible();
    await expect(page.locator('[data-testid="podcast-detail"]')).toBeVisible();

    // Verify two-column layout
    const sidebar = page.locator('[data-testid="podcast-list-sidebar"]');
    const detail = page.locator('[data-testid="podcast-detail"]');

    const sidebarBox = await sidebar.boundingBox();
    const detailBox = await detail.boundingBox();

    // Detail should be to the right of sidebar
    expect(detailBox?.x).toBeGreaterThan(sidebarBox?.x || 0);
  });
});

test.describe.skip('F058: Accessibility', () => {
  test('should have no accessibility violations on podcast page', async ({ page }) => {
    // Navigate to podcast page
    await page.goto('/dashboard/podcasts/1');

    // Wait for page to load
    await expect(page.locator('[data-testid="podcast-detail"]')).toBeVisible();

    // Run axe accessibility test
    // Note: This requires @axe-core/playwright to be installed
    // await injectAxe(page);
    // const violations = await checkA11y(page);
    // expect(violations).toHaveLength(0);

    // For now, just verify basic accessibility features
    // Verify all images have alt text
    const images = page.locator('img');
    const count = await images.count();
    for (let i = 0; i < count; i++) {
      await expect(images.nth(i)).toHaveAttribute('alt');
    }

    // Verify all buttons have accessible names
    const buttons = page.locator('button');
    const buttonCount = await buttons.count();
    for (let i = 0; i < buttonCount; i++) {
      const button = buttons.nth(i);
      const ariaLabel = await button.getAttribute('aria-label');
      const text = await button.textContent();
      expect(ariaLabel || text).toBeTruthy();
    }
  });

  test('should be keyboard navigable', async ({ page }) => {
    // Navigate to podcast edit page
    await page.goto('/dashboard/podcasts/1/edit');

    // Wait for form
    await expect(page.locator('[data-testid="podcast-edit-form"]')).toBeVisible();

    // Tab through form fields
    await page.keyboard.press('Tab'); // Focus first field
    await expect(page.locator('input[name="title"]')).toBeFocused();

    await page.keyboard.press('Tab'); // Focus next field
    // Continue tabbing through all interactive elements

    // Verify Enter key works on buttons
    await page.keyboard.press('Enter'); // Should trigger button action

    // Verify Escape closes modals/dialogs
    await page.keyboard.press('Escape');
  });

  test('should announce route changes to screen readers', async ({ page }) => {
    // Navigate to podcasts page
    await page.goto('/dashboard/podcasts');

    // Look for aria-live region
    await expect(page.locator('[aria-live="polite"]')).toBeVisible();

    // Click on podcast
    await page.click('[data-testid="podcast-list-item"]:first-child');

    // Verify announcement
    await expect(page.locator('[aria-live="polite"]')).toContainText(/Podcast detail/i);
  });
});
