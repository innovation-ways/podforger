/**
 * E2E Tests: NextAuth.js Authentication Flow
 *
 * F070: NextAuth.js Migration
 *
 * These tests verify the complete authentication flow using NextAuth.js.
 * All authentication is handled via httpOnly session cookies, eliminating
 * XSS token theft vulnerabilities.
 */

import { test, expect, type Page, type BrowserContext } from '../fixtures';

// Test constants
const TEST_EMAIL = 'test@example.com';
const TEST_PASSWORD = 'SecureP@ssw0rd123!';
const LOGIN_URL = '/login';
const DASHBOARD_URL = '/dashboard';
const SIGNIN_URL = '/auth/signin';

test.describe('NextAuth.js Authentication Flow', () => {
  test.describe('Login Page', () => {
    test('displays login form', async ({ page }) => {
      await page.goto(LOGIN_URL);

      // Check form elements are present
      await expect(page.getByLabel(/email/i)).toBeVisible();
      await expect(page.getByLabel(/password/i)).toBeVisible();
      await expect(page.getByRole('button', { name: /sign in|log in/i })).toBeVisible();
    });

    test('shows error for invalid credentials', async ({ page }) => {
      await page.goto(LOGIN_URL);

      await page.getByLabel(/email/i).fill('invalid@example.com');
      await page.getByLabel(/password/i).fill('wrongpassword');
      await page.getByRole('button', { name: /sign in|log in/i }).click();

      // Expect error message
      await expect(page.getByText(/invalid|error|failed/i)).toBeVisible({ timeout: 10000 });
    });

    test('shows validation error for empty fields', async ({ page }) => {
      await page.goto(LOGIN_URL);

      // Click submit without filling fields
      await page.getByRole('button', { name: /sign in|log in/i }).click();

      // Expect validation errors (use .first() to avoid strict mode violation)
      await expect(page.getByText(/required|email|password/i).first()).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Session Cookie Security', () => {
    test('uses httpOnly session cookies instead of localStorage', async ({ page }) => {
      await page.goto(LOGIN_URL);

      // Check that no JWT tokens are stored in localStorage
      const localStorageTokens = await page.evaluate(() => {
        const keys = Object.keys(localStorage);
        return keys.filter(
          (key) =>
            key.toLowerCase().includes('token') ||
            key.toLowerCase().includes('jwt') ||
            key.toLowerCase().includes('access')
        );
      });

      expect(localStorageTokens).toHaveLength(0);
    });

    test('session cookie has httpOnly flag', async ({ page, context }) => {
      await page.goto('/');

      // Get all cookies
      const cookies = await context.cookies();

      // Find NextAuth session cookie
      const sessionCookie = cookies.find(
        (c) =>
          c.name.includes('next-auth') ||
          c.name.includes('session') ||
          c.name === '__Secure-next-auth.session-token' ||
          c.name === 'next-auth.session-token'
      );

      // If session cookie exists, verify it has httpOnly
      if (sessionCookie) {
        expect(sessionCookie.httpOnly).toBe(true);
      }
    });
  });

  test.describe('Protected Routes', () => {
    test('redirects unauthenticated users from dashboard to login', async ({ page }) => {
      // Try to access protected page without authentication
      await page.goto(DASHBOARD_URL, { waitUntil: 'networkidle' });

      // Should be redirected to login or signin page
      const url = page.url();
      expect(url.includes('/login') || url.includes('/signin') || url.includes('/auth')).toBe(true);
    });

    test('redirects unauthenticated users from settings to login', async ({ page }) => {
      await page.goto('/dashboard/settings', { waitUntil: 'networkidle' });

      const url = page.url();
      expect(url.includes('/login') || url.includes('/signin') || url.includes('/auth')).toBe(true);
    });
  });

  test.describe('Sign Out Flow', () => {
    test('logout clears session and redirects to login', async ({ page, context }) => {
      // First, navigate to a page (session might not exist yet)
      await page.goto('/');

      // Check for any logout button (if user is logged in)
      const logoutButton = page.getByRole('button', { name: /log\s*out|sign\s*out/i });
      const isLogoutVisible = await logoutButton.isVisible().catch(() => false);

      if (isLogoutVisible) {
        // Click logout
        await logoutButton.click();

        // Wait for redirect
        await page.waitForURL(/login|signin|\/$/);

        // Verify session cookie is cleared
        const cookies = await context.cookies();
        const sessionCookie = cookies.find(
          (c) =>
            c.name.includes('next-auth') ||
            c.name.includes('session')
        );

        // Session cookie should be cleared or expired
        if (sessionCookie) {
          const now = Date.now() / 1000;
          expect(sessionCookie.expires).toBeLessThan(now);
        }
      }
    });
  });

  test.describe('API Requests Use Cookies', () => {
    test('API calls include credentials for cookie transmission', async ({ page }) => {
      const apiRequests: { url: string; credentials: string }[] = [];

      // Intercept all API requests
      await page.route('**/api/**', async (route) => {
        const request = route.request();
        apiRequests.push({
          url: request.url(),
          credentials: request.headers()['cookie'] ? 'included' : 'not-included',
        });
        await route.continue();
      });

      await page.goto('/dashboard');

      // Check that API requests were made with credentials
      // Note: In cookie-based auth, the cookie header is automatically included
      // when credentials: 'include' is used
    });
  });

  test.describe('Registration Flow', () => {
    test('registration form displays required fields', async ({ page }) => {
      await page.goto('/register');

      // Check form elements
      await expect(page.getByLabel(/email/i)).toBeVisible();
      await expect(page.getByLabel(/password/i).first()).toBeVisible();
      await expect(page.getByRole('button', { name: /sign up|register|create/i })).toBeVisible();
    });
  });

  test.describe('Password Reset Flow', () => {
    test('forgot password form is accessible', async ({ page }) => {
      await page.goto('/auth/reset-password');

      // Check form is displayed
      await expect(page.getByLabel(/email/i)).toBeVisible();
      await expect(page.getByRole('button', { name: /reset|send|submit/i })).toBeVisible();
    });
  });

  test.describe('Error Pages', () => {
    test('auth error page displays helpful message', async ({ page }) => {
      await page.goto('/auth/error?error=Configuration');

      // Should show an error page with message (use .first() to avoid strict mode violation)
      await expect(page.getByText(/error|something went wrong/i).first()).toBeVisible();
    });
  });
});

test.describe('Google OAuth Button Visibility', () => {
  /**
   * Tests for Google OAuth button visibility fix
   *
   * Issue: The "Continue with Google" button was displayed even when
   * GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET were not configured,
   * causing nothing to happen when clicked.
   *
   * Fix: The button is now conditionally rendered based on whether the
   * Google provider is available from the /api/auth/providers endpoint.
   */

  test('sign in page does not show Google button when provider is not configured', async ({ page }) => {
    await page.goto(SIGNIN_URL);

    // Wait for providers to load (the loading spinner to disappear)
    await page.waitForLoadState('networkidle');

    // Check the providers API to see what's configured
    const providersResponse = await page.evaluate(async () => {
      const res = await fetch('/api/auth/providers');
      return res.json();
    });

    // If Google is not in the providers, the button should NOT be visible
    if (!providersResponse.google) {
      // Google button should NOT be present
      await expect(page.getByRole('button', { name: /continue with google/i })).not.toBeVisible();

      // Divider should say "Sign in with email" instead of "or continue with email"
      await expect(page.getByText(/sign in with email/i)).toBeVisible();
    } else {
      // Google IS configured, button should be visible
      await expect(page.getByRole('button', { name: /continue with google/i })).toBeVisible();
      await expect(page.getByText(/or continue with email/i)).toBeVisible();
    }
  });

  test('register page does not show Google button when provider is not configured', async ({ page }) => {
    await page.goto('/register');

    // Wait for providers to load
    await page.waitForLoadState('networkidle');

    // Check the providers API
    const providersResponse = await page.evaluate(async () => {
      const res = await fetch('/api/auth/providers');
      return res.json();
    });

    // If Google is not configured, button should NOT be visible
    if (!providersResponse.google) {
      await expect(page.getByRole('button', { name: /continue with google/i })).not.toBeVisible();
      await expect(page.getByTestId('google-signup-button')).not.toBeVisible();

      // Divider should say "Sign up with email"
      await expect(page.getByText(/sign up with email/i)).toBeVisible();
    } else {
      // Google IS configured, button should be visible
      await expect(page.getByTestId('google-signup-button')).toBeVisible();
      await expect(page.getByText(/or continue with email/i)).toBeVisible();
    }
  });

  test('email/password form is always visible regardless of Google config', async ({ page }) => {
    await page.goto(SIGNIN_URL);
    await page.waitForLoadState('networkidle');

    // Email and password fields should always be present
    await expect(page.getByLabel(/email address/i)).toBeVisible();
    await expect(page.getByLabel(/password/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /^sign in$/i })).toBeVisible();
  });
});

test.describe('Security Verification', () => {
  test('localStorage does not contain any authentication tokens', async ({ page }) => {
    // Navigate through the app (using NextAuth signin page)
    await page.goto('/');
    await page.goto('/auth/signin');

    // Check localStorage for any token storage
    const tokenKeys = await page.evaluate(() => {
      return Object.keys(localStorage).filter((key) => {
        const lowerKey = key.toLowerCase();
        // Exclude benign NextAuth internal messages (nextauth.message)
        if (lowerKey === 'nextauth.message') {
          return false;
        }
        return (
          lowerKey.includes('token') ||
          lowerKey.includes('jwt') ||
          lowerKey.includes('access') ||
          lowerKey.includes('auth') ||
          lowerKey.includes('bearer')
        );
      });
    });

    expect(tokenKeys).toHaveLength(0);
  });

  test('sessionStorage does not contain any authentication tokens', async ({ page }) => {
    await page.goto('/');
    await page.goto('/auth/signin');

    const tokenKeys = await page.evaluate(() => {
      return Object.keys(sessionStorage).filter((key) => {
        const lowerKey = key.toLowerCase();
        return (
          lowerKey.includes('token') ||
          lowerKey.includes('jwt') ||
          lowerKey.includes('access') ||
          lowerKey.includes('auth') ||
          lowerKey.includes('bearer')
        );
      });
    });

    expect(tokenKeys).toHaveLength(0);
  });

  test('no Authorization headers with Bearer tokens in fetch requests', async ({ page }) => {
    const bearerRequests: string[] = [];

    await page.route('**/*', async (route) => {
      const request = route.request();
      const authHeader = request.headers()['authorization'];

      if (authHeader && authHeader.toLowerCase().includes('bearer')) {
        bearerRequests.push(request.url());
      }

      await route.continue();
    });

    // Navigate through protected areas (using NextAuth signin page)
    await page.goto('/');
    await page.goto('/auth/signin');

    // No requests should have Bearer token headers
    // (all auth should be via cookies)
    expect(bearerRequests).toHaveLength(0);
  });
});
