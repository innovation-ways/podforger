import { test, expect, createTestUser } from '../fixtures';
import { LoginPage, PodcastDetailPage } from '../pages';

test('debug podcast API call', async ({ page, db, setupMocks }) => {
  await setupMocks();

  // Create user with podcast
  const { email, password } = await createTestUser(db);
  const podcast = await db.createPodcast(email, { title: 'Test Podcast' });

  console.log(`Created user email: ${email}`);
  console.log(`Created podcast_id: ${podcast.podcast_id}`);

  // Login
  const loginPage = new LoginPage(page);
  await loginPage.goto();
  await loginPage.login(email, password);

  // Capture network requests
  page.on('request', request => {
    if (request.url().includes('/api/v1/podcasts') || request.url().includes('/api/auth/session')) {
      console.log('REQUEST:', request.method(), request.url());
    }
  });

  page.on('response', async response => {
    if (response.url().includes('/api/v1/podcasts')) {
      console.log('PODCAST API RESPONSE:', response.status(), response.url());
      try {
        const body = await response.text();
        console.log('RESPONSE BODY:', body.substring(0, 500));
      } catch (e) {
        console.log('Could not read body');
      }
    }
  });

  // Navigate to podcast
  console.log(`Navigating to /podcasts/${podcast.podcast_id}`);
  await page.goto(`/podcasts/${podcast.podcast_id}`);
  
  // Wait for network idle
  await page.waitForLoadState('networkidle');
  
  // Check result
  const podcastDetail = new PodcastDetailPage(page);
  const displayed = await podcastDetail.isDisplayed();
  console.log(`Is displayed: ${displayed}`);
  
  expect(displayed).toBe(true);
});
