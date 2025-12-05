import { test, expect } from '@playwright/test';

test('Debug: Dashboard and My Podcasts data loading', async ({ page }) => {
  console.log('=== DEBUGGING DASHBOARD DATA ===');

  // Track all network requests
  const apiCalls: Array<{ url: string; status: number; method: string; response?: any }> = [];

  page.on('response', async response => {
    const url = response.url();
    // Only track backend API calls
    if (url.includes('localhost:8000')) {
      const method = response.request().method();
      const status = response.status();
      let responseData;
      try {
        responseData = await response.json();
      } catch {
        responseData = 'Not JSON';
      }
      apiCalls.push({ url, status, method, response: responseData });
      console.log(`  API: [${status}] ${method} ${url}`);
    }
  });

  // Capture console errors
  const errors: string[] = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });

  // 1. Login first
  console.log('\n1. Logging in...');
  await page.goto('http://localhost:3000/auth/signin');
  await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
  await page.fill('input[id="password"]', 'Jobe.4ever.123');
  await page.click('button[type="submit"]');

  // Wait for dashboard to load
  await page.waitForURL('**/dashboard', { timeout: 10000 });
  console.log('   ✅ Logged in, on dashboard');

  // Wait for any loading to complete
  await page.waitForTimeout(3000);

  // 2. Check what's on the dashboard
  console.log('\n2. Checking dashboard content...');
  await page.screenshot({ path: 'test-results/dashboard-content.png', fullPage: true });

  const dashboardText = await page.locator('[data-testid="dashboard-page"]').textContent().catch(() => 'Not found');
  console.log('   Dashboard text content:', dashboardText?.substring(0, 200));

  // Check for specific components
  const hasHeader = await page.locator('text=Dashboard').count() > 0;
  const hasScheduledCard = await page.locator('text=/scheduled|next podcast/i').count() > 0;
  const hasUsageCard = await page.locator('text=/usage|minutes/i').count() > 0;
  const hasRecentEpisodes = await page.locator('text=/recent|episodes/i').count() > 0;

  console.log('   Components found:');
  console.log('     - Header:', hasHeader);
  console.log('     - Scheduled Podcast Card:', hasScheduledCard);
  console.log('     - Usage Card:', hasUsageCard);
  console.log('     - Recent Episodes:', hasRecentEpisodes);

  // 3. Check API calls made by dashboard
  console.log('\n3. API calls from dashboard:');
  if (apiCalls.length === 0) {
    console.log('   ⚠️  NO API CALLS MADE!');
  } else {
    apiCalls.forEach(call => {
      console.log(`   [${call.status}] ${call.method} ${call.url.replace('http://localhost:8000', '')}`);
      if (call.status >= 400) {
        console.log(`      Error response:`, JSON.stringify(call.response).substring(0, 200));
      }
    });
  }

  // 4. Navigate to My Podcasts
  console.log('\n4. Navigating to My Podcasts...');
  apiCalls.length = 0; // Clear previous API calls

  // Find and click the My Podcasts link
  const podcastsLink = page.locator('a[href*="podcasts"], nav >> text=/my podcasts/i').first();
  await podcastsLink.click().catch(async () => {
    console.log('   ⚠️  Could not click My Podcasts link, trying direct navigation');
    await page.goto('http://localhost:3000/podcasts');
  });

  await page.waitForTimeout(3000);
  console.log('   Current URL:', page.url());

  // 5. Check My Podcasts content
  console.log('\n5. Checking My Podcasts content...');
  await page.screenshot({ path: 'test-results/my-podcasts-content.png', fullPage: true });

  const podcastsText = await page.textContent('main').catch(() => 'Not found');
  console.log('   Page text content:', podcastsText?.substring(0, 200));

  // Check for podcast elements
  const hasPodcastCards = await page.locator('[data-testid*="podcast"], .podcast-card, article').count();
  const hasEmptyState = await page.locator('text=/no podcasts|create your first|get started/i').count();

  console.log('   Elements found:');
  console.log('     - Podcast cards:', hasPodcastCards);
  console.log('     - Empty state:', hasEmptyState);

  // 6. Check API calls made by My Podcasts page
  console.log('\n6. API calls from My Podcasts:');
  if (apiCalls.length === 0) {
    console.log('   ⚠️  NO API CALLS MADE!');
  } else {
    apiCalls.forEach(call => {
      console.log(`   [${call.status}] ${call.method} ${call.url.replace('http://localhost:8000', '')}`);
      if (call.status >= 400) {
        console.log(`      Error response:`, JSON.stringify(call.response).substring(0, 200));
      } else if (call.status === 200) {
        console.log(`      Success data:`, JSON.stringify(call.response).substring(0, 200));
      }
    });
  }

  // 7. Check browser console errors
  console.log('\n7. Browser console errors:');
  if (errors.length === 0) {
    console.log('   ✅ No console errors');
  } else {
    errors.forEach(err => {
      console.log('   ❌', err.substring(0, 200));
    });
  }

  // 8. Check session/auth
  console.log('\n8. Checking auth status...');
  const sessionResponse = await page.goto('http://localhost:3000/api/auth/session');
  const session = await sessionResponse?.json();
  console.log('   Session user:', session?.user?.email || 'NO SESSION');
  console.log('   Session has accessToken:', !!session?.accessToken);

  console.log('\n=== END DEBUGGING ===');
});
