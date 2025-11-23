/**
 * E2E Tests for Tier Feature Gating
 *
 * Tests complete user flows for Free vs Pro tier access
 * Note: These tests mock the tier API to simulate different user tiers
 */
import { test, expect } from '../fixtures';

test.describe('Pricing Page', () => {
  test('displays pricing page with tiers', async ({ page }) => {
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
    await expect(page.getByText('Free').first()).toBeVisible();
    await expect(page.getByText('Pro').first()).toBeVisible();

    // Should show feature comparison (Premium Features section)
    await expect(page.getByText('Public Publishing').first()).toBeVisible();
    await expect(page.getByText('Advanced Analytics').first()).toBeVisible();
  });

  test('FAQ section is visible on pricing page', async ({ page }) => {
    await page.route('**/api/v1/tiers', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ tiers: [] }),
      });
    });

    await page.goto('/pricing');

    // FAQ should be visible
    await expect(
      page.getByText('Frequently Asked Questions')
    ).toBeVisible();

    // FAQ questions should be visible
    await expect(page.getByText('Can I upgrade or downgrade my plan anytime?')).toBeVisible();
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

    // Find the first FAQ question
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
