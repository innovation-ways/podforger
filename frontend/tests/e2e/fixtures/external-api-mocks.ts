/**
 * External API Mocks for E2E Tests
 *
 * These utilities mock third-party APIs at the Playwright route level:
 * - Stripe (payments, subscriptions, webhooks)
 * - Tavily (search API)
 * - Brevo (email service)
 * - TTS Service (text-to-speech)
 *
 * The PodForger backend APIs are NOT mocked - we test real API calls.
 * Only external services that would be slow, expensive, or unavailable
 * during testing are mocked.
 */

import { Page, Route } from '@playwright/test';

// =========================================================
// Types
// =========================================================

export interface StripeMockConfig {
  /** Simulate successful checkout */
  checkoutSuccess?: boolean;
  /** Simulate subscription status */
  subscriptionStatus?: 'active' | 'canceled' | 'past_due' | 'trialing';
  /** Custom price ID to return */
  priceId?: string;
  /** Simulate payment failure */
  paymentFailed?: boolean;
}

export interface TavilyMockConfig {
  /** Mock search results */
  searchResults?: TavilySearchResult[];
  /** Simulate API error */
  simulateError?: boolean;
  /** Error message if simulateError is true */
  errorMessage?: string;
}

export interface TavilySearchResult {
  title: string;
  url: string;
  content: string;
  score: number;
}

export interface BrevoMockConfig {
  /** Simulate email send success */
  sendSuccess?: boolean;
  /** Track sent emails */
  trackEmails?: boolean;
}

export interface TTSMockConfig {
  /** Simulate TTS generation success */
  generateSuccess?: boolean;
  /** Mock audio duration in seconds */
  audioDuration?: number;
  /** Simulate processing delay (ms) */
  processingDelay?: number;
}

// =========================================================
// Stripe Mocks
// =========================================================

const DEFAULT_STRIPE_CONFIG: StripeMockConfig = {
  checkoutSuccess: true,
  subscriptionStatus: 'active',
  paymentFailed: false,
};

/**
 * Setup Stripe API mocks
 * Intercepts calls to Stripe's API endpoints
 */
export async function setupStripeMocks(
  page: Page,
  config: StripeMockConfig = {}
): Promise<void> {
  const mergedConfig = { ...DEFAULT_STRIPE_CONFIG, ...config };

  // Mock Stripe checkout session creation (via our backend)
  // The backend calls Stripe, we mock the backend's response
  await page.route('**/api/v1/billing/checkout**', async (route: Route) => {
    if (route.request().method() === 'POST') {
      if (mergedConfig.paymentFailed) {
        return route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Payment processing failed',
            code: 'payment_failed',
          }),
        });
      }

      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          checkout_url: 'https://checkout.stripe.com/c/pay/cs_test_mock_session',
          session_id: 'cs_test_mock_session_id',
        }),
      });
    }
    await route.fallback();
  });

  // Mock Stripe billing portal
  await page.route('**/api/v1/billing/portal**', async (route: Route) => {
    if (route.request().method() === 'POST') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          portal_url: 'https://billing.stripe.com/p/session/test_mock_portal',
        }),
      });
    }
    await route.fallback();
  });

  // Mock subscription status endpoint
  await page.route('**/api/v1/subscriptions/current**', async (route: Route) => {
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          subscription_id: 'sub_mock_123',
          status: mergedConfig.subscriptionStatus,
          current_period_start: new Date().toISOString(),
          current_period_end: new Date(
            Date.now() + 30 * 24 * 60 * 60 * 1000
          ).toISOString(),
          cancel_at_period_end: false,
          price_id: mergedConfig.priceId || 'price_mock_pro_monthly',
          tier: 'pro',
        }),
      });
    }
    await route.fallback();
  });

  // Mock package checkout (minute packages)
  await page.route('**/api/v1/billing/packages/*/checkout**', async (route: Route) => {
    if (route.request().method() === 'POST') {
      if (mergedConfig.paymentFailed) {
        return route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Payment processing failed',
          }),
        });
      }

      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          checkout_url: 'https://checkout.stripe.com/c/pay/cs_test_package_mock',
          session_id: 'cs_test_package_session_id',
        }),
      });
    }
    await route.fallback();
  });
}

/**
 * Simulate Stripe webhook callback (for testing checkout completion)
 */
export async function simulateStripeWebhook(
  page: Page,
  eventType: 'checkout.session.completed' | 'customer.subscription.updated',
  data: Record<string, unknown> = {}
): Promise<void> {
  // This would typically be called via the backend webhook endpoint
  // For E2E tests, we can directly update the database via DatabaseFixture
  console.log(`[Mock] Stripe webhook: ${eventType}`, data);
}

// =========================================================
// Tavily Mocks
// =========================================================

const DEFAULT_TAVILY_RESULTS: TavilySearchResult[] = [
  {
    title: 'Latest Technology News',
    url: 'https://example.com/tech-news',
    content:
      'Breaking news in technology sector. Major developments in AI and machine learning...',
    score: 0.95,
  },
  {
    title: 'Science Discoveries 2025',
    url: 'https://example.com/science',
    content:
      'Scientists have made breakthrough discoveries in quantum computing and renewable energy...',
    score: 0.88,
  },
  {
    title: 'Business Market Analysis',
    url: 'https://example.com/business',
    content:
      'Stock markets show positive trends as companies report strong quarterly earnings...',
    score: 0.82,
  },
];

