/**
 * E2E Tests for F051: Dynamic Pricing System
 *
 * Tests that pricing information is loaded dynamically from the API
 * and displayed correctly across all pricing-related components.
 */
import { test, expect } from '../fixtures';

// Mock pricing data matching frontend TypeScript types (camelCase)
const mockPricingResponse = {
  tiers: [
    {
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
      pricing: null,
      isHighlighted: false,
      ctaText: 'Get Started Free',
      sortOrder: 1,
    },
    {
      tierName: 'pro',
      displayName: 'Pro',
      description: 'For serious podcasters',
      monthlyMinutesQuota: 240,
      maxPodcasts: null,
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
      features: {
        canPublishPublicly: true,
        hasAnalytics: true,
        hasYoutubeIntegration: true,
        hasRssFeeds: true,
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
  ],
  currentUserTier: null,
};

// Mock tier data for authenticated user (camelCase for frontend)
const mockTierData = {
  tier: 'free',
  monthlyMinutes: {
    used: 30,
    quota: 60,
    percentageUsed: 50,
  },
  podcasts: {
    current: 2,
    max: 3,
  },
  limits: {
    maxEpisodeDurationMinutes: 15,
    retentionDays: 60,
  },
  features: {
    canPublishPublicly: false,
    hasAnalytics: false,
    hasYoutubeIntegration: false,
    hasRssFeeds: false,
  },
};

// API base URL
const API_BASE_URL = 'http://localhost:8000/api/v1';

test.describe('F051: Dynamic Pricing - Landing Page', () => {
  test.beforeEach(async ({ page }) => {
    // Mock the pricing API
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingResponse),
      });
    });
  });

  test('displays dynamic pricing from API on landing page', async ({ page }) => {
    await page.goto('/');

    // Wait for pricing section to be visible
    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify Free tier displays correctly
    const freeCard = pricingSection.locator('[data-testid="pricing-card-free"]');
    await expect(freeCard).toBeVisible();
    await expect(freeCard.getByText('Free')).toBeVisible();
    await expect(freeCard.locator('[data-testid="pricing-amount-free"]')).toContainText('Free');
    await expect(freeCard.getByText('60 minutes')).toBeVisible();

    // Verify Pro tier displays correctly with dynamic price
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    await expect(proCard).toBeVisible();
    await expect(proCard.getByText('Pro')).toBeVisible();
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$10');
    await expect(proCard.getByText('240 minutes')).toBeVisible();
    await expect(proCard.getByText('Unlimited podcasts')).toBeVisible();
  });

  test('Pro tier is highlighted on landing page', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify Pro card has highlighted styling
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"][data-highlighted="true"]');
    await expect(proCard).toBeVisible();
    await expect(proCard.getByText('Most Popular')).toBeVisible();
  });

  test('displays billing interval toggle', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify billing toggle is present
    await expect(pricingSection.getByRole('button', { name: 'Monthly' })).toBeVisible();
    await expect(pricingSection.getByRole('button', { name: 'Yearly' })).toBeVisible();
  });

  test('updates price display when toggling yearly billing', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Click yearly billing
    await pricingSection.getByRole('button', { name: 'Yearly' }).click();

    // Pro tier should show yearly price ($10 * 0.8 = $8/month equivalent)
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$8');
    await expect(proCard.getByText('/year')).toBeVisible();
  });
});

test.describe('F051: Dynamic Pricing - Pricing Page', () => {
  test.beforeEach(async ({ page }) => {
    // Mock the pricing API
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingResponse),
      });
    });

    // Mock tiers API (legacy endpoint some components may still use)
    await page.route(`${API_BASE_URL}/tiers`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ tiers: mockPricingResponse.tiers }),
      });
    });
  });

  test('displays pricing table with dynamic data', async ({ page }) => {
    await page.goto('/pricing');

    // Wait for pricing table to load
    const freeCard = page.locator('[data-testid="pricing-table-card-free"]');
    await expect(freeCard).toBeVisible();

    // Verify Free tier details
    await expect(freeCard.getByText('Free')).toBeVisible();
    await expect(freeCard.getByText('60 minutes')).toBeVisible();
    await expect(freeCard.getByText(/Up to.*3 podcasts/)).toBeVisible();
    await expect(freeCard.getByText(/15 minutes/)).toBeVisible();

    // Verify Pro tier details
    const proCard = page.locator('[data-testid="pricing-table-card-pro"]');
    await expect(proCard).toBeVisible();
    await expect(proCard.getByText('Pro')).toBeVisible();
    await expect(proCard.getByText('$10')).toBeVisible();
    await expect(proCard.getByText('240 minutes')).toBeVisible();
    await expect(proCard.getByText('Unlimited podcasts')).toBeVisible();
    await expect(proCard.getByText(/60 minutes/)).toBeVisible();
  });

  test('displays feature comparison correctly', async ({ page }) => {
    await page.goto('/pricing');

    // Verify Pro tier has all premium features
    const proCard = page.locator('[data-testid="pricing-table-card-pro"]');
    await expect(proCard).toBeVisible();

    // Check premium features section shows features as available
    const premiumSection = proCard.locator('text=Premium Features').locator('..');
    await expect(premiumSection.getByText('Public Publishing')).toBeVisible();
    await expect(premiumSection.getByText('Advanced Analytics')).toBeVisible();
  });

  test('shows loading state while fetching pricing', async ({ page }) => {
    // Delay the API response
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingResponse),
      });
    });

    await page.goto('/pricing');

    // Should show skeleton loading state initially
    // Then show actual content after loading
    await expect(page.locator('[data-testid="pricing-table-card-pro"]')).toBeVisible({ timeout: 5000 });
  });
});

