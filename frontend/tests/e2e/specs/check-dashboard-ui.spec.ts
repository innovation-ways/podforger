import { test, expect } from '../fixtures';

test('Check dashboard displays correctly', async ({ page, login, db }) => {
  const consoleMessages: string[] = [];

  // Capture all console messages
  page.on('console', msg => {
    const text = msg.text();
    if (text.includes('pricing') || text.includes('CORS') || text.includes('Failed')) {
      consoleMessages.push(`[${msg.type()}] ${text}`);
    }
  });

  // Login with fixtures
  const email = `dashboard-check-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
  const password = 'password123';
  await db.createVerifiedUser(email, password, { tier: 'pro' });
  await login(email, password);
  await page.goto('/dashboard');

  // Wait for page to fully load
  await page.waitForTimeout(3000);

  // Take screenshot
  await page.screenshot({ path: 'test-results/dashboard-ui.png', fullPage: true });

  // Check for key dashboard elements
  const hasSchedules = await page.locator('text=Innovation Ways Podcast').isVisible().catch(() => false);
  const hasUsageData = await page.locator('text=minutes').isVisible().catch(() => false);

  console.log('\n=== DASHBOARD UI CHECK ===');
  console.log(`Schedules visible: ${hasSchedules}`);
  console.log(`Usage data visible: ${hasUsageData}`);
  console.log(`\nPricing-related console messages: ${consoleMessages.length}`);
  consoleMessages.forEach(msg => console.log(`  ${msg}`));

  // Expect dashboard to show data
  expect(hasSchedules || hasUsageData).toBe(true);
});
