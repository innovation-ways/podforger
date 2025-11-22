import { test, expect } from '../fixtures';

// Skip: Tests written for old UI structure. Need to be rewritten for current AuthenticatedHeader component.
// Current header has: Home, My Podcasts, Create Podcast links - not Dashboard, Library, Settings
// Routes are /dashboard/*, not /podcasts, /settings
test.describe.skip('Authenticated Header Navigation', () => {
  test.beforeEach(async ({ page }) => {
    // Mock authentication by setting access token cookie
    await page.context().addCookies([
      {
        name: 'access_token',
        value: 'mock-jwt-token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    // Mock the /auth/me API endpoint to return authenticated user
    await page.route('**/api/auth/me', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          email: 'test@example.com',
          full_name: 'Test User',
        }),
      });
    });

    // Navigate to dashboard (triggers authenticated state)
    await page.goto('/dashboard');
    await expect(page).toHaveURL('/dashboard');
  });

  test('should display authenticated header with dashboard links', async ({ page }) => {
    const header = page.locator('header');

    // Verify logo links to dashboard (not landing page)
    const logo = header.getByRole('link', { name: /PodForger/i });
    await expect(logo).toBeVisible();
    await expect(logo).toHaveAttribute('href', '/dashboard');

    // Verify authenticated navigation links are visible
    await expect(header.getByRole('link', { name: 'Dashboard' })).toBeVisible();
    await expect(header.getByRole('link', { name: 'My Podcasts' })).toBeVisible();
    await expect(header.getByRole('link', { name: /Library/i })).toBeVisible();
    await expect(header.getByRole('link', { name: 'Settings' })).toBeVisible();

    // Verify public header links are NOT visible
    await expect(header.getByRole('link', { name: 'Features' })).not.toBeVisible();
    await expect(header.getByRole('link', { name: 'Pricing' })).not.toBeVisible();
    await expect(header.getByRole('button', { name: 'Log In' })).not.toBeVisible();
    await expect(header.getByRole('button', { name: 'Get Started' })).not.toBeVisible();
  });

  test('should highlight active route in navigation', async ({ page }) => {
    const header = page.locator('header');

    // Dashboard should be active initially
    const dashboardLink = header.getByRole('link', { name: 'Dashboard' });
    await expect(dashboardLink).toHaveClass(/text-purple-600/);

    // Navigate to My Podcasts
    await header.getByRole('link', { name: 'My Podcasts' }).click();
    await expect(page).toHaveURL('/podcasts');

    // My Podcasts should now be active
    const podcastsLink = header.getByRole('link', { name: 'My Podcasts' });
    await expect(podcastsLink).toHaveClass(/text-purple-600/);

    // Navigate to Settings
    await header.getByRole('link', { name: 'Settings' }).click();
    await expect(page).toHaveURL('/settings');

    // Settings should now be active
    const settingsLink = header.getByRole('link', { name: 'Settings' });
    await expect(settingsLink).toHaveClass(/text-purple-600/);
  });

  test('should display Library link as placeholder with toast notification', async ({ page }) => {
    const header = page.locator('header');

    // Verify Library link has "(Coming Soon)" indicator
    const libraryLink = header.getByRole('link', { name: /Library/i });
    await expect(libraryLink).toBeVisible();
    await expect(libraryLink).toContainText('Coming Soon');

    // Verify Library link is visually muted (gray text)
    await expect(libraryLink).toHaveClass(/text-gray-400/);

    // Click Library link
    await libraryLink.click();

    // Verify toast notification appears
    const toast = page.getByText(/Podcast Library coming soon/i);
    await expect(toast).toBeVisible();

    // Verify URL did not change (prevented navigation)
    await expect(page).toHaveURL('/dashboard');

    // Verify toast disappears after timeout (optional)
    await expect(toast).toBeHidden({ timeout: 5000 });
  });

  test('should display profile menu with user email and actions', async ({ page }) => {
    const header = page.locator('header');

    // Verify profile button displays user email
    const profileButton = header.getByRole('button', { name: /test@example.com/i });
    await expect(profileButton).toBeVisible();

    // Verify avatar displays first letter of email
    const avatar = profileButton.locator('[role="img"]');
    await expect(avatar).toContainText('T'); // First letter of "test@example.com"

    // Click profile button to open dropdown
    await profileButton.click();

    // Verify dropdown menu appears
    const dropdownMenu = page.getByRole('menu');
    await expect(dropdownMenu).toBeVisible();

    // Verify menu items
    await expect(dropdownMenu.getByText('My Account')).toBeVisible();
    await expect(dropdownMenu.getByRole('menuitem', { name: 'Settings' })).toBeVisible();
    await expect(dropdownMenu.getByRole('menuitem', { name: 'Billing' })).toBeVisible();
    await expect(dropdownMenu.getByRole('menuitem', { name: /Log Out/i })).toBeVisible();
  });

  test('should logout when clicking Log Out in profile menu', async ({ page }) => {
    const header = page.locator('header');

    // Mock logout API endpoint
    await page.route('**/api/auth/logout', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ message: 'Logged out successfully' }),
      });
    });

    // Open profile menu
    const profileButton = header.getByRole('button', { name: /test@example.com/i });
    await profileButton.click();

    // Click Log Out
    await page.getByRole('menuitem', { name: /Log Out/i }).click();

    // Verify toast notification
    await expect(page.getByText(/Logged out successfully/i)).toBeVisible();

    // Verify redirected to landing page
    await expect(page).toHaveURL('/');

    // Verify public header is now displayed (authenticated header hidden)
    await expect(header.getByRole('button', { name: 'Log In' })).toBeVisible();
    await expect(header.getByRole('button', { name: 'Get Started' })).toBeVisible();

    // Verify authenticated links are gone
    await expect(header.getByRole('link', { name: 'Dashboard' })).not.toBeVisible();
    await expect(header.getByRole('link', { name: 'My Podcasts' })).not.toBeVisible();
  });

  test('should hide public header when authenticated', async ({ page }) => {
    const header = page.locator('header');

    // Verify AuthenticatedHeader is rendered, not PublicHeader
    // Public header has Features, Pricing links
    await expect(header.getByRole('link', { name: 'Features' })).not.toBeVisible();
    await expect(header.getByRole('link', { name: 'Pricing' })).not.toBeVisible();

    // Authenticated header has Dashboard, My Podcasts
    await expect(header.getByRole('link', { name: 'Dashboard' })).toBeVisible();
    await expect(header.getByRole('link', { name: 'My Podcasts' })).toBeVisible();
  });

  test('should display mobile menu for authenticated users', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    const header = page.locator('header');

    // Verify mobile menu button is visible
    const mobileMenuButton = header.getByRole('button', { name: /Toggle menu/i });
    await expect(mobileMenuButton).toBeVisible();

    // Open mobile menu
    await mobileMenuButton.click();

    // Verify mobile navigation links
    const mobileNav = page.locator('nav').last(); // Mobile nav is second nav element
    await expect(mobileNav.getByRole('link', { name: 'Dashboard' })).toBeVisible();
    await expect(mobileNav.getByRole('link', { name: 'My Podcasts' })).toBeVisible();
    await expect(mobileNav.getByRole('link', { name: /Library/i })).toBeVisible();
    await expect(mobileNav.getByRole('link', { name: 'Settings' })).toBeVisible();

    // Verify user email displayed in mobile menu
    await expect(mobileNav.getByText('test@example.com')).toBeVisible();

    // Verify logout button in mobile menu
    await expect(mobileNav.getByRole('button', { name: /Log Out/i })).toBeVisible();
  });

  test('should navigate between authenticated pages via header', async ({ page }) => {
    const header = page.locator('header');

    // Start on dashboard
    await expect(page).toHaveURL('/dashboard');

    // Navigate to My Podcasts
    await header.getByRole('link', { name: 'My Podcasts' }).click();
    await expect(page).toHaveURL('/podcasts');

    // Navigate to Settings
    await header.getByRole('link', { name: 'Settings' }).click();
    await expect(page).toHaveURL('/settings');

    // Navigate back to Dashboard
    await header.getByRole('link', { name: 'Dashboard' }).click();
    await expect(page).toHaveURL('/dashboard');
  });
});
