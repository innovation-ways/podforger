/**
 * E2E Tests for Additional Admin Resources
 *
 * Tests cover:
 * - Launch Processes page
 * - Audit Logs list and filters
 * - Security Events list and filters
 * - Scheduled Tasks list and CRUD
 */

import { test, expect } from '../fixtures';

test.describe('Admin Launch Processes', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-launch-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin#/launch-processes');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display Launch Processes page with action cards', async ({ page }) => {
    // Verify page header
    await expect(page.getByRole('heading', { name: /Launch Processes/i })).toBeVisible({
      timeout: 10000,
    });

    // Verify the three action cards are present
    await expect(page.getByText('Launch RSS Feed Retrieval')).toBeVisible({ timeout: 5000 });
    await expect(page.getByText('Launch RSS Classification')).toBeVisible({ timeout: 5000 });
    await expect(page.getByText('Launch Episode Generation')).toBeVisible({ timeout: 5000 });
  });

  test('should display RSS Feed Retrieval card with description', async ({ page }) => {
    const rssCard = page.locator('text=Launch RSS Feed Retrieval').locator('..');
    await expect(rssCard).toBeVisible({ timeout: 5000 });

    // Check description is present
    await expect(
      page.getByText(/Fetch the latest articles from RSS sources/i)
    ).toBeVisible();
  });

  test('should display Classification card with description', async ({ page }) => {
    await expect(page.getByText('Launch RSS Classification')).toBeVisible({ timeout: 5000 });
    await expect(
      page.getByText(/Classify unprocessed articles/i)
    ).toBeVisible();
  });

  test('should display Episode Generation card with description', async ({ page }) => {
    await expect(page.getByText('Launch Episode Generation')).toBeVisible({ timeout: 5000 });
    await expect(
      page.getByText(/Generate a new podcast episode/i)
    ).toBeVisible();
  });

  test('should open RSS Source selector dialog when clicking RSS card', async ({ page }) => {
    // Click on RSS Feed Retrieval card
    await page.getByText('Launch RSS Feed Retrieval').click();

    // Dialog should open - wait for dialog content
    await page.waitForTimeout(1000);

    // Check for dialog elements (dialog may show RSS sources or "Select Sources" title)
    const dialogVisible =
      (await page.locator('[role="dialog"]').isVisible().catch(() => false)) ||
      (await page.getByText(/Select RSS Sources/i).isVisible().catch(() => false)) ||
      (await page.getByText(/RSS Sources/i).isVisible().catch(() => false));

    expect(dialogVisible).toBe(true);
  });
});

test.describe('Admin Audit Logs', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-audit-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin#/audit-logs');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display Audit Logs page heading', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Audit Logs/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should display filter inputs', async ({ page }) => {
    // User ID filter should be visible (alwaysOn)
    const userIdFilter = page.locator('input[name="userId"]');
    await expect(userIdFilter).toBeVisible({ timeout: 5000 });

    // Email filter should be visible (alwaysOn)
    const emailFilter = page.locator('input[name="email"]');
    await expect(emailFilter).toBeVisible({ timeout: 5000 });
  });

  test('should display export button', async ({ page }) => {
    const exportButton = page.getByRole('button', { name: /Export/i });
    await expect(exportButton).toBeVisible({ timeout: 5000 });
  });

  test('should display table or empty state', async ({ page }) => {
    // Page should show either table or empty state
    const table = page.locator('table');
    const emptyState = page.getByText(/No Audit Logs found/i);

    await expect(table.or(emptyState)).toBeVisible({ timeout: 10000 });
  });

  test('should allow filtering by email', async ({ page }) => {
    const emailFilter = page.locator('input[name="email"]');
    await expect(emailFilter).toBeVisible({ timeout: 5000 });

    // Type a search term
    await emailFilter.fill('test@example.com');
    await page.waitForTimeout(1000);

    // Page should remain responsive
    await expect(page.getByRole('heading', { name: /Audit Logs/i })).toBeVisible();
  });
});

test.describe('Admin Security Events', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-security-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin#/security-incidents');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display Security Events page heading', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Security Events/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should display event type filter', async ({ page }) => {
    // Event Type filter should be visible (alwaysOn) - use combobox role for MUI select
    const eventTypeSelect = page.getByRole('combobox', { name: /Event Type/i });
    await expect(eventTypeSelect).toBeVisible({ timeout: 5000 });
  });

  test('should display severity filter', async ({ page }) => {
    // Severity filter should be visible (alwaysOn) - use combobox role for MUI select
    const severitySelect = page.getByRole('combobox', { name: /Severity/i });
    await expect(severitySelect).toBeVisible({ timeout: 5000 });
  });

  test('should display time range toggle buttons', async ({ page }) => {
    // Time range presets should be visible
    await expect(page.getByRole('button', { name: /All Time/i })).toBeVisible({ timeout: 5000 });
    await expect(page.getByRole('button', { name: /Last Hour/i })).toBeVisible({ timeout: 5000 });
    await expect(page.getByRole('button', { name: /Last Day/i })).toBeVisible({ timeout: 5000 });
    await expect(page.getByRole('button', { name: /Last Week/i })).toBeVisible({ timeout: 5000 });
  });

  test('should display export button', async ({ page }) => {
    const exportButton = page.getByRole('button', { name: /Export/i });
    await expect(exportButton).toBeVisible({ timeout: 5000 });
  });

  test('should display table or empty state', async ({ page }) => {
    // Page should show either table or empty state
    const table = page.locator('table');
    const emptyState = page.getByText(/No Security Events found/i);

    await expect(table.or(emptyState)).toBeVisible({ timeout: 10000 });
  });

  test('should allow changing time range filter', async ({ page }) => {
    // Click on "Last Day" button
    const lastDayButton = page.getByRole('button', { name: /Last Day/i });
    await lastDayButton.click();

    // Page should remain responsive
    await page.waitForTimeout(500);
    await expect(page.getByRole('heading', { name: /Security Events/i })).toBeVisible();
  });
});

