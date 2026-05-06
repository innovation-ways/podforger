/**
 * E2E Test Fixtures Entry Point
 *
 * This file re-exports all fixtures from the fixtures/ directory.
 * Tests import from here: import { test, expect, db } from '../fixtures';
 *
 * The fixtures provide:
 * - Real database access via DatabaseFixture
 * - External API mocks (Stripe, Tavily, Brevo, TTS)
 * - Test data factories
 * - Page interaction helpers
 */

// Re-export everything from the fixtures module
export {
  test,
  expect,
  factories,
  BasePage,
  testId,
  createTestUser,
  waitForElement,
  screenshot,
  emailUtils,
} from './fixtures/index';

// Re-export database utilities
export {
  DatabaseFixture,
  getDatabaseFixture,
  closeDatabaseFixture,
} from './fixtures/database';

// Re-export mock utilities
export {
  setupAllExternalMocks,
  setupStripeMocks,
  setupTavilyMocks,
  setupBrevoMocks,
  setupTTSMocks,
} from './fixtures/external-api-mocks';

// Re-export types
export type {
  TestUser,
  TestPodcast,
  TestEpisode,
} from './fixtures/database';

export type {
  StripeMockConfig,
  TavilyMockConfig,
  BrevoMockConfig,
  TTSMockConfig,
  AllMocksConfig,
} from './fixtures/external-api-mocks';

export type {
  UserFactoryData,
  PodcastFactoryData,
  EpisodeFactoryData,
  ScheduleFactoryData,
  FeedbackFactoryData,
  NotificationFactoryData,
} from './fixtures/factories';

// =========================================================
// Legacy Compatibility Layer
// =========================================================

import type { Page } from '@playwright/test';

/**
 * Legacy fixtures object for backward compatibility
 * New tests should use the db fixture and factories directly
 *
 * @deprecated Use db fixture and factories instead
 */
export const fixtures = {
  /**
   * Login as test user
   * @deprecated Use the login fixture instead
   */
  async login(page: Page) {
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
    await page.locator('#email').fill('test@example.com');
    await page.locator('#password').fill('password123');
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard|\//, { timeout: 10000 });
  },

  /**
   * Login as a specific user
   * @deprecated Use the login fixture instead
   */
  async loginAs(page: Page, email: string, password: string) {
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });
  },

  /**
   * Logout current user
   * @deprecated Use the logout fixture instead
   */
  async logout(page: Page) {
    await page.goto('/auth/signout');
    await page.getByRole('button', { name: /sign out|log out/i }).click();
    await page.waitForURL(/auth\/signin|login|\//, { timeout: 10000 });
  },
};
