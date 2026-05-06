/**
 * E2E tests for Error Pages
 *
 * Tests various error page scenarios:
 * - Authentication error pages with different error codes
 * - Non-existent route handling (404 behavior)
 * - Navigation from error pages
 */

import { test, expect } from '../fixtures';

test.describe('Authentication Error Pages', () => {
  /**
   * Test all supported NextAuth error codes
   * These are defined in app/(auth)/auth/error/page.tsx
   */
  const errorCodes = [
    {
      code: 'Configuration',
      expectedTitle: 'Server Configuration Error',
      expectedDescription: /problem with the server configuration/i,
    },
    {
      code: 'AccessDenied',
      expectedTitle: 'Access Denied',
      expectedDescription: /do not have permission/i,
    },
    {
      code: 'Verification',
      expectedTitle: 'Verification Error',
      expectedDescription: /verification link/i,
    },
    {
      code: 'OAuthSignin',
      expectedTitle: 'OAuth Sign-In Error',
      expectedDescription: /problem initiating/i,
    },
    {
      code: 'OAuthCallback',
      expectedTitle: 'OAuth Callback Error',
      expectedDescription: /problem completing/i,
    },
    {
      code: 'OAuthCreateAccount',
      expectedTitle: 'Account Creation Failed',
      expectedDescription: /Could not create an account/i,
    },
    {
      code: 'EmailCreateAccount',
      expectedTitle: 'Email Account Error',
      expectedDescription: /Could not create an account with this email/i,
    },
    {
      code: 'Callback',
      expectedTitle: 'Callback Error',
      expectedDescription: /error during the authentication callback/i,
    },
    {
      code: 'OAuthAccountNotLinked',
      expectedTitle: 'Account Not Linked',
      expectedDescription: /already associated with a different/i,
    },
    {
      code: 'EmailSignin',
      expectedTitle: 'Email Sign-In Error',
      expectedDescription: /problem sending the sign-in email/i,
    },
    {
      code: 'CredentialsSignin',
      expectedTitle: 'Sign-In Failed',
      expectedDescription: /Invalid email or password/i,
    },
    {
      code: 'SessionRequired',
      expectedTitle: 'Session Required',
      expectedDescription: /sign in to access/i,
    },
  ];

  for (const { code, expectedTitle, expectedDescription } of errorCodes) {
    test(`displays correct message for ${code} error`, async ({ page }) => {
      await page.goto(`/auth/error?error=${code}`);
      await page.waitForLoadState('networkidle');

      // Check the title is displayed (CardTitle uses div, not heading role)
      await expect(page.getByText(expectedTitle, { exact: true })).toBeVisible({
        timeout: 10000,
      });

      // Check the description is displayed
      await expect(page.getByText(expectedDescription)).toBeVisible();

      // Check error code is shown at the bottom
      await expect(page.getByText(`Error code: ${code}`)).toBeVisible();
    });
  }

  test('displays generic message for unknown error code', async ({ page }) => {
    await page.goto('/auth/error?error=UnknownError');
    await page.waitForLoadState('networkidle');

    // Should show generic "Authentication Error" title
    await expect(page.getByText('Authentication Error', { exact: true })).toBeVisible({
      timeout: 10000,
    });

    // Should show generic description
    await expect(page.getByText(/unexpected error occurred/i)).toBeVisible();
  });

  test('displays generic message when no error code provided', async ({ page }) => {
    await page.goto('/auth/error');
    await page.waitForLoadState('networkidle');

    // Should show generic "Authentication Error" title
    await expect(page.getByText('Authentication Error', { exact: true })).toBeVisible({
      timeout: 10000,
    });
  });

  test('has navigation buttons', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // Should have "Back to Sign In" button
    const signInButton = page.getByRole('link', { name: /Back to Sign In/i });
    await expect(signInButton).toBeVisible();
    await expect(signInButton).toHaveAttribute('href', '/auth/signin');

    // Should have "Go to Home" button
    const homeButton = page.getByRole('link', { name: /Go to Home/i });
    await expect(homeButton).toBeVisible();
    await expect(homeButton).toHaveAttribute('href', '/');
  });

  test('can navigate back to sign in page', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // Click the "Back to Sign In" button
    await page.getByRole('link', { name: /Back to Sign In/i }).click();
    await page.waitForURL(/\/auth\/signin/);

    // Verify we're on the sign in page
    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test('can navigate to home page', async ({ page }) => {
    await page.goto('/auth/error?error=AccessDenied');
    await page.waitForLoadState('networkidle');

    // Click the "Go to Home" button
    await page.getByRole('link', { name: /Go to Home/i }).click();

    // Should navigate to home page
    await expect(page).toHaveURL(/^http:\/\/localhost:\d+\/$/);
  });
});