test.describe('Admin Scheduled Tasks', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-scheduled-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin#/scheduled-tasks');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display Scheduled Tasks page heading', async ({ page }) => {
    await expect(page.getByRole('heading', { name: /Scheduled Tasks/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should display task type filter', async ({ page }) => {
    // Task type filter should be visible (alwaysOn)
    const taskTypeFilter = page.locator('input[name="taskType"]');
    await expect(taskTypeFilter).toBeVisible({ timeout: 5000 });
  });

  test('should display Create button', async ({ page }) => {
    const createButton = page.getByRole('link', { name: /Create/i });
    await expect(createButton).toBeVisible({ timeout: 5000 });
  });

  test('should display table or empty state', async ({ page }) => {
    // Page should show either table or empty state
    const table = page.locator('table');
    const emptyState = page.getByText(/No Scheduled Tasks found/i);

    await expect(table.or(emptyState)).toBeVisible({ timeout: 10000 });
  });

  test('should navigate to Create page', async ({ page }) => {
    const createButton = page.getByRole('link', { name: /Create/i });
    await createButton.click();

    // Verify navigation
    await page.waitForURL(/admin#\/scheduled-tasks\/create/, { timeout: 5000 });

    // Verify form is visible
    await expect(page.locator('form')).toBeVisible({ timeout: 5000 });
  });

  test('should display form fields on Create page', async ({ page }) => {
    await page.click('a[href="#/scheduled-tasks/create"]');
    await page.waitForURL(/admin#\/scheduled-tasks\/create/, { timeout: 5000 });

    // Task type input should be present
    const taskTypeInput = page.locator('input[name="taskType"]');
    await expect(taskTypeInput).toBeVisible({ timeout: 5000 });

    // Cron expression input should be present
    const cronInput = page.locator('input[name="cronExpression"]');
    await expect(cronInput).toBeVisible({ timeout: 5000 });
  });

  test('should navigate back to list from Create page', async ({ page }) => {
    // Go to create page
    await page.click('a[href="#/scheduled-tasks/create"]');
    await page.waitForURL(/admin#\/scheduled-tasks\/create/, { timeout: 5000 });

    // Click back/cancel or navigate via menu
    await page.click('a[href="#/scheduled-tasks"]');
    await page.waitForURL(/admin#\/scheduled-tasks(?!\/create)/, { timeout: 5000 });

    // Verify we're back on list
    await expect(page.getByRole('heading', { name: /Scheduled Tasks/i })).toBeVisible();
  });
});

test.describe('Admin Navigation - Additional Resources', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-nav-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display Launch Processes in navigation menu', async ({ page }) => {
    await expect(page.locator('a[href="#/launch-processes"]')).toBeVisible({ timeout: 10000 });
  });

  test('should display Audit Logs in navigation menu', async ({ page }) => {
    await expect(page.locator('a[href="#/audit-logs"]')).toBeVisible({ timeout: 10000 });
  });

  test('should display Security Events in navigation menu', async ({ page }) => {
    await expect(page.locator('a[href="#/security-incidents"]')).toBeVisible({ timeout: 10000 });
  });

  test('should display Scheduled Tasks in navigation menu', async ({ page }) => {
    await expect(page.locator('a[href="#/scheduled-tasks"]')).toBeVisible({ timeout: 10000 });
  });

  test('should navigate to Launch Processes from menu', async ({ page }) => {
    await page.click('a[href="#/launch-processes"]');
    await page.waitForURL(/admin#\/launch-processes/, { timeout: 10000 });

    await expect(page.getByRole('heading', { name: /Launch Processes/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should navigate to Audit Logs from menu', async ({ page }) => {
    await page.click('a[href="#/audit-logs"]');
    await page.waitForURL(/admin#\/audit-logs/, { timeout: 10000 });

    await expect(page.getByRole('heading', { name: /Audit Logs/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should navigate to Security Events from menu', async ({ page }) => {
    await page.click('a[href="#/security-incidents"]');
    await page.waitForURL(/admin#\/security-incidents/, { timeout: 10000 });

    await expect(page.getByRole('heading', { name: /Security Events/i })).toBeVisible({
      timeout: 10000,
    });
  });

  test('should navigate to Scheduled Tasks from menu', async ({ page }) => {
    await page.click('a[href="#/scheduled-tasks"]');
    await page.waitForURL(/admin#\/scheduled-tasks/, { timeout: 10000 });

    await expect(page.getByRole('heading', { name: /Scheduled Tasks/i })).toBeVisible({
      timeout: 10000,
    });
  });
});
