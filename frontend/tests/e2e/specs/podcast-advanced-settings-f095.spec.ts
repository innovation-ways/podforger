/**
 * E2E tests for Podcast Advanced Settings (F095)
 *
 * Tests that verify the Advanced Settings section works correctly:
 * - Section positioning (after Basic Information, before Cover Art)
 * - description_llm field saves to database
 * - Collapsible behavior
 * - Character counter and validation
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Advanced Settings (F095)', () => {
  const PODCAST_ID = 13; // Test short podcast
  const TEST_EMAIL = 'sergio.gaspar@innovation-ways.com';
  const TEST_PASSWORD = 'Jobe.4ever.123';

  test.beforeEach(async ({ page }) => {
    // Login with test credentials
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.locator('#email').fill(TEST_EMAIL);
    await page.locator('#password').fill(TEST_PASSWORD);
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });
  });

  test('Advanced Settings section appears in correct position', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form by clicking Edit button
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Get all section headings
    const sections = page.locator('h2, h3').filter({ hasText: /Basic Information|Advanced Settings|Cover Art|Episode Segments/i });
    const sectionTexts: string[] = [];

    const count = await sections.count();
    for (let i = 0; i < count; i++) {
      const text = await sections.nth(i).textContent();
      if (text) {
        sectionTexts.push(text.trim());
      }
    }

    // Find the indices
    const basicInfoIndex = sectionTexts.findIndex(s => /basic information/i.test(s));
    const advancedIndex = sectionTexts.findIndex(s => /advanced settings/i.test(s));
    const coverArtIndex = sectionTexts.findIndex(s => /cover art/i.test(s));

    // Verify positioning: Advanced Settings should be after Basic Information and before Cover Art
    expect(basicInfoIndex).toBeGreaterThanOrEqual(0);
    expect(advancedIndex).toBeGreaterThanOrEqual(0);
    expect(coverArtIndex).toBeGreaterThanOrEqual(0);

    expect(advancedIndex).toBeGreaterThan(basicInfoIndex);
    expect(advancedIndex).toBeLessThan(coverArtIndex);
  });

  test('Advanced Settings is collapsed by default', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Advanced Settings button should be visible
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await expect(advancedButton).toBeVisible();

    // AI Generation Instructions field should NOT be visible (collapsed by default)
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).not.toBeVisible();
  });

  test('Advanced Settings expands to show AI Generation Instructions field', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Click Advanced Settings to expand
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await advancedButton.click();

    // AI Generation Instructions field should now be visible
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).toBeVisible({ timeout: 2000 });

    // Should have correct label
    await expect(page.locator('label:has-text("AI Generation Instructions")')).toBeVisible();

    // Should show privacy info box
    await expect(page.locator('text=/private instructions|only visible to you/i')).toBeVisible();

    // Should show placeholder
    const placeholder = await aiField.getAttribute('placeholder');
    expect(placeholder).toContain('specific instructions');
  });

  test('AI Generation Instructions saves to database', async ({ page }) => {
    const testInstructions = 'Test AI instructions: emphasize technology trends and avoid political topics. Keep tone professional and informative.';

    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Expand Advanced Settings
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await advancedButton.click();

    // Wait for field to be visible
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).toBeVisible({ timeout: 2000 });

    // Clear existing content and add test instructions
    await aiField.clear();
    await aiField.fill(testInstructions);

    // Verify character counter updates
    await expect(page.locator(`text=/${testInstructions.length}.*5000/`)).toBeVisible();

    // Click Save
    const saveButton = page.locator('button:has-text("Save Changes"), button[type="submit"]:has-text("Save")');
    await saveButton.first().click();

    // Wait for save to complete
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Reopen edit form to verify persistence
    await page.reload();
    await page.waitForLoadState('networkidle');

    const editButtonAfterSave = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButtonAfterSave.first().click();
    await page.waitForLoadState('networkidle');

    // Expand Advanced Settings again
    const advancedButtonAfterSave = page.locator('button:has-text("Advanced Settings")');
    await advancedButtonAfterSave.click();

    // Verify the saved value is present
    const aiFieldAfterSave = page.locator('textarea[id="description_llm"]');
    await expect(aiFieldAfterSave).toBeVisible({ timeout: 2000 });

    const savedValue = await aiFieldAfterSave.inputValue();
    expect(savedValue).toBe(testInstructions);
  });

  test('Character counter updates as user types', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Expand Advanced Settings
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await advancedButton.click();

    // Wait for field to be visible
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).toBeVisible({ timeout: 2000 });

    // Clear and type
    await aiField.clear();
    await expect(page.locator('text=/0.*5000/')).toBeVisible();

    await aiField.fill('Test');
    await expect(page.locator('text=/4.*5000/')).toBeVisible();

    await aiField.fill('Test instructions for AI');
    await expect(page.locator('text=/24.*5000/')).toBeVisible();
  });

  test('Field respects maxLength of 5000 characters', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Expand Advanced Settings
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await advancedButton.click();

    // Wait for field to be visible
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).toBeVisible({ timeout: 2000 });

    // Verify maxLength attribute
    const maxLength = await aiField.getAttribute('maxLength');
    expect(maxLength).toBe('5000');
  });

  test('Can clear saved AI instructions', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButton.first().click();
    await page.waitForLoadState('networkidle');

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Expand Advanced Settings
    const advancedButton = page.locator('button:has-text("Advanced Settings")');
    await advancedButton.click();

    // Wait for field to be visible
    const aiField = page.locator('textarea[id="description_llm"]');
    await expect(aiField).toBeVisible({ timeout: 2000 });

    // Clear the field
    await aiField.clear();

    // Verify character counter shows 0
    await expect(page.locator('text=/0.*5000/')).toBeVisible();

    // Click Save
    const saveButton = page.locator('button:has-text("Save Changes"), button[type="submit"]:has-text("Save")');
    await saveButton.first().click();

    // Wait for save to complete
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Reopen edit form to verify cleared value persisted
    await page.reload();
    await page.waitForLoadState('networkidle');

    const editButtonAfterSave = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    await editButtonAfterSave.first().click();
    await page.waitForLoadState('networkidle');

    // Expand Advanced Settings again
    const advancedButtonAfterSave = page.locator('button:has-text("Advanced Settings")');
    await advancedButtonAfterSave.click();

    // Verify the field is empty
    const aiFieldAfterSave = page.locator('textarea[id="description_llm"]');
    await expect(aiFieldAfterSave).toBeVisible({ timeout: 2000 });

    const savedValue = await aiFieldAfterSave.inputValue();
    expect(savedValue).toBe('');
  });
});
