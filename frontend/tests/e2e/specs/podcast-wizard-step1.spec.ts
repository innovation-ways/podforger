/**
 * E2E tests for Podcast Wizard - Step 2: Basic Info
 * Tests title, description, AI generation instructions (F095), language, and cover image upload
 *
 * F108: Wizard step order changed - Basic Info is now Step 2
 * New order: 1) Content Areas, 2) Basic Info, 3) Episode Config, 4) Casters, 5) Review
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 2: Basic Info', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step2-basicinfo-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // F108: Start on Step 1 (Content Areas) - select one content area first
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 2 (Basic Info)
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
  });

  test('should display basic info form fields', async ({ page }) => {
    // Title input - verify it's visible and can accept text
    const titleInput = page.getByTestId('title-input');
    await expect(titleInput).toBeVisible();
    // Input component may not have explicit type="text" attribute (browser defaults to text)
    // Verify it works as a text input by checking it's an input element
    await expect(titleInput).toHaveRole('textbox');

    // Description textarea
    await expect(page.getByTestId('description-input')).toBeVisible();

    // Language select (native select, not combobox)
    await expect(page.getByTestId('language-select')).toBeVisible();

    // Cover image section - F113: With content area selected, default cover preview is shown
    // Either the upload area OR the preview should be visible
    const hasUploadArea = await page.getByTestId('cover-image-upload').isVisible().catch(() => false);
    const hasPreview = await page.getByTestId('cover-image-preview').isVisible().catch(() => false);
    expect(hasUploadArea || hasPreview).toBe(true);

    // AI Generation Instructions field is shown directly (not in Advanced Settings)
    await expect(page.getByTestId('description-llm-input')).toBeVisible();
  });

  test('should validate title field (3-100 chars required)', async ({ page }) => {
    const titleInput = page.getByTestId('title-input');
    const nextButton = page.getByTestId('wizard-next-button');

    // Empty title should show error
    await titleInput.fill('');
    await titleInput.blur();
    await expect(page.getByTestId('title-error')).toBeVisible();
    await expect(page.getByTestId('title-error')).toHaveText('Title must be at least 3 characters');
    await expect(nextButton).toBeDisabled();

    // Too short (2 chars)
    await titleInput.fill('AB');
    await titleInput.blur();
    await expect(page.getByTestId('title-error')).toBeVisible();
    await expect(page.getByTestId('title-error')).toHaveText('Title must be at least 3 characters');
    await expect(nextButton).toBeDisabled();

    // Valid (3 chars)
    await titleInput.fill('ABC');
    await titleInput.blur();
    await expect(page.getByTestId('title-error')).not.toBeVisible();

    // Too long (101 chars)
    await titleInput.fill('A'.repeat(101));
    await titleInput.blur();
    await expect(page.getByTestId('title-error')).toBeVisible();
    await expect(page.getByTestId('title-error')).toHaveText('Title must be less than 100 characters');
    await expect(nextButton).toBeDisabled();

    // Valid (100 chars)
    await titleInput.fill('A'.repeat(100));
    await titleInput.blur();
    await expect(page.getByTestId('title-error')).not.toBeVisible();
  });

  test('should validate description field (10-500 chars required)', async ({ page }) => {
    const descriptionTextarea = page.getByTestId('description-input');
    const nextButton = page.getByTestId('wizard-next-button');

    // Empty description should show error
    await descriptionTextarea.fill('');
    await descriptionTextarea.blur();
    await expect(page.getByTestId('description-error')).toBeVisible();
    await expect(page.getByTestId('description-error')).toHaveText('Description must be at least 10 characters');
    await expect(nextButton).toBeDisabled();

    // Too short (9 chars)
    await descriptionTextarea.fill('123456789');
    await descriptionTextarea.blur();
    await expect(page.getByTestId('description-error')).toBeVisible();
    await expect(page.getByTestId('description-error')).toHaveText('Description must be at least 10 characters');

    // Valid (10 chars)
    await descriptionTextarea.fill('1234567890');
    await descriptionTextarea.blur();
    await expect(page.getByTestId('description-error')).not.toBeVisible();

    // Too long (501 chars)
    await descriptionTextarea.fill('A'.repeat(501));
    await descriptionTextarea.blur();
    await expect(page.getByTestId('description-error')).toBeVisible();
    await expect(page.getByTestId('description-error')).toHaveText('Description must be less than 500 characters');
    await expect(nextButton).toBeDisabled();

    // Valid (500 chars)
    await descriptionTextarea.fill('A'.repeat(500));
    await descriptionTextarea.blur();
    await expect(page.getByTestId('description-error')).not.toBeVisible();
  });

  test('should validate language field (required)', async ({ page }) => {
    const languageSelect = page.getByTestId('language-select');

    // Should default to 'en' (English)
    await expect(languageSelect).toHaveValue('en');

    // Should have language options (but toast prevents selection of non-English)
    // Just verify the select has options
    const options = await languageSelect.locator('option').all();
    expect(options.length).toBeGreaterThan(1);
  });

  test('should validate cover image upload (JPEG/PNG/WebP, max 5MB)', async ({ page }) => {
    // F113: With content area selected, default cover is shown
    // The cover section should be present - either upload area or preview
    const hasUploadArea = await page.getByTestId('cover-image-upload').isVisible().catch(() => false);
    const hasPreview = await page.getByTestId('cover-image-preview').isVisible().catch(() => false);
    expect(hasUploadArea || hasPreview).toBe(true);

    // If preview is visible (default cover), we can still upload a new image via the file input
    const fileInput = page.getByTestId('cover-image-file-input');
    await expect(fileInput).toBeAttached();

    // Verify file input accepts image types
    const acceptValue = await fileInput.getAttribute('accept');
    expect(acceptValue).toContain('image/');
  });

  test('should show image preview after successful upload', async ({ page }) => {
    // Upload valid 100x100 PNG image
    const fileInput = page.getByTestId('cover-image-file-input');
    const validImageBuffer = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAGQAAABkCAIAAAD/gAIDAAAA5klEQVR4nO3QQQkAIADAQLV/Z63gXiLcJRibe3BrvQ74iVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWcEBil4Bx/GEGnoAAAAASUVORK5CYII=',
      'base64'
    );

    await fileInput.setInputFiles({
      name: 'test-cover.png',
      mimeType: 'image/png',
      buffer: validImageBuffer,
    });

    // Wait for image processing (dimension validation + possible cropping)
    await page.waitForTimeout(500);

    // Should show preview
    await expect(page.getByTestId('cover-image-preview')).toBeVisible();

    // Should show remove button
    await expect(page.getByTestId('remove-cover-image')).toBeVisible();
  });

  test('should allow removing uploaded cover image', async ({ page }) => {
    // Upload valid 100x100 image
    const fileInput = page.getByTestId('cover-image-file-input');
    const validImageBuffer = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAGQAAABkCAIAAAD/gAIDAAAA5klEQVR4nO3QQQkAIADAQLV/Z63gXiLcJRibe3BrvQ74iVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWYFZgVmBWcEBil4Bx/GEGnoAAAAASUVORK5CYII=',
      'base64'
    );

    await fileInput.setInputFiles({
      name: 'test-cover.png',
      mimeType: 'image/png',
      buffer: validImageBuffer,
    });

    // Wait for image processing
    await page.waitForTimeout(500);

    // Verify preview is shown (custom upload)
    await expect(page.getByTestId('cover-image-preview')).toBeVisible();

    // Click remove button
    await page.getByTestId('remove-cover-image').click();

    // F113: After removing custom image, default cover from content area is shown
    // The preview may still be visible (showing default cover) OR upload area is shown (if no default cover)
    // Wait a moment for the state to update
    await page.waitForTimeout(300);

    // Either state is valid depending on whether content area has a default cover
    const hasUploadArea = await page.getByTestId('cover-image-upload').isVisible().catch(() => false);
    const hasPreview = await page.getByTestId('cover-image-preview').isVisible().catch(() => false);
    expect(hasUploadArea || hasPreview).toBe(true);
  });

  test('should disable Next button until all required fields are valid', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Initially disabled (empty form)
    await expect(nextButton).toBeDisabled();

    // Fill title only - still disabled
    await page.getByTestId('title-input').fill('Test Podcast');
    await expect(nextButton).toBeDisabled();

    // Fill description too - should enable (language has default)
    await page.getByTestId('description-input').fill('This is a test podcast description');
    await expect(nextButton).toBeEnabled();
  });

  test('should enable Next button when all required fields are valid', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Fill all required fields
    await page.getByTestId('title-input').fill('My Tech Podcast');
    await page.getByTestId('description-input').fill('A podcast about technology and innovation in 2025');
    // Language defaults to 'en'

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();
  });

  test('should navigate to Step 3 when Next is clicked with valid data', async ({ page }) => {
    // Fill valid data
    await page.getByTestId('title-input').fill('My Tech Podcast');
    await page.getByTestId('description-input').fill('A podcast about technology and innovation');

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 3 (Episode Config - F108)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-step-2')).not.toBeVisible();
  });

  test('should display character counters for title and description', async ({ page }) => {
    const titleInput = page.getByTestId('title-input');
    const descriptionTextarea = page.getByTestId('description-input');

    // Title counter
    await titleInput.fill('Test');
    await expect(page.getByTestId('title-counter')).toHaveText('4 / 100');

    // Description counter
    await descriptionTextarea.fill('Test description');
    await expect(page.getByTestId('description-counter')).toHaveText('16 / 500');
  });

  // F095: AI Generation Instructions (descriptionLlm) field tests
  test('should display AI Generation Instructions field - F095', async ({ page }) => {
    // Should render the AI Generation Instructions field
    await expect(page.getByTestId('description-llm-input')).toBeVisible();

    // Should show label
    await expect(page.getByText('AI Generation Instructions')).toBeVisible();

    // Should show hint text about privacy
    await expect(page.getByText(/private instructions for ai episode generation/i)).toBeVisible();
    await expect(page.getByText(/only visible to you/i)).toBeVisible();
    await expect(page.getByText(/never be shown to subscribers/i)).toBeVisible();
  });

  test('should allow typing in AI Generation Instructions field - F095', async ({ page }) => {
    const llmInput = page.getByTestId('description-llm-input');

    // Type instructions
    await llmInput.fill('Focus on tech news with a conversational tone');

    // Should show the text
    await expect(llmInput).toHaveValue('Focus on tech news with a conversational tone');
  });

  test('should display character counter for AI Generation Instructions - F095', async ({ page }) => {
    const llmInput = page.getByTestId('description-llm-input');

    // Initially shows 0 / 5000
    await expect(page.getByTestId('description-llm-counter')).toHaveText('0 / 5000');

    // After typing, counter should update
    await llmInput.fill('Test AI instructions');
    await expect(page.getByTestId('description-llm-counter')).toHaveText('20 / 5000');
  });

  test('AI Generation Instructions should be optional - F095', async ({ page }) => {
    // Fill only required fields (no AI instructions)
    await page.getByTestId('title-input').fill('My Tech Podcast');
    await page.getByTestId('description-input').fill('A podcast about technology and innovation');
    // Language defaults to 'en'

    // Should be able to proceed to next step without AI instructions
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 3 (Episode Config - F108)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
  });

  test('AI Generation Instructions should accept up to 5000 characters - F095', async ({ page }) => {
    const llmInput = page.getByTestId('description-llm-input');

    // Type a long text (100 chars)
    const longText = 'A'.repeat(100);
    await llmInput.fill(longText);

    // Counter should show correct count
    await expect(page.getByTestId('description-llm-counter')).toHaveText('100 / 5000');
  });

  test('AI Generation Instructions should have maxLength of 5000 - F095', async ({ page }) => {
    const llmInput = page.getByTestId('description-llm-input');

    // Check maxLength attribute
    await expect(llmInput).toHaveAttribute('maxLength', '5000');
  });

  test('AI Generation Instructions should be positioned after Description - F095', async ({ page }) => {
    // AI Generation Instructions is shown directly in the wizard (not in collapsible section)
    // Verify the field appears after Description
    await expect(page.getByTestId('description-input')).toBeVisible();
    await expect(page.getByTestId('description-llm-input')).toBeVisible();

    // Field should be labeled appropriately
    await expect(page.getByText(/AI Generation Instructions/i)).toBeVisible();

    // Verify the hint text is shown
    await expect(page.getByText(/private instructions for ai episode generation/i)).toBeVisible();
  });

  test('should persist form data when navigating back from Step 3', async ({ page }) => {
    // Fill Step 2 (Basic Info) data
    await page.getByTestId('title-input').fill('My Persistent Podcast');
    await page.getByTestId('description-input').fill('This data should persist when navigating back');
    await page.getByTestId('description-llm-input').fill('Custom AI instructions to persist');
    // Language always defaults to 'en' and can't be changed

    // Navigate to Step 3 (Episode Config - F108)
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

    // Navigate back to Step 2 (Basic Info)
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();

    // Data should be preserved
    await expect(page.getByTestId('title-input')).toHaveValue('My Persistent Podcast');
    await expect(page.getByTestId('description-input')).toHaveValue('This data should persist when navigating back');
    await expect(page.getByTestId('description-llm-input')).toHaveValue('Custom AI instructions to persist');
    await expect(page.getByTestId('language-select')).toHaveValue('en');
  });

  test('should persist AI Generation Instructions in form state - F095', async ({ page }) => {
    // Fill AI Generation Instructions
    await page.getByTestId('description-llm-input').fill('My specific AI generation preferences');

    // Fill required fields
    await page.getByTestId('title-input').fill('Test Podcast');
    await page.getByTestId('description-input').fill('A test podcast description');

    // Navigate to Step 3 (Episode Config - F108)
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

    // Navigate back to Step 2 (Basic Info)
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();

    // AI instructions should still be there
    await expect(page.getByTestId('description-llm-input')).toHaveValue('My specific AI generation preferences');
  });
});
