/**
 * Authentication Journey Tests
 *
 * E2E tests for authentication flows using real backend.
 * Tests cover: login, registration, password reset, logout
 */

import { test, expect, createTestUser, factories } from '../../fixtures';
import { LoginPage, RegisterPage, DashboardPage, SignOutPage } from '../../pages';

test.describe('Authentication Journeys', () => {
  test.describe('Login Flow', () => {
    test('user can login with valid credentials', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create a verified user directly in database
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Wait for dashboard to fully load and verify
      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();
      expect(await dashboard.isDisplayed()).toBe(true);
    });

    test('login fails with invalid credentials', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create a user
      const { email } = await createTestUser(db);

      // Attempt login with wrong password
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      const errorMessage = await loginPage.loginExpectingError(email, 'WrongPassword123!');

      // Verify error message
      expect(errorMessage.toLowerCase()).toContain('invalid');
    });

    test('login fails with non-existent user', async ({ page, setupMocks }) => {
      await setupMocks();

      const loginPage = new LoginPage(page);
      await loginPage.goto();
      const errorMessage = await loginPage.loginExpectingError(
        'nonexistent@test.podforger.example.com',
        'Password123!'
      );

      expect(errorMessage.toLowerCase()).toContain('invalid');
    });

    test('user is redirected to login when accessing protected route', async ({ page, setupMocks }) => {
      await setupMocks();

      // Try to access dashboard without login
      await page.goto('/dashboard');

      // Should be redirected to login
      await expect(page).toHaveURL(/auth\/signin/);
    });
  });

  test.describe('Logout Flow', () => {
    test('user can logout successfully', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create and login user
      const { email, password } = await createTestUser(db);
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Wait for dashboard to fully load and verify
      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();
      expect(await dashboard.isDisplayed()).toBe(true);

      // Logout
      const signOutPage = new SignOutPage(page);
      await signOutPage.goto();
      await signOutPage.confirmSignOut();

      // Verify redirected to login
      await expect(page).toHaveURL(/auth\/signin|\/$/);
    });

    test('user cannot access protected routes after logout', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create, login, and logout user
      const { email, password } = await createTestUser(db);
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      const signOutPage = new SignOutPage(page);
      await signOutPage.goto();
      await signOutPage.confirmSignOut();

      // Try to access dashboard
      await page.goto('/dashboard');

      // Should be redirected to login
      await expect(page).toHaveURL(/auth\/signin/);
    });
  });

  test.describe('Session Persistence', () => {
    test('user remains logged in after page refresh', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create and login user
      const { email, password } = await createTestUser(db);
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Wait for dashboard to fully load and verify
      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();
      expect(await dashboard.isDisplayed()).toBe(true);

      // Refresh page
      await page.reload();

      // Wait for dashboard to load again and verify
      await dashboard.waitForDashboardLoad();
      expect(await dashboard.isDisplayed()).toBe(true);
    });

    test('user remains logged in when navigating between pages', async ({ page, db, setupMocks }) => {
      await setupMocks();

      // Create and login user
      const { email, password } = await createTestUser(db);
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Wait for initial dashboard load
      const dashboard = new DashboardPage(page);
      await dashboard.waitForDashboardLoad();

      // Navigate to different pages
      await page.goto('/dashboard/library');
      await expect(page).toHaveURL(/library/);

      await page.goto('/dashboard/settings');
      await expect(page).toHaveURL(/settings/);

      // Return to dashboard and verify
      await page.goto('/dashboard');
      await dashboard.waitForDashboardLoad();
      expect(await dashboard.isDisplayed()).toBe(true);
    });
  });

  test.describe('Input Validation', () => {
    test('login form validates email format', async ({ page, setupMocks }) => {
      await setupMocks();

      const loginPage = new LoginPage(page);
      await loginPage.goto();

      // Try invalid email
      await loginPage.fillCredentials('notanemail', 'Password123!');
      await loginPage.submit();

      // Should show validation error or not submit
      // The form should either show an error or stay on the login page
      await expect(page).toHaveURL(/auth\/signin/);
    });

    test('login form requires password', async ({ page, setupMocks }) => {
      await setupMocks();

      const loginPage = new LoginPage(page);
      await loginPage.goto();

      // Fill only email
      await loginPage.emailInput.fill('test@example.com');
      await loginPage.submit();

      // Should stay on login page
      await expect(page).toHaveURL(/auth\/signin/);
    });
  });
});