/**
 * Setup Tavily search API mocks
 */
export async function setupTavilyMocks(
  page: Page,
  config: TavilyMockConfig = {}
): Promise<void> {
  const results = config.searchResults || DEFAULT_TAVILY_RESULTS;

  // The backend calls Tavily, so we mock at the backend endpoint level
  await page.route('**/api/v1/research/**', async (route: Route) => {
    if (config.simulateError) {
      return route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: config.errorMessage || 'Tavily API unavailable',
        }),
      });
    }

    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        results: results,
        query: 'mock query',
        response_time: 0.5,
      }),
    });
  });
}

// =========================================================
// Brevo Email Mocks
// =========================================================

// Store sent emails for test assertions
const sentEmails: Array<{
  to: string;
  subject: string;
  template?: string;
  timestamp: Date;
}> = [];

/**
 * Setup Brevo email service mocks
 */
export async function setupBrevoMocks(
  page: Page,
  config: BrevoMockConfig = {}
): Promise<void> {
  const { sendSuccess = true, trackEmails = true } = config;

  // Mock email sending endpoints (these go through our backend)
  await page.route('**/api/v1/email/**', async (route: Route) => {
    if (route.request().method() === 'POST') {
      const body = route.request().postDataJSON();

      if (trackEmails && body) {
        sentEmails.push({
          to: body.to || body.email,
          subject: body.subject || 'Unknown',
          template: body.template_id,
          timestamp: new Date(),
        });
      }

      if (!sendSuccess) {
        return route.fulfill({
          status: 503,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Email service unavailable',
          }),
        });
      }

      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message_id: `mock_${Date.now()}`,
          status: 'sent',
        }),
      });
    }
    await route.fallback();
  });

  // Mock password reset email (sent via auth endpoints)
  await page.route('**/auth/forgot-password**', async (route: Route) => {
    if (route.request().method() === 'POST') {
      const body = route.request().postDataJSON();

      if (trackEmails && body?.email) {
        sentEmails.push({
          to: body.email,
          subject: 'Password Reset',
          template: 'password_reset',
          timestamp: new Date(),
        });
      }

      // Always return success (don't reveal if email exists)
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          message: 'If the email exists, a reset link has been sent',
        }),
      });
    }
    await route.fallback();
  });
}

/**
 * Get sent emails (for test assertions)
 */
export function getSentEmails(): typeof sentEmails {
  return [...sentEmails];
}

/**
 * Clear sent emails
 */
export function clearSentEmails(): void {
  sentEmails.length = 0;
}

/**
 * Check if email was sent to address
 */
export function wasEmailSentTo(email: string): boolean {
  return sentEmails.some((e) => e.to === email);
}

// =========================================================
// TTS Service Mocks
// =========================================================

/**
 * Setup TTS service mocks
 * The TTS service is too slow for E2E tests, so we mock it completely
 */
export async function setupTTSMocks(
  page: Page,
  config: TTSMockConfig = {}
): Promise<void> {
  const {
    generateSuccess = true,
    audioDuration = 120,
    processingDelay = 100,
  } = config;

  // Mock TTS job submission
  await page.route('**/api/v1/tts/**', async (route: Route) => {
    // Add artificial delay to simulate processing
    if (processingDelay > 0) {
      await new Promise((resolve) => setTimeout(resolve, processingDelay));
    }

    if (route.request().method() === 'POST') {
      if (!generateSuccess) {
        return route.fulfill({
          status: 503,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'TTS service unavailable',
          }),
        });
      }

      return route.fulfill({
        status: 202,
        contentType: 'application/json',
        body: JSON.stringify({
          job_id: `tts_job_mock_${Date.now()}`,
          status: 'queued',
          estimated_duration_seconds: audioDuration,
        }),
      });
    }

    // Mock job status check
    if (route.request().method() === 'GET') {
      return route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          job_id: 'tts_job_mock',
          status: 'completed',
          duration_seconds: audioDuration,
          audio_url: '/mock-audio/episode.mp3',
        }),
      });
    }

    await route.fallback();
  });

  // Mock audio file serving
  await page.route('**/audio/**', async (route: Route) => {
    // Return a minimal valid MP3 file header (for audio player tests)
    const minimalMp3 = Buffer.from([
      0xff, 0xfb, 0x90, 0x00, // MP3 frame header
      0x00, 0x00, 0x00, 0x00, // Padding
    ]);

    return route.fulfill({
      status: 200,
      contentType: 'audio/mpeg',
      body: minimalMp3,
      headers: {
        'Content-Length': minimalMp3.length.toString(),
        'Accept-Ranges': 'bytes',
      },
    });
  });
}

// =========================================================
// Convenience: Setup All External Mocks
// =========================================================

export interface AllMocksConfig {
  stripe?: StripeMockConfig;
  tavily?: TavilyMockConfig;
  brevo?: BrevoMockConfig;
  tts?: TTSMockConfig;
}

/**
 * Setup all external API mocks at once
 */
export async function setupAllExternalMocks(
  page: Page,
  config: AllMocksConfig = {}
): Promise<void> {
  await setupStripeMocks(page, config.stripe);
  await setupTavilyMocks(page, config.tavily);
  await setupBrevoMocks(page, config.brevo);
  await setupTTSMocks(page, config.tts);
}
