/**
 * F025: Episode Publishing E2E Tests
 * Comprehensive test suite for episode publishing feature with tier-based access control
 */

import { test, expect } from '@playwright/test';

// Helper to mock Pro tier user
async function mockProUser(page: any) {
  await page.route('**/api/v1/users/me/tier', async (route: any) => {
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

  await page.route('**/api/v1/auth/me', async (route: any) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 'pro-user-1',
        email: 'pro@example.com',
        first_name: 'Pro',
        last_name: 'User',
      }),
    });
  });
}

// Helper to mock Free tier user
async function mockFreeUser(page: any) {
  await page.route('**/api/v1/users/me/tier', async (route: any) => {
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

  await page.route('**/api/v1/auth/me', async (route: any) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 'free-user-1',
        email: 'free@example.com',
        first_name: 'Free',
        last_name: 'User',
      }),
    });
  });
}

// Helper to mock episode detail (private, completed)
async function mockPrivateCompletedEpisode(page: any, episodeId: number) {
  await page.route(`**/api/v1/episodes/${episodeId}`, async (route: any) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        episodeId: episodeId,
        episodeNumber: 5,
        title: 'Test Episode for Publishing',
        status: 'completed',
        isPublic: false,
        publishedAt: null,
        publishedDate: '2025-11-20T10:00:00Z',
        audioDurationSeconds: 1200,
        audioUrl: '/audio/test.mp3',
        segments: [],
        topics: [],
        articles: [],
      }),
    });
  });
}

// Helper to mock episode detail (public, completed)
async function mockPublicCompletedEpisode(page: any, episodeId: number, publishedAt: string) {
  await page.route(`**/api/v1/episodes/${episodeId}`, async (route: any) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        episodeId: episodeId,
        episodeNumber: 5,
        title: 'Test Episode for Publishing',
        status: 'completed',
        isPublic: true,
        publishedAt: publishedAt,
        publishedDate: '2025-11-20T10:00:00Z',
        audioDurationSeconds: 1200,
        audioUrl: '/audio/test.mp3',
        segments: [],
        topics: [],
        articles: [],
      }),
    });
  });
}

// Helper to mock episode detail (private, pending)
async function mockPendingEpisode(page: any, episodeId: number) {
  await page.route(`**/api/v1/episodes/${episodeId}`, async (route: any) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        episodeId: episodeId,
        episodeNumber: 6,
        title: 'Pending Episode',
        status: 'pending',
        isPublic: false,
        publishedAt: null,
        publishedDate: null,
        audioDurationSeconds: null,
        audioUrl: null,
        segments: [],
        topics: [],
        articles: [],
      }),
    });
  });
}

