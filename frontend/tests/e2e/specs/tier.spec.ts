/**
 * E2E Tests for Tier Feature Gating
 *
 * Tests complete user flows for Free vs Pro tier access
 */
import { test, expect } from '@playwright/test';

test.describe('Tier Feature Gating - Free User', () => {
  test.beforeEach(async ({ page }) => {
    // Mock Free tier user authentication
    await page.route('**/api/v1/users/me/tier', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          current_tier: {
            tier_name: 'free',
            display_name: 'Free',
          },
          features: {
            can_publish_publicly: false,
            has_analytics: false,
            has_youtube_integration: false,
            has_rss_feeds: false,
          },
        }),
      });
    });

    await page.route('**/api/v1/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'user-1',
          email: 'free@example.com',
          first_name: 'Free',
          last_name: 'User',
        }),
      });
    });
  });

  test('Free user sees locked analytics page', async ({ page }) => {
    // Set auth token
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });

    await page.goto('/usage');

    // Should see LockedFeature component
    await expect(page.getByText('Advanced Analytics')).toBeVisible();
    await expect(page.getByText('Upgrade to Pro to Unlock')).toBeVisible();

    // Should NOT see the actual analytics content
    await expect(
      page.getByText('Detailed usage analytics coming in Module 3B')
    ).not.toBeVisible();
  });

  test('Free user can click upgrade button', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });

    await page.goto('/usage');

    // Click upgrade button on locked feature
    const upgradeButton = page.getByRole('button', {
      name: /upgrade to pro to unlock/i,
    });
    await upgradeButton.click();

    // Should open upgrade modal (requires UpgradeModal component in layout)
    // For now, just verify button is clickable
    await expect(upgradeButton).toBeVisible();
  });
});

test.describe('Tier Feature Gating - Pro User', () => {
  test.beforeEach(async ({ page }) => {
    // Mock Pro tier user authentication
    await page.route('**/api/v1/users/me/tier', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          current_tier: {
            tier_name: 'pro',
            display_name: 'Pro',
          },
          features: {
            can_publish_publicly: true,
            has_analytics: true,
            has_youtube_integration: true,
            has_rss_feeds: true,
          },
        }),
      });
    });

    await page.route('**/api/v1/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: 'user-2',
          email: 'pro@example.com',
          first_name: 'Pro',
          last_name: 'User',
        }),
      });
    });
  });

  test('Pro user sees analytics page content', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });

    await page.goto('/usage');

    // Should see the actual analytics content
    await expect(page.getByText('Usage Analytics')).toBeVisible();

    // Should NOT see locked feature
    await expect(page.getByText('Upgrade to Pro to Unlock')).not.toBeVisible();
  });
});

test.describe('Pricing Page', () => {
  test('displays tier comparison for anonymous users', async ({ page }) => {
    await page.route('**/api/v1/tiers', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          tiers: [
            {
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
            },
            {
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
            },
          ],
        }),
      });
    });

    await page.goto('/pricing');

    // Should display both tiers
    await expect(page.getByText('Free')).toBeVisible();
    await expect(page.getByText('Pro')).toBeVisible();

    // Should show feature comparison
    await expect(page.getByText('Public Publishing')).toBeVisible();
    await expect(page.getByText('Advanced Analytics')).toBeVisible();
    await expect(page.getByText('YouTube Integration')).toBeVisible();
    await expect(page.getByText('RSS Feed Generation')).toBeVisible();

    // Should show FAQ accordion
    await expect(
      page.getByText('Frequently Asked Questions')
    ).toBeVisible();
  });

  test('FAQ accordion is interactive', async ({ page }) => {
    await page.route('**/api/v1/tiers', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ tiers: [] }),
      });
    });

    await page.goto('/pricing');

    // FAQ should be visible
    const faqQuestion = page.getByText('Can I upgrade or downgrade my plan anytime?');
    await expect(faqQuestion).toBeVisible();

    // Click to expand
    await faqQuestion.click();

    // Answer should become visible
    await expect(
      page.getByText(/You can upgrade to Pro at any time/i)
    ).toBeVisible();
  });
});

test.describe('Accessibility', () => {
  test('LockedFeature has proper ARIA labels', async ({ page }) => {
    await page.route('**/api/v1/users/me/tier', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          current_tier: { tier_name: 'free' },
          features: { has_analytics: false },
        }),
      });
    });

    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });

    await page.goto('/usage');

    // Verify button has accessible name
    const upgradeButton = page.getByRole('button', {
      name: /upgrade to pro to unlock/i,
    });
    await expect(upgradeButton).toBeVisible();
  });
});
