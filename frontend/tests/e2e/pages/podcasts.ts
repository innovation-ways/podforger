/**
 * Podcast Page Objects
 *
 * Page objects for podcast management:
 * - LibraryPage (podcast list)
 * - PodcastDetailPage
 * - PodcastCreatePage (wizard)
 * - PodcastSettingsPage
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

// =========================================================
// Library Page (Podcast List)
// =========================================================

export class LibraryPage extends BasePage {
  // Tabs
  readonly myPodcastsTab: Locator;
  readonly subscribedTab: Locator;
  readonly browseTab: Locator;
  readonly discoverTab: Locator;

  // Podcast Grid
  readonly podcastCards: Locator;
  readonly emptyState: Locator;
  readonly createPodcastButton: Locator;

  // Filters
  readonly searchInput: Locator;
  readonly contentAreaFilter: Locator;
  readonly sortSelect: Locator;

  constructor(page: Page) {
    super(page);

    // Tabs
    this.myPodcastsTab = page.getByRole('tab', { name: /my podcasts|your podcasts/i });
    this.subscribedTab = page.getByRole('tab', { name: /subscribed/i });
    this.browseTab = page.getByRole('tab', { name: /browse/i });
    this.discoverTab = page.getByRole('tab', { name: /discover/i });

    // Podcast Grid
    this.podcastCards = page.locator('[data-testid="podcast-card"], .podcast-card, [class*="podcast"][class*="card"]');
    this.emptyState = page.locator('[data-testid="empty-state"], .empty-state');
    this.createPodcastButton = page.getByRole('button', { name: /create.*podcast|new.*podcast/i });

    // Filters
    this.searchInput = page.locator('[data-testid="search-input"], input[placeholder*="search" i]');
    this.contentAreaFilter = page.locator('[data-testid="content-area-filter"]');
    this.sortSelect = page.locator('[data-testid="sort-select"], select[name="sort"]');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/library');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    const hasTabs = await this.myPodcastsTab.isVisible().catch(() => false);
    const hasCards = await this.podcastCards.first().isVisible().catch(() => false);
    const hasEmpty = await this.emptyState.isVisible().catch(() => false);
    return hasTabs || hasCards || hasEmpty;
  }

  // Tab Navigation
  async selectMyPodcasts(): Promise<void> {
    await this.myPodcastsTab.click();
  }

  async selectSubscribed(): Promise<void> {
    await this.subscribedTab.click();
  }

  async selectBrowse(): Promise<void> {
    await this.browseTab.click();
  }

  async selectDiscover(): Promise<void> {
    await this.discoverTab.click();
  }

  // Podcast Actions
  async getPodcastCount(): Promise<number> {
    return this.podcastCards.count();
  }

  async clickPodcast(index: number): Promise<void> {
    await this.podcastCards.nth(index).click();
  }

  async clickPodcastByTitle(title: string): Promise<void> {
    await this.podcastCards.filter({ hasText: title }).first().click();
  }

  async getPodcastTitle(index: number): Promise<string> {
    const card = this.podcastCards.nth(index);
    const title = card.locator('h3, h4, .title, [class*="title"]').first();
    return (await title.textContent()) || '';
  }

  async search(query: string): Promise<void> {
    await this.searchInput.fill(query);
    // Wait for search to take effect
    await this.page.waitForTimeout(500);
  }

  async clickCreatePodcast(): Promise<void> {
    await this.createPodcastButton.click();
    await this.page.waitForURL(/new|create|wizard/);
  }

  async hasEmptyState(): Promise<boolean> {
    return this.emptyState.isVisible();
  }
}

// =========================================================
// Podcast Detail Page
// =========================================================

export class PodcastDetailPage extends BasePage {
  // Header
  readonly podcastTitle: Locator;
  readonly podcastDescription: Locator;
  readonly coverImage: Locator;
  readonly statusBadge: Locator;

  // Actions
  readonly settingsButton: Locator;
  readonly generateEpisodeButton: Locator;
  readonly deleteButton: Locator;

  // Stats
  readonly episodeCount: Locator;
  readonly subscriberCount: Locator;
  readonly lastUpdated: Locator;

  // Episodes List
  readonly episodesSection: Locator;
  readonly episodeItems: Locator;
  readonly viewAllEpisodesLink: Locator;

  // Tabs
  readonly episodesTab: Locator;
  readonly schedulesTab: Locator;
  readonly analyticsTab: Locator;

  constructor(page: Page) {
    super(page);

    // Header
    this.podcastTitle = page.locator('h1, [data-testid="podcast-title"]');
    this.podcastDescription = page.locator('[data-testid="podcast-description"], .description');
    this.coverImage = page.locator('[data-testid="cover-image"], .cover-image, img[alt*="cover" i]');
    this.statusBadge = page.locator('[data-testid="status-badge"], .status-badge, [class*="badge"]');

    // Actions
    this.settingsButton = page.getByRole('button', { name: /settings/i });
    this.generateEpisodeButton = page.getByRole('button', { name: /generate|create.*episode/i });
    this.deleteButton = page.getByRole('button', { name: /delete/i });

    // Stats
    this.episodeCount = page.locator('[data-testid="episode-count"]');
    this.subscriberCount = page.locator('[data-testid="subscriber-count"]');
    this.lastUpdated = page.locator('[data-testid="last-updated"]');

    // Episodes List
    this.episodesSection = page.locator('[data-testid="episodes-section"], section:has-text("episodes")');
    this.episodeItems = page.locator('[data-testid="episode-item"], .episode-item, .episode-row');
    this.viewAllEpisodesLink = page.getByRole('link', { name: /view all|see all/i });

    // Tabs
    this.episodesTab = page.getByRole('tab', { name: /episodes/i });
    this.schedulesTab = page.getByRole('tab', { name: /schedules/i });
    this.analyticsTab = page.getByRole('tab', { name: /analytics/i });
  }

  async goto(podcastId: number | string): Promise<void> {
    await this.page.goto(`/dashboard/library/podcasts/${podcastId}`);
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.podcastTitle.isVisible();
  }

  async getTitle(): Promise<string> {
    return (await this.podcastTitle.textContent()) || '';
  }

  async getDescription(): Promise<string> {
    return (await this.podcastDescription.textContent()) || '';
  }

  async goToSettings(): Promise<void> {
    await this.settingsButton.click();
    await this.page.waitForURL(/settings/);
  }

  async clickGenerateEpisode(): Promise<void> {
    await this.generateEpisodeButton.click();
  }

  async getEpisodeCount(): Promise<number> {
    return this.episodeItems.count();
  }

  async clickEpisode(index: number): Promise<void> {
    await this.episodeItems.nth(index).click();
  }

  async selectEpisodesTab(): Promise<void> {
    await this.episodesTab.click();
  }

  async selectSchedulesTab(): Promise<void> {
    await this.schedulesTab.click();
  }

  async selectAnalyticsTab(): Promise<void> {
    await this.analyticsTab.click();
  }
}

// =========================================================
// Podcast Create Page (Wizard)
// =========================================================

export class PodcastCreatePage extends BasePage {
  // Step Indicators
  readonly stepIndicator: Locator;
  readonly currentStep: Locator;

  // Step 1: Basic Info
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly languageSelect: Locator;

  // Step 2: Content Areas
  readonly contentAreaCheckboxes: Locator;

  // Step 3: Casters
  readonly casterCards: Locator;
  readonly hostCasterSelect: Locator;
  readonly coCasterSelect: Locator;

  // Step 4: Cover Image
  readonly coverImageUpload: Locator;
  readonly coverImagePreview: Locator;

  // Navigation
  readonly nextButton: Locator;
  readonly backButton: Locator;
  readonly skipButton: Locator;
  readonly createButton: Locator;
  readonly cancelButton: Locator;

  // Validation
  readonly errorMessages: Locator;

  constructor(page: Page) {
    super(page);

    // Step Indicators
    this.stepIndicator = page.locator('[data-testid="step-indicator"], .step-indicator');
    this.currentStep = page.locator('[data-testid="current-step"], .step.active');

    // Step 1: Basic Info
    this.titleInput = page.locator('#title, [name="title"]');
    this.descriptionInput = page.locator('#description, [name="description"], textarea');
    this.languageSelect = page.locator('#language, [name="language"]');

    // Step 2: Content Areas
    this.contentAreaCheckboxes = page.locator('[data-testid="content-area"], input[type="checkbox"][name*="content"]');

    // Step 3: Casters
    this.casterCards = page.locator('[data-testid="caster-card"], .caster-card');
    this.hostCasterSelect = page.locator('[data-testid="host-caster"], #hostCaster');
    this.coCasterSelect = page.locator('[data-testid="co-caster"], #coCaster');

    // Step 4: Cover Image
    this.coverImageUpload = page.locator('input[type="file"]');
    this.coverImagePreview = page.locator('[data-testid="cover-preview"], .cover-preview');

    // Navigation
    this.nextButton = page.getByRole('button', { name: /next|continue/i });
    this.backButton = page.getByRole('button', { name: /back|previous/i });
    this.skipButton = page.getByRole('button', { name: /skip/i });
    this.createButton = page.getByRole('button', { name: /create|finish|done/i });
    this.cancelButton = page.getByRole('button', { name: /cancel/i });

    // Validation
    this.errorMessages = page.locator('[role="alert"], .error-message, .text-red-500');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/library/podcasts/new');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.titleInput.isVisible();
  }

  // Step 1: Basic Info
  async fillBasicInfo(data: {
    title: string;
    description?: string;
    language?: string;
  }): Promise<void> {
    await this.titleInput.fill(data.title);
    if (data.description) {
      await this.descriptionInput.fill(data.description);
    }
    if (data.language) {
      await this.languageSelect.selectOption(data.language);
    }
  }

  // Step 2: Content Areas
  async selectContentAreas(areas: string[]): Promise<void> {
    for (const area of areas) {
      await this.page
        .locator(`[data-testid="content-area-${area}"], label:has-text("${area}")`)
        .click();
    }
  }

  // Step 3: Casters
  async selectCaster(index: number): Promise<void> {
    await this.casterCards.nth(index).click();
  }

  async selectCasterByName(name: string): Promise<void> {
    await this.casterCards.filter({ hasText: name }).first().click();
  }

  // Navigation
  async goToNextStep(): Promise<void> {
    await this.nextButton.click();
  }

  async goToPreviousStep(): Promise<void> {
    await this.backButton.click();
  }

  async skipStep(): Promise<void> {
    await this.skipButton.click();
  }

  async finishCreation(): Promise<void> {
    await this.createButton.click();
    await this.page.waitForURL(/podcasts\/\d+|library/);
  }

  async cancel(): Promise<void> {
    await this.cancelButton.click();
  }

  // Complete Flow
  async createPodcast(data: {
    title: string;
    description?: string;
    contentAreas?: string[];
  }): Promise<void> {
    // Step 1
    await this.fillBasicInfo(data);
    await this.goToNextStep();

    // Step 2 (if content areas provided)
    if (data.contentAreas && data.contentAreas.length > 0) {
      await this.selectContentAreas(data.contentAreas);
    }
    await this.goToNextStep();

    // Step 3 - Select first available caster
    if (await this.casterCards.first().isVisible()) {
      await this.selectCaster(0);
    }
    await this.goToNextStep();

    // Step 4 - Skip cover image
    await this.skipButton.click().catch(() => {
      // Skip might not be available
    });

    // Finish
    await this.finishCreation();
  }

  async hasValidationError(): Promise<boolean> {
    return this.errorMessages.first().isVisible();
  }

  async getValidationErrors(): Promise<string[]> {
    const errors: string[] = [];
    const count = await this.errorMessages.count();
    for (let i = 0; i < count; i++) {
      const text = await this.errorMessages.nth(i).textContent();
      if (text) errors.push(text);
    }
    return errors;
  }
}

// =========================================================
// Podcast Settings Page
// =========================================================

export class PodcastSettingsPage extends BasePage {
  // Tabs/Sections
  readonly generalTab: Locator;
  readonly castersTab: Locator;
  readonly advancedTab: Locator;
  readonly dangerTab: Locator;

  // General Settings
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly languageSelect: Locator;
  readonly saveButton: Locator;

  // Caster Settings
  readonly hostCasterSelect: Locator;
  readonly coCasterSelect: Locator;

  // Advanced Settings
  readonly topicFocusInput: Locator;
  readonly llmProviderSelect: Locator;

  // Danger Zone
  readonly pausePodcastButton: Locator;
  readonly deletePodcastButton: Locator;
  readonly confirmDeleteInput: Locator;
  readonly confirmDeleteButton: Locator;

  // Feedback
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Tabs/Sections
    this.generalTab = page.getByRole('tab', { name: /general/i });
    this.castersTab = page.getByRole('tab', { name: /casters|voices/i });
    this.advancedTab = page.getByRole('tab', { name: /advanced/i });
    this.dangerTab = page.getByRole('tab', { name: /danger/i });

    // General Settings
    this.titleInput = page.locator('#title, [name="title"]');
    this.descriptionInput = page.locator('#description, [name="description"]');
    this.languageSelect = page.locator('#language, [name="language"]');
    this.saveButton = page.getByRole('button', { name: /save|update/i });

    // Caster Settings
    this.hostCasterSelect = page.locator('[data-testid="host-caster"], #hostCaster');
    this.coCasterSelect = page.locator('[data-testid="co-caster"], #coCaster');

    // Advanced Settings
    this.topicFocusInput = page.locator('#topicFocus, [name="topicFocus"]');
    this.llmProviderSelect = page.locator('#llmProvider, [name="llmProvider"]');

    // Danger Zone
    this.pausePodcastButton = page.getByRole('button', { name: /pause/i });
    this.deletePodcastButton = page.getByRole('button', { name: /delete.*podcast/i });
    this.confirmDeleteInput = page.locator('#confirmDelete, [name="confirmDelete"]');
    this.confirmDeleteButton = page.getByRole('button', { name: /confirm.*delete|yes.*delete/i });

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message, .toast-success');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(podcastId: number | string): Promise<void> {
    await this.page.goto(`/dashboard/library/podcasts/${podcastId}/settings`);
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.titleInput.isVisible();
  }

  async updateTitle(title: string): Promise<void> {
    await this.titleInput.fill(title);
    await this.saveButton.click();
    await this.waitForToast(/saved|updated/i);
  }

  async updateDescription(description: string): Promise<void> {
    await this.descriptionInput.fill(description);
    await this.saveButton.click();
    await this.waitForToast(/saved|updated/i);
  }

  async selectGeneralTab(): Promise<void> {
    await this.generalTab.click();
  }

  async selectCastersTab(): Promise<void> {
    await this.castersTab.click();
  }

  async selectAdvancedTab(): Promise<void> {
    await this.advancedTab.click();
  }

  async selectDangerTab(): Promise<void> {
    await this.dangerTab.click();
  }

  async deletePodcast(confirmText: string): Promise<void> {
    await this.selectDangerTab();
    await this.deletePodcastButton.click();
    await this.confirmDeleteInput.fill(confirmText);
    await this.confirmDeleteButton.click();
    await this.page.waitForURL(/library/);
  }
}
