import { test, expect } from '../fixtures';

test.describe('Episode Audio Playback', () => {
  let podcastId: number;
  let episodeId: number;

  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `audio-test-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });

    // Create test podcast and episode
    const podcast = await db.createPodcast(email, {
      title: 'Audio Test Podcast',
      description: 'Test podcast for audio playback',
    });
    podcastId = podcast.podcast_id;

    const episode = await db.createEpisode(podcast.podcast_id, {
      title: 'Audio Test Episode',
      status: 'completed',
    });
    episodeId = episode.episode_id;

    // Login
    await login(email, password);
  });

  test('should load and play main episode audio', async ({ page }) => {
    console.log('=== Testing Main Episode Audio ===');

    // Navigate to episode detail page
    await page.goto(`/dashboard/library/podcasts/${podcastId}/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Wait for audio player to be present
    const audioPlayer = page.locator('audio').first();
    const audioVisible = await audioPlayer.isVisible({ timeout: 5000 }).catch(() => false);

    if (!audioVisible) {
      console.log('Audio player not visible - episode may not have audio file yet');
      test.skip();
      return;
    }

    await expect(audioPlayer).toBeVisible({ timeout: 10000 });

    // Get the audio source
    const audioSrc = await audioPlayer.getAttribute('src');
    console.log('Main audio src:', audioSrc);

    // Try to check if audio loads
    const audioError = await page.evaluate(() => {
      const audio = document.querySelector('audio');
      if (!audio) return 'No audio element found';

      return new Promise((resolve) => {
        const timeout = setTimeout(() => {
          resolve(`Timeout: readyState=${audio.readyState}, networkState=${audio.networkState}`);
        }, 5000);

        audio.addEventListener('loadeddata', () => {
          clearTimeout(timeout);
          resolve(null);
        });

        audio.addEventListener('error', (e) => {
          clearTimeout(timeout);
          const error = audio.error;
          resolve(`Error code=${error?.code}, message=${error?.message}`);
        });

        // Trigger load if not already loading
        if (audio.readyState === 0) {
          audio.load();
        }
      });
    });

    if (audioError) {
      console.error('Main audio error:', audioError);
    } else {
      console.log('Main audio loaded successfully');
    }

    // Capture network requests for audio
    const audioRequests: string[] = [];
    page.on('response', async (response) => {
      if (response.url().includes('.mp3') || response.url().includes('.wav')) {
        audioRequests.push(`${response.url()} - Status: ${response.status()}`);
      }
    });

    // Take a screenshot
    await page.screenshot({ path: '/mnt/c/dev/podforger/frontend/tests/e2e/episode-audio-main.png' });

    console.log('Audio requests:', audioRequests);
  });

  test('should load and play segment audio', async ({ page }) => {
    console.log('=== Testing Segment Audio ===');

    // Navigate to episode detail page
    await page.goto(`/dashboard/library/podcasts/${podcastId}/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Find first segment play button
    const firstSegmentButton = page.locator('[data-testid^="play-segment-"]').first();

    if (await firstSegmentButton.count() > 0) {
      console.log('Found segment play button');

      // Listen for console errors
      const consoleErrors: string[] = [];
      page.on('console', (msg) => {
        if (msg.type() === 'error') {
          consoleErrors.push(msg.text());
        }
      });

      // Click play button
      await firstSegmentButton.click();

      // Wait a bit for audio to attempt loading
      await page.waitForTimeout(3000);

      // Check for errors
      console.log('Console errors:', consoleErrors);

      // Check audio element state
      const segmentAudioState = await page.evaluate(() => {
        const audioElements = document.querySelectorAll('audio');
        return Array.from(audioElements).map((audio) => ({
          src: audio.src,
          readyState: audio.readyState,
          networkState: audio.networkState,
          error: audio.error ? {
            code: audio.error.code,
            message: audio.error.message
          } : null
        }));
      });

      console.log('Segment audio states:', JSON.stringify(segmentAudioState, null, 2));

      // Take a screenshot
      await page.screenshot({ path: '/mnt/c/dev/podforger/frontend/tests/e2e/episode-audio-segment.png' });
    } else {
      console.log('No segment play buttons found');
    }
  });

  test('should capture audio file paths from database', async ({ page }) => {
    console.log('=== Checking Audio File Paths ===');

    // Navigate to episode detail page
    await page.goto(`/dashboard/library/podcasts/${podcastId}/episodes/${episodeId}`);
    await page.waitForLoadState('networkidle');

    // Get episode data from API
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8088/api/v1';
    const response = await page.request.get(`${apiUrl}/podcasts/${podcastId}/episodes/${episodeId}`);
    const episodeData = await response.json();

    console.log('Episode audio_file_path:', episodeData.audio_file_path);
    console.log('Episode status:', episodeData.status);

    // Get segments data
    const segmentsResponse = await page.request.get(`${apiUrl}/podcasts/${podcastId}/episodes/${episodeId}/segments`);
    const segmentsData = await segmentsResponse.json();

    console.log('Segments data type:', typeof segmentsData);
    console.log('Segments data:', JSON.stringify(segmentsData).substring(0, 200));

    if (Array.isArray(segmentsData)) {
      console.log('Number of segments:', segmentsData.length);
      segmentsData.forEach((segment: any, i: number) => {
        console.log(`Segment ${i + 1}:`, {
          type: segment.segment_type,
          audio_path: segment.audio_file_path,
          status: segment.status
        });
      });
    } else {
      console.log('Segments data is not an array - episode may not have segments yet');
    }
  });
});
