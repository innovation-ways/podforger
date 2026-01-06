/**
 * Debug test to understand network connectivity issues
 *
 * NOTE: This test is for debugging purposes only and should be skipped in normal test runs.
 * Run with: npx playwright test debug-network.spec.ts --grep "debug network connectivity"
 */
import { test, expect, createTestUser } from '../fixtures';
import { LoginPage } from '../pages';

test.skip('debug network connectivity', async ({ page, db, setupMocks }) => {
  await setupMocks();

  // Create user with podcast
  const { email, password } = await createTestUser(db);
  const podcast = await db.createPodcast(email, { title: 'Debug Test Podcast' });

  console.log(`Created user email: ${email}`);
  console.log(`Created podcast_id: ${podcast.podcast_id}`);

  // Login
  const loginPage = new LoginPage(page);
  await loginPage.goto();
  await loginPage.login(email, password);

  // Wait for dashboard
  await page.waitForURL(/dashboard/, { timeout: 15000 });
  console.log('Login complete');

  // Test 1: Check session state
  console.log('\n=== TEST 1: Session state ===');
  const session = await page.evaluate(async () => {
    const response = await fetch('/api/auth/session');
    return await response.json();
  });
  console.log('Session:', JSON.stringify(session, null, 2));
  expect(session.accessToken).toBeTruthy();

  // Test 2: Check what URL the frontend would use for API
  console.log('\n=== TEST 2: API URL configuration ===');
  const apiUrl = await page.evaluate(() => {
    // This is how the apiClient determines the URL
    return process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  });
  console.log('API URL from env:', apiUrl);

  // Test 3: Try to make a request to the backend using the same URL pattern as apiClient
  console.log('\n=== TEST 3: Direct backend request ===');
  const backendResult = await page.evaluate(async (podcastId) => {
    const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8088/api/v1';
    const url = `${apiBaseUrl}/podcasts/${podcastId}`;
    console.log('Attempting fetch to:', url);

    try {
      // First, get the session to get the access token
      const sessionResp = await fetch('/api/auth/session');
      const session = await sessionResp.json();
      console.log('Session accessToken exists:', !!session?.accessToken);

      // Try the preflight manually
      const preflightUrl = url;
      console.log('Sending preflight OPTIONS to:', preflightUrl);

      const options = {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${session?.accessToken || ''}`,
        },
      };

      console.log('Fetch options:', JSON.stringify(options));
      const response = await fetch(url, options);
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
        stack: error.stack?.split('\n').slice(0, 5).join('\n'),
      };
    }
  }, podcast.podcast_id);
  console.log('Backend result:', JSON.stringify(backendResult, null, 2));

  // Test 4: Try with XMLHttpRequest to see if it gives different errors
  console.log('\n=== TEST 4: XMLHttpRequest test ===');
  const xhrResult = await page.evaluate(async (podcastId) => {
    return new Promise((resolve) => {
      const xhr = new XMLHttpRequest();
      const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8088/api/v1';
      const url = `${apiBaseUrl}/podcasts/${podcastId}`;

      xhr.onload = () => {
        resolve({
          success: true,
          status: xhr.status,
          statusText: xhr.statusText,
          response: xhr.responseText?.substring(0, 500),
        });
      };

      xhr.onerror = () => {
        resolve({
          success: false,
          error: 'Network error',
          status: xhr.status,
          statusText: xhr.statusText,
          readyState: xhr.readyState,
        });
      };

      xhr.ontimeout = () => {
        resolve({
          success: false,
          error: 'Timeout',
        });
      };

      xhr.open('GET', url);
      xhr.timeout = 5000;

      // Get session first to add auth header
      fetch('/api/auth/session')
        .then(r => r.json())
        .then(session => {
          if (session?.accessToken) {
            xhr.setRequestHeader('Authorization', `Bearer ${session.accessToken}`);
          }
          xhr.send();
        })
        .catch(() => {
          xhr.send();
        });
    });
  }, podcast.podcast_id);
  console.log('XHR result:', JSON.stringify(xhrResult, null, 2));

  // Test 5: Navigate to the podcast page and check if the apiClient makes the request
  console.log('\n=== TEST 5: Navigate to podcast page ===');

  // Set up request interception to log ALL requests
  const requests: { url: string; method: string; status?: number }[] = [];
  page.on('requestfinished', async (request) => {
    const response = await request.response();
    requests.push({
      url: request.url(),
      method: request.method(),
      status: response?.status(),
    });
  });
  page.on('requestfailed', (request) => {
    requests.push({
      url: request.url(),
      method: request.method(),
      status: -1,
    });
  });

  await page.goto(`/podcasts/${podcast.podcast_id}`);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(3000);

  // Filter to show only API-related requests
  const apiRequests = requests.filter(r => r.url.includes('/api/'));
  console.log('API requests made:', JSON.stringify(apiRequests, null, 2));

  // Check page content
  const pageContent = await page.textContent('body');
  const hasError = pageContent?.includes('Podcast not found');
  const hasPodcast = pageContent?.includes('Debug Test Podcast');
  console.log('Page has "Podcast not found":', hasError);
  console.log('Page has podcast title:', hasPodcast);

  // The test should pass if the podcast is found
  expect(hasPodcast).toBe(true);
});
