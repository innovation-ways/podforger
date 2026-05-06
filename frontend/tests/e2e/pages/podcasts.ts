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
    // Create Podcast is a link in sidebar, not a button on the page
    this.createPodcastButton = page.getByRole('link', { name: /create.*podcast|new.*podcast/i });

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
    // Wait for redirect chain: /dashboard/podcasts/new -> /podcasts/new
    await this.page.waitForURL(/\/podcasts\/new$/, { timeout: 15000 });
    await this.page.waitForLoadState('domcontentloaded');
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

  // Episodes List (on episodes page, not podcast detail)
  readonly episodesSection: Locator;
  readonly episodeItems: Locator;
  readonly viewAllEpisodesLink: Locator;

  // Episode Statistics (on podcast detail page)
  readonly episodeStatistics: Locator;
  readonly viewEpisodesButton: Locator;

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

    // Episodes List (on /podcasts/[id]/episodes page)
    this.episodesSection = page.locator('[data-testid="episodes-section"], section:has-text("episodes")');
    // Match episode rows: either with testid, or button role with cursor-pointer class (specific to EpisodeRow)
    this.episodeItems = page.locator('[data-testid^="episode-row"], [data-testid="episode-item"], div[role="button"][tabindex="0"].cursor-pointer');
    this.viewAllEpisodesLink = page.getByRole('link', { name: /view all|see all/i });

    // Episode Statistics (on podcast detail page)
    this.episodeStatistics = page.locator('[data-testid="episode-statistics"]');
    this.viewEpisodesButton = page.locator('[data-testid="view-episodes-button"]');

    // Tabs
    this.episodesTab = page.getByRole('tab', { name: /episodes/i });
    this.schedulesTab = page.getByRole('tab', { name: /schedules/i });
    this.analyticsTab = page.getByRole('tab', { name: /analytics/i });
  }

  async goto(podcastId: number | string): Promise<void> {
    await this.page.goto(`/podcasts/${podcastId}`);
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for DOM to be ready (don't use networkidle - it times out with API polling)
    await this.page.waitForLoadState('domcontentloaded');
    try {
      await this.podcastTitle.waitFor({ state: 'visible', timeout: 10000 });
      return true;
    } catch {
      return false;
    }
  }

  /**
   * Click on a specific episode by episode ID
   */
  async clickEpisode(episodeId: number | string): Promise<void> {
    // Try to click an episode link/row that contains the episode ID
    const episodeLink = this.page.locator(`a[href*="episodes/${episodeId}"], [data-episode-id="${episodeId}"]`).first();
    if (await episodeLink.isVisible().catch(() => false)) {
      await episodeLink.click();
    } else {
      // Fallback to clicking the first episode item
      await this.episodeItems.first().click();
    }
  }

  /**
   * Wait for page content to fully load
   */
  async waitForPageLoad(): Promise<void> {
    await this.page.waitForLoadState('domcontentloaded');
    await Promise.race([
      this.podcastTitle.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
      this.page.locator('.error, [role="alert"]').waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
    ]);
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
    // Wait for DOM and give React time to render the episodes list
    await this.page.waitForLoadState('domcontentloaded');
    await this.page.waitForTimeout(1000);
    return this.episodeItems.count();
  }

  /**
   * Wait for episodes to load on the episodes page
   */
  async waitForEpisodes(timeout = 10000): Promise<boolean> {
    await this.page.waitForLoadState('domcontentloaded');
    try {
      await this.episodeItems.first().waitFor({ state: 'visible', timeout });
      return true;
    } catch {
      // No episodes found (might be empty state)
      return false;
    }
  }

  /**
   * Click on episode by index (backwards compatible)
   * Note: Podcast detail page doesn't show episodes - use goToEpisodesPage() first
   */
  async clickEpisodeByIndex(index: number): Promise<void> {
    await this.episodeItems.nth(index).click();
    // Wait for navigation to episode detail page
    await this.page.waitForURL(/\/episodes\/\d+/, { timeout: 10000 });
    await this.page.waitForLoadState('domcontentloaded');
  }

  /**
   * Navigate to episodes list page via View All button or direct URL
   */
  async goToEpisodesPage(): Promise<void> {
    // Wait for page to render
    await this.page.waitForLoadState('domcontentloaded');
    await this.page.waitForTimeout(1000);

    // Try clicking the View Episodes button if visible
    const buttonVisible = await this.viewEpisodesButton.isVisible().catch(() => false);
    if (buttonVisible) {
      await this.viewEpisodesButton.click();
    } else {
      // Fallback: navigate directly via URL
      const currentUrl = this.page.url();
      const episodesUrl = currentUrl.replace(/\/podcasts\/(\d+).*/, '/podcasts/$1/episodes');
      await this.page.goto(episodesUrl);
    }

    await this.page.waitForLoadState('domcontentloaded');
    // Wait for URL to change to episodes page
    await this.page.waitForURL(/\/episodes/, { timeout: 10000 });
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
    // Use testid to avoid matching <meta name="description"> and other textareas
    this.descriptionInput = page.getByTestId('description-input');
    this.languageSelect = page.locator('#language, [name="language"]');

    // Step 2: Content Areas
    this.contentAreaCheckboxes = page.locator('[data-testid="content-area"], input[type="checkbox"][name*="content"]');

    // Step 4: Casters - use prefix match for caster-card testids
    this.casterCards = page.locator('[data-testid^="caster-card-"]');
    this.hostCasterSelect = page.locator('[data-testid="host-caster-selection"]');
    this.coCasterSelect = page.locator('[data-testid="guest-caster-selection"]');

    // Step 4: Cover Image
    this.coverImageUpload = page.locator('input[type="file"]');
    this.coverImagePreview = page.locator('[data-testid="cover-preview"], .cover-preview');

    // Navigation - use testids to avoid matching Next.js dev tools button
    this.nextButton = page.getByTestId('wizard-next-button');
    this.backButton = page.getByTestId('wizard-back-button');
    this.skipButton = page.getByRole('button', { name: /skip/i });
    // Review step has 'create-podcast-button' testid
    this.createButton = page.getByTestId('create-podcast-button');
    this.cancelButton = page.getByRole('button', { name: /cancel/i });

    // Validation
    this.errorMessages = page.locator('[role="alert"], .error-message, .text-red-500');
  }

  async goto(): Promise<void> {
    await this.page.goto('/podcasts/new');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    await this.page.waitForLoadState('domcontentloaded');
    try {
      // F108: Wizard now starts with Content Area step (Step 1)
      // Check for wizard presence by looking for progress indicator or any step content
      const wizardPresent = await this.page.locator('[data-testid="wizard-progress"], [data-testid^="wizard-step-"]').first().waitFor({ state: 'visible', timeout: 10000 });
      return !!wizardPresent || true;
    } catch {
      return false;
    }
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

  // Step 3: Content Areas (Note: wizard step 3, after Basic Info and Episode Configuration)
  async selectContentAreas(areas: string[]): Promise<void> {
    // Wait for step 3 to be visible first
    await this.page.locator('[data-testid="wizard-step-3"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Wait for content areas to load from API (longer timeout for slow API responses)
    await this.page.locator('[data-testid="content-areas-grid"]').waitFor({ state: 'visible', timeout: 20000 });

    // Wait for animations to settle
    await this.page.waitForTimeout(500);

    for (const area of areas) {
      // Find content area card by text content (h4 contains the name)
      const card = this.page.locator('[data-testid^="content-area-card-"]').filter({ hasText: area });
      await card.click();
    }
  }

  /**
   * Check if we're on a specific step by testid
   */
  async isOnStep(step: number): Promise<boolean> {
    return this.page.locator(`[data-testid="wizard-step-${step}"]`).isVisible().catch(() => false);
  }

  /**
   * Navigate to a specific wizard step
   * Step 1: Basic Info, Step 2: Episode Config, Step 3: Content Areas, Step 4: Casters, Step 5: Review
   */
  async goToStep(targetStep: number): Promise<void> {
    // Keep clicking Next until we reach the target step
    for (let attempts = 0; attempts < 5; attempts++) {
      if (await this.isOnStep(targetStep)) {
        return;
      }
      await this.goToNextStep();
      await this.page.waitForTimeout(500); // Wait for transition
    }
  }

  // Step 4: Casters
  async selectCaster(index: number): Promise<void> {
    // Wait for the casters step to fully load (use first() to avoid strict mode with multiple elements)
    await this.page.locator('[data-testid="wizard-step-4"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Wait for host caster section to be visible
    await this.page.locator('[data-testid="host-caster-selection"]').waitFor({ state: 'visible', timeout: 10000 });

    // Wait for caster cards to be loaded
    await this.page.waitForSelector('[data-testid^="select-caster-"]', { state: 'visible', timeout: 15000 });

    // Wait for animations to settle
    await this.page.waitForTimeout(1000);

    // Find all caster selection buttons in the host section
    const hostSection = this.page.locator('[data-testid="host-caster-selection"]');
    const casterButtons = hostSection.locator('[data-testid^="select-caster-"]');
    const buttonCount = await casterButtons.count();

    if (buttonCount === 0) {
      throw new Error('No host caster selection buttons found');
    }

    if (index >= buttonCount) {
      throw new Error(`Caster index ${index} out of range, only ${buttonCount} casters available`);
    }

    const selectButton = casterButtons.nth(index);

    // Scroll to button and ensure it's visible
    await selectButton.scrollIntoViewIfNeeded();
    await selectButton.waitFor({ state: 'visible', timeout: 5000 });

    // Click the button using Playwright's click method
    await selectButton.click({ force: true });

    // Wait for selection to register in React state
    await this.page.waitForTimeout(500);

    // Verify selection succeeded by checking for bg-primary class
    const hasSelectedClass = await selectButton.evaluate((el) => {
      return el.classList.contains('bg-primary');
    }).catch(() => false);

    if (!hasSelectedClass) {
      // Try using dispatchEvent for native click
      await selectButton.dispatchEvent('click');
      await this.page.waitForTimeout(500);
    }
  }

  async selectCasterByName(name: string): Promise<void> {
    await this.casterCards.filter({ hasText: name }).first().click();
  }

  // Navigation
  async goToNextStep(): Promise<void> {
    // Get current step number before clicking (use first() to avoid strict mode violation)
    const stepBefore = await this.page.locator('[data-testid^="wizard-step-"]').first().getAttribute('data-testid');
    const stepNumBefore = stepBefore ? parseInt(stepBefore.replace('wizard-step-', '')) : 0;

    // Check if next button is enabled - if not, validation is preventing progress
    const isEnabled = await this.nextButton.isEnabled().catch(() => false);
    if (!isEnabled) {
      // Button is disabled due to validation - don't click, just return
      await this.page.waitForTimeout(500); // Allow time for validation messages to appear
      return;
    }

    await this.nextButton.click();

    // Wait for transition - either step changes or error toast appears
    await this.page.waitForTimeout(1000); // Allow more time for wizard transition

    // Wait for next step to appear (current step + 1)
    if (stepNumBefore < 5) {
      const nextStepNum = stepNumBefore + 1;
      // Don't catch errors - let them bubble up if step transition fails
      await this.page.locator(`[data-testid="wizard-step-${nextStepNum}"]`).first().waitFor({
        state: 'visible',
        timeout: 10000,
      });

      // Additional wait for step content to fully render
      await this.page.waitForTimeout(500);
    }
  }

  async goToPreviousStep(): Promise<void> {
    // Back button only appears after step 1
    await this.backButton.waitFor({ state: 'visible', timeout: 5000 });
    await this.backButton.click();
    await this.page.waitForTimeout(500);
  }

  async skipStep(): Promise<void> {
    await this.skipButton.click();
  }

  async finishCreation(): Promise<void> {
    // Check what step we're on
    const currentStepEl = await this.page.locator('[data-testid^="wizard-step-"]').first();
    const testid = await currentStepEl.getAttribute('data-testid');
    const currentStep = testid ? parseInt(testid.replace('wizard-step-', '')) : 0;

    // If not on step 5, navigate there first
    if (currentStep < 5) {
      console.log(`Currently on step ${currentStep}, navigating to step 5...`);
      for (let step = currentStep; step < 5; step++) {
        await this.goToNextStep();
      }
    }

    // Now wait for Review step to be fully visible
    await this.page.locator('[data-testid="wizard-step-5"]').first().waitFor({ state: 'visible', timeout: 10000 });
    await this.createButton.click();
    await this.page.waitForURL(/podcasts\/\d+|dashboard.*podcasts|library/, { timeout: 15000 });
  }

  async cancel(): Promise<void> {
    await this.cancelButton.click();

    // Wait for confirmation dialog and click "Yes, Cancel"
    const confirmDialog = this.page.locator('[data-testid="cancel-dialog"]');
    await confirmDialog.waitFor({ state: 'visible', timeout: 5000 }).catch(() => {
      // If dialog doesn't appear, maybe cancel navigates directly
    });

    // Click the confirm button if dialog appeared
    const confirmButton = this.page.locator('[data-testid="cancel-confirm-yes"]');
    if (await confirmButton.isVisible().catch(() => false)) {
      await confirmButton.click();
      // Cancel can navigate to /podcasts, /dashboard, or /library
      await this.page.waitForURL(/podcasts|dashboard|library/, { timeout: 10000 });
    }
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
    await this.page.goto(`/podcasts/${podcastId}/settings`);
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
