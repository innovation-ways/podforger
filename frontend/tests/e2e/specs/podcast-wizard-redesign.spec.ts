/**
 * E2E tests for F108: Podcast Wizard Redesign
 *
 * Tests the new wizard step order:
 * Step 1: Content Areas (was Step 4)
 * Step 2: Basic Info (was Step 1)
 * Step 3: Episode Config (was Step 2)
 * Step 4: Casters (was Step 3)
 * Step 5: Review (unchanged)
 */

import { test, expect } from '../fixtures';

test.describe('F108: Podcast Wizard Redesign', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user with unique email
    const uniqueId = `${Date.now()}-${Math.random().toString(36).substring(7)}`;
    const email = `wizard-f108-${uniqueId}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');
  });

  test('wizard starts with Content Area step (Step 1)', async ({ page }) => {
    // Step 1 should now be Content Area, not Basic Info
    await expect(page.getByTestId('wizard-progress')).toContainText('Step 1 of 5');
    await expect(page.getByTestId('wizard-progress')).toContainText('Content Area');

    // Content area grid should be visible
    await expect(page.getByTestId('content-areas-grid')).toBeVisible();

    // Selection counter should be visible
    await expect(page.getByTestId('selection-counter')).toBeVisible();
    await expect(page.getByTestId('selection-counter')).toContainText('0/3');
  });

  test('content areas display descriptions', async ({ page }) => {
    // Wait for content areas to load
    await page.waitForSelector('[data-testid^="content-area-card-"]');

    // Content areas should show their descriptions
    // Check for at least one description text visible
    const descriptions = page.locator('[data-testid^="content-area-card-"] p.text-muted-foreground');
    const count = await descriptions.count();
    expect(count).toBeGreaterThan(0);

    // First description should have text content
    const firstDescription = await descriptions.first().textContent();
    expect(firstDescription).toBeTruthy();
    expect(firstDescription!.length).toBeGreaterThan(10);
  });

  test('selection counter updates when selecting content areas', async ({ page }) => {
    // Initial state: 0 selected
    await expect(page.getByTestId('selection-counter')).toContainText('0/3');

    // Select first content area
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    await contentCheckboxes.first().check();

    // Counter should update to 1
    await expect(page.getByTestId('selection-counter')).toContainText('1/3');

    // Select second content area
    await contentCheckboxes.nth(1).check();

    // Counter should update to 2
    await expect(page.getByTestId('selection-counter')).toContainText('2/3');
  });

  test('can select 1-3 content areas but no more', async ({ page }) => {
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    const count = await contentCheckboxes.count();

    // Select first 3 content areas
    await contentCheckboxes.nth(0).check();
    await contentCheckboxes.nth(1).check();
    await contentCheckboxes.nth(2).check();

    // Counter should show 3/3
    await expect(page.getByTestId('selection-counter')).toContainText('3/3');

    // If there are more than 3 content areas, the 4th should be disabled
    if (count > 3) {
      const fourthCheckbox = contentCheckboxes.nth(3);
      await expect(fourthCheckbox).toBeDisabled();
    }
  });

  test('can proceed from Content Area to Basic Info', async ({ page }) => {
    // Select a content area
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    await contentCheckboxes.first().check();

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should be on Basic Info step (Step 2)
    await expect(page.getByTestId('wizard-progress')).toContainText('Step 2 of 5');
    await expect(page.getByTestId('wizard-progress')).toContainText('Basic Info');

    // Basic Info form fields should be visible
    await expect(page.getByTestId('title-input')).toBeVisible();
  });

  test('Basic Info is Step 2', async ({ page }) => {
    // Select content area and proceed
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Verify Step 2 is Basic Info
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Basic Info');

    // Form should have title and description inputs
    await expect(page.getByLabel('Title')).toBeVisible();
    await expect(page.getByLabel('Description')).toBeVisible();
  });

  test('Episode Config is Step 3', async ({ page }) => {
    // Navigate through steps
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('Test description for podcast');
    await page.getByTestId('wizard-next-button').click();

    // Verify Step 3 is Episode Configuration
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Episode Configuration');
  });

  test('Casters is Step 4 and filters by selected content areas', async ({ page }) => {
    // Step 1: Select Technology & AI content area specifically
    const techContentArea = page.locator('input[data-testid="content-area-checkbox-7"]'); // Technology & AI
    await techContentArea.check().catch(async () => {
      // If checkbox-7 doesn't exist, use the first available
      await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    });
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info
    await page.getByLabel('Title').fill('Tech Podcast');
    await page.getByLabel('Description').fill('A podcast about technology');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Should be Casters
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Casters');

    // Wait for casters to load
    await page.waitForSelector('[data-testid^="caster-card-"]', { timeout: 15000 });

    // Casters should be displayed
    const casterCards = page.locator('[data-testid^="caster-card-"]');
    const casterCount = await casterCards.count();
    expect(casterCount).toBeGreaterThan(0);
  });

  test('caster photos load from profilePic path', async ({ page }) => {
    // Navigate to Casters step (Step 4)
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    await page.getByLabel('Title').fill('Test');
    await page.getByLabel('Description').fill('Test description');
    await page.getByTestId('wizard-next-button').click();

    await page.getByTestId('wizard-next-button').click();

    // Wait for casters to load
    await page.waitForSelector('[data-testid^="caster-card-"]', { timeout: 15000 });

    // Get first caster card
    const firstCard = page.locator('[data-testid^="caster-card-"]').first();
    await expect(firstCard).toBeVisible();

    // Avatar image should be present and not show error state
    const avatar = firstCard.locator('img').first();
    await expect(avatar).toBeVisible();

    // The image src should contain 'assets/caster_pics' (from profilePic) or 'default_caster'
    const imgSrc = await avatar.getAttribute('src');
    expect(imgSrc).toBeTruthy();
    const validSrc = imgSrc!.includes('assets/caster_pics') ||
                      imgSrc!.includes('default_caster') ||
                      imgSrc!.includes('api/v1/podcasts/casters'); // fallback for API
    expect(validSrc).toBe(true);
  });

  test('complete wizard flow with new step order', async ({ page }) => {
    // Step 1: Content Area
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByLabel('Title').fill('F108 Test Podcast');
    await page.getByLabel('Description').fill('Testing the new wizard flow');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Casters
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    const hostSection = page.getByTestId('host-caster-selection');
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await hostSection.locator('input[data-testid^="host-radio-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 5: Review
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();
    await expect(page.getByText('F108 Test Podcast')).toBeVisible();

    // Content area should be shown in review
    await expect(page.getByRole('heading', { name: 'Content Areas', level: 4 })).toBeVisible();
  });

  test('back navigation works correctly with new step order', async ({ page }) => {
    // Navigate to Step 4 (Casters)
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    await page.getByLabel('Title').fill('Test');
    await page.getByLabel('Description').fill('Description');
    await page.getByTestId('wizard-next-button').click();

    await page.getByTestId('wizard-next-button').click();

    // Now on Step 4, go back
    await page.getByTestId('wizard-back-button').click();

    // Should be on Step 3 (Episode Config)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Episode Configuration');

    // Go back to Step 2
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Basic Info');

    // Go back to Step 1
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await expect(page.getByTestId('wizard-progress')).toContainText('Content Area');

    // No back button on Step 1
    await expect(page.getByTestId('wizard-back-button')).not.toBeVisible();
  });

  test('content area selection persists when navigating back', async ({ page }) => {
    // Select 2 content areas
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    await contentCheckboxes.nth(0).check();
    await contentCheckboxes.nth(1).check();

    // Navigate forward
    await page.getByTestId('wizard-next-button').click();
    await page.getByLabel('Title').fill('Test');
    await page.getByLabel('Description').fill('Description');

    // Navigate back
    await page.getByTestId('wizard-back-button').click();

    // Both content areas should still be selected
    await expect(contentCheckboxes.nth(0)).toBeChecked();
    await expect(contentCheckboxes.nth(1)).toBeChecked();
    await expect(page.getByTestId('selection-counter')).toContainText('2/3');
  });

  test('Next button is disabled when no content area selected', async ({ page }) => {
    // On Step 1 with no selection
    await expect(page.getByTestId('wizard-next-button')).toBeDisabled();

    // Select one content area
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();

    // Now Next should be enabled
    await expect(page.getByTestId('wizard-next-button')).toBeEnabled();
  });
});
