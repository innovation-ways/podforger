/**
 * Episode Page Objects
 *
 * Page objects for episode management:
 * - EpisodeListPage
 * - EpisodeDetailPage
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

// =========================================================
// Episode List Page
// =========================================================

export class EpisodeListPage extends BasePage {
  // Filters
  readonly statusFilter: Locator;
  readonly podcastFilter: Locator;
  readonly dateFilter: Locator;
  readonly searchInput: Locator;

  // Episode Grid
  readonly episodeCards: Locator;
  readonly emptyState: Locator;

  // Pagination
  readonly previousButton: Locator;
  readonly nextButton: Locator;
  readonly pageInfo: Locator;

  // Bulk Actions
  readonly selectAllCheckbox: Locator;
  readonly bulkDeleteButton: Locator;

  constructor(page: Page) {
    super(page);

    // Filters
    this.statusFilter = page.locator('[data-testid="status-filter"], select[name="status"]');
    this.podcastFilter = page.locator('[data-testid="podcast-filter"], select[name="podcast"]');
    this.dateFilter = page.locator('[data-testid="date-filter"]');
    this.searchInput = page.locator('[data-testid="search-input"], input[placeholder*="search" i]');

    // Episode Grid
    this.episodeCards = page.locator('[data-testid="episode-card"], .episode-card, [class*="episode"][class*="card"]');
    this.emptyState = page.locator('[data-testid="empty-state"], .empty-state');

    // Pagination
    this.previousButton = page.getByRole('button', { name: /previous|prev/i });
    this.nextButton = page.getByRole('button', { name: /next/i });
    this.pageInfo = page.locator('[data-testid="page-info"], .page-info');

    // Bulk Actions
    this.selectAllCheckbox = page.locator('[data-testid="select-all"], input[type="checkbox"][aria-label*="select all" i]');
    this.bulkDeleteButton = page.getByRole('button', { name: /delete selected/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/episodes');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    const hasCards = await this.episodeCards.first().isVisible().catch(() => false);
    const hasEmpty = await this.emptyState.isVisible().catch(() => false);
    return hasCards || hasEmpty;
  }

  async getEpisodeCount(): Promise<number> {
    return this.episodeCards.count();
  }

  async clickEpisode(index: number): Promise<void> {
    await this.episodeCards.nth(index).click();
  }

  async clickEpisodeByTitle(title: string): Promise<void> {
    await this.episodeCards.filter({ hasText: title }).first().click();
  }

  async filterByStatus(status: string): Promise<void> {
    await this.statusFilter.selectOption(status);
    await this.page.waitForTimeout(500);
  }

  async filterByPodcast(podcastId: string): Promise<void> {
    await this.podcastFilter.selectOption(podcastId);
    await this.page.waitForTimeout(500);
  }

  async search(query: string): Promise<void> {
    await this.searchInput.fill(query);
    await this.page.waitForTimeout(500);
  }

  async goToNextPage(): Promise<void> {
    await this.nextButton.click();
    await this.page.waitForTimeout(500);
  }

  async goToPreviousPage(): Promise<void> {
    await this.previousButton.click();
    await this.page.waitForTimeout(500);
  }

  async hasEmptyState(): Promise<boolean> {
    return this.emptyState.isVisible();
  }
}

// =========================================================
// Episode Detail Page
// =========================================================

export class EpisodeDetailPage extends BasePage {
  // Header
  readonly episodeTitle: Locator;
  readonly podcastTitle: Locator;
  readonly episodeNumber: Locator;
  readonly statusBadge: Locator;
  readonly publishDate: Locator;
  readonly duration: Locator;

  // Navigation
  readonly previousEpisodeButton: Locator;
  readonly nextEpisodeButton: Locator;
  readonly backToPodcastLink: Locator;

  // Audio Player
  readonly audioPlayer: Locator;
  readonly playButton: Locator;
  readonly pauseButton: Locator;
  readonly progressBar: Locator;
  readonly volumeSlider: Locator;
  readonly downloadButton: Locator;

  // Segments
  readonly segmentsSection: Locator;
  readonly segmentItems: Locator;
  readonly segmentPlayButtons: Locator;

  // Script
  readonly scriptSection: Locator;
  readonly scriptContent: Locator;
  readonly expandScriptButton: Locator;

  // References
  readonly referencesSection: Locator;
  readonly referenceItems: Locator;

  // Actions
  readonly publishButton: Locator;
  readonly regenerateButton: Locator;
  readonly deleteButton: Locator;
  readonly shareButton: Locator;

  // Caster Info
  readonly casterInfo: Locator;
  readonly hostCaster: Locator;
  readonly coCaster: Locator;

  constructor(page: Page) {
    super(page);

    // Header - use a more specific locator that works on episode detail page
    // The h1 on episode detail page is inside the container at font-bold mb-4
    this.episodeTitle = page.locator('[data-testid="episode-title"], h1.text-4xl, h1.font-bold').first();
    this.podcastTitle = page.locator('[data-testid="podcast-title"], .podcast-title');
    this.episodeNumber = page.locator('[data-testid="episode-number"], .episode-number');
    this.statusBadge = page.locator('[data-testid="status-badge"], .status-badge');
    this.publishDate = page.locator('[data-testid="publish-date"], .publish-date');
    this.duration = page.locator('[data-testid="duration"], .duration');

    // Navigation
    this.previousEpisodeButton = page.getByTestId('prev-episode-button');
    this.nextEpisodeButton = page.getByTestId('next-episode-button');
    // The back link can say "Back to Episodes" or "Back to [Podcast Name]"
    this.backToPodcastLink = page.locator('a:has-text("Back to")');

    // Audio Player (UnifiedAudioPlayer component has data-testid="unified-audio-player")
    // Use specific testid first to avoid matching nested audio element
    this.audioPlayer = page.getByTestId('unified-audio-player');
    this.playButton = page.getByRole('button', { name: /play/i });
    this.pauseButton = page.getByRole('button', { name: /pause/i });
    this.progressBar = page.locator('[data-testid="progress-bar"], .progress-bar, input[type="range"]');
    this.volumeSlider = page.locator('[data-testid="volume-slider"], .volume-slider');
    this.downloadButton = page.getByRole('button', { name: /download/i });

    // Segments
    this.segmentsSection = page.locator('[data-testid="segments-section"], .segments');
    this.segmentItems = page.locator('[data-testid="segment-item"], .segment-item');
    this.segmentPlayButtons = page.locator('[data-testid="segment-play"], .segment-play');

    // Script
    this.scriptSection = page.locator('[data-testid="script-section"], .script');
    this.scriptContent = page.locator('[data-testid="script-content"], .script-content');
    this.expandScriptButton = page.getByRole('button', { name: /expand|show.*script/i });

    // References
    this.referencesSection = page.locator('[data-testid="references-section"], .references');
    this.referenceItems = page.locator('[data-testid="reference-item"], .reference-item');

    // Actions
    this.publishButton = page.getByRole('button', { name: /publish/i });
    this.regenerateButton = page.getByRole('button', { name: /regenerate/i });
    this.deleteButton = page.getByRole('button', { name: /delete/i });
    this.shareButton = page.getByRole('button', { name: /share/i });

    // Caster Info
    this.casterInfo = page.locator('[data-testid="caster-info"], .caster-info');
    this.hostCaster = page.locator('[data-testid="host-caster"], .host-caster');
    this.coCaster = page.locator('[data-testid="co-caster"], .co-caster');
  }

  async goto(podcastId: number | string, episodeId: number | string): Promise<void> {
    await this.page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for DOM to be ready (don't use networkidle - it times out with API polling)
    await this.page.waitForLoadState('domcontentloaded');
    try {
      await this.episodeTitle.waitFor({ state: 'visible', timeout: 10000 });
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Wait for page content to fully load
   */
  async waitForPageLoad(): Promise<void> {
    await this.page.waitForLoadState('domcontentloaded');
    await Promise.race([
      this.episodeTitle.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
      this.page.locator('.error, [role="alert"]').waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
    ]);
  }

  /**
   * Check if next episode navigation is available
   */
  async hasNextEpisode(): Promise<boolean> {
    return this.nextEpisodeButton.isVisible();
  }

  /**
   * Check if audio player is available
   */
  async hasAudioPlayer(): Promise<boolean> {
    // Wait for page data to load and React to render the audio player
    await this.page.waitForLoadState('domcontentloaded');
    await this.page.waitForTimeout(1500); // Allow time for API data to load and render
    try {
      // Try to find the audio player with a reasonable timeout
      await this.audioPlayer.waitFor({ state: 'visible', timeout: 5000 });
      return true;
    } catch {
      return false;
    }
  }

  async getTitle(): Promise<string> {
    // Wait for page to load and title to appear
    await this.page.waitForLoadState('domcontentloaded');
    await this.page.waitForTimeout(500);
    await this.episodeTitle.waitFor({ state: 'visible', timeout: 5000 });
    return (await this.episodeTitle.textContent()) || '';
  }

  async getStatus(): Promise<string> {
    return (await this.statusBadge.textContent()) || '';
  }

  async getDuration(): Promise<string> {
    return (await this.duration.textContent()) || '';
  }

  // Audio Player Controls
  async play(): Promise<void> {
    await this.playButton.click();
  }

  async pause(): Promise<void> {
    await this.pauseButton.click();
  }

  async isPlaying(): Promise<boolean> {
    return this.pauseButton.isVisible();
  }

  async download(): Promise<void> {
    await this.downloadButton.click();
  }

  // Segments
  async getSegmentCount(): Promise<number> {
    return this.segmentItems.count();
  }

  async playSegment(index: number): Promise<void> {
    await this.segmentPlayButtons.nth(index).click();
  }

  async clickSegment(index: number): Promise<void> {
    await this.segmentItems.nth(index).click();
  }

  // Script
  async expandScript(): Promise<void> {
    if (await this.expandScriptButton.isVisible()) {
      await this.expandScriptButton.click();
    }
  }

  async getScriptText(): Promise<string> {
    await this.expandScript();
    return (await this.scriptContent.textContent()) || '';
  }

  // References
  async getReferenceCount(): Promise<number> {
    return this.referenceItems.count();
  }

  async clickReference(index: number): Promise<void> {
    await this.referenceItems.nth(index).click();
  }

  // Actions
  async publish(): Promise<void> {
    await this.publishButton.click();
    await this.waitForToast(/published/i);
  }

  async regenerate(): Promise<void> {
    await this.regenerateButton.click();
  }

  async deleteEpisode(): Promise<void> {
    await this.deleteButton.click();
    // Handle confirmation dialog
    await this.page.getByRole('button', { name: /confirm|yes/i }).click();
  }

  // Navigation
  async goToPreviousEpisode(): Promise<void> {
    await this.previousEpisodeButton.click();
  }

  async goToNextEpisode(): Promise<void> {
    await this.nextEpisodeButton.click();
  }

  async goBackToPodcast(): Promise<void> {
    await this.backToPodcastLink.click();
  }

  /**
   * Check if segments section exists
   */
  async hasSegments(): Promise<boolean> {
    return this.segmentsSection.isVisible().catch(() => false);
  }

  /**
   * Check if segment detail panel exists
   */
  async hasSegmentPanel(): Promise<boolean> {
    const panel = this.page.locator('[data-testid="segment-panel"], .segment-detail-panel, [class*="segment"][class*="panel"]');
    return panel.isVisible().catch(() => false);
  }

  /**
   * Check if download button exists
   */
  async hasDownloadButton(): Promise<boolean> {
    return this.downloadButton.isVisible().catch(() => false);
  }

  /**
   * Check if share button exists
   */
  async hasShareButton(): Promise<boolean> {
    return this.shareButton.isVisible().catch(() => false);
  }

  /**
   * Click play button (alias for play())
   */
  async clickPlay(): Promise<void> {
    await this.playButton.click();
  }
}
