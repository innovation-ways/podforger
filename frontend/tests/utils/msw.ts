/**
 * MSW (Mock Service Worker) Setup for Unit and Integration Tests
 *
 * This module provides centralized API mocking for Vitest tests.
 * For E2E tests, Playwright uses page.route() in fixtures.ts instead.
 */

import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

/**
 * Default MSW handlers for common API endpoints
 */
export const handlers = [
  // Authentication endpoints
  http.post(`${API_BASE_URL}/auth/register`, async ({ request }) => {
    const body = await request.json() as { email: string; password: string };

    // Validation
    if (!body.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email)) {
      return HttpResponse.json(
        { detail: 'Invalid email format' },
        { status: 400 }
      );
    }

    if (!body.password || body.password.length < 8) {
      return HttpResponse.json(
        { detail: 'Password must be at least 8 characters long' },
        { status: 400 }
      );
    }

    return HttpResponse.json(
      {
        user: {
          id: 1,
          email: body.email,
          firstName: 'Test',
          lastName: 'User',
          isActive: true,
          isSuperuser: false,
          createdDate: '2025-01-01T00:00:00Z',
        },
        message: 'Registration successful',
      },
      { status: 201 }
    );
  }),

  http.post(`${API_BASE_URL}/auth/login`, async ({ request }) => {
    const body = await request.json() as { email: string; password: string };

    // Mock successful login
    if (body.email === 'admin@example.com' && body.password === 'AdminPass123!') {
      return HttpResponse.json(
        {
          accessToken: 'mock-jwt-token',
          user: {
            id: 1,
            email: 'admin@example.com',
            firstName: 'Admin',
            lastName: 'User',
            isSuperuser: true,
          },
        },
        { status: 200 }
      );
    }

    return HttpResponse.json(
      { detail: 'Invalid credentials' },
      { status: 401 }
    );
  }),

  http.post(`${API_BASE_URL}/auth/logout`, () => {
    return HttpResponse.json(
      { message: 'Logout successful' },
      { status: 200 }
    );
  }),

  http.get(`${API_BASE_URL}/auth/me`, () => {
    return HttpResponse.json(
      {
        id: 1,
        email: 'test@example.com',
        firstName: 'Test',
        lastName: 'User',
        isActive: true,
        isSuperuser: false,
      },
      { status: 200 }
    );
  }),

  // Podcasts endpoints
  http.get(`${API_BASE_URL}/podcasts`, ({ request }) => {
    const url = new URL(request.url);
    const page = parseInt(url.searchParams.get('page') || '1');
    const limit = parseInt(url.searchParams.get('limit') || '10');

    return HttpResponse.json(
      {
        podcasts: [
          {
            id: 1,
            title: 'Tech Daily',
            description: 'Daily technology news podcast',
            language: 'en',
            coverImageUrl: '/images/podcast1.jpg',
            isActive: true,
            episodeCount: 10,
            createdDate: '2025-01-01T00:00:00Z',
          },
          {
            id: 2,
            title: 'News Hour',
            description: 'Hourly news updates',
            language: 'en',
            coverImageUrl: '/images/podcast2.jpg',
            isActive: true,
            episodeCount: 50,
            createdDate: '2025-01-02T00:00:00Z',
          },
        ],
        total: 2,
        page,
        limit,
      },
      { status: 200 }
    );
  }),

  http.get(`${API_BASE_URL}/podcasts/:id`, ({ params }) => {
    const { id } = params;

    return HttpResponse.json(
      {
        id: Number(id),
        title: 'Tech Daily',
        description: 'Daily technology news podcast',
        language: 'en',
        coverImageUrl: '/images/podcast1.jpg',
        isActive: true,
        episodeCount: 10,
        targetDurationMinutes: 15,
        episodeFrequency: 'daily',
        createdDate: '2025-01-01T00:00:00Z',
      },
      { status: 200 }
    );
  }),

  http.post(`${API_BASE_URL}/podcasts`, async ({ request }) => {
    const body = await request.json() as any;

    return HttpResponse.json(
      {
        id: 3,
        title: body.title,
        description: body.description,
        language: body.language,
        coverImageUrl: body.coverImageUrl || null,
        isActive: true,
        episodeCount: 0,
        createdDate: new Date().toISOString(),
      },
      { status: 201 }
    );
  }),

  http.patch(`${API_BASE_URL}/podcasts/:id`, async ({ params, request }) => {
    const { id } = params;
    const body = await request.json() as any;

    return HttpResponse.json(
      {
        id: Number(id),
        title: body.title || 'Tech Daily',
        description: body.description || 'Daily technology news podcast',
        language: body.language || 'en',
        coverImageUrl: body.coverImageUrl || '/images/podcast1.jpg',
        isActive: body.isActive ?? true,
        episodeCount: 10,
        updatedDate: new Date().toISOString(),
      },
      { status: 200 }
    );
  }),

  http.delete(`${API_BASE_URL}/podcasts/:id`, ({ params }) => {
    return HttpResponse.json(
      { message: 'Podcast archived successfully' },
      { status: 200 }
    );
  }),

  // Episodes endpoints
  http.get(`${API_BASE_URL}/podcasts/:podcastId/episodes`, ({ params }) => {
    const { podcastId } = params;

    return HttpResponse.json(
      {
        episodes: [
          {
            id: 1,
            podcastId: Number(podcastId),
            episodeNumber: 1,
            title: 'Episode 1: Introduction',
            date: '2025-01-01',
            status: 'completed',
            audioFileUrl: '/audio/episode1.mp3',
            duration: 900,
          },
          {
            id: 2,
            podcastId: Number(podcastId),
            episodeNumber: 2,
            title: 'Episode 2: Getting Started',
            date: '2025-01-02',
            status: 'completed',
            audioFileUrl: '/audio/episode2.mp3',
            duration: 1200,
          },
        ],
        total: 2,
      },
      { status: 200 }
    );
  }),

  http.get(`${API_BASE_URL}/episodes/:id`, ({ params }) => {
    const { id } = params;

    return HttpResponse.json(
      {
        id: Number(id),
        podcastId: 1,
        episodeNumber: 1,
        title: 'Episode 1: Introduction',
        date: '2025-01-01',
        status: 'completed',
        audioFileUrl: '/audio/episode1.mp3',
        duration: 900,
        script: 'Episode script content...',
      },
      { status: 200 }
    );
  }),

  // Health check
  http.get(`${API_BASE_URL}/health`, () => {
    return HttpResponse.json(
      { status: 'ok', timestamp: new Date().toISOString() },
      { status: 200 }
    );
  }),
];

/**
 * Create and export MSW server instance
 */
export const server = setupServer(...handlers);

/**
 * Setup MSW server for tests (called from tests/setup.ts)
 */
export const setupMSW = () => {
  return server;
};
