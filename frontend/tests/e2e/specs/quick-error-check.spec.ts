import { test, expect } from '../fixtures';

test('Quick check: Dashboard console errors', async ({ page, login, db }) => {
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

  // Login using fixtures
  const email = `quick-check-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
  const password = 'password123';
  await db.createVerifiedUser(email, password, { tier: 'pro' });
  await login(email, password);

  // Navigate to dashboard
  await page.goto('/dashboard');
  await page.waitForLoadState('networkidle');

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
