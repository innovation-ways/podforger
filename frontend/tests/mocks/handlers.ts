import { http, HttpResponse } from 'msw';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

// Mock user data
const mockUser = {
  id: 1,
  email: 'test@example.com',
  created_at: '2025-11-01T00:00:00Z',
  updated_at: '2025-11-01T00:00:00Z',
};

// In-memory storage for registered users (simulating database)
const registeredUsers = new Map<string, { email: string; password: string }>();
registeredUsers.set('existing@example.com', { email: 'existing@example.com', password: 'Password123!' });
registeredUsers.set('test@example.com', { email: 'test@example.com', password: 'password123' });
registeredUsers.set('newuser@example.com', { email: 'newuser@example.com', password: 'password123' });

// Session storage for authenticated users
const authenticatedSessions = new Set<string>();

export const handlers = [
  // POST /auth/register - User registration
  http.post(`${API_BASE_URL}/auth/register`, async ({ request }) => {
    const body = await request.json() as { email: string; password: string };

    // Check if user already exists
    if (registeredUsers.has(body.email)) {
      return HttpResponse.json(
        { detail: 'Email already registered' },
        { status: 400 }
      );
    }

    // Validate email format
    if (!body.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return HttpResponse.json(
        { detail: 'Invalid email format' },
        { status: 400 }
      );
    }

    // Validate password strength
    if (!body.password || body.password.length < 8) {
      return HttpResponse.json(
        { detail: 'Password must be at least 8 characters long' },
        { status: 400 }
      );
    }

    // Register user
    registeredUsers.set(body.email, { email: body.email, password: body.password });
    authenticatedSessions.add(body.email);

    return HttpResponse.json(
      {
        user: { ...mockUser, email: body.email },
        message: 'Registration successful',
      },
      {
        status: 201,
        headers: {
          'Set-Cookie': 'access_token=mock_jwt_token; Path=/; HttpOnly; SameSite=Lax',
        },
      }
    );
  }),

  // POST /auth/login - User login
  http.post(`${API_BASE_URL}/auth/login`, async ({ request }) => {
    const body = await request.json() as { email: string; password: string };

    // Check if user exists and password matches
    const user = registeredUsers.get(body.email);
    if (!user || user.password !== body.password) {
      return HttpResponse.json(
        { detail: 'Invalid email or password' },
        { status: 401 }
      );
    }

    // Authenticate user
    authenticatedSessions.add(body.email);

    return HttpResponse.json(
      {
        user: { ...mockUser, email: body.email },
        message: 'Login successful',
      },
      {
        status: 200,
        headers: {
          'Set-Cookie': 'access_token=mock_jwt_token; Path=/; HttpOnly; SameSite=Lax',
        },
      }
    );
  }),

  // POST /auth/logout - User logout
  http.post(`${API_BASE_URL}/auth/logout`, async ({ request }) => {
    const cookieHeader = request.headers.get('cookie');

    // Simple validation - in real scenario, parse JWT from cookie
    if (!cookieHeader || !cookieHeader.includes('access_token')) {
      return HttpResponse.json(
        { detail: 'Not authenticated' },
        { status: 401 }
      );
    }

    // Clear authentication
    // Note: In real implementation, we'd parse email from JWT
    authenticatedSessions.clear();

    return HttpResponse.json(
      { message: 'Logout successful' },
      {
        status: 200,
        headers: {
          'Set-Cookie': 'access_token=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0',
        },
      }
    );
  }),

  // GET /auth/me - Get current user
  http.get(`${API_BASE_URL}/auth/me`, async ({ request }) => {
    const cookieHeader = request.headers.get('cookie');

    // Check for authentication cookie
    if (!cookieHeader || !cookieHeader.includes('access_token')) {
      return HttpResponse.json(
        { detail: 'Not authenticated' },
        { status: 401 }
      );
    }

    // Return authenticated user
    // In real scenario, decode JWT to get user email
    const email = Array.from(authenticatedSessions)[0] || 'test@example.com';

    return HttpResponse.json(
      { ...mockUser, email },
      { status: 200 }
    );
  }),

  // POST /auth/reset-password - Password reset request
  http.post(`${API_BASE_URL}/auth/reset-password`, async ({ request }) => {
    const body = await request.json() as { email: string };

    // Validate email format
    if (!body.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return HttpResponse.json(
        { detail: 'Invalid email format' },
        { status: 400 }
      );
    }

    // Always return success (don't reveal if email exists)
    return HttpResponse.json(
      { message: 'Password reset email sent if account exists' },
      { status: 200 }
    );
  }),

  // GET /health - Health check endpoint
  http.get(`${API_BASE_URL}/health`, () => {
    return HttpResponse.json(
      { status: 'ok', timestamp: new Date().toISOString() },
      { status: 200 }
    );
  }),

  // GET /users/dashboard - Dashboard data
  http.get(`${API_BASE_URL}/users/dashboard`, () => {
    return HttpResponse.json(
      {
        user: {
          user_id: 1,
          name: "Test User",
          email: "test@example.com",
        },
        usage: {
          hours_used: 6,
          hours_limit: 10,
          percentage: 60,
        },
        next_scheduled_episode: {
          episode_id: 42,
          podcast_title: "Tech News Daily",
          episode_title: "The Future of AI",
          scheduled_time: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
          casters: [
            {
              caster_id: 1,
              name: "Alex",
              avatar_url: "/images/avatars/alex.jpg",
            },
            {
              caster_id: 2,
              name: "Jordan",
              avatar_url: "/images/avatars/jordan.jpg",
            },
          ],
          has_special_guests: false,
        },
        recent_episodes: [
          {
            episode_id: 41,
            title: "The AI Revolution",
            episode_number: 1,
            thumbnail_url: "/images/episodes/ai-revolution.jpg",
            status: "published",
            duration_seconds: 754,
            created_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
          },
          {
            episode_id: 40,
            title: "AI and Ethics",
            episode_number: 2,
            thumbnail_url: "/images/episodes/ai-ethics.jpg",
            status: "draft",
            duration_seconds: 902,
            created_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
          },
          {
            episode_id: 39,
            title: "AI in Healthcare",
            episode_number: 3,
            thumbnail_url: "/images/episodes/ai-healthcare.jpg",
            status: "published",
            duration_seconds: 1101,
            created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
          },
        ],
        podcast_count: 3,
        total_episodes: 15,
      },
      { status: 200 }
    );
  }),
];

// Helper function to reset mock state (useful for test isolation)
export function resetMockState() {
  registeredUsers.clear();
  registeredUsers.set('existing@example.com', { email: 'existing@example.com', password: 'Password123!' });
  registeredUsers.set('test@example.com', { email: 'test@example.com', password: 'password123' });
  registeredUsers.set('newuser@example.com', { email: 'newuser@example.com', password: 'password123' });
  authenticatedSessions.clear();
}