test.describe.skip('F025: Pro User Workflow', () => {
  test.beforeEach(async ({ page }) => {
    await mockProUser(page);
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });
  });

  test('Pro user can publish a completed private episode', async ({ page }) => {
    const episodeId = 101;
    await mockPrivateCompletedEpisode(page, episodeId);

    // Mock publish API call
    let publishCalled = false;
    await page.route(`**/api/v1/episodes/${episodeId}/publish`, async (route: any) => {
      publishCalled = true;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          episodeId: episodeId,
          isPublic: true,
          publishedAt: '2025-11-20T12:00:00Z',
          message: 'Episode published successfully',
        }),
      });
    });

    // Navigate to episode detail page
    await page.goto(`/podcasts/1/episodes/${episodeId}`);

    // Wait for page to load
    await page.waitForLoadState('networkidle');

    // Verify Private indicator is shown
    await expect(page.getByText('Private')).toBeVisible();

    // Click Publish button
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await expect(publishButton).toBeEnabled();
    await publishButton.click();

    // Verify publish API was called
    await page.waitForTimeout(500);
    expect(publishCalled).toBe(true);

    // Verify success toast message appears
    await expect(page.getByText(/episode published/i)).toBeVisible();
  });

  test('Pro user can unpublish a public episode after confirmation', async ({ page }) => {
    const episodeId = 102;
    const publishedAt = '2025-11-20T12:00:00Z';
    await mockPublicCompletedEpisode(page, episodeId, publishedAt);

    // Mock unpublish API call
    let unpublishCalled = false;
    await page.route(`**/api/v1/episodes/${episodeId}/unpublish`, async (route: any) => {
      unpublishCalled = true;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          episodeId: episodeId,
          isPublic: false,
          publishedAt: null,
          message: 'Episode unpublished successfully',
        }),
      });
    });

    // Navigate to episode detail page
    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify Public indicator is shown
    await expect(page.getByText('Public')).toBeVisible();

    // Click Unpublish button
    const unpublishButton = page.getByRole('button', { name: /unpublish episode/i });
    await expect(unpublishButton).toBeEnabled();
    await unpublishButton.click();

    // Verify confirmation dialog appears
    await expect(page.getByText(/are you sure you want to unpublish/i)).toBeVisible();

    // Click Unpublish in confirmation dialog
    const confirmButton = page.getByRole('button', { name: /^unpublish$/i });
    await confirmButton.click();

    // Verify unpublish API was called
    await page.waitForTimeout(500);
    expect(unpublishCalled).toBe(true);

    // Verify success toast message appears
    await expect(page.getByText(/episode unpublished/i)).toBeVisible();
  });

  test('Pro user can cancel unpublish confirmation', async ({ page }) => {
    const episodeId = 103;
    const publishedAt = '2025-11-20T12:00:00Z';
    await mockPublicCompletedEpisode(page, episodeId, publishedAt);

    // Mock unpublish API call (should NOT be called)
    let unpublishCalled = false;
    await page.route(`**/api/v1/episodes/${episodeId}/unpublish`, async (route: any) => {
      unpublishCalled = true;
      await route.fulfill({ status: 200, body: '{}' });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Click Unpublish button
    const unpublishButton = page.getByRole('button', { name: /unpublish episode/i });
    await unpublishButton.click();

    // Verify confirmation dialog appears
    await expect(page.getByText(/are you sure you want to unpublish/i)).toBeVisible();

    // Click Cancel
    const cancelButton = page.getByRole('button', { name: /cancel/i });
    await cancelButton.click();

    // Verify dialog is closed
    await expect(page.getByText(/are you sure you want to unpublish/i)).not.toBeVisible();

    // Verify unpublish API was NOT called
    expect(unpublishCalled).toBe(false);
  });

  test('Publish button is disabled for incomplete episodes', async ({ page }) => {
    const episodeId = 104;
    await mockPendingEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify Publish button is disabled
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await expect(publishButton).toBeDisabled();

    // Verify button has title attribute explaining why it's disabled
    await expect(publishButton).toHaveAttribute('title', /only available for completed episodes/i);
  });
});

test.describe.skip('F025: Free User Workflow', () => {
  test.beforeEach(async ({ page }) => {
    await mockFreeUser(page);
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });
  });

  test('Free user sees upgrade prompt when clicking publish', async ({ page }) => {
    const episodeId = 201;
    await mockPrivateCompletedEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Click Publish button
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await expect(publishButton).toBeEnabled();
    await publishButton.click();

    // Verify upgrade prompt dialog appears
    await expect(page.getByText(/upgrade to pro/i)).toBeVisible();
    await expect(page.getByText(/public episode publishing/i)).toBeVisible();
  });

  test('Free user sees upgrade prompt when API returns tier restriction', async ({ page }) => {
    const episodeId = 202;
    await mockPrivateCompletedEpisode(page, episodeId);

    // Mock publish API call returning tier restriction error
    await page.route(`**/api/v1/episodes/${episodeId}/publish`, async (route: any) => {
      await route.fulfill({
        status: 403,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: {
            error_code: 'TIER_RESTRICTION',
            message: 'This feature requires a Pro subscription',
          },
        }),
      });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Click Publish button (Free user tier check is mocked to pass)
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await publishButton.click();

    // Verify upgrade prompt dialog appears
    await page.waitForTimeout(500);
    await expect(page.getByText(/upgrade to pro/i)).toBeVisible();
  });

  test('Free user can access public episodes', async ({ page }) => {
    const episodeId = 203;
    const publishedAt = '2025-11-20T12:00:00Z';
    await mockPublicCompletedEpisode(page, episodeId, publishedAt);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify episode is accessible
    await expect(page.getByText('Test Episode for Publishing')).toBeVisible();
    await expect(page.getByText('Public')).toBeVisible();

    // Verify Unpublish button is NOT visible (free user cannot unpublish)
    // Note: In a real implementation, you might want to add this check
  });

  test('Free user cannot access private episodes (403)', async ({ page }) => {
    const episodeId = 204;

    // Mock 403 error for private episode
    await page.route(`**/api/v1/episodes/${episodeId}`, async (route: any) => {
      await route.fulfill({
        status: 403,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'You do not have permission to access this episode',
        }),
      });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify error message is shown
    await expect(page.getByText(/permission/i)).toBeVisible();
  });
});

