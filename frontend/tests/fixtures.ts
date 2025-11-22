import { test as base } from '@playwright/test';
import type { Page } from '@playwright/test';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
const AUTH_BASE_URL = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';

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
  await page.route(`${AUTH_BASE_URL}/auth/register`, async (route) => {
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

  // Intercept POST /auth/jwt/login
  await page.route(`${AUTH_BASE_URL}/auth/jwt/login`, async (route) => {
    const request = route.request();
    const postData = request.postData();

    // Parse form data (URLSearchParams format)
    const params = new URLSearchParams(postData || '');
    const email = params.get('username') || '';
    const password = params.get('password') || '';

    // Check if user exists and password matches
    const user = state.registeredUsers.get(email);
    if (!user || user.password !== password) {
      return route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Invalid email or password' }),
      });
    }

    // Authenticate user
    state.authenticatedUser = email;

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        access_token: 'mock_jwt_token',
        token_type: 'bearer',
      }),
    });
  });

  // Intercept POST /auth/jwt/logout
  await page.route(`${AUTH_BASE_URL}/auth/jwt/logout`, async (route) => {
    state.authenticatedUser = null;

    return route.fulfill({
      status: 204,
      contentType: 'application/json',
    });
  });

  // Intercept GET /users/me (API_BASE_URL is /api/v1)
  await page.route(`${API_BASE_URL}/users/me`, async (route) => {
    if (route.request().method() === 'GET') {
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
    }

    // Continue to PATCH handler
    await route.fallback();
  });

  // Intercept PATCH /users/me (update user profile)
  await page.route(`${API_BASE_URL}/users/me`, async (route) => {
    if (route.request().method() === 'PATCH') {
      if (!state.authenticatedUser) {
        return route.fulfill({
          status: 401,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Not authenticated' }),
        });
      }

      const request = route.request();
      const body = request.postDataJSON() as { email?: string; full_name?: string; password?: string };

      // Validate email if provided
      if (body.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
        return route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Invalid email format' }),
        });
      }

      // Validate password if provided
      if (body.password && body.password.length < 12) {
        return route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Password must be at least 12 characters long' }),
        });
      }

      // Update user data
      const oldEmail = state.authenticatedUser;
      const newEmail = body.email || oldEmail;

      // If email changed, update the registeredUsers map
      if (body.email && body.email !== oldEmail) {
        const userData = state.registeredUsers.get(oldEmail);
        if (userData) {
          state.registeredUsers.delete(oldEmail);
          state.registeredUsers.set(newEmail, {
            email: newEmail,
            password: body.password || userData.password,
          });
          state.authenticatedUser = newEmail;
        }
      } else if (body.password) {
        // Update password only
        const userData = state.registeredUsers.get(oldEmail);
        if (userData) {
          state.registeredUsers.set(oldEmail, {
            email: oldEmail,
            password: body.password,
          });
        }
      }

      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ...mockUser,
          email: newEmail,
          full_name: body.full_name || null,
        }),
      });
    }

    // If not PATCH, continue to the GET /users/me handler
    await route.fallback();
  });

  // Intercept POST /auth/reset-password
  await page.route(`${AUTH_BASE_URL}/auth/reset-password`, async (route) => {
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

  // Mock podcasts data
  const mockPodcasts = [
    {
      podcast_id: 1,
      title: 'Tech News Daily',
      description: 'Daily technology news and updates',
      language: 'en',
      status: 'active',
      cover_image_url: null,
      total_episodes: 5,
      episode_frequency: 'daily',
      publication_schedule: { day_of_week: 1, time_of_day: '09:00' },
      created_at: '2025-11-01T00:00:00Z',
      updated_at: '2025-11-01T00:00:00Z',
    },
    {
      podcast_id: 2,
      title: 'Science Weekly',
      description: 'Weekly science discoveries',
      language: 'en',
      status: 'active',
      cover_image_url: null,
      total_episodes: 12,
      episode_frequency: 'weekly',
      publication_schedule: { day_of_week: 5, time_of_day: '14:00' },
      created_at: '2025-11-05T00:00:00Z',
      updated_at: '2025-11-05T00:00:00Z',
    },
  ];

  // Mock episodes data
  const mockEpisodes = [
    {
      episode_id: 1,
      podcast_id: 1,
      episode_number: 1,
      title: 'AI Breakthroughs in 2025',
      status: 'completed',
      publish_date: '2025-11-01T00:00:00Z',
      duration_seconds: 1200,
      audio_url: 'https://example.com/audio/episode1.mp3',
      thumbnail_url: null,
      created_at: '2025-11-01T00:00:00Z',
      updated_at: '2025-11-01T01:00:00Z',
    },
    {
      episode_id: 2,
      podcast_id: 1,
      episode_number: 2,
      title: 'Climate Change Update',
      status: 'generating_content',
      publish_date: null,
      duration_seconds: null,
      audio_url: null,
      thumbnail_url: null,
      created_at: '2025-11-05T00:00:00Z',
      updated_at: '2025-11-05T00:05:00Z',
    },
  ];

  // Intercept GET /api/v1/podcasts
  await page.route(`${API_BASE_URL}/podcasts*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPodcasts),
      });
    }
    await route.fallback();
  });

  // Intercept GET /api/v1/f004/podcasts
  await page.route(`${API_BASE_URL}/f004/podcasts*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPodcasts),
      });
    }
    await route.fallback();
  });

  // Intercept GET /api/v1/episodes
  await page.route(`${API_BASE_URL}/episodes*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockEpisodes),
      });
    }
    await route.fallback();
  });

  // Intercept GET /api/v1/public/episodes (public library)
  await page.route(`${API_BASE_URL}/public/episodes*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          episodes: mockEpisodes.map(ep => ({
            ...ep,
            podcast_title: 'Tech News Daily',
            content_areas: ['Technology'],
          })),
          total: mockEpisodes.length,
          page: 1,
          page_size: 20,
        }),
      });
    }
    await route.fallback();
  });

  // Mock dashboard data
  await page.route(`${API_BASE_URL}/users/dashboard`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        user: {
          user_id: 1,
          name: 'Test User',
          email: state.authenticatedUser || 'test@example.com',
        },
        usage: {
          hours_used: 2.5,
          hours_limit: 10,
          percentage: 25,
        },
        next_scheduled_episode: {
          episode_id: 3,
          title: 'Upcoming Episode',
          podcast_title: 'Tech News Daily',
          scheduled_at: new Date(Date.now() + 86400000).toISOString(), // Tomorrow
        },
        recent_episodes: mockEpisodes.slice(0, 5),
        podcast_count: mockPodcasts.length,
        total_episodes: mockEpisodes.length,
      }),
    });
  });

  // Mock user preferences
  await page.route(`${API_BASE_URL}/user-preferences*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          theme: 'system',
          email_on_episode_complete: true,
          email_on_episode_error: true,
          email_on_podcast_invite: true,
          email_weekly_digest: false,
          email_marketing: false,
        }),
      });
    }
    if (route.request().method() === 'PATCH') {
      const body = route.request().postDataJSON();
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(body),
      });
    }
    await route.fallback();
  });

  // Mock user profile
  await page.route(`${API_BASE_URL}/user-profile*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          email: state.authenticatedUser || 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
          timezone: 'UTC',
          country: 'US',
          preferred_language: 'en',
        }),
      });
    }
    await route.fallback();
  });

  // Mock avatar info
  await page.route(`${API_BASE_URL}/avatar*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        has_avatar: false,
        avatar_url: null,
      }),
    });
  });

  // Mock casters
  await page.route(`${API_BASE_URL}/casters*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        { caster_id: 1, name: 'Alex', voice_id: 'voice1', is_host: true },
        { caster_id: 2, name: 'Jordan', voice_id: 'voice2', is_host: false },
      ]),
    });
  });

  // Mock content areas
  await page.route(`${API_BASE_URL}/content-areas*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        { id: 1, name: 'Technology', slug: 'technology' },
        { id: 2, name: 'Science', slug: 'science' },
        { id: 3, name: 'Business', slug: 'business' },
        { id: 4, name: 'Health', slug: 'health' },
        { id: 5, name: 'Entertainment', slug: 'entertainment' },
      ]),
    });
  });

  // Mock subscription/billing info
  await page.route(`${API_BASE_URL}/billing*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        plan: 'free',
        status: 'active',
        usage: { hours_used: 2.5, hours_limit: 10 },
      }),
    });
  });

  // Mock tier info
  await page.route(`${API_BASE_URL}/tier*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        tier: 'free',
        features: ['basic_generation', 'standard_voices'],
        limits: { podcasts: 5, episodes_per_month: 10 },
      }),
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
