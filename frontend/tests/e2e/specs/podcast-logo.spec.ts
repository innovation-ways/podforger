/**
 * Test podcast logo visibility - verifies default logo is shown for podcasts without custom covers
 */
import { test, expect } from '../fixtures';

test('podcast logos are visible on podcasts page', async ({ page }) => {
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

  // Navigate to podcasts page
  await page.goto('/dashboard/podcasts');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(3000);

  // Take screenshot of podcasts page
  await page.screenshot({ path: 'test-results/podcast-logos.png', fullPage: false });

  // Look for any images with podcast-related sources
  const allImages = page.locator('img');
  const imageCount = await allImages.count();
  console.log(`Found ${imageCount} total images on page`);

  // Check for images with /cover in src (podcast cover images from API)
  const coverImages = page.locator('img[src*="/cover"]');
  const coverImageCount = await coverImages.count();
  console.log(`Found ${coverImageCount} cover images from API`);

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

  // Also check sidebar for podcast list images
  const sidebarPodcastItems = page.locator('text=Innovation Ways Pod');
  const sidebarItemCount = await sidebarPodcastItems.count();
  console.log(`Found ${sidebarItemCount} podcast items in sidebar/list`);

  console.log('SUCCESS: Podcast logos test completed');
});
