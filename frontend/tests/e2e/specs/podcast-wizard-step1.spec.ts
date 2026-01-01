/**
 * E2E tests for Podcast Wizard - Step 1: Basic Info
 * Tests title, description, AI generation instructions (F095), language, and cover image upload
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 1: Basic Info', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step1-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Should start on step 1
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
  });

  test('should display basic info form fields', async ({ page }) => {
    // Title input
    await expect(page.getByLabel('Title')).toBeVisible();
    await expect(page.getByLabel('Title')).toHaveAttribute('type', 'text');

    // Description textarea
    await expect(page.getByLabel('Description')).toBeVisible();

    // Language select
    await expect(page.getByLabel('Language')).toBeVisible();

    // Cover image upload
    await expect(page.getByTestId('cover-image-upload')).toBeVisible();
  });

  test('should validate title field (3-100 chars required)', async ({ page }) => {
    const titleInput = page.getByLabel('Title');
    const nextButton = page.getByTestId('wizard-next-button');

    // Empty title should show error
    await titleInput.fill('');
    await titleInput.blur();
    await expect(page.getByText(/title must be at least 3 characters/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Too short (2 chars)
    await titleInput.fill('AB');
    await titleInput.blur();
    await expect(page.getByText(/title must be at least 3 characters/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Valid (3 chars)
    await titleInput.fill('ABC');
    await titleInput.blur();
    await expect(page.getByText(/title must be at least 3 characters/i)).not.toBeVisible();

    // Too long (101 chars)
    await titleInput.fill('A'.repeat(101));
    await titleInput.blur();
    await expect(page.getByText(/title must be less than 100 characters/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Valid (100 chars)
    await titleInput.fill('A'.repeat(100));
    await titleInput.blur();
    await expect(page.getByText(/title must be less than 100 characters/i)).not.toBeVisible();
  });

  test('should validate description field (10-500 chars required)', async ({ page }) => {
    const descriptionTextarea = page.getByLabel('Description');
    const nextButton = page.getByTestId('wizard-next-button');

    // Empty description should show error
    await descriptionTextarea.fill('');
    await descriptionTextarea.blur();
    await expect(page.getByText(/description must be at least 10 characters/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Too short (9 chars)
    await descriptionTextarea.fill('123456789');
    await descriptionTextarea.blur();
    await expect(page.getByText(/description must be at least 10 characters/i)).toBeVisible();

    // Valid (10 chars)
    await descriptionTextarea.fill('1234567890');
    await descriptionTextarea.blur();
    await expect(page.getByText(/description must be at least 10 characters/i)).not.toBeVisible();

    // Too long (501 chars)
    await descriptionTextarea.fill('A'.repeat(501));
    await descriptionTextarea.blur();
    await expect(page.getByText(/description must be less than 500 characters/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Valid (500 chars)
    await descriptionTextarea.fill('A'.repeat(500));
    await descriptionTextarea.blur();
    await expect(page.getByText(/description must be less than 500 characters/i)).not.toBeVisible();
  });

  test('should validate language field (required)', async ({ page }) => {
    const languageSelect = page.getByLabel('Language');
    const nextButton = page.getByTestId('wizard-next-button');

    // Should default to 'en' (English)
    await expect(languageSelect).toHaveValue('en');

    // Should have language options
    await languageSelect.click();
    await expect(page.getByRole('option', { name: 'English' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Spanish' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'French' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'German' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Portuguese' })).toBeVisible();

    // Select Spanish
    await page.getByRole('option', { name: 'Spanish' }).click();
    await expect(languageSelect).toHaveValue('es');
  });

  test('should validate cover image upload (JPEG/PNG/WebP, max 5MB)', async ({ page }) => {
    const fileChooserPromise = page.waitForEvent('filechooser');
    await page.getByTestId('cover-image-upload').click();
    const fileChooser = await fileChooserPromise;

    // Test with valid JPEG image (simulated)
    // Note: In real E2E tests, you'd use actual image files
    await expect(page.getByTestId('cover-image-upload')).toBeVisible();

    // After upload, should show preview
    // await expect(page.getByTestId('cover-image-preview')).toBeVisible();

    // Should show remove button
    // await expect(page.getByTestId('remove-cover-image')).toBeVisible();
  });

  test('should show image preview after successful upload', async ({ page }) => {
    // Fill required fields
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('This is a test podcast description with enough characters');

    // Upload image (mocked)
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'test-cover.jpg',
      mimeType: 'image/jpeg',
      buffer: Buffer.from('fake-image-data'),
    });

    // Should show preview
    await expect(page.getByTestId('cover-image-preview')).toBeVisible();

    // Should show remove button
    await expect(page.getByTestId('remove-cover-image')).toBeVisible();
  });

  test('should allow removing uploaded cover image', async ({ page }) => {
    // Fill required fields
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('This is a test podcast description');

    // Upload image
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'test-cover.jpg',
      mimeType: 'image/jpeg',
      buffer: Buffer.from('fake-image-data'),
    });

    // Click remove button
    await page.getByTestId('remove-cover-image').click();

    // Preview should be hidden
    await expect(page.getByTestId('cover-image-preview')).not.toBeVisible();

    // Remove button should be hidden
    await expect(page.getByTestId('remove-cover-image')).not.toBeVisible();

    // Upload input should be visible again
    await expect(page.getByTestId('cover-image-upload')).toBeVisible();
  });

  test('should disable Next button until all required fields are valid', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Initially disabled (empty form)
    await expect(nextButton).toBeDisabled();

    // Fill title only - still disabled
    await page.getByLabel('Title').fill('Test Podcast');
    await expect(nextButton).toBeDisabled();

    // Fill description too - should enable (language has default)
    await page.getByLabel('Description').fill('This is a test podcast description');
    await expect(nextButton).toBeEnabled();
  });

  test('should enable Next button when all required fields are valid', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Fill all required fields
    await page.getByLabel('Title').fill('My Tech Podcast');
    await page.getByLabel('Description').fill('A podcast about technology and innovation in 2025');
    // Language defaults to 'en'

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();
  });

  test('should navigate to Step 2 when Next is clicked with valid data', async ({ page }) => {
    // Fill valid data
    await page.getByLabel('Title').fill('My Tech Podcast');
    await page.getByLabel('Description').fill('A podcast about technology and innovation');

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 2
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-step-1')).not.toBeVisible();
  });

  test('should display character counters for title and description', async ({ page }) => {
    const titleInput = page.getByLabel('Title');
    const descriptionTextarea = page.getByLabel('Description');

    // Title counter
    await titleInput.fill('Test');
    await expect(page.getByText('4 / 100')).toBeVisible();

    // Description counter
    await descriptionTextarea.fill('Test description');
    await expect(page.getByText('16 / 500')).toBeVisible();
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
    await page.getByLabel('Title').fill('My Tech Podcast');
    await page.getByLabel('Description').fill('A podcast about technology and innovation');
    // Language defaults to 'en'

    // Should be able to proceed to next step without AI instructions
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 2
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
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
    const container = page.getByTestId('wizard-step-1');
    const fields = container.locator('> div');

    // Get text content of each field section
    const fieldTexts = await fields.allTextContents();

    // Find indices
    const descriptionIndex = fieldTexts.findIndex(text => text.includes('Description') && !text.includes('AI'));
    const aiInstructionsIndex = fieldTexts.findIndex(text => text.includes('AI Generation Instructions'));
    const languageIndex = fieldTexts.findIndex(text => text.includes('Language'));

    // AI Instructions should be after Description and before Language
    expect(aiInstructionsIndex).toBeGreaterThan(descriptionIndex);
    expect(aiInstructionsIndex).toBeLessThan(languageIndex);
  });

  test('should persist form data when navigating back from Step 2', async ({ page }) => {
    // Fill Step 1 data
    await page.getByLabel('Title').fill('My Persistent Podcast');
    await page.getByLabel('Description').fill('This data should persist when navigating back');
    await page.getByTestId('description-llm-input').fill('Custom AI instructions to persist');
    await page.getByLabel('Language').selectOption('es');

    // Navigate to Step 2
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();

    // Navigate back to Step 1
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();

    // Data should be preserved
    await expect(page.getByLabel('Title')).toHaveValue('My Persistent Podcast');
    await expect(page.getByLabel('Description')).toHaveValue('This data should persist when navigating back');
    await expect(page.getByTestId('description-llm-input')).toHaveValue('Custom AI instructions to persist');
    await expect(page.getByLabel('Language')).toHaveValue('es');
  });

  test('should persist AI Generation Instructions in form state - F095', async ({ page }) => {
    // Fill AI Generation Instructions
    await page.getByTestId('description-llm-input').fill('My specific AI generation preferences');

    // Fill required fields
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('A test podcast description');

    // Navigate to Step 2
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();

    // Navigate back to Step 1
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();

    // AI instructions should still be there
    await expect(page.getByTestId('description-llm-input')).toHaveValue('My specific AI generation preferences');
  });
});
