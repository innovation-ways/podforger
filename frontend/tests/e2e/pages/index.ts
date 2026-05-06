/**
 * Page Objects Index
 *
 * Central export for all page objects used in E2E tests.
 *
 * Usage:
 * ```typescript
 * import { LoginPage, DashboardPage } from '../pages';
 *
 * test('user can login', async ({ page }) => {
 *   const loginPage = new LoginPage(page);
 *   await loginPage.goto();
 *   await loginPage.login('user@example.com', 'password');
 *
 *   const dashboard = new DashboardPage(page);
 *   expect(await dashboard.isDisplayed()).toBe(true);
 * });
 * ```
 */

// Authentication Pages
export {
  LoginPage,
  RegisterPage,
  ForgotPasswordPage,
  ResetPasswordPage,
  SignOutPage,
} from './auth';

// Dashboard
export { DashboardPage } from './dashboard';

// Podcasts
export {
  LibraryPage,
  PodcastDetailPage,
  PodcastCreatePage,
  PodcastSettingsPage,
} from './podcasts';

// Episodes
export { EpisodeListPage, EpisodeDetailPage } from './episodes';

// Schedules
export {
  SchedulesPage,
  CreateScheduleDialog,
  ScheduleSidePanel,
} from './schedules';

// Settings
export {
  SettingsPage,
  ProfileSettingsPage,
  NotificationSettingsPage,
  UsageSettingsPage,
  AccountSettingsPage,
  UpgradePage,
} from './settings';

// =========================================================
// Page Factory
// =========================================================

import { Page } from '@playwright/test';
import { LoginPage } from './auth';
import { DashboardPage } from './dashboard';
import { LibraryPage, PodcastDetailPage, PodcastCreatePage } from './podcasts';
import { EpisodeListPage, EpisodeDetailPage } from './episodes';
import { SchedulesPage } from './schedules';
import { SettingsPage, UpgradePage } from './settings';

/**
 * Page factory for convenient page object instantiation
 *
 * Usage:
 * ```typescript
 * import { pages } from '../pages';
 *
 * test('user journey', async ({ page }) => {
 *   const p = pages(page);
 *   await p.login.goto();
 *   await p.login.login('user@example.com', 'password');
 *   await p.dashboard.navigateToLibrary();
 *   await p.library.clickCreatePodcast();
 * });
 * ```
 */
export function pages(page: Page) {
  return {
    // Auth
    login: new LoginPage(page),

    // Main
    dashboard: new DashboardPage(page),
    library: new LibraryPage(page),
    episodes: new EpisodeListPage(page),
    schedules: new SchedulesPage(page),
    settings: new SettingsPage(page),
    upgrade: new UpgradePage(page),

    // Detail pages (factory functions since they need IDs)
    podcastDetail: (id: number | string) => new PodcastDetailPage(page),
    episodeDetail: (podcastId: number | string, episodeId: number | string) =>
      new EpisodeDetailPage(page),
    podcastCreate: () => new PodcastCreatePage(page),
  };
}

// =========================================================
// Type Exports
// =========================================================

export type { Page, Locator } from '@playwright/test';
