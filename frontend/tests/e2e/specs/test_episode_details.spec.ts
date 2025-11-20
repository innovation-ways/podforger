import { test, expect } from '@playwright/test';

test('Episode details page test', async ({ page }) => {
  // Step 1: Navigate to login page
  console.log('Step 1: Navigating to login page...');
  await page.goto('http://localhost:3000/login');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);

  // Step 2: Login
  console.log('Step 2: Logging in...');
  const emailInput = page.locator('input[type="email"], input[name="email"]');
  const passwordInput = page.locator('input[type="password"], input[name="password"]');

  await emailInput.fill('sergio.gaspar@innovation-ways.com');
  await passwordInput.fill('Jobe.4ever.123');

  // Click login button and wait for navigation
  await page.click('button[type="submit"]');
  await page.waitForURL(/dashboard/, { timeout: 10000 });
  await page.waitForLoadState('networkidle');
  console.log('Login completed, now at:', page.url());

  // Step 3: Navigate to episode details page
  console.log('Step 3: Navigating to episode details page...');
  await page.goto('http://localhost:3000/dashboard/podcasts/5/episodes/43');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(3000);

  console.log('Current URL after navigation:', page.url());

  // Step 4: Take screenshots
  console.log('Step 4: Taking screenshots...');
  await page.screenshot({ path: 'episode-details-test.png', fullPage: true });

  // Also take a viewport screenshot to see what's visible
  await page.screenshot({ path: 'episode-details-viewport.png', fullPage: false });

  // Step 5: Verify page content
  console.log('Step 5: Verifying page content...');

  // Check for error message
  const errorMessage = await page.locator('text=/Failed to load episode details/i').count();
  console.log('Error message "Failed to load episode details" found:', errorMessage > 0);

  // Check for other error indicators
  const anyError = await page.locator('text=/error/i').count();
  console.log('Any error text found:', anyError);

  // Check for episode details presence
  const hasEpisodeTitle = await page.locator('h1, h2, h3').count() > 0;
  console.log('Page has headings (likely episode title):', hasEpisodeTitle);

  // Check for segments section
  const hasSegments = await page.locator('text=/segment/i').count() > 0;
  console.log('Segments visible on page:', hasSegments);

  // Check for Episode 43 specifically
  const hasEpisode43 = await page.locator('text=/Episode 43/i').count() > 0;
  console.log('Episode 43 text found:', hasEpisode43);

  // Get all headings text
  const headings = await page.locator('h1, h2, h3').allTextContents();
  console.log('Headings found:', headings.slice(0, 5));

  // Get page title
  const pageTitle = await page.title();
  console.log('Page title:', pageTitle);

  // Get visible text to check for specific content
  const bodyText = await page.textContent('body');
  const hasEpisodeContent = bodyText && (bodyText.includes('Episode') || bodyText.includes('episode'));
  console.log('Page contains "Episode" text:', hasEpisodeContent);

  // Check for loading states
  const isLoading = await page.locator('text=/loading/i').count() > 0;
  console.log('Loading indicator visible:', isLoading);

  // Check if we're actually on the episode details page or podcast list page
  const isOnEpisodeDetailsPage = page.url().includes('episodes/43');
  console.log('URL contains episodes/43:', isOnEpisodeDetailsPage);

  // Summary
  console.log('\n=== VERIFICATION SUMMARY ===');
  console.log('URL:', page.url());
  console.log('Error "Failed to load episode details" found:', errorMessage > 0 ? 'YES ❌' : 'NO ✅');
  console.log('Episode details visible:', hasEpisodeTitle && hasEpisodeContent ? 'YES ✅' : 'NO ❌');
  console.log('Segments displayed:', hasSegments ? 'YES ✅' : 'NO ❌');
  console.log('Screenshot saved to: episode-details-test.png');

  // Create assertions
  expect(errorMessage).toBe(0);
  expect(hasEpisodeTitle).toBe(true);
});
