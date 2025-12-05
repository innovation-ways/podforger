import { test, expect } from '@playwright/test';

test('Quick check: Dashboard console errors', async ({ page }) => {
  const consoleErrors: string[] = [];
  const apiErrors: Array<{ url: string; status: number }> = [];

  // Capture console errors
  page.on('console', msg => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  // Capture failed API calls
  page.on('response', response => {
    const url = response.url();
    const status = response.status();
    if (url.includes('localhost:8000') && status >= 400) {
      apiErrors.push({ url, status });
    }
  });

  // Login
  await page.goto('http://localhost:3000/auth/signin');
  await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
  await page.fill('input[id="password"]', 'Jobe.4ever.123');
  await page.click('button[type="submit"]');

  // Wait for dashboard
  await page.waitForURL('**/dashboard', { timeout: 10000 });

  // Wait a bit for all API calls to complete
  await page.waitForTimeout(5000);

  // Report results
  console.log('\n=== ERROR SUMMARY ===');
  console.log(`Console Errors: ${consoleErrors.length}`);
  consoleErrors.forEach(err => console.log(`  ❌ ${err}`));

  console.log(`\nFailed API Calls: ${apiErrors.length}`);
  apiErrors.forEach(({ url, status }) => console.log(`  ❌ [${status}] ${url}`));

  if (consoleErrors.length === 0 && apiErrors.length === 0) {
    console.log('\n✅ No errors found!');
  }

  // Test should pass if no critical errors
  expect(apiErrors.length).toBe(0);
});
