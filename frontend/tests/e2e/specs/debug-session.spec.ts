/**
 * Debug test to trace session and API call issues
 *
 * NOTE: This test is for debugging purposes only and should be skipped in normal test runs.
 * Run with: npx playwright test debug-session.spec.ts --grep "debug session and API calls"
 */
import { test, expect, createTestUser } from '../fixtures';
import { LoginPage } from '../pages';

test('debug session and API calls', async ({ page, db, setupMocks }) => {
  await setupMocks();

  // Create user with podcast
  const { email, password } = await createTestUser(db);
  const podcast = await db.createPodcast(email, { title: 'Debug Test Podcast' });

  console.log(`Created user email: ${email}`);
  console.log(`Created podcast_id: ${podcast.podcast_id}`);

  // Capture ALL network requests
  const requests: string[] = [];
  page.on('request', request => {
    const url = request.url();
    requests.push(`${request.method()} ${url}`);
    console.log('REQUEST:', request.method(), url);
  });

  page.on('response', async response => {
    const url = response.url();
    if (url.includes('/api/auth/session') || url.includes('/api/v1/podcasts')) {
      console.log('RESPONSE:', response.status(), url);
      try {
        const text = await response.text();
        console.log('RESPONSE BODY:', text.substring(0, 500));
      } catch {
        console.log('Could not read response body');
      }
    }
  });

  // Login
  console.log('\n=== LOGIN ===');
  const loginPage = new LoginPage(page);
  await loginPage.goto();
  await loginPage.login(email, password);

  // Wait for dashboard to be ready
  await page.waitForURL(/dashboard/, { timeout: 15000 });
  console.log('Login complete, on dashboard');

  // Clear request tracking before navigation
  requests.length = 0;

  // Check session immediately after login
  console.log('\n=== CHECKING SESSION ===');
  const sessionResponse = await page.evaluate(async () => {
    const response = await fetch('/api/auth/session');
    const data = await response.json();
    return {
      status: response.status,
      hasUser: !!data?.user,
      hasAccessToken: !!data?.accessToken,
      user: data?.user,
      accessTokenPrefix: data?.accessToken?.substring(0, 20),
    };
  });
  console.log('Session state:', JSON.stringify(sessionResponse, null, 2));

  // Navigate to podcast detail page
  console.log('\n=== NAVIGATING TO PODCAST ===');
  console.log(`Navigating to /podcasts/${podcast.podcast_id}`);
  await page.goto(`/podcasts/${podcast.podcast_id}`);

  // Wait for page to settle
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000);

  // Check what's on the page
  const pageContent = await page.evaluate(() => {
    const h1 = document.querySelector('h1, h2');
    const error = document.querySelector('[data-testid="error-message"]');
    return {
      title: h1?.textContent || 'No title found',
      hasErrorMessage: !!error,
      errorText: error?.textContent || '',
      url: window.location.href,
    };
  });
  console.log('Page content:', JSON.stringify(pageContent, null, 2));

  // Log all API calls that were made
  console.log('\n=== API CALLS MADE ===');
  const apiCalls = requests.filter(r => r.includes('/api/'));
  console.log(apiCalls.join('\n'));

  // Check for console errors
  const consoleErrors: string[] = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  // Try making API call directly from browser
  console.log('\n=== DIRECT API CALL ===');
  const directApiResult = await page.evaluate(async (podcastId) => {
    try {
      const sessionResp = await fetch('/api/auth/session');
      const session = await sessionResp.json();

      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
      };
      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8088/api/v1';
      const apiUrl = `${apiBaseUrl}/podcasts/${podcastId}`;
      console.log('Fetching:', apiUrl);
      console.log('Headers:', JSON.stringify(headers));

      const response = await fetch(apiUrl, {
        method: 'GET',
        headers,
        credentials: 'include',
      });

      const text = await response.text();
      return {
        status: response.status,
        statusText: response.statusText,
        body: text.substring(0, 500),
        hasAccessToken: !!session?.accessToken,
      };
    } catch (err) {
      return {
        error: String(err),
        stack: err instanceof Error ? err.stack : undefined,
      };
    }
  }, podcast.podcast_id);
  console.log('Direct API result:', JSON.stringify(directApiResult, null, 2));

  // Verify the podcast page is shown correctly
  expect(pageContent.hasErrorMessage).toBe(false);
});
