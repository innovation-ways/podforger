import { test, expect } from '@playwright/test';

test('Admin Dashboard - Check all views', async ({ page }) => {
  console.log('=== ADMIN DASHBOARD COMPREHENSIVE CHECK ===\n');

  const errors: Array<{ view: string; error: string; status?: number }> = [];
  const apiCalls: Array<{ url: string; status: number; view: string }> = [];

  // Track console errors
  page.on('console', msg => {
    if (msg.type() === 'error') {
      const text = msg.text();
      if (text.includes('API') || text.includes('Failed') || text.includes('401') || text.includes('403')) {
        console.log(`  ❌ Console Error: ${text}`);
      }
    }
  });

  // Track API calls
  page.on('response', async response => {
    const url = response.url();
    const status = response.status();

    if (url.includes('localhost:8000')) {
      const currentView = await page.title().catch(() => 'Unknown');
      apiCalls.push({ url, status, view: currentView });

      if (status >= 400) {
        console.log(`  ❌ API Error [${status}]: ${url}`);
        errors.push({ view: currentView, error: `HTTP ${status}`, status });
      }
    }
  });

  // Login
  console.log('1. Logging in to admin dashboard...');
  await page.goto('http://localhost:3000/admin');

  // Wait for redirect to signin if needed
  await page.waitForTimeout(2000);

  // Check if we're on signin page
  const currentUrl = page.url();
  if (currentUrl.includes('/auth/signin')) {
    console.log('   → Redirected to signin, logging in...');
    await page.fill('input[id="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('input[id="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForTimeout(3000);
  }

  // Should now be on admin dashboard
  const finalUrl = page.url();
  console.log(`   → Current URL: ${finalUrl}`);

  // Wait for page to load
  await page.waitForTimeout(2000);

  // List of admin views to check (based on typical React Admin menu structure)
  const viewsToCheck = [
    { name: 'Dashboard', selector: 'a[href="#/"]' },
    { name: 'Users', selector: 'a[href="#/admin_users"]' },
    { name: 'Podcasts', selector: 'a[href="#/admin_podcasts"]' },
    { name: 'Episodes', selector: 'a[href="#/admin_episodes"]' },
    { name: 'Casters', selector: 'a[href="#/admin_casters"]' },
    { name: 'RSS Sources', selector: 'a[href="#/admin_rss_sources"]' },
    { name: 'LLM Configs', selector: 'a[href="#/admin_llm_configs"]' },
    { name: 'Analytics', selector: 'a[href="#/admin_analytics"]' },
    { name: 'Task Queue', selector: 'a[href="#/admin_task_queue"]' },
  ];

  console.log('\n2. Checking each admin view:\n');

  for (const view of viewsToCheck) {
    console.log(`   Checking: ${view.name}...`);

    try {
      // Try to find and click the menu item
      const menuItem = await page.locator(view.selector).first();
      const isVisible = await menuItem.isVisible().catch(() => false);

      if (isVisible) {
        await menuItem.click();
        await page.waitForTimeout(2000);

        // Check for error messages on the page
        const errorText = await page.locator('text=/error|Error|failed|Failed/i').first().textContent().catch(() => null);
        if (errorText) {
          console.log(`     ❌ Page shows error: ${errorText}`);
          errors.push({ view: view.name, error: errorText });
        } else {
          console.log(`     ✅ ${view.name} loaded`);
        }
      } else {
        console.log(`     ⚠️  Menu item not found: ${view.selector}`);
      }
    } catch (error) {
      console.log(`     ❌ Failed to check ${view.name}: ${error}`);
      errors.push({ view: view.name, error: String(error) });
    }
  }

  // Summary
  console.log('\n=== SUMMARY ===');
  console.log(`Total views checked: ${viewsToCheck.length}`);
  console.log(`Errors found: ${errors.length}`);
  console.log(`Failed API calls: ${apiCalls.filter(c => c.status >= 400).length}`);

  if (errors.length > 0) {
    console.log('\n❌ ERRORS FOUND:');
    errors.forEach(e => console.log(`  - ${e.view}: ${e.error}`));
  }

  if (apiCalls.filter(c => c.status >= 400).length > 0) {
    console.log('\n❌ FAILED API CALLS:');
    apiCalls.filter(c => c.status >= 400).forEach(c =>
      console.log(`  - [${c.status}] ${c.url} (${c.view})`)
    );
  }

  // Take screenshot
  await page.screenshot({ path: 'test-results/admin-dashboard.png', fullPage: true });
});