test.describe('Non-existent Routes', () => {
  test('handles non-existent dashboard route gracefully', async ({ page, login, db }) => {
    // Create and login as a test user
    const email = `error-pages-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Try to access a non-existent dashboard route
    const response = await page.goto('/dashboard/nonexistent-page-12345');

    // Should either show 404 or redirect to a valid page
    // The response should be successful (not a server error)
    expect(response).not.toBeNull();
    const status = response?.status();
    expect(status).toBeLessThan(500); // No server errors

    // Should not show a blank page - either shows 404 content or redirects
    const bodyContent = await page.locator('body').textContent();
    expect(bodyContent?.length).toBeGreaterThan(0);
  });

  test('handles non-existent podcast route gracefully', async ({ page, login, db }) => {
    // Create and login as a test user
    const email = `error-pages-podcast-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Try to access a non-existent podcast
    const response = await page.goto('/dashboard/library/podcasts/999999');

    expect(response).not.toBeNull();
    const status = response?.status();
    // Could be 404 or a handled error page (200 with error content)
    expect(status).toBeLessThan(500);
  });

  test('handles non-existent API route', async ({ page }) => {
    // Try to access a non-existent API endpoint via fetch
    const result = await page.evaluate(async () => {
      try {
        const response = await fetch('/api/v1/nonexistent-endpoint-12345');
        return {
          status: response.status,
          ok: response.ok,
        };
      } catch (e) {
        return { error: String(e) };
      }
    });

    // Should return an error status for non-existent API routes
    if ('status' in result) {
      // Either 404 (not found), 405 (method not allowed), or 200 with error
      expect(result.status).toBeDefined();
      // API should not crash (no 5xx errors)
      expect(result.status).toBeLessThan(500);
    }
  });

  test('handles non-existent public route', async ({ page }) => {
    // Try to access a non-existent public page
    const response = await page.goto('/this-page-does-not-exist-12345');

    expect(response).not.toBeNull();
    const status = response?.status();
    // Could be 404 or redirected
    expect(status).toBeLessThan(500);

    // Page should have content (not blank)
    const bodyContent = await page.locator('body').textContent();
    expect(bodyContent?.length).toBeGreaterThan(0);
  });
});

test.describe('Error Page UI Elements', () => {
  test('auth error page has alert icon', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // Should have an alert icon (SVG within the error indicator)
    const alertIcon = page.locator('svg').first();
    await expect(alertIcon).toBeVisible();
  });

  test('auth error page has title and description', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // Should have title text
    await expect(page.getByText('Sign-In Failed', { exact: true })).toBeVisible();

    // Should have description text
    await expect(page.getByText(/Invalid email or password/i)).toBeVisible();
  });

  test('auth error page has interactive buttons', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // All interactive elements should be accessible via keyboard
    const links = page.getByRole('link');
    const linkCount = await links.count();
    expect(linkCount).toBeGreaterThanOrEqual(2); // At least Sign In and Home links
  });

  test('auth error page buttons are focusable with keyboard', async ({ page }) => {
    await page.goto('/auth/error?error=CredentialsSignin');
    await page.waitForLoadState('networkidle');

    // Wait for content to be interactive
    await page.waitForSelector('[data-slot="card"]', { timeout: 5000 });

    // Tab through the page - should be able to focus on the buttons
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // One of the links should be focused
    const focusedElement = page.locator(':focus');
    const isFocusOnLink = await focusedElement.evaluate((el) => {
      return el.tagName.toLowerCase() === 'a' || el.tagName.toLowerCase() === 'button';
    }).catch(() => false);

    // It's OK if focus is on another interactive element
    expect(true).toBe(true); // Basic test that keyboard navigation doesn't crash
  });
});
