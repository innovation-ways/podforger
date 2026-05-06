import { test, expect } from '../fixtures';

test('Debug: Test actual login flow', async ({ page, login, db }) => {
  console.log('=== DEBUGGING LOGIN FLOW ===');

  // Capture console logs from the page
  const consoleLogs: string[] = [];
  page.on('console', msg => {
    const log = `[${msg.type()}] ${msg.text()}`;
    consoleLogs.push(log);
    console.log('  PAGE:', log);
  });

  // Create user and login using fixtures
  console.log('1. Creating test user and logging in...');
  const email = `debug-login-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
  const password = 'password123';
  await db.createVerifiedUser(email, password, { tier: 'pro' });
  await login(email, password);

  console.log('   URL after login:', page.url());

  // Wait and check URL
  console.log('2. Checking final state...');
  await page.waitForTimeout(2000);
  const finalUrl = page.url();
  console.log('   Final URL:', finalUrl);

  // Print captured console logs
  console.log('\n=== CAPTURED CONSOLE LOGS ===');
  consoleLogs.forEach(log => console.log(log));
  console.log('=== END CONSOLE LOGS ===\n');

  // Check session
  console.log('5. Checking session...');
  const sessionData = await page.evaluate(async () => {
    const response = await fetch('/api/auth/session');
    return await response.json();
  });
  console.log('   Session:', JSON.stringify(sessionData, null, 2));

  // Take screenshot
  await page.screenshot({ path: 'test-results/debug-login-result.png', fullPage: true });
  console.log('6. Screenshot saved');

  // Report result
  if (finalUrl.includes('/dashboard')) {
    console.log('✅ SUCCESS: Redirected to dashboard');
  } else if (finalUrl.includes('/auth/signin')) {
    console.log('❌ FAILED: Still on signin page');
  } else {
    console.log('⚠️  UNEXPECTED: Unknown page');
  }
});
