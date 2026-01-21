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

  // Mock user preferences (camelCase to match API response)
  await page.route(`${API_BASE_URL}/user-preferences*`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          theme: 'system',
          emailOnEpisodeComplete: true,
          emailOnEpisodeError: true,
          emailOnPodcastInvite: true,
          emailWeeklyDigest: false,
          emailMarketing: false,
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
    const url = route.request().url();

    // Mock packages endpoint (F084)
    if (url.includes('/billing/packages')) {
      // Handle checkout request
      if (url.match(/\/billing\/packages\/\d+\/checkout/)) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            checkout_url: 'https://checkout.stripe.com/test_session',
            session_id: 'cs_test_mock123',
          }),
        });
      }

      // Handle get packages
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          packages: [
            {
              package_id: 1,
              name: 'starter',
              display_name: '30 Minutes',
              description: 'Get started with podcast creation',
              minutes: 30,
              price_cents: 1500,
              price_display: '$15.00',
              currency: 'usd',
              savings_percent: null,
              is_popular: false,
              expires_months: 12,
              sort_order: 1,
            },
            {
              package_id: 2,
              name: 'standard',
              display_name: '100 Minutes',
              description: 'Most popular package',
              minutes: 100,
              price_cents: 4000,
              price_display: '$40.00',
              currency: 'usd',
              savings_percent: 20,
              is_popular: true,
              expires_months: 12,
              sort_order: 2,
            },
            {
              package_id: 3,
              name: 'bulk',
              display_name: '250 Minutes',
              description: 'Best value for regular creators',
              minutes: 250,
              price_cents: 8750,
              price_display: '$87.50',
              currency: 'usd',
              savings_percent: 30,
              is_popular: false,
              expires_months: 12,
              sort_order: 3,
            },
          ],
        }),
      });
    }

    // Mock portal endpoint
    if (url.includes('/billing/portal')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          portal_url: 'https://billing.stripe.com/test_portal',
        }),
      });
    }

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

  // Mock pricing API (F051: Dynamic Pricing) - camelCase for frontend
  const mockPricingTiers = [
    {
      tierName: 'free',
      displayName: 'Free',
      description: 'Get started with podcast generation. Create up to 30 minutes of audio per month.',
      monthlyMinutesQuota: 30,
      maxPodcasts: 3,
      maxEpisodeDurationMinutes: 15,
      retentionDays: 60,
      features: {
        canPublishPublicly: false,
        hasAnalytics: false,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      pricing: null,
      isHighlighted: false,
      ctaText: 'Get Started Free',
      sortOrder: 1,
    },
    {
      tierName: 'pro',
      displayName: 'Pro',
      description: 'Unlock more power. Publish to public libraries, 120 minutes of audio, longer episodes, and extended retention.',
      monthlyMinutesQuota: 120,
      maxPodcasts: 10,
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
      features: {
        canPublishPublicly: true,
        hasAnalytics: false,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      pricing: {
        priceCents: 1000,
        currency: 'USD',
        billingInterval: 'month',
        stripePriceId: 'price_pro_monthly',
      },
      isHighlighted: true,
      ctaText: 'Upgrade to Pro',
      sortOrder: 2,
    },
    {
      tierName: 'pro_max',
      displayName: 'Pro Max',
      description: 'Maximum power for serious creators. 650 minutes of audio, 50 podcasts, and all premium features.',
      monthlyMinutesQuota: 650,
      maxPodcasts: 50,
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
      features: {
        canPublishPublicly: true,
        hasAnalytics: false,
        hasYoutubeIntegration: false,
        hasRssFeeds: false,
      },
      pricing: {
        priceCents: 5000,
        currency: 'USD',
        billingInterval: 'month',
        stripePriceId: 'price_pro_max_monthly',
      },
      isHighlighted: false,
      ctaText: 'Upgrade to Pro Max',
      sortOrder: 3,
    },
  ];

  await page.route(`${API_BASE_URL}/pricing*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        tiers: mockPricingTiers,
        currentUserTier: state.authenticatedUser ? 'free' : null,
      }),
    });
  });

  // Mock tiers endpoint (legacy, may still be used by some components)
  await page.route(`${API_BASE_URL}/tiers*`, async (route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ tiers: mockPricingTiers }),
    });
  });

  // Mock schedules data (DD-F060)
  const mockSchedules = [
    {
      schedule_id: 1,
      podcast_id: 1,
      task_type: 'episode_generation',
      cron_expression: '0 9 * * *',
      description: 'Daily at 9am',
      is_active: true,
      next_run: new Date(Date.now() + 3600000).toISOString(),
      last_run: new Date(Date.now() - 86400000).toISOString(),
      run_count: 10,
      created_at: '2025-11-01T00:00:00Z',
      pause_reason: null,
      last_error_message: null,
      consecutive_failures: 0,
      user_timezone: 'America/New_York',
    },
    {
      schedule_id: 2,
      podcast_id: 1,
      task_type: 'episode_generation',
      cron_expression: '0 9 * * 1',
      description: 'Weekly on Monday',
      is_active: false,
      next_run: null,
      last_run: new Date(Date.now() - 604800000).toISOString(),
      run_count: 5,
      created_at: '2025-10-15T00:00:00Z',
      pause_reason: 'manual',
      last_error_message: null,
      consecutive_failures: 0,
      user_timezone: 'America/New_York',
    },
  ];

  // Mock user schedules with podcast info (DD-F060 centralized endpoint)
  const mockUserSchedulesWithPodcast = [
    {
      schedule_id: 1,
      podcast_id: 1,
      task_type: 'episode_generation',
      cron_expression: '0 9 * * *',
      description: 'Daily at 9am',
      is_active: true,
      next_run: new Date(Date.now() + 3600000).toISOString(),
      last_run: new Date(Date.now() - 86400000).toISOString(),
      run_count: 10,
      created_at: '2025-11-01T00:00:00Z',
      pause_reason: null,
      last_error_message: null,
      consecutive_failures: 0,
      user_timezone: 'America/New_York',
      podcast_title: 'Tech News Daily',
      podcast_cover_url: null,
    },
    {
      schedule_id: 2,
      podcast_id: 1,
      task_type: 'episode_generation',
      cron_expression: '0 9 * * 1',
      description: 'Weekly on Monday',
      is_active: false,
      next_run: null,
      last_run: new Date(Date.now() - 604800000).toISOString(),
      run_count: 5,
      created_at: '2025-10-15T00:00:00Z',
      pause_reason: 'manual',
      last_error_message: null,
      consecutive_failures: 0,
      user_timezone: 'America/New_York',
      podcast_title: 'Tech News Daily',
      podcast_cover_url: null,
    },
  ];

  // Intercept GET /api/v1/users/me/schedules (DD-F060 centralized endpoint)
  await page.route(`${API_BASE_URL}/users/me/schedules`, async (route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          schedules: mockUserSchedulesWithPodcast,
          total: mockUserSchedulesWithPodcast.length,
        }),
      });
    }
    await route.fallback();
  });

  // Intercept GET/POST /api/v1/podcasts/:id/schedules
  await page.route(`${API_BASE_URL}/podcasts/*/schedules*`, async (route) => {
    const url = route.request().url();
    const method = route.request().method();

    // GET list of schedules
    if (method === 'GET' && !url.includes('/schedules/')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockSchedules),
      });
    }

    // POST create schedule
    if (method === 'POST' && !url.includes('/schedules/')) {
      const body = route.request().postDataJSON();
      const newSchedule = {
        schedule_id: 3,
        podcast_id: 1,
        task_type: 'episode_generation',
        cron_expression: body.cron_expression || '0 9 * * *',
        description: body.description || null,
        is_active: true,
        next_run: new Date(Date.now() + 3600000).toISOString(),
        last_run: null,
        run_count: 0,
        created_at: new Date().toISOString(),
        pause_reason: null,
        last_error_message: null,
        consecutive_failures: 0,
        user_timezone: body.user_timezone || 'UTC',
      };
      return route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify(newSchedule),
      });
    }

    await route.fallback();
  });

  // Intercept schedule operations (PATCH, DELETE, activate, deactivate, trigger)
  await page.route(`${API_BASE_URL}/podcasts/*/schedules/*`, async (route) => {
    const url = route.request().url();
    const method = route.request().method();

    // GET single schedule
    if (method === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockSchedules[0]),
      });
    }

    // PATCH update schedule
    if (method === 'PATCH') {
      const body = route.request().postDataJSON();
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ ...mockSchedules[0], ...body }),
      });
    }

    // DELETE schedule
    if (method === 'DELETE') {
      return route.fulfill({
        status: 204,
        contentType: 'application/json',
      });
    }

    // POST activate/deactivate/trigger
    if (method === 'POST') {
      if (url.includes('/activate')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ ...mockSchedules[0], is_active: true }),
        });
      }
      if (url.includes('/deactivate')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ ...mockSchedules[0], is_active: false }),
        });
      }
      if (url.includes('/trigger')) {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ success: true, message: 'Episode generation started', task_id: 123 }),
        });
      }
    }

    await route.fallback();
  });

  // Mock notifications data (DD-F060)
  const mockNotifications = [
    {
      notification_id: 1,
      user_id: 1,
      notification_type: 'episode_completed',
      title: 'Episode Generated',
      message: 'Your episode "AI Breakthroughs" has been generated successfully.',
      is_read: false,
      related_entity_type: 'episode',
      related_entity_id: 1,
      created_at: new Date(Date.now() - 3600000).toISOString(),
    },
    {
      notification_id: 2,
      user_id: 1,
      notification_type: 'schedule_paused',
      title: 'Schedule Paused',
      message: 'Your schedule for Tech News Daily was paused due to quota limits.',
      is_read: false,
      related_entity_type: 'schedule',
      related_entity_id: 1,
      created_at: new Date(Date.now() - 7200000).toISOString(),
    },
    {
      notification_id: 3,
      user_id: 1,
      notification_type: 'quota_warning',
      title: 'Approaching Quota Limit',
      message: "You've used 80% of your monthly audio generation quota.",
      is_read: true,
      related_entity_type: null,
      related_entity_id: null,
      created_at: new Date(Date.now() - 86400000).toISOString(),
    },
  ];

  // Intercept GET /api/v1/notifications
  await page.route(`${API_BASE_URL}/notifications*`, async (route) => {
    const url = route.request().url();
    const method = route.request().method();

    // GET list of notifications
    if (method === 'GET' && url.endsWith('/notifications')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          notifications: mockNotifications,
          total: mockNotifications.length,
          unread_count: mockNotifications.filter(n => !n.is_read).length,
        }),
      });
    }

    // GET unread count
    if (method === 'GET' && url.includes('/unread-count')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          unread_count: mockNotifications.filter(n => !n.is_read).length,
        }),
      });
    }

    // POST mark all as read
    if (method === 'POST' && url.includes('/read-all')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ updated_count: mockNotifications.filter(n => !n.is_read).length }),
      });
    }

    await route.fallback();
  });

  // Intercept notification operations (mark read, delete)
  await page.route(`${API_BASE_URL}/notifications/*`, async (route) => {
    const url = route.request().url();
    const method = route.request().method();

    // POST mark as read
    if (method === 'POST' && url.includes('/read')) {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ ...mockNotifications[0], is_read: true }),
      });
    }

    // DELETE notification
    if (method === 'DELETE') {
      return route.fulfill({
        status: 204,
        contentType: 'application/json',
      });
    }

    await route.fallback();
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
