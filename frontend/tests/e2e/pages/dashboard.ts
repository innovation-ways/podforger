/**
 * Dashboard Page Object
 *
 * Main dashboard page after login showing:
 * - Usage statistics
 * - Recent episodes
 * - Quick actions
 * - Notifications
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

export class DashboardPage extends BasePage {
  // Navigation
  readonly sidebar: Locator;
  readonly libraryLink: Locator;
  readonly episodesLink: Locator;
  readonly schedulesLink: Locator;
  readonly settingsLink: Locator;
  readonly upgradeLink: Locator;

  // Header
  readonly userMenu: Locator;
  readonly notificationBell: Locator;
  readonly notificationBadge: Locator;

  // Usage Section
  readonly usageCard: Locator;
  readonly usageProgress: Locator;
  readonly usageText: Locator;
  readonly minutesUsed: Locator;
  readonly minutesLimit: Locator;

  // Recent Episodes
  readonly recentEpisodesSection: Locator;
  readonly episodeCards: Locator;
  readonly viewAllEpisodesLink: Locator;

  // Quick Actions
  readonly createPodcastButton: Locator;
  readonly generateEpisodeButton: Locator;
  readonly buyMinutesButton: Locator;

  // Empty States
  readonly emptyState: Locator;
  readonly getStartedButton: Locator;

  // Main dashboard container
  readonly dashboardContainer: Locator;

  constructor(page: Page) {
    super(page);

    // Main dashboard container
    this.dashboardContainer = page.locator('[data-testid="dashboard-page"]');

    // Navigation
    this.sidebar = page.locator('[data-testid="sidebar"], nav, aside');
    // Use exact match for Library to avoid matching "My Podcasts"
    this.libraryLink = page.getByRole('link', { name: 'Library' });
    this.episodesLink = page.getByRole('link', { name: /episodes/i });
    this.schedulesLink = page.getByRole('link', { name: /schedules/i });
    this.settingsLink = page.getByRole('link', { name: /settings/i });
    this.upgradeLink = page.getByRole('link', { name: /upgrade/i });

    // Header
    this.userMenu = page.locator('[data-testid="user-menu"], .user-menu, button:has([alt*="avatar"])');
    this.notificationBell = page.locator('[data-testid="notification-bell"], button:has-text("notifications"), [aria-label*="notification"]');
    this.notificationBadge = page.locator('[data-testid="notification-badge"], .notification-badge');

    // Usage Section
    this.usageCard = page.locator('[data-testid="usage-card"], .usage-card, [class*="usage"]').first();
    this.usageProgress = page.locator('[data-testid="usage-progress"], [role="progressbar"]').first();
    this.usageText = page.locator('[data-testid="usage-text"]');
    this.minutesUsed = page.locator('[data-testid="minutes-used"]');
    this.minutesLimit = page.locator('[data-testid="minutes-limit"]');

    // Recent Episodes
    this.recentEpisodesSection = page.locator('[data-testid="recent-episodes"], section:has-text("recent")');
    this.episodeCards = page.locator('[data-testid="episode-card"], .episode-card, [class*="episode"][class*="card"]');
    this.viewAllEpisodesLink = page.getByRole('link', { name: /view all|see all/i });

    // Quick Actions
    this.createPodcastButton = page.getByRole('button', { name: /create.*podcast|new.*podcast/i });
    this.generateEpisodeButton = page.getByRole('button', { name: /generate.*episode|new.*episode/i });
    this.buyMinutesButton = page.getByRole('button', { name: /buy.*minutes|add.*minutes/i });

    // Empty States
    this.emptyState = page.locator('[data-testid="empty-state"], .empty-state');
    this.getStartedButton = page.getByRole('button', { name: /get started|create.*first/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Check for dashboard page container first
    const hasDashboard = await this.dashboardContainer.isVisible().catch(() => false);
    if (hasDashboard) return true;

    // Fallback: Check for either usage card or empty state
    const hasUsage = await this.usageCard.isVisible().catch(() => false);
    const hasEmpty = await this.emptyState.isVisible().catch(() => false);
    return hasUsage || hasEmpty;
  }

  // =========================================================
  // Navigation Actions
  // =========================================================

  async navigateToLibrary(): Promise<void> {
    await this.libraryLink.click();
    await this.page.waitForURL(/library|podcasts/);
  }

  async navigateToEpisodes(): Promise<void> {
    await this.episodesLink.click();
    await this.page.waitForURL(/episodes/);
  }

  async navigateToSchedules(): Promise<void> {
    await this.schedulesLink.click();
    await this.page.waitForURL(/schedules/);
  }

  async navigateToSettings(): Promise<void> {
    await this.settingsLink.click();
    await this.page.waitForURL(/settings/);
  }

  async navigateToUpgrade(): Promise<void> {
    await this.upgradeLink.click();
    await this.page.waitForURL(/upgrade/);
  }

  // =========================================================
  // User Menu Actions
  // =========================================================

  async openUserMenu(): Promise<void> {
    await this.userMenu.click();
  }

  async signOut(): Promise<void> {
    await this.openUserMenu();
    await this.page.getByRole('menuitem', { name: /sign out|log out/i }).click();
    await this.page.waitForURL(/signin|login/);
  }

  // =========================================================
  // Notifications
  // =========================================================

  async openNotifications(): Promise<void> {
    await this.notificationBell.click();
  }

  async getUnreadNotificationCount(): Promise<number> {
    if (await this.notificationBadge.isVisible()) {
      const text = await this.notificationBadge.textContent();
      return parseInt(text || '0', 10);
    }
    return 0;
  }

  // =========================================================
  // Usage Information
  // =========================================================

  async getUsagePercentage(): Promise<number> {
    const progressBar = this.usageProgress;
    if (await progressBar.isVisible()) {
      const value = await progressBar.getAttribute('aria-valuenow');
      if (value) return parseInt(value, 10);

      // Try to get from style width
      const style = await progressBar.getAttribute('style');
      const widthMatch = style?.match(/width:\s*(\d+)/);
      if (widthMatch) return parseInt(widthMatch[1], 10);
    }
    return 0;
  }

  async getUsageText(): Promise<string> {
    if (await this.usageText.isVisible()) {
      return (await this.usageText.textContent()) || '';
    }
    return '';
  }

  // =========================================================
  // Episodes
  // =========================================================

  async getRecentEpisodeCount(): Promise<number> {
    return this.episodeCards.count();
  }

  async clickEpisode(index: number): Promise<void> {
    await this.episodeCards.nth(index).click();
  }

  async getEpisodeTitle(index: number): Promise<string> {
    const card = this.episodeCards.nth(index);
    const title = card.locator('h3, h4, .title, [class*="title"]').first();
    return (await title.textContent()) || '';
  }

  // =========================================================
  // Quick Actions
  // =========================================================

  async clickCreatePodcast(): Promise<void> {
    await this.createPodcastButton.click();
  }

  async clickGenerateEpisode(): Promise<void> {
    await this.generateEpisodeButton.click();
  }

  async clickBuyMinutes(): Promise<void> {
    await this.buyMinutesButton.click();
  }

  // =========================================================
  // Empty State
  // =========================================================

  async hasEmptyState(): Promise<boolean> {
    return this.emptyState.isVisible();
  }

  async clickGetStarted(): Promise<void> {
    await this.getStartedButton.click();
  }

  // =========================================================
  // Wait Helpers
  // =========================================================

  /**
   * Wait for dashboard to fully load (for visual regression testing)
   */
  async waitForDashboardLoad(): Promise<void> {
    // Use 'load' instead of 'networkidle' to avoid timeout with polling/long-running requests
    await this.page.waitForLoadState('load');

    // Wait for dashboard container, usage card, or empty state to be visible
    await Promise.race([
      this.dashboardContainer.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
      this.usageCard.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
      this.emptyState.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {}),
    ]);

    // Small delay for animations
    await this.page.waitForTimeout(200);
  }
}
