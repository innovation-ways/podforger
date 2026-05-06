import { test, expect } from '../fixtures';

test('Cover image proxy auth test', async ({ page, login, db }) => {
  // Login with fixtures
  const email = `cover-auth-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
  const password = 'password123';
  await db.createVerifiedUser(email, password, { tier: 'pro' });
  await login(email, password);
  console.log('Logged in, current URL:', page.url());

  // Navigate to schedules page
  await page.goto('/dashboard/schedules');
  await page.waitForLoadState('networkidle');
  
  // Wait for images to trigger the cover proxy
  await page.waitForTimeout(5000);
  
  // Take screenshot
  await page.screenshot({ path: 'test-results/schedules_cover.png', fullPage: true });
  
  // Verify we're on schedules
  await expect(page).toHaveURL(/\/dashboard\/schedules/);
});
