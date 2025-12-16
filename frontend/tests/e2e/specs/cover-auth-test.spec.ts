import { test, expect } from '@playwright/test';

test('Cover image proxy auth test', async ({ page }) => {
  // Go to signin
  await page.goto('/auth/signin');
  await page.waitForLoadState('networkidle');

  // Fill credentials
  await page.fill('input[name="email"]', 'sergio.gaspar@innovation-ways.com');
  await page.fill('input[name="password"]', 'Dg$3SergioGaspar');
  
  // Click sign in
  await page.click('button[type="submit"]');
  
  // Wait for redirect to dashboard
  await page.waitForURL('**/dashboard**', { timeout: 30000 });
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
