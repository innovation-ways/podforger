/**
 * E2E Tests for F082: Annual Subscription
 *
 * Tests that annual billing toggle and pricing displays work correctly
 * across the application.
 */
import { test, expect, fixtures } from '../fixtures';

// Mock pricing data with annual pricing (camelCase for frontend)
const mockPricingWithAnnual = {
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
      annualPricing: null,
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
        planGroupId: 1,
      },
      annualPricing: {
        priceCents: 10000,
        currency: 'USD',
        billingInterval: 'year',
        stripePriceId: 'price_pro_annual',
        planGroupId: 1,
        monthlyCostCents: 833,
        savingsPercent: 17,
        savingsCents: 2000,
      },
      isHighlighted: true,
      ctaText: 'Upgrade to Pro',
      sortOrder: 2,
    },
  ],
  currentUserTier: null,
};

// API base URL
const API_BASE_URL = 'http://localhost:8000/api/v1';

test.describe('F082: Annual Subscription - Landing Page', () => {
  test.beforeEach(async ({ page }) => {
    // Mock the pricing API with annual pricing
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingWithAnnual),
      });
    });
  });

  test('pricing page shows billing toggle', async ({ page }) => {
    await page.goto('/');

    // Wait for pricing section
    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify toggle components
    await expect(page.getByTestId('billing-interval-toggle')).toBeVisible();
    await expect(page.getByText('Monthly')).toBeVisible();
    await expect(page.getByText('Annual')).toBeVisible();
  });

  test('displays savings badge in toggle', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Verify savings badge shows 17%
    await expect(page.getByTestId('billing-savings-badge')).toBeVisible();
    await expect(page.getByTestId('billing-savings-badge')).toContainText('Save 17%');
  });

  test('toggle switches to annual pricing', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Initially shows monthly price ($10)
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$10');

    // Click the toggle to switch to annual
    await page.getByTestId('billing-interval-switch').click();

    // Now shows monthly equivalent of annual ($8.33)
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$8');
  });

  test('annual pricing shows monthly equivalent', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();

    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');

    // Should show "billed annually"
    await expect(proCard.getByText(/billed annually/)).toBeVisible();
  });

  test('annual pricing shows total annual cost', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();

    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');

    // Should show total annual cost ($100/year)
    await expect(proCard.getByText(/\$100\/year/)).toBeVisible();
  });

  test('annual card shows savings badge', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();

    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');

    // Should show savings badge with $20 savings
    await expect(proCard.getByTestId('pricing-savings-pro')).toBeVisible();
    await expect(proCard.getByTestId('pricing-savings-pro')).toContainText('Save $20/year');
  });

  test('toggle back to monthly restores monthly prices', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');

    // Initially monthly
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$10');

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$8');

    // Switch back to monthly
    await page.getByTestId('billing-interval-switch').click();
    await expect(proCard.locator('[data-testid="pricing-amount-pro"]')).toContainText('$10');
  });

  test('free tier shows no annual option', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();

    // Free tier should still show "Free"
    const freeCard = pricingSection.locator('[data-testid="pricing-card-free"]');
    await expect(freeCard.locator('[data-testid="pricing-amount-free"]')).toContainText('Free');

    // No savings badge for free tier
    await expect(freeCard.locator('[data-testid="pricing-savings-free"]')).not.toBeVisible();
  });

  test('annual CTA link includes interval parameter', async ({ page }) => {
    await page.goto('/');

    const pricingSection = page.locator('#pricing');
    await expect(pricingSection).toBeVisible();

    // Switch to annual
    await page.getByTestId('billing-interval-switch').click();

    // Pro card CTA should have interval=year
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    const ctaLink = proCard.getByRole('link', { name: /Upgrade to Pro/i });
    await expect(ctaLink).toHaveAttribute('href', /interval=year/);
  });
});

