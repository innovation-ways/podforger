/**
 * Debug test to verify the API proxy is working
 */
import { test, expect, createTestUser } from '../fixtures';
import { LoginPage } from '../pages';

test('debug proxy API call', async ({ page, db, setupMocks }) => {
  await setupMocks();

  // Create user with podcast
  const { email, password } = await createTestUser(db);
  const podcast = await db.createPodcast(email, { title: 'Proxy Test Podcast' });

  console.log(`Created user: ${email}`);
  console.log(`Created podcast_id: ${podcast.podcast_id}`);

  // Login
  const loginPage = new LoginPage(page);
  await loginPage.goto();
  await loginPage.login(email, password);

  // Wait for dashboard
  await page.waitForURL(/dashboard/, { timeout: 15000 });
  console.log('Logged in');

  // Test 1: Check what getApiBaseUrl returns in browser
  console.log('\n=== TEST 1: getApiBaseUrl in browser ===');
  const baseUrl = await page.evaluate(() => {
    // Inline the logic to check what URL would be used
    if (typeof window !== 'undefined') {
      return '/api/v1';
    }
    return 'http://localhost:8000/api/v1';
  });
  console.log('Expected API base URL in browser:', baseUrl);

  // Test 2: Make a direct fetch to the proxy endpoint
  console.log('\n=== TEST 2: Direct fetch to proxy ===');
  const proxyResult = await page.evaluate(async (podcastId) => {
    try {
      // First get session
      const sessionResp = await fetch('/api/auth/session');
      const session = await sessionResp.json();
      console.log('Session accessToken exists:', !!session?.accessToken);

      // Now make request to the proxy
      const url = `/api/v1/podcasts/${podcastId}`;
      console.log('Fetching:', url);

      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include',
      });

      console.log('Response status:', response.status);
      const text = await response.text();
      return {
        success: true,
        status: response.status,
        statusText: response.statusText,
        body: text.substring(0, 500),
      };
    } catch (err) {
      const error = err as Error;
      return {
        success: false,
        error: error.message,
        name: error.name,
      };
    }
  }, podcast.podcast_id);
  console.log('Proxy result:', JSON.stringify(proxyResult, null, 2));

  // Test 3: Navigate to podcast page and capture network requests
  console.log('\n=== TEST 3: Navigate to podcast page ===');

  const apiRequests: { url: string; status: number | null }[] = [];
  page.on('request', (request) => {
    if (request.url().includes('/api/v1/podcasts')) {
      console.log('PODCAST REQUEST:', request.method(), request.url());
    }
  });
  page.on('response', async (response) => {
    if (response.url().includes('/api/v1/podcasts')) {
      console.log('PODCAST RESPONSE:', response.status(), response.url());
      apiRequests.push({ url: response.url(), status: response.status() });
    }
  });

  await page.goto(`/podcasts/${podcast.podcast_id}`);
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000);

  console.log('API requests captured:', JSON.stringify(apiRequests, null, 2));

  // Check page content
  const pageTitle = await page.locator('h1, h2').first().textContent().catch(() => 'No title');
  const hasError = await page.locator('[data-testid="error-message"]').isVisible().catch(() => false);
  console.log('Page title:', pageTitle);
  console.log('Has error message:', hasError);

  // The test should pass if we can fetch the podcast via proxy
  expect(proxyResult.success).toBe(true);
  expect(proxyResult.status).toBe(200);
});
