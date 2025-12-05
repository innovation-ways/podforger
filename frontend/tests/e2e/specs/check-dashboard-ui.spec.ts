import { test, expect } from '@playwright/test';

test('Check dashboard displays correctly', async ({ page }) => {
  const consoleMessages: string[] = [];

  // Capture all console messages
  page.on('console', msg => {
    const text = msg.text();
    if (text.includes('pricing') || text.includes('CORS') || text.includes('Failed')) {
      consoleMessages.push(`[${msg.type()}] ${text}`);
    }
  });

  // Login
  await page.goto('http://localhost:3000/auth/signin');
  await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
  await page.fill('input[id="password"]', 'Jobe.4ever.123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/dashboard', { timeout: 10000 });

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