test.describe('F082: Annual Subscription - Billing Settings', () => {
  // Mock tier data for a monthly subscriber
  const mockMonthlyTierData = {
    tier: 'pro',
    monthlyMinutes: {
      used: 100,
      quota: 240,
      percentageUsed: 42,
    },
    podcasts: {
      current: 5,
      max: null,
    },
    limits: {
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
    },
    features: {
      canPublishPublicly: true,
      hasAnalytics: true,
      hasYoutubeIntegration: true,
      hasRssFeeds: true,
    },
  };

  test.beforeEach(async ({ page }) => {
    // Mock pricing API with annual pricing
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingWithAnnual),
      });
    });

    // Mock tier data for pro monthly subscriber
    await page.route(`${API_BASE_URL}/tier*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockMonthlyTierData),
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

  test('monthly subscriber sees switch to annual option', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show "Switch to Annual Billing" section
    await expect(billingPage.getByText('Switch to Annual Billing')).toBeVisible();
    await expect(billingPage.getByRole('button', { name: /Switch to Annual/i })).toBeVisible();
  });

  test('monthly subscriber sees savings info', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show savings percentage
    await expect(billingPage.getByText(/Save 17%/)).toBeVisible();

    // Should show savings amount
    await expect(billingPage.getByText(/Save \$20/)).toBeVisible();
  });

  test('billing page shows Monthly badge for monthly subscriber', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show "Monthly" badge
    await expect(billingPage.getByText('Monthly')).toBeVisible();
  });
});

test.describe('F082: Annual Subscription - Annual Subscriber', () => {
  // Mock tier data for an annual subscriber
  const mockAnnualTierData = {
    tier: 'pro',
    monthlyMinutes: {
      used: 100,
      quota: 240,
      percentageUsed: 42,
    },
    podcasts: {
      current: 5,
      max: null,
    },
    limits: {
      maxEpisodeDurationMinutes: 60,
      retentionDays: 365,
    },
    features: {
      canPublishPublicly: true,
      hasAnalytics: true,
      hasYoutubeIntegration: true,
      hasRssFeeds: true,
    },
  };

  // Mock pricing with annual as current (simulating annual subscriber)
  const mockPricingAnnualCurrent = {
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
        annualPricing: null,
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
        // Annual as current billing
        pricing: {
          priceCents: 10000,
          currency: 'USD',
          billingInterval: 'year',
          stripePriceId: 'price_pro_annual',
          planGroupId: 1,
        },
        annualPricing: null,
        isHighlighted: true,
        ctaText: 'Your Plan',
        sortOrder: 2,
      },
    ],
    currentUserTier: 'pro',
  };

  test.beforeEach(async ({ page }) => {
    // Mock pricing API with annual as current
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingAnnualCurrent),
      });
    });

    // Mock tier data for annual subscriber
    await page.route(`${API_BASE_URL}/tier*`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockAnnualTierData),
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

  test('annual subscriber sees Annual badge', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show "Annual" badge
    await expect(billingPage.getByText('Annual')).toBeVisible();
  });

  test('annual subscriber sees schedule switch to monthly option', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show "Switch to Monthly Billing" section
    await expect(billingPage.getByText('Switch to Monthly Billing')).toBeVisible();
    await expect(billingPage.getByRole('button', { name: /Schedule Switch/i })).toBeVisible();
  });

  test('annual subscriber sees period end message', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Should show message about change taking effect at period end
    await expect(billingPage.getByText(/end of your current annual period/)).toBeVisible();
  });
});

test.describe('F082: Billing Interval Switch API - URL Fix Verification', () => {
  /**
   * Tests to verify the billing interval switch API calls the correct URL.
   *
   * Bug fixed: Frontend was calling /subscriptions/switch-interval
   * but backend expects /billing/subscriptions/switch-interval
   * (router has prefix="/billing")
   */

  // Mock tier data for a monthly subscriber
  const mockMonthlyTierData = {
    tier: 'pro',
    monthlyMinutes: { used: 100, quota: 240, percentageUsed: 42 },
    podcasts: { current: 5, max: null },
    limits: { maxEpisodeDurationMinutes: 60, retentionDays: 365 },
    features: {
      canPublishPublicly: true,
      hasAnalytics: true,
      hasYoutubeIntegration: true,
      hasRssFeeds: true,
    },
  };

  test.beforeEach(async ({ page }) => {
    // Login first using demo user credentials (seeded in database)
    await fixtures.loginAs(page, 'demo@podforger.dev', 'demo123');

    // Mock pricing API with annual pricing
    await page.route(`${API_BASE_URL}/pricing`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockPricingWithAnnual),
      });
    });

    // Mock tier data for pro monthly subscriber
    await page.route(`${API_BASE_URL}/users/me/tier`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockMonthlyTierData),
      });
    });

    // Mock packages API
    await page.route(`${API_BASE_URL}/billing/packages`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ packages: [] }),
      });
    });

    // Mock all other required APIs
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

    await page.route(`${API_BASE_URL}/users/me/preferences`, async (route) => {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) });
    });

    await page.route(`${API_BASE_URL}/users/me/avatar/info`, async (route) => {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({}) });
    });

    await page.route(`${API_BASE_URL}/users/me/monthly-stats`, async (route) => {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({
        podcasts: 1, episodes: 5, minutes: 100
      }) });
    });

    await page.route(`${API_BASE_URL}/subscriptions/unread-count`, async (route) => {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ count: 0 }) });
    });

    await page.route(`${API_BASE_URL}/users/me/quota/balance`, async (route) => {
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({
        total_minutes: 240, used_minutes: 100, remaining_minutes: 140
      }) });
    });
  });

  test('switch to annual calls correct API endpoint', async ({ page }) => {
    /**
     * Verifies the bug fix: API calls /billing/subscriptions/switch-interval
     * NOT /subscriptions/switch-interval
     */
    let switchApiCalled = false;
    let requestUrl = '';

    // Intercept the switch-interval API call
    await page.route(`${API_BASE_URL}/billing/subscriptions/switch-interval`, async (route) => {
      switchApiCalled = true;
      requestUrl = route.request().url();
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          message: 'Switched to annual billing',
          effective_date: new Date().toISOString(),
          prorated_amount_cents: -500,
          new_price_cents: 10000,
          new_interval: 'year',
        }),
      });
    });

    // Also intercept the OLD incorrect URL to verify it's NOT being called
    let oldUrlCalled = false;
    await page.route(`${API_BASE_URL}/subscriptions/switch-interval`, async (route) => {
      oldUrlCalled = true;
      await route.fulfill({ status: 405, contentType: 'application/json', body: JSON.stringify({ detail: 'Method Not Allowed' }) });
    });

    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    // Click switch to annual button
    const switchButton = page.getByRole('button', { name: /Switch to Annual/i });
    await expect(switchButton).toBeVisible({ timeout: 5000 });

    // Handle the confirmation dialog
    page.on('dialog', async (dialog) => {
      await dialog.accept();
    });

    await switchButton.click();

    // Wait for API call
    await page.waitForTimeout(2000);

    // Verify the correct URL was called
    expect(switchApiCalled).toBe(true);
    expect(requestUrl).toContain('/billing/subscriptions/switch-interval');

    // Verify the old incorrect URL was NOT called
    expect(oldUrlCalled).toBe(false);
  });

  test('switch API sends correct request body', async ({ page }) => {
    let requestBody: unknown = null;

    await page.route(`${API_BASE_URL}/billing/subscriptions/switch-interval`, async (route) => {
      requestBody = JSON.parse(route.request().postData() || '{}');
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          message: 'Switched to annual billing',
          effective_date: new Date().toISOString(),
          prorated_amount_cents: -500,
          new_price_cents: 10000,
          new_interval: 'year',
        }),
      });
    });

    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    const switchButton = page.getByRole('button', { name: /Switch to Annual/i });
    await expect(switchButton).toBeVisible({ timeout: 5000 });

    page.on('dialog', async (dialog) => {
      await dialog.accept();
    });

    await switchButton.click();
    await page.waitForTimeout(2000);

    // Verify request body
    expect(requestBody).toBeDefined();
    expect((requestBody as { target_interval?: string }).target_interval).toBe('year');
  });

  test('switch API error shows error toast notification', async ({ page }) => {
    await page.route(`${API_BASE_URL}/billing/subscriptions/switch-interval`, async (route) => {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Already on annual billing' }),
      });
    });

    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    const switchButton = page.getByRole('button', { name: /Switch to Annual/i });
    await expect(switchButton).toBeVisible({ timeout: 5000 });

    page.on('dialog', async (dialog) => {
      await dialog.accept();
    });

    await switchButton.click();

    // Verify error toast appears (Sonner toast)
    await expect(page.getByText(/Failed to switch billing interval/i)).toBeVisible({ timeout: 5000 });

    // Page should still be on billing settings (not redirected)
    await expect(page).toHaveURL(/\/dashboard\/settings\/billing/);
  });

  test('successful switch shows success toast notification', async ({ page }) => {
    /**
     * Verifies the bug fix: Success toast is shown after successful switch
     * and data is refreshed via query invalidation.
     */
    await page.route(`${API_BASE_URL}/billing/subscriptions/switch-interval`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          message: 'Successfully switched to annual billing with proration credit applied.',
          effective_date: new Date().toISOString(),
          amount_due_cents: 9000,
          new_price_cents: 10000,
          new_interval: 'year',
          stripe_status: 'active',
          payment_status: 'paid',
          invoice_id: 'in_test123',
          database_updated: false,
          webhook_pending: true,
        }),
      });
    });

    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    const switchButton = page.getByRole('button', { name: /Switch to Annual/i });
    await expect(switchButton).toBeVisible({ timeout: 5000 });

    page.on('dialog', async (dialog) => {
      await dialog.accept();
    });

    await switchButton.click();

    // Verify success toast appears (Sonner toast)
    await expect(page.getByText(/Billing interval updated/i)).toBeVisible({ timeout: 5000 });
    // Verify the description message is shown
    await expect(page.getByText(/Successfully switched to annual billing/i)).toBeVisible({ timeout: 5000 });
  });

  test('switch button shows loading state during API call', async ({ page }) => {
    /**
     * Verifies the button shows "Switching..." during the API call.
     */
    let resolveRoute: (() => void) | null = null;
    const routePromise = new Promise<void>((resolve) => {
      resolveRoute = resolve;
    });

    await page.route(`${API_BASE_URL}/billing/subscriptions/switch-interval`, async (route) => {
      // Wait before fulfilling to allow us to check loading state
      await page.waitForTimeout(500);
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          message: 'Switched to annual billing',
          effective_date: new Date().toISOString(),
          new_price_cents: 10000,
          new_interval: 'year',
          database_updated: false,
          webhook_pending: true,
        }),
      });
      resolveRoute?.();
    });

    await page.goto('/dashboard/settings/billing');

    const billingPage = page.locator('[data-testid="billing-page"]');
    await expect(billingPage).toBeVisible({ timeout: 10000 });

    const switchButton = page.getByRole('button', { name: /Switch to Annual/i });
    await expect(switchButton).toBeVisible({ timeout: 5000 });

    page.on('dialog', async (dialog) => {
      await dialog.accept();
    });

    await switchButton.click();

    // Verify loading state appears
    await expect(page.getByText(/Switching\.\.\./i)).toBeVisible({ timeout: 2000 });

    // Wait for the route to complete
    await routePromise;
  });
});
