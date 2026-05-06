/**
 * Settings Page Objects
 *
 * Page objects for user settings:
 * - SettingsPage (main)
 * - ProfileSettings
 * - NotificationSettings
 * - UsageSettings
 * - AccountSettings (danger zone)
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

// =========================================================
// Settings Page (Main)
// =========================================================

export class SettingsPage extends BasePage {
  // Navigation Tabs - Only 3 tabs exist: Account, Billing, Usage
  readonly accountTab: Locator;
  readonly billingTab: Locator;
  readonly usageTab: Locator;

  // Aliases for backwards compatibility
  readonly profileTab: Locator;
  readonly notificationsTab: Locator;

  // Common Elements
  readonly pageTitle: Locator;
  readonly saveButton: Locator;
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Navigation Tabs (Settings layout uses role="tab")
    // Only 3 tabs exist in the actual implementation
    this.accountTab = page.getByRole('tab', { name: /^account$/i });
    this.billingTab = page.getByRole('tab', { name: /^billing$/i });
    this.usageTab = page.getByRole('tab', { name: /^usage$/i });

    // Aliases for backwards compatibility
    // Profile, notifications, and account security are all on the Account tab
    this.profileTab = this.accountTab;
    this.notificationsTab = this.accountTab; // Notifications section is on Account tab

    // Common Elements
    this.pageTitle = page.locator('h1, [data-testid="settings-page"]');
    this.saveButton = page.locator('[data-testid="settings-save-button"]');
    this.successMessage = page.locator('[role="status"], .success-message, .toast-success');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/settings');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for page to load
    await this.page.waitForLoadState('load');
    await this.page.waitForTimeout(2000); // Wait for React hydration

    // Check for Account tab or the settings page container
    const hasTab = await this.accountTab.isVisible().catch(() => false);
    const hasPage = await this.page.locator('[data-testid="settings-page"]').isVisible().catch(() => false);
    return hasTab || hasPage;
  }

  async goToProfile(): Promise<void> {
    // Profile is on the Account tab
    await this.accountTab.scrollIntoViewIfNeeded();
    await this.accountTab.click();
    await this.page.waitForURL(/\/dashboard\/settings$/, { timeout: 15000 });
  }

  async goToNotifications(): Promise<void> {
    // Notifications section is on the Account tab, just scroll to it
    await this.accountTab.scrollIntoViewIfNeeded();
    await this.accountTab.click();
    await this.page.waitForURL(/\/dashboard\/settings$/, { timeout: 15000 });
  }

  async goToUsage(): Promise<void> {
    await this.usageTab.scrollIntoViewIfNeeded();
    await this.usageTab.click();
    await this.page.waitForURL(/\/dashboard\/settings\/usage/, { timeout: 15000 });
  }

  async goToBilling(): Promise<void> {
    await this.billingTab.scrollIntoViewIfNeeded();
    await this.billingTab.click();
    await this.page.waitForURL(/\/dashboard\/settings\/billing/, { timeout: 15000 });
  }

  async goToAccount(): Promise<void> {
    // Account security is on the Account tab
    await this.accountTab.scrollIntoViewIfNeeded();
    await this.accountTab.click();
    await this.page.waitForURL(/\/dashboard\/settings$/, { timeout: 15000 });
  }

  async waitForSaveSuccess(): Promise<void> {
    await this.successMessage.waitFor({ state: 'visible', timeout: 5000 });
  }

  async hasError(): Promise<boolean> {
    return this.errorMessage.isVisible();
  }
}

// =========================================================
// Profile Settings
// =========================================================

export class ProfileSettingsPage extends BasePage {
  // Form Fields
  readonly firstNameInput: Locator;
  readonly lastNameInput: Locator;
  readonly emailInput: Locator;
  readonly timezoneSelect: Locator;
  readonly countrySelect: Locator;
  readonly languageSelect: Locator;

  // Avatar
  readonly avatarImage: Locator;
  readonly uploadAvatarButton: Locator;
  readonly removeAvatarButton: Locator;
  readonly avatarFileInput: Locator;

  // Actions
  readonly saveButton: Locator;

  // Feedback
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Form Fields - using data-testid from actual implementation
    this.firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
    this.lastNameInput = page.locator('[data-testid="settings-lastname-input"]');
    this.emailInput = page.locator('[data-testid="settings-email-input"]');
    this.timezoneSelect = page.locator('[data-testid="settings-timezone-select"]');
    this.countrySelect = page.locator('[data-testid="settings-country-select"]');
    this.languageSelect = page.locator('[data-testid="settings-language-select"]');

    // Avatar
    this.avatarImage = page.locator('[data-testid="avatar"], .avatar img');
    this.uploadAvatarButton = page.getByRole('button', { name: /upload|change.*avatar/i });
    this.removeAvatarButton = page.getByRole('button', { name: /remove.*avatar/i });
    this.avatarFileInput = page.locator('input[type="file"]');

    // Actions
    this.saveButton = page.getByRole('button', { name: /save|update.*profile/i });

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    // Profile section is on the main settings page, not a separate route
    await this.page.goto('/dashboard/settings');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for the settings page to load
    await this.page.waitForLoadState('load');

    // Wait for the settings-page container to be visible (not skeleton)
    await this.page.locator('[data-testid="settings-page"]').waitFor({ state: 'visible', timeout: 15000 });

    // Wait for the email input to exist and be attached
    await this.emailInput.waitFor({ state: 'attached', timeout: 10000 });

    // Wait for React to finish hydrating and populating form from API
    // Fixed wait is more reliable than networkidle (which can timeout with polling/websockets)
    await this.page.waitForTimeout(3000);

    try {
      await this.emailInput.scrollIntoViewIfNeeded({ timeout: 5000 });
      return await this.emailInput.isVisible();
    } catch {
      return false;
    }
  }

  async updateName(firstName: string, lastName: string): Promise<void> {
    // CRITICAL: Wait for form data to be populated before making changes
    // Otherwise save button stays disabled because formData hasn't loaded yet
    await this.firstNameInput.scrollIntoViewIfNeeded();

    // Poll until form has actual data (not empty) - up to 20 seconds for E2E environment
    for (let i = 0; i < 20; i++) {
      const currentValue = await this.firstNameInput.inputValue();
      if (currentValue && currentValue.trim()) {
        break; // Form data is loaded
      }
      await this.page.waitForTimeout(1000);
    }

    // Now make the changes
    await this.firstNameInput.clear();
    await this.firstNameInput.fill(firstName);

    await this.lastNameInput.scrollIntoViewIfNeeded();
    await this.lastNameInput.clear();
    await this.lastNameInput.fill(lastName);

    // Wait for hasUnsavedChanges to update (useEffect needs to run)
    await this.page.waitForTimeout(500);

    await this.saveButton.scrollIntoViewIfNeeded();
    await this.saveButton.click();

    // Wait for save to complete and unsaved changes indicator to disappear
    await this.page.waitForTimeout(2000);
  }

  async updateTimezone(timezone: string): Promise<void> {
    // Wait for form data to be loaded first
    await this.firstNameInput.scrollIntoViewIfNeeded();
    for (let i = 0; i < 20; i++) {
      const currentValue = await this.firstNameInput.inputValue();
      if (currentValue && currentValue.trim()) {
        break;
      }
      await this.page.waitForTimeout(1000);
    }

    // Radix UI custom select - need to click to open dropdown
    await this.timezoneSelect.scrollIntoViewIfNeeded();
    await this.timezoneSelect.click();
    await this.page.waitForTimeout(1000);

    // Wait for dropdown options to appear
    await this.page.waitForSelector('[role="option"]', { state: 'visible', timeout: 10000 });
    await this.page.waitForTimeout(500);

    // Find and click the timezone option
    const timezoneOption = this.page.getByRole('option').filter({ hasText: new RegExp(timezone, 'i') });
    await timezoneOption.first().click({ timeout: 5000 });

    // Wait for hasUnsavedChanges to update
    await this.page.waitForTimeout(500);

    await this.saveButton.click();
  }

  async getEmail(): Promise<string> {
    await this.emailInput.scrollIntoViewIfNeeded();
    // Poll for non-empty value with retries (up to 20 seconds for E2E environment)
    for (let i = 0; i < 20; i++) {
      const value = await this.emailInput.inputValue();
      if (value && value.trim()) {
        return value;
      }
      await this.page.waitForTimeout(1000);
    }
    // Final attempt after 20 seconds
    return (await this.emailInput.inputValue()) || '';
  }

  async getFirstName(): Promise<string> {
    await this.firstNameInput.scrollIntoViewIfNeeded();
    // Poll for non-empty value with retries (up to 20 seconds for E2E environment)
    for (let i = 0; i < 20; i++) {
      const value = await this.firstNameInput.inputValue();
      if (value && value.trim()) {
        return value;
      }
      await this.page.waitForTimeout(1000);
    }
    // Final attempt after 20 seconds
    return (await this.firstNameInput.inputValue()) || '';
  }

  async getLastName(): Promise<string> {
    await this.lastNameInput.scrollIntoViewIfNeeded();
    // Poll for non-empty value with retries (up to 20 seconds for E2E environment)
    for (let i = 0; i < 20; i++) {
      const value = await this.lastNameInput.inputValue();
      if (value && value.trim()) {
        return value;
      }
      await this.page.waitForTimeout(1000);
    }
    // Final attempt after 20 seconds
    return (await this.lastNameInput.inputValue()) || '';
  }
}

// =========================================================
// Notification Settings
// =========================================================

export class NotificationSettingsPage extends BasePage {
  // Email Notifications
  readonly emailOnEpisodeComplete: Locator;
  readonly emailOnEpisodeError: Locator;
  readonly emailOnPodcastInvite: Locator;
  readonly emailWeeklyDigest: Locator;
  readonly emailMarketing: Locator;

  // Push Notifications
  readonly pushNotificationsToggle: Locator;

  // Actions
  readonly saveButton: Locator;

  // Feedback
  readonly successMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Email Notifications - using data-testid-switch from actual implementation
    this.emailOnEpisodeComplete = page.locator('[data-testid="notification-episode-complete-switch"]');
    this.emailOnEpisodeError = page.locator('[data-testid="notification-episode-error-switch"]');
    this.emailOnPodcastInvite = page.locator('[data-testid="notification-podcast-invite-switch"]');
    this.emailWeeklyDigest = page.locator('[data-testid="notification-weekly-digest-switch"]');
    this.emailMarketing = page.locator('[data-testid="notification-marketing-switch"]');

    // Push Notifications
    this.pushNotificationsToggle = page.locator('[name="pushNotifications"], #pushNotifications');

    // Actions
    this.saveButton = page.getByRole('button', { name: /save|update/i });

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message');
  }

  async goto(): Promise<void> {
    // Notifications section is on the main settings page, not a separate route
    await this.page.goto('/dashboard/settings');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for the settings page to load
    await this.page.waitForLoadState('load');

    // Wait for the settings-page container to be visible (not skeleton)
    await this.page.locator('[data-testid="settings-page"]').waitFor({ state: 'visible', timeout: 15000 });

    // Wait for the notification switch to exist and be attached
    await this.emailOnEpisodeComplete.waitFor({ state: 'attached', timeout: 10000 });

    // Fixed wait for React hydration and data loading
    await this.page.waitForTimeout(3000);

    try {
      await this.emailOnEpisodeComplete.scrollIntoViewIfNeeded({ timeout: 5000 });
      return await this.emailOnEpisodeComplete.isVisible();
    } catch {
      return false;
    }
  }

  async toggleEpisodeCompleteEmail(enabled: boolean): Promise<void> {
    await this.emailOnEpisodeComplete.scrollIntoViewIfNeeded();

    // Wait for the switch to be enabled (not disabled by tier restrictions)
    await this.emailOnEpisodeComplete.waitFor({ state: 'attached', timeout: 10000 });

    // Wait for preferences to load and switch to stabilize
    for (let i = 0; i < 10; i++) {
      const isDisabled = await this.emailOnEpisodeComplete.isDisabled().catch(() => true);
      if (!isDisabled) {
        break;
      }
      await this.page.waitForTimeout(1000);
    }

    const isChecked = await this.emailOnEpisodeComplete.isChecked();
    if (isChecked !== enabled) {
      await this.emailOnEpisodeComplete.click();
      // Wait for hasUnsavedChanges to update
      await this.page.waitForTimeout(500);
    }
  }

  async toggleWeeklyDigest(enabled: boolean): Promise<void> {
    await this.emailWeeklyDigest.scrollIntoViewIfNeeded();

    // Wait for the switch to be enabled (not disabled by tier restrictions)
    await this.emailWeeklyDigest.waitFor({ state: 'attached', timeout: 10000 });

    // Wait for preferences to load and switch to stabilize
    for (let i = 0; i < 10; i++) {
      const isDisabled = await this.emailWeeklyDigest.isDisabled().catch(() => true);
      if (!isDisabled) {
        break;
      }
      await this.page.waitForTimeout(1000);
    }

    const isChecked = await this.emailWeeklyDigest.isChecked();
    if (isChecked !== enabled) {
      await this.emailWeeklyDigest.click();
      // Wait for hasUnsavedChanges to update
      await this.page.waitForTimeout(500);
    }
  }

  async toggleMarketing(enabled: boolean): Promise<void> {
    await this.emailMarketing.scrollIntoViewIfNeeded();

    // Wait for the switch to be ready
    await this.emailMarketing.waitFor({ state: 'attached', timeout: 10000 });

    // Wait for preferences to load (marketing is available to all tiers, so no disabled check needed)
    await this.page.waitForTimeout(2000);

    const isChecked = await this.emailMarketing.isChecked();
    if (isChecked !== enabled) {
      await this.emailMarketing.click();
      // Wait for hasUnsavedChanges to update
      await this.page.waitForTimeout(500);
    }
  }

  async save(): Promise<void> {
    await this.saveButton.click();
  }
}

// =========================================================
// Usage Settings Page
// =========================================================

export class UsageSettingsPage extends BasePage {
  // Page Container
  readonly pageContainer: Locator;

  // Summary Section
  readonly usageSummarySection: Locator;
  readonly thisMonthCard: Locator;
  readonly minutesUsed: Locator;
  readonly minutesLimit: Locator;

  // Usage History
  readonly usageHistoryItems: Locator;
  readonly filterSelect: Locator;

  // Package Credits
  readonly packageCreditsSection: Locator;
  readonly packageCreditsBalance: Locator;
  readonly buyMoreButton: Locator;

  // Subscription Info
  readonly currentPlan: Locator;
  readonly renewalDate: Locator;
  readonly upgradeButton: Locator;

  constructor(page: Page) {
    super(page);

    // Page Container
    this.pageContainer = page.locator('[data-testid="usage-history-page"]');

    // Summary Section
    this.usageSummarySection = page.locator('[data-testid="usage-summary-section"]');
    this.thisMonthCard = page.locator('[data-testid="this-month-card"]');
    this.minutesUsed = page.locator('[data-testid="minutes-used"]');
    this.minutesLimit = page.locator('[data-testid="minutes-limit"]');

    // Usage History
    this.usageHistoryItems = page.locator('[data-testid="usage-item"], .usage-item');
    this.filterSelect = page.locator('[data-testid="filter-select"], #filter');

    // Package Credits
    this.packageCreditsSection = page.locator('[data-testid="package-credits"]');
    this.packageCreditsBalance = page.locator('[data-testid="credits-balance"]');
    this.buyMoreButton = page.getByRole('button', { name: /buy.*more|add.*minutes/i });

    // Subscription Info
    this.currentPlan = page.locator('[data-testid="current-plan"]');
    this.renewalDate = page.locator('[data-testid="renewal-date"]');
    this.upgradeButton = page.getByRole('button', { name: /upgrade/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/settings/usage');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.pageContainer.isVisible() || this.usageSummarySection.isVisible();
  }

  async getUsagePercentage(): Promise<number> {
    // Extract percentage from "X% of monthly quota used" text in thisMonthCard
    const cardText = await this.thisMonthCard.textContent();
    const match = cardText?.match(/(\d+)%\s+of\s+monthly\s+quota\s+used/i);
    return match ? parseInt(match[1], 10) : 0;
  }

  async getMinutesUsed(): Promise<number> {
    const text = await this.minutesUsed.textContent();
    return parseFloat(text || '0');
  }

  async getMinutesLimit(): Promise<number> {
    const text = await this.minutesLimit.textContent();
    return parseFloat(text || '0');
  }

  async getHistoryItemCount(): Promise<number> {
    return this.usageHistoryItems.count();
  }

  async filterHistory(period: string): Promise<void> {
    await this.filterSelect.selectOption(period);
  }

  async clickBuyMore(): Promise<void> {
    await this.buyMoreButton.click();
  }

  async clickUpgrade(): Promise<void> {
    await this.upgradeButton.click();
  }
}

// =========================================================
// Account Settings (Danger Zone)
// =========================================================

export class AccountSettingsPage extends BasePage {
  // Password Change
  readonly currentPasswordInput: Locator;
  readonly newPasswordInput: Locator;
  readonly confirmPasswordInput: Locator;
  readonly changePasswordButton: Locator;

  // Email Change
  readonly newEmailInput: Locator;
  readonly changeEmailButton: Locator;

  // Danger Zone
  readonly dangerZoneSection: Locator;
  readonly deleteAccountButton: Locator;
  readonly deleteConfirmInput: Locator;
  readonly deleteConfirmButton: Locator;

  // Dialogs
  readonly deleteAccountDialog: Locator;

  // Feedback
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Password Change - using data-testid from actual implementation
    this.currentPasswordInput = page.locator('[data-testid="current-password-input"]');
    this.newPasswordInput = page.locator('[data-testid="new-password-input"]');
    this.confirmPasswordInput = page.locator('[data-testid="confirm-new-password-input"]');
    this.changePasswordButton = page.locator('[data-testid="change-password-button"]');

    // Email Change
    this.newEmailInput = page.locator('#newEmail, [name="newEmail"]');
    this.changeEmailButton = page.getByRole('button', { name: /change.*email|update.*email/i });

    // Danger Zone - using data-testid from actual implementation
    this.dangerZoneSection = page.locator('[data-testid="delete-account-section"]');
    this.deleteAccountButton = page.locator('[data-testid="delete-account-button"]');
    this.deleteConfirmInput = page.locator('[data-testid="delete-password-input"]');
    this.deleteConfirmButton = page.locator('[data-testid="confirm-delete-button"]');

    // Dialogs
    this.deleteAccountDialog = page.locator('[data-testid="change-password-dialog"], [role="dialog"]');

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    // Account security/danger zone is on the main settings page, not a separate route
    await this.page.goto('/dashboard/settings');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for the settings page to load
    await this.page.waitForLoadState('load');

    // Wait for the settings-page container to be visible (not skeleton)
    await this.page.locator('[data-testid="settings-page"]').waitFor({ state: 'visible', timeout: 15000 });

    // Wait for the danger zone section to exist and be attached
    await this.dangerZoneSection.waitFor({ state: 'attached', timeout: 10000 });

    // Fixed wait for React hydration and data loading
    await this.page.waitForTimeout(3000);

    // The danger zone (delete account) section is at the bottom of the page
    try {
      await this.dangerZoneSection.scrollIntoViewIfNeeded({ timeout: 5000 });
      return await this.dangerZoneSection.isVisible();
    } catch {
      return false;
    }
  }

  async changePassword(
    currentPassword: string,
    newPassword: string,
    confirmPassword?: string
  ): Promise<void> {
    await this.currentPasswordInput.scrollIntoViewIfNeeded();
    await this.currentPasswordInput.fill(currentPassword);
    await this.newPasswordInput.scrollIntoViewIfNeeded();
    await this.newPasswordInput.fill(newPassword);
    await this.confirmPasswordInput.scrollIntoViewIfNeeded();
    await this.confirmPasswordInput.fill(confirmPassword || newPassword);
    await this.changePasswordButton.scrollIntoViewIfNeeded();
    await this.changePasswordButton.click();
  }

  async changeEmail(newEmail: string): Promise<void> {
    await this.newEmailInput.fill(newEmail);
    await this.changeEmailButton.click();
  }

  async deleteAccount(confirmText: string): Promise<void> {
    await this.deleteAccountButton.scrollIntoViewIfNeeded();
    await this.deleteAccountButton.click();
    await this.deleteAccountDialog.waitFor({ state: 'visible' });
    await this.deleteConfirmInput.scrollIntoViewIfNeeded();
    await this.deleteConfirmInput.fill(confirmText);
    await this.deleteConfirmButton.scrollIntoViewIfNeeded();
    await this.deleteConfirmButton.click();
  }

  async hasPasswordChangeError(): Promise<boolean> {
    return this.errorMessage.isVisible();
  }

  async getErrorMessage(): Promise<string> {
    return (await this.errorMessage.textContent()) || '';
  }
}

// =========================================================
// Upgrade Page
// =========================================================

export class UpgradePage extends BasePage {
  // Plan Cards (UpgradePlanCard uses data-testid="upgrade-plan-card-{tierName}")
  readonly planCards: Locator;
  readonly freePlanCard: Locator;
  readonly proPlanCard: Locator;
  readonly enterprisePlanCard: Locator;

  // Billing Toggle
  readonly billingToggle: Locator;
  readonly monthlyOption: Locator;
  readonly annualOption: Locator;

  // Current Plan
  readonly currentPlanBadge: Locator;

  // Actions
  readonly upgradeToPro: Locator;
  readonly contactSales: Locator;

  // Package Section
  readonly minutePackagesSection: Locator;
  readonly packageCards: Locator;

  constructor(page: Page) {
    super(page);

    // Plan Cards - actual implementation uses "upgrade-plan-card-{tierName}"
    this.planCards = page.locator('[data-testid^="upgrade-plan-card-"]');
    this.freePlanCard = page.locator('[data-testid="upgrade-plan-card-free"]');
    this.proPlanCard = page.locator('[data-testid="upgrade-plan-card-pro"]');
    this.enterprisePlanCard = page.locator('[data-testid="upgrade-plan-card-enterprise"]');

    // Billing Toggle
    this.billingToggle = page.locator('[data-testid="billing-toggle"]');
    this.monthlyOption = page.getByRole('button', { name: /monthly/i });
    this.annualOption = page.getByRole('button', { name: /annual|yearly/i });

    // Current Plan - actual implementation uses tier name badge
    this.currentPlanBadge = page.locator('text=/free|pro|enterprise|current/i').first();

    // Actions
    this.upgradeToPro = page.getByRole('button', { name: /upgrade.*pro|get.*pro/i }).first();
    this.contactSales = page.getByRole('button', { name: /contact.*sales/i });

    // Package Section
    this.minutePackagesSection = page.locator('[data-testid="minute-packages"]');
    this.packageCards = page.locator('[data-testid="package-card"], .package-card');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/upgrade');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Check if page is loaded by looking for plan cards or "no upgrades" message
    const hasCards = await this.planCards.first().isVisible().catch(() => false);
    const hasNoUpgradesMessage = await this.page.locator('text=/highest tier|no upgrades available/i').isVisible().catch(() => false);
    return hasCards || hasNoUpgradesMessage;
  }

  async selectMonthly(): Promise<void> {
    await this.monthlyOption.click();
  }

  async selectAnnual(): Promise<void> {
    await this.annualOption.click();
  }

  async clickUpgradeToPro(): Promise<void> {
    await this.upgradeToPro.click();
  }

  async clickPackage(index: number): Promise<void> {
    await this.packageCards.nth(index).click();
  }

  async getCurrentPlan(): Promise<string> {
    // CurrentPlanBadge shows tier name in <p> with font-semibold class
    const tierNameElement = this.page.locator('[data-testid="current-plan-badge"] .font-semibold');
    return (await tierNameElement.textContent()) || '';
  }

  async getPlanCount(): Promise<number> {
    return this.planCards.count();
  }

  async getPackageCount(): Promise<number> {
    return this.packageCards.count();
  }
}