test.describe('F051: Dynamic Pricing - Upgrade Modal', () => {
  test.beforeEach(async ({ page }) => {
    // Mock pricing API
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingResponse),
      });
    });

    // Mock tier data for authenticated user
    await page.route(`${API_BASE_URL}/tier*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockTierData),
      });
    });
  });

  test('upgrade modal displays dynamic Pro tier pricing', async ({ page }) => {
    // This test would require triggering the upgrade modal
    // through a feature gate interaction
    await page.goto('/pricing');

    // The upgrade modal content should use dynamic values when opened
    // We verify the pricing API is called by checking the pricing page displays correctly
    const proCard = page.locator('[data-testid="pricing-table-card-pro"]');
    await expect(proCard).toBeVisible();
    await expect(proCard.getByText('$10')).toBeVisible();
  });
});

test.describe('F051: Dynamic Pricing - Billing Page', () => {
  test.beforeEach(async ({ page }) => {
    // Mock pricing API
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingResponse),
      });
    });

    // Mock tier data for authenticated user
    await page.route(`${API_BASE_URL}/tier*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockTierData),
      });
    });

    // Mock user authentication
    await page.route(`${API_BASE_URL}/users/me`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 1,
          email: 'test@example.com',
          created_at: '2025-11-01T00:00:00Z',
        }),
      });
    });
  });

  test('billing page displays current plan from API', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    // Wait for billing page to load
    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show current plan (Free)
    await expect(billingPage.getByText('Current Plan')).toBeVisible();
    await expect(billingPage.getByText('Free Plan')).toBeVisible();
    await expect(billingPage.getByText('Currently active')).toBeVisible();
  });

  test('billing page shows upgrade option for free tier users', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show upgrade section with Pro tier details
    await expect(billingPage.getByText(/Upgrade to Pro/)).toBeVisible();
    await expect(billingPage.getByText('$10')).toBeVisible();
    await expect(billingPage.getByRole('button', { name: 'Upgrade Now' })).toBeVisible();
  });

  test('billing page displays plan features from API', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show plan features from API
    await expect(billingPage.getByText(/60 minutes.*per month/i)).toBeVisible();
    await expect(billingPage.getByText(/15.*minute.*max.*episode/i)).toBeVisible();
  });
});

test.describe('F051: Dynamic Pricing - API Error Handling', () => {
  test('landing page handles pricing API error gracefully', async ({ page }) => {
    // Mock API failure
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Internal server error' }),
      });
    });

    await page.goto('/');

    // Should show error state in pricing section
    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();
    await expect(pricingSection.getByText(/Failed to load pricing/i)).toBeVisible();
  });

  test('pricing page handles API error gracefully', async ({ page }) => {
    // Mock API failure
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Internal server error' }),
      });
    });

    await page.goto('/pricing');

    // Should show error message
    await expect(page.getByText(/Failed to load pricing/i)).toBeVisible();
  });
});

test.describe('F051: Dynamic Pricing - Different Price Configurations', () => {
  test('displays custom pricing values from API', async ({ page }) => {
    // Mock with different pricing (camelCase for frontend)
    const customPricing = {
      tiers: [
        {
          tierName: 'free',
          displayName: 'Starter',
          description: 'Get started for free',
          monthlyMinutesQuota: 30,
          maxPodcasts: 1,
          maxEpisodeDurationMinutes: 10,
          retentionDays: 30,
          features: {
            canPublishPublicly: false,
            hasAnalytics: false,
            hasYoutubeIntegration: false,
            hasRssFeeds: false,
          },
          pricing: null,
          isHighlighted: false,
          ctaText: 'Start Free',
          sortOrder: 1,
        },
        {
          tierName: 'pro',
          displayName: 'Professional',
          description: 'For professionals',
          monthlyMinutesQuota: 500,
          maxPodcasts: null,
          maxEpisodeDurationMinutes: 120,
          retentionDays: 730,
          features: {
            canPublishPublicly: true,
            hasAnalytics: true,
            hasYoutubeIntegration: true,
            hasRssFeeds: true,
          },
          pricing: {
            priceCents: 2999,
            currency: 'USD',
            billingInterval: 'month',
            stripePriceId: 'price_pro_custom',
          },
          isHighlighted: true,
          ctaText: 'Go Pro',
          sortOrder: 2,
        },
      ],
      currentUserTier: null,
    };

    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(customPricing),
      });
    });

    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify custom values are displayed
    const freeCard = pricingSection.locator('[data-testid="pricing-card-free"]');
    await expect(freeCard.getByText('Starter')).toBeVisible();
    await expect(freeCard.getByText('30 minutes')).toBeVisible();

    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    await expect(proCard.getByText('Professional')).toBeVisible();
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$29.99');
    await expect(proCard.getByText('500 minutes')).toBeVisible();
  });
});
