/**
 * MSW (Mock Service Worker) setup for API mocking in tests
 */
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

/**
 * Default mock tier data for tests
 */
export const mockFreeTier = {
  tier_id: '1',
  tier_name: 'free',
  display_name: 'Free',
  description: 'Perfect for trying out PodForger',
  monthly_minutes_quota: 60,
  max_podcasts: 3,
  max_episode_duration_minutes: 15,
  retention_days: 60,
  features: {
    can_publish_publicly: false,
    has_analytics: false,
    has_youtube_integration: false,
    has_rss_feeds: false,
  },
};

export const mockProTier = {
  tier_id: '2',
  tier_name: 'pro',
  display_name: 'Pro',
  description: 'For serious podcasters',
  monthly_minutes_quota: 300,
  max_podcasts: null,
  max_episode_duration_minutes: 60,
  retention_days: 365,
  features: {
    can_publish_publicly: true,
    has_analytics: true,
    has_youtube_integration: true,
    has_rss_feeds: true,
  },
};

export const mockTierData = {
  current_tier: mockFreeTier,
  features: mockFreeTier.features,
};

export const mockProTierData = {
  current_tier: mockProTier,
  features: mockProTier.features,
};

/**
 * MSW request handlers
 */
export const handlers = [
  // Get tiers list
  http.get('http://localhost:8000/api/v1/tiers', () => {
    return HttpResponse.json({
      tiers: [mockFreeTier, mockProTier],
    });
  }),

  // Get user's tier data
  http.get('http://localhost:8000/api/v1/users/me/tier', () => {
    return HttpResponse.json(mockTierData);
  }),

  // Upgrade to Pro
  http.post('http://localhost:8000/api/v1/users/me/tier/upgrade', () => {
    return HttpResponse.json({
      success: true,
      message: 'Upgraded to Pro',
    });
  }),

  // Downgrade to Free
  http.post('http://localhost:8000/api/v1/users/me/tier/downgrade', () => {
    return HttpResponse.json({
      success: true,
      message: 'Downgraded to Free',
    });
  }),
];

/**
 * Setup MSW server for Node environment
 */
export function setupMSW() {
  return setupServer(...handlers);
}
