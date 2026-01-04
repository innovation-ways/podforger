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

  // Check for key dashboard elements that should exist for any user
  const dashboardPage = await page.locator('[data-testid="dashboard-page"]').isVisible().catch(() => false);
  const usageCard = await page.locator('[data-testid="usage-card"], [data-testid="usage-card-loading"], [data-testid="usage-card-error"]').first().isVisible().catch(() => false);
  const schedulesCard = await page.locator('[data-testid="next-scheduled-podcast-card"], [data-testid="next-scheduled-podcast-card-loading"], [data-testid="next-scheduled-podcast-card-error"], [data-testid="no-scheduled-episode-empty-state"]').first().isVisible().catch(() => false);
  const recentEpisodes = await page.locator('text=/recent episodes/i').isVisible().catch(() => false);

  console.log('\n=== DASHBOARD UI CHECK ===');
  console.log(`Dashboard page visible: ${dashboardPage}`);
  console.log(`Usage card visible: ${usageCard}`);
  console.log(`Schedules card visible: ${schedulesCard}`);
  console.log(`Recent episodes section visible: ${recentEpisodes}`);
  console.log(`\nPricing-related console messages: ${consoleMessages.length}`);
  consoleMessages.forEach(msg => console.log(`  ${msg}`));

  // Expect dashboard core elements to be visible
  expect(dashboardPage).toBe(true);
  expect(usageCard).toBe(true);
  expect(schedulesCard).toBe(true);
});
