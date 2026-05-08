/**
 * Test podcast logo visibility on podcast detail page
 */
import { test, expect } from '../fixtures';

test('podcast logo is visible on podcast detail page', async ({ page, db, login }) => {
  // Create test user and podcast
  const email = `detail-logo-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
  const password = 'password123';

  const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
  const podcast = await db.createPodcast(email, {
    title: 'Logo Test Podcast',
    description: 'Test podcast for logo visibility',
  });

  // Login
  await login(email, password);

  // Navigate to podcast detail page
  await page.goto(`/dashboard/library/podcasts/${podcast.podcast_id}`);
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(2000);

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

  // Verify at least one cover image is visible and loaded if present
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
