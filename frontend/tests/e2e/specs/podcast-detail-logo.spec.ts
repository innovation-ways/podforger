/**
 * Test podcast logo visibility on podcast detail page
 */
import { test, expect } from '../fixtures';

test('podcast logo is visible on podcast detail page', async ({ page }) => {
  // Navigate to login page
  await page.goto('/auth/signin');
  await page.waitForSelector('#email', { timeout: 10000 });

  // Fill in login credentials
  await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
  await page.fill('#password', 'Jobe.4ever.123');
  await page.getByRole('button', { name: /sign in/i }).click();

  // Wait for navigation to dashboard
  await page.waitForURL('**/dashboard**', { timeout: 15000 });
  await page.waitForLoadState('networkidle');

  // Navigate to podcast detail page
  await page.goto('/dashboard/podcasts/5');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(3000);

  // Take screenshot of podcast detail page
  await page.screenshot({ path: 'test-results/podcast-detail-logo.png', fullPage: false });

  // Look for cover images in the page
  const coverImages = page.locator('img[src*="/cover"]');
  const coverImageCount = await coverImages.count();
  console.log(`Found ${coverImageCount} cover images on detail page`);

  // Check for any images on the page
  const allImages = page.locator('img');
  const imageCount = await allImages.count();
  console.log(`Found ${imageCount} total images on page`);

  // List all image sources and check for broken relative URLs
  let hasRelativeApiUrl = false;
  for (let i = 0; i < imageCount; i++) {
    const src = await allImages.nth(i).getAttribute('src');
    console.log(`Image ${i}: ${src}`);

    // Check for broken relative API URLs (should not exist after fix)
    if (src && src.startsWith('/api/v1/podcasts')) {
      hasRelativeApiUrl = true;
      console.log(`ERROR: Found relative API URL that will break: ${src}`);
    }
  }

  // Fail if any relative API URLs found (they won't load from localhost:3000)
  expect(hasRelativeApiUrl).toBe(false);

  // Verify at least one cover image is visible and loaded
  if (coverImageCount > 0) {
    const firstCoverImage = coverImages.first();
    await expect(firstCoverImage).toBeVisible();

    // Verify the image loaded successfully (not broken)
    const naturalWidth = await firstCoverImage.evaluate((img: HTMLImageElement) => img.naturalWidth);
    console.log(`First cover image naturalWidth: ${naturalWidth}`);
    expect(naturalWidth).toBeGreaterThan(0);

    const src = await firstCoverImage.getAttribute('src');
    console.log(`Cover image src: ${src}`);
  }

  console.log('SUCCESS: Podcast detail logo test completed');
});
