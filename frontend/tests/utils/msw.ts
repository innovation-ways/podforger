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
};

export const mockProTier = {
  tierId: '2',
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
};

export const mockProMaxTier = {
  tierId: '3',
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
};

export const mockTierData = {
  currentTier: mockFreeTier,
  features: mockFreeTier.features,
};

export const mockProTierData = {
  currentTier: mockProTier,
  features: mockProTier.features,
};

export const mockProMaxTierData = {
  currentTier: mockProMaxTier,
  features: mockProMaxTier.features,
};

/**
 * MSW request handlers
 */
export const handlers = [
  // Get tiers list
  http.get('http://localhost:8000/api/v1/tiers', () => {
    return HttpResponse.json({
      tiers: [mockFreeTier, mockProTier, mockProMaxTier],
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
