import { test, expect } from '@playwright/test';

test('Debug: Test actual login flow', async ({ page }) => {
  console.log('=== DEBUGGING LOGIN FLOW ===');

  // Capture console logs from the page
  const consoleLogs: string[] = [];
  page.on('console', msg => {
    const log = `[${msg.type()}] ${msg.text()}`;
    consoleLogs.push(log);
    console.log('  PAGE:', log);
  });

  // Navigate to signin page
  console.log('1. Going to signin page...');
  await page.goto('http://localhost:3000/auth/signin');
  await page.waitForLoadState('networkidle');
  console.log('   URL:', page.url());

  // Fill credentials
  console.log('2. Filling credentials...');
  await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
  await page.fill('input[id="password"]', 'Jobe.4ever.123');

  // Click signin button
  console.log('3. Clicking Sign in...');
  await page.click('button[type="submit"]');

  // Wait and check URL
  console.log('4. Waiting for response...');
  await page.waitForTimeout(5000);
  const finalUrl = page.url();
  console.log('   Final URL:', finalUrl);

  // Print captured console logs
  console.log('\n=== CAPTURED CONSOLE LOGS ===');
  consoleLogs.forEach(log => console.log(log));
  console.log('=== END CONSOLE LOGS ===\n');

  // Check session
  console.log('5. Checking session...');
  const sessionResponse = await page.goto('http://localhost:3000/api/auth/session');
  const sessionData = await sessionResponse?.json();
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
