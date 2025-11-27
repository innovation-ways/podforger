/**
 * MSW (Mock Service Worker) setup for API mocking in tests
 */
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

/**
 * Default mock tier data for tests
 */
export const mockFreeTier = {
  tierId: '1',
  tierName: 'free',
  displayName: 'Free',
  description: 'Perfect for trying out PodForger',
  monthlyMinutesQuota: 60,
  maxPodcasts: 3,
  maxEpisodeDurationMinutes: 15,
  retentionDays: 60,
  features: {
    canPublishPublicly: false,
    hasAnalytics: false,
    hasYoutubeIntegration: false,
    hasRssFeeds: false,
  },
};

export const mockProTier = {
  tierId: '2',
  tierName: 'pro',
  displayName: 'Pro',
  description: 'For serious podcasters',
  monthlyMinutesQuota: 300,
  maxPodcasts: null,
  maxEpisodeDurationMinutes: 60,
  retentionDays: 365,
  features: {
    canPublishPublicly: true,
    hasAnalytics: true,
    hasYoutubeIntegration: true,
    hasRssFeeds: true,
  },
};

export const mockTierData = {
  currentTier: mockFreeTier,
  features: mockFreeTier.features,
};

export const mockProTierData = {
  currentTier: mockProTier,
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
