/**
 * Unit tests for dataProvider episodes fix
 *
 * Tests verify that the dataProvider sends correct query parameters
 * for episodes resource (limit, sort_field, sort_order uppercase)
 * vs other resources (page_size, sort_by, sort_order lowercase)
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
    stringify: (obj: Record<string, any>) => {
      return Object.entries(obj)
        .map(([key, value]) => `${key}=${value}`)
        .join('&');
    },
  },
}));

describe('DataProvider - Episodes Parameter Fix', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Mock successful API response
    (fetchUtils.fetchJson as any).mockResolvedValue({
      json: { data: [], total: 0 },
    });

    // Mock NextAuth session
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        user: { email: 'test@test.com' },
        accessToken: 'test-token',
      }),
    }) as any;
  });

  it('should send correct parameters for episodes resource', async () => {
    // Import dataProvider after mocks are set up
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.getList('episodes', {
      pagination: { page: 1, perPage: 25 },
      sort: { field: 'episodeNumber', order: 'DESC' },
      filter: {},
    });

    // Verify fetchJson was called
    expect(fetchUtils.fetchJson).toHaveBeenCalled();

    // Get the URL that was called
    const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
    const url = callArgs[0];

    // Verify URL contains correct parameters
    expect(url).toContain('limit=25');
    expect(url).not.toContain('page_size');
    expect(url).toContain('sort_field=');
    expect(url).not.toContain('sort_by');
    expect(url).toContain('sort_order=DESC'); // Uppercase
  });

  it('should send correct parameters for audit-logs resource', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.getList('audit-logs', {
      pagination: { page: 1, perPage: 25 },
      sort: { field: 'createdAt', order: 'DESC' },
      filter: {},
    });

    // Get the URL that was called
    const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
    const url = callArgs[0];

    // Verify URL contains correct parameters for audit-logs
    expect(url).toContain('page_size=25');
    expect(url).not.toContain('limit=');
    expect(url).toContain('sort_by=');
    expect(url).not.toContain('sort_field');
    expect(url).toContain('sort_order=desc'); // Lowercase
  });

  it('should send correct parameters for podcasts resource', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.getList('podcasts', {
      pagination: { page: 2, perPage: 10 },
      sort: { field: 'createdAt', order: 'ASC' },
      filter: {},
    });

    const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
    const url = callArgs[0];

    // Podcasts should use limit/sort_field pattern
    expect(url).toContain('limit=10');
    expect(url).toContain('sort_field=');
    expect(url).toContain('sort_order=ASC'); // Uppercase
  });

  it('should convert field names correctly for episodes', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.getList('episodes', {
      pagination: { page: 1, perPage: 25 },
      sort: { field: 'episodeNumber', order: 'DESC' },
      filter: {},
    });

    const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
    const url = callArgs[0];

    // episodeNumber should be converted to episode_number
    expect(url).toContain('sort_field=episode_number');
  });

  it('should handle getManyReference with correct parameters for episodes', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    await dataProvider.getManyReference('episodes', {
      pagination: { page: 1, perPage: 25 },
      sort: { field: 'id', order: 'ASC' },
      filter: {},
      target: 'podcast_id',
      id: 123,
    });

    const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
    const url = callArgs[0];

    // Should use limit pattern for episodes
    expect(url).toContain('limit=25');
    expect(url).toContain('sort_field=');
    expect(url).toContain('sort_order=ASC');
    expect(url).toContain('podcast_id=123');
  });

  it('should map all limitSortFieldResources correctly', async () => {
    const { dataProvider } = await import('../../../src/admin/dataProvider');

    const resources = [
      'episodes',
      'casters',
      'feedback',
      'llm-configs',
      'podcasts',
      'rss-sources',
      'users',
    ];

    for (const resource of resources) {
      vi.clearAllMocks();

      await dataProvider.getList(resource, {
        pagination: { page: 1, perPage: 10 },
        sort: { field: 'id', order: 'DESC' },
        filter: {},
      });

      const callArgs = (fetchUtils.fetchJson as any).mock.calls[0];
      const url = callArgs[0];

      expect(url).toContain('limit=10');
      expect(url).toContain('sort_field=');
      expect(url).toContain('sort_order=DESC');
    }
  });
});