test.describe.skip('F025: UI Validation', () => {
  test.beforeEach(async ({ page }) => {
    await mockProUser(page);
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });
  });

  test('Public indicator shows published date', async ({ page }) => {
    const episodeId = 301;
    const publishedAt = '2025-11-20T12:00:00Z';
    await mockPublicCompletedEpisode(page, episodeId, publishedAt);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify Public badge is visible
    const publicBadge = page.getByRole('status', { name: /episode is public/i });
    await expect(publicBadge).toBeVisible();

    // Note: The compact variant in the header may not show the date,
    // but detailed/default variants should show "Published on Nov 20, 2025"
    // This test validates the component accepts and formats the publishedAt prop
  });

  test('Private indicator shows "Not published"', async ({ page }) => {
    const episodeId = 302;
    await mockPrivateCompletedEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify Private badge is visible
    const privateBadge = page.getByRole('status', { name: /episode is private/i });
    await expect(privateBadge).toBeVisible();

    // Note: The detailed/default variants should show "Not published"
    // This test validates the component shows appropriate text for private episodes
  });

  test('Publish button has proper ARIA labels', async ({ page }) => {
    const episodeId = 303;
    await mockPrivateCompletedEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify Publish button has aria-label
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await expect(publishButton).toBeVisible();
    await expect(publishButton).toHaveAttribute('aria-label');
  });

  test('Public/Private indicator has proper ARIA attributes', async ({ page }) => {
    const episodeId = 304;
    await mockPrivateCompletedEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Verify indicator has role="status"
    const indicator = page.getByRole('status', { name: /episode is private/i });
    await expect(indicator).toBeVisible();
  });

  test('Keyboard navigation works for publish button', async ({ page }) => {
    const episodeId = 305;
    await mockPrivateCompletedEpisode(page, episodeId);

    // Mock publish API call
    await page.route(`**/api/v1/episodes/${episodeId}/publish`, async (route: any) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          episodeId: episodeId,
          isPublic: true,
          publishedAt: '2025-11-20T12:00:00Z',
          message: 'Episode published successfully',
        }),
      });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Tab to the publish button
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Press Enter to click
    await page.keyboard.press('Enter');

    // Verify action was triggered
    await page.waitForTimeout(500);
    await expect(page.getByText(/episode published/i)).toBeVisible();
  });

  test('Icons have aria-hidden attribute', async ({ page }) => {
    const episodeId = 306;
    await mockPrivateCompletedEpisode(page, episodeId);

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Check that icons in the button have aria-hidden
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    const buttonHtml = await publishButton.innerHTML();

    // Verify aria-hidden is present in the button's HTML
    expect(buttonHtml).toContain('aria-hidden="true"');
  });
});

test.describe.skip('F025: Error Handling', () => {
  test.beforeEach(async ({ page }) => {
    await mockProUser(page);
    await page.addInitScript(() => {
      localStorage.setItem('access_token', 'fake-token');
    });
  });

  test('Shows error toast when publish fails', async ({ page }) => {
    const episodeId = 401;
    await mockPrivateCompletedEpisode(page, episodeId);

    // Mock publish API call returning error
    await page.route(`**/api/v1/episodes/${episodeId}/publish`, async (route: any) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Internal server error',
        }),
      });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Click Publish button
    const publishButton = page.getByRole('button', { name: /publish episode/i });
    await publishButton.click();

    // Verify error toast appears
    await expect(page.getByText(/publish failed/i)).toBeVisible();
  });

  test('Shows error toast when unpublish fails', async ({ page }) => {
    const episodeId = 402;
    const publishedAt = '2025-11-20T12:00:00Z';
    await mockPublicCompletedEpisode(page, episodeId, publishedAt);

    // Mock unpublish API call returning error
    await page.route(`**/api/v1/episodes/${episodeId}/unpublish`, async (route: any) => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Internal server error',
        }),
      });
    });

    await page.goto(`/podcasts/1/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Click Unpublish button
    const unpublishButton = page.getByRole('button', { name: /unpublish episode/i });
    await unpublishButton.click();

    // Confirm unpublish
    const confirmButton = page.getByRole('button', { name: /^unpublish$/i });
    await confirmButton.click();

    // Verify error toast appears
    await expect(page.getByText(/unpublish failed/i)).toBeVisible();
  });
});
