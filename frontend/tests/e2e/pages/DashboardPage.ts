/**
 * Dashboard Page Object
 *
 * Page object pattern for dashboard page interactions
 */

import { Page, Locator } from '@playwright/test';

export class DashboardPage {
  readonly page: Page;
  readonly createPodcastButton: Locator;
  readonly podcastList: Locator;
  readonly episodesList: Locator;
  readonly usageStats: Locator;
  readonly nextScheduledEpisode: Locator;

  constructor(page: Page) {
    this.page = page;
    this.createPodcastButton = page.locator('button:has-text("Create Podcast")');
    this.podcastList = page.locator('[data-testid="podcast-list"]');
    this.episodesList = page.locator('[data-testid="episodes-list"]');
    this.usageStats = page.locator('[data-testid="usage-stats"]');
    this.nextScheduledEpisode = page.locator('[data-testid="next-scheduled-episode"]');
  }

  async goto() {
    await this.page.goto('/dashboard');
  }

  async clickCreatePodcast() {
    await this.createPodcastButton.click();
  }

  async getPodcastCount(): Promise<number> {
    return await this.podcastList.locator('[data-testid="podcast-card"]').count();
  }

  async clickPodcast(title: string) {
    await this.page.locator(`[data-testid="podcast-card"]:has-text("${title}")`).click();
  }

  async getUsagePercentage(): Promise<string | null> {
    return await this.usageStats.locator('[data-testid="usage-percentage"]').textContent();
  }

  async hasNextScheduledEpisode(): Promise<boolean> {
    return await this.nextScheduledEpisode.isVisible();
  }
}
