/**
 * Unit tests for dataProvider feedback PATCH fix
 *
 * Tests verify that the dataProvider uses PATCH method for feedback updates
 * instead of PUT, since the backend only supports PATCH for partial updates.
 *
 * Issue: Admin feedback management was returning "Method Not Allowed" (405)
 * because frontend was using PUT but backend only supports PATCH.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { fetchUtils } from 'react-admin';

// Mock fetchUtils
vi.mock('react-admin', () => ({
  fetchUtils: {
    fetchJson: vi.fn(),
  },
}));

// Mock queryString
vi.mock('query-string', () => ({
  default: {
    stringify: (obj: Record<string, unknown>) => {
      return Object.entries(obj)
        .map(([key, value]) => `${key}=${value}`)
        .join('&');
    },
  },
}));

describe('DataProvider - Feedback PATCH Update Fix', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Mock successful API response
    (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mockResolvedValue({
      json: { feedbackId: 1, status: 'resolved', adminNotes: 'Test note' },
    });

    // Mock NextAuth session
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        user: { email: 'test@test.com' },
        accessToken: 'test-token',
      }),
    }) as typeof fetch;
  });

  it('should use PATCH method for feedback update', async () => {
    // Import dataProvider after mocks are set up
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.update('feedback', {
      id: 7,
      data: { status: 'resolved', adminNotes: 'Test note' },
      previousData: { id: 7, status: 'new' },
    });

    // Verify fetchJson was called
    expect(fetchUtils.fetchJson).toHaveBeenCalled();

    // Get the options that were passed
    const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
    const options = callArgs[1];

    // Verify PATCH method is used for feedback
    expect(options.method).toBe('PATCH');
  });

  it('should use PUT method for non-feedback resources', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.update('podcasts', {
      id: 1,
      data: { title: 'Updated Podcast' },
      previousData: { id: 1, title: 'Original Podcast' },
    });

    const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
    const options = callArgs[1];

    // Verify PUT method is used for non-feedback resources
    expect(options.method).toBe('PUT');
  });

  it('should send correct URL for feedback update', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.update('feedback', {
      id: 8,
      data: { status: 'in_review' },
      previousData: { id: 8, status: 'new' },
    });

    const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
    const url = callArgs[0];

    // Verify URL is correct
    expect(url).toContain('/admin/feedback/8');
  });

  it('should include request body in feedback update', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    const updateData = {
      status: 'resolved',
      adminNotes: 'Issue resolved after investigation',
    };

    await dataProvider.update('feedback', {
      id: 5,
      data: updateData,
      previousData: { id: 5, status: 'new' },
    });

    const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
    const options = callArgs[1];

    // Verify body contains the update data
    expect(options.body).toBeDefined();
    const body = JSON.parse(options.body);
    expect(body.status).toBe('resolved');
    expect(body.adminNotes).toBe('Issue resolved after investigation');
  });

  it('should handle all feedback status values', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    const statuses = ['new', 'in_review', 'responded', 'resolved', 'archived', 'spam'];

    for (const status of statuses) {
      vi.clearAllMocks();
      (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mockResolvedValue({
        json: { feedbackId: 1, status },
      });

      await dataProvider.update('feedback', {
        id: 1,
        data: { status },
        previousData: { id: 1, status: 'new' },
      });

      const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
      const options = callArgs[1];

      // All feedback updates should use PATCH
      expect(options.method).toBe('PATCH');

      const body = JSON.parse(options.body);
      expect(body.status).toBe(status);
    }
  });

  it('should return updated feedback data with correct id field', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mockResolvedValue({
      json: {
        feedbackId: 7,
        status: 'resolved',
        adminNotes: 'Done',
        email: 'test@example.com',
      },
    });

    const result = await dataProvider.update('feedback', {
      id: 7,
      data: { status: 'resolved', adminNotes: 'Done' },
      previousData: { id: 7, status: 'new' },
    });

    // Verify the result includes mapped id field
    expect(result.data.id).toBe(7);
    expect(result.data.feedbackId).toBe(7);
    expect(result.data.status).toBe('resolved');
  });

  it('should use PUT for other admin resources that support it', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    const putResources = ['rss-sources', 'casters', 'episodes', 'users'];

    for (const resource of putResources) {
      vi.clearAllMocks();
      (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mockResolvedValue({
        json: { id: 1 },
      });

      await dataProvider.update(resource, {
        id: 1,
        data: { name: 'Updated' },
        previousData: { id: 1, name: 'Original' },
      });

      const callArgs = (fetchUtils.fetchJson as ReturnType<typeof vi.fn>).mock.calls[0];
      const options = callArgs[1];

      // Non-feedback resources should use PUT
      expect(options.method).toBe('PUT');
    }
  });
});
