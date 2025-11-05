import { test as base } from '@playwright/test';
import type { Page } from '@playwright/test';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Mock user data
const mockUser = {
  id: 1,
  email: 'test@example.com',
  created_at: '2025-11-01T00:00:00Z',
  updated_at: '2025-11-01T00:00:00Z',
};

// In-memory storage for test isolation
interface TestState {
  registeredUsers: Map<string, { email: string; password: string }>;
  authenticatedUser: string | null;
}

async function setupMockRoutes(page: Page, state: TestState) {
  // Intercept POST /auth/register
  await page.route(`${API_BASE_URL}/auth/register`, async (route) => {
    const request = route.request();
    const body = request.postDataJSON() as { email: string; password: string };

    // Check if user already exists
    if (state.registeredUsers.has(body.email)) {
      return route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Email already registered' }),
      });
    }

    // Validate email format
    if (!body.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Invalid email format' }),
      });
    }

    // Validate password strength
    if (!body.password || body.password.length < 8) {
      return route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Password must be at least 8 characters long' }),
      });
    }

    // Register user
    state.registeredUsers.set(body.email, { email: body.email, password: body.password });
    state.authenticatedUser = body.email;

    return route.fulfill({
      status: 201,
      contentType: 'application/json',
      headers: {
        'Set-Cookie': 'access_token=mock_jwt_token; Path=/; HttpOnly; SameSite=Lax',
      },
      body: JSON.stringify({
        user: { ...mockUser, email: body.email },
        message: 'Registration successful',
      }),
    });
  });

  // Intercept POST /auth/login
  await page.route(`${API_BASE_URL}/auth/login`, async (route) => {
    const request = route.request();
    const body = request.postDataJSON() as { email: string; password: string };

    // Check if user exists and password matches
    const user = state.registeredUsers.get(body.email);
    if (!user || user.password !== body.password) {
      return route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Invalid email or password' }),
      });
    }

    // Authenticate user
    state.authenticatedUser = body.email;

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: {
        'Set-Cookie': 'access_token=mock_jwt_token; Path=/; HttpOnly; SameSite=Lax',
      },
      body: JSON.stringify({
        user: { ...mockUser, email: body.email },
        message: 'Login successful',
      }),
    });
  });

  // Intercept POST /auth/logout
  await page.route(`${API_BASE_URL}/auth/logout`, async (route) => {
    state.authenticatedUser = null;

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      headers: {
        'Set-Cookie': 'access_token=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0',
      },
      body: JSON.stringify({ message: 'Logout successful' }),
    });
  });

  // Intercept GET /auth/me
  await page.route(`${API_BASE_URL}/auth/me`, async (route) => {
    if (!state.authenticatedUser) {
      return route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Not authenticated' }),
      });
    }

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ ...mockUser, email: state.authenticatedUser }),
    });
  });

  // Intercept POST /auth/reset-password
  await page.route(`${API_BASE_URL}/auth/reset-password`, async (route) => {
    const request = route.request();
    const body = request.postDataJSON() as { email: string };

    // Validate email format
    if (!body.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Invalid email format' }),
      });
    }

    // Always return success (don't reveal if email exists)
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ message: 'Password reset email sent if account exists' }),
    });
  });

  // Intercept GET /health
  await page.route(`${API_BASE_URL}/health`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ status: 'ok', timestamp: new Date().toISOString() }),
    });
  });
}

// Extend base test with automatic API mocking
export const test = base.extend<{ mockApi: void }>({
  mockApi: [
    async ({ page }, use) => {
      // Initialize test state
      const state: TestState = {
        registeredUsers: new Map(),
        authenticatedUser: null,
      };

      // Add default registered users for testing login
      state.registeredUsers.set('existing@example.com', {
        email: 'existing@example.com',
        password: 'Password123!',
      });

      // Add test user for dashboard tests
      state.registeredUsers.set('test@example.com', {
        email: 'test@example.com',
        password: 'password123',
      });

      // Add new user for empty states tests
      state.registeredUsers.set('newuser@example.com', {
        email: 'newuser@example.com',
        password: 'password123',
      });

      // Setup mock routes
      await setupMockRoutes(page, state);

      // Use the fixture
      await use();
    },
    { auto: true }, // Automatically applied to all tests
  ],
});

export { expect } from '@playwright/test';
