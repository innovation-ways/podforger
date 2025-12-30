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
  // Navigation Tabs
  readonly profileTab: Locator;
  readonly notificationsTab: Locator;
  readonly usageTab: Locator;
  readonly billingTab: Locator;
  readonly accountTab: Locator;

  // Common Elements
  readonly pageTitle: Locator;
  readonly saveButton: Locator;
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    // Navigation Tabs
    this.profileTab = page.getByRole('link', { name: /profile/i });
    this.notificationsTab = page.getByRole('link', { name: /notifications/i });
    this.usageTab = page.getByRole('link', { name: /usage/i });
    this.billingTab = page.getByRole('link', { name: /billing|subscription/i });
    this.accountTab = page.getByRole('link', { name: /account|security/i });

    // Common Elements
    this.pageTitle = page.locator('h1, [data-testid="page-title"]');
    this.saveButton = page.getByRole('button', { name: /save|update/i });
    this.successMessage = page.locator('[role="status"], .success-message, .toast-success');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/settings');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.profileTab.isVisible() || this.pageTitle.isVisible();
  }

  async goToProfile(): Promise<void> {
    await this.profileTab.click();
    await this.page.waitForURL(/settings\/profile|settings$/);
  }

  async goToNotifications(): Promise<void> {
    await this.notificationsTab.click();
    await this.page.waitForURL(/settings\/notifications/);
  }

  async goToUsage(): Promise<void> {
    await this.usageTab.click();
    await this.page.waitForURL(/settings\/usage/);
  }

  async goToBilling(): Promise<void> {
    await this.billingTab.click();
    await this.page.waitForURL(/settings\/billing/);
  }

  async goToAccount(): Promise<void> {
    await this.accountTab.click();
    await this.page.waitForURL(/settings\/account/);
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

    // Form Fields
    this.firstNameInput = page.locator('#firstName, [name="firstName"]');
    this.lastNameInput = page.locator('#lastName, [name="lastName"]');
    this.emailInput = page.locator('#email, [name="email"]');
    this.timezoneSelect = page.locator('#timezone, [name="timezone"]');
    this.countrySelect = page.locator('#country, [name="country"]');
    this.languageSelect = page.locator('#language, [name="language"]');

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
    await this.page.goto('/dashboard/settings/profile');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.firstNameInput.isVisible();
  }

  async updateName(firstName: string, lastName: string): Promise<void> {
    await this.firstNameInput.fill(firstName);
    await this.lastNameInput.fill(lastName);
    await this.saveButton.click();
  }

  async updateTimezone(timezone: string): Promise<void> {
    await this.timezoneSelect.selectOption(timezone);
    await this.saveButton.click();
  }

  async getEmail(): Promise<string> {
    return (await this.emailInput.inputValue()) || '';
  }

  async getFirstName(): Promise<string> {
    return (await this.firstNameInput.inputValue()) || '';
  }

  async getLastName(): Promise<string> {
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

    // Email Notifications
    this.emailOnEpisodeComplete = page.locator('[name="emailOnEpisodeComplete"], #emailOnEpisodeComplete');
    this.emailOnEpisodeError = page.locator('[name="emailOnEpisodeError"], #emailOnEpisodeError');
    this.emailOnPodcastInvite = page.locator('[name="emailOnPodcastInvite"], #emailOnPodcastInvite');
    this.emailWeeklyDigest = page.locator('[name="emailWeeklyDigest"], #emailWeeklyDigest');
    this.emailMarketing = page.locator('[name="emailMarketing"], #emailMarketing');

    // Push Notifications
    this.pushNotificationsToggle = page.locator('[name="pushNotifications"], #pushNotifications');

    // Actions
    this.saveButton = page.getByRole('button', { name: /save|update/i });

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/settings/notifications');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.emailOnEpisodeComplete.isVisible();
  }

  async toggleEpisodeCompleteEmail(enabled: boolean): Promise<void> {
    const isChecked = await this.emailOnEpisodeComplete.isChecked();
    if (isChecked !== enabled) {
      await this.emailOnEpisodeComplete.click();
    }
  }

  async toggleWeeklyDigest(enabled: boolean): Promise<void> {
    const isChecked = await this.emailWeeklyDigest.isChecked();
    if (isChecked !== enabled) {
      await this.emailWeeklyDigest.click();
    }
  }

  async toggleMarketing(enabled: boolean): Promise<void> {
    const isChecked = await this.emailMarketing.isChecked();
    if (isChecked !== enabled) {
      await this.emailMarketing.click();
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
  // Current Usage
  readonly usageProgress: Locator;
  readonly minutesUsed: Locator;
  readonly minutesLimit: Locator;
  readonly usagePercentage: Locator;

  // Usage History
  readonly usageHistorySection: Locator;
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

    // Current Usage
    this.usageProgress = page.locator('[data-testid="usage-progress"], .usage-progress');
    this.minutesUsed = page.locator('[data-testid="minutes-used"]');
    this.minutesLimit = page.locator('[data-testid="minutes-limit"]');
    this.usagePercentage = page.locator('[data-testid="usage-percentage"]');

    // Usage History
    this.usageHistorySection = page.locator('[data-testid="usage-history"], .usage-history');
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
    return this.usageProgress.isVisible() || this.usageHistorySection.isVisible();
  }

  async getUsagePercentage(): Promise<number> {
    const text = await this.usagePercentage.textContent();
    return parseInt(text?.replace('%', '') || '0', 10);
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

    // Password Change
    this.currentPasswordInput = page.locator('#currentPassword, [name="currentPassword"]');
    this.newPasswordInput = page.locator('#newPassword, [name="newPassword"]');
    this.confirmPasswordInput = page.locator('#confirmPassword, [name="confirmPassword"]');
    this.changePasswordButton = page.getByRole('button', { name: /change.*password|update.*password/i });

    // Email Change
    this.newEmailInput = page.locator('#newEmail, [name="newEmail"]');
    this.changeEmailButton = page.getByRole('button', { name: /change.*email|update.*email/i });

    // Danger Zone
    this.dangerZoneSection = page.locator('[data-testid="danger-zone"], .danger-zone');
    this.deleteAccountButton = page.getByRole('button', { name: /delete.*account/i });
    this.deleteConfirmInput = page.locator('#deleteConfirm, [name="deleteConfirm"]');
    this.deleteConfirmButton = page.getByRole('button', { name: /confirm.*delete|permanently.*delete/i });

    // Dialogs
    this.deleteAccountDialog = page.locator('[data-testid="delete-dialog"], [role="dialog"]');

    // Feedback
    this.successMessage = page.locator('[role="status"], .success-message');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/settings/account');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.currentPasswordInput.isVisible() || this.dangerZoneSection.isVisible();
  }

  async changePassword(
    currentPassword: string,
    newPassword: string,
    confirmPassword?: string
  ): Promise<void> {
    await this.currentPasswordInput.fill(currentPassword);
    await this.newPasswordInput.fill(newPassword);
    await this.confirmPasswordInput.fill(confirmPassword || newPassword);
    await this.changePasswordButton.click();
  }

  async changeEmail(newEmail: string): Promise<void> {
    await this.newEmailInput.fill(newEmail);
    await this.changeEmailButton.click();
  }

  async deleteAccount(confirmText: string): Promise<void> {
    await this.deleteAccountButton.click();
    await this.deleteAccountDialog.waitFor({ state: 'visible' });
    await this.deleteConfirmInput.fill(confirmText);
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
  // Plan Cards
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

    // Plan Cards
    this.planCards = page.locator('[data-testid="plan-card"], .plan-card');
    this.freePlanCard = page.locator('[data-testid="plan-free"]');
    this.proPlanCard = page.locator('[data-testid="plan-pro"]');
    this.enterprisePlanCard = page.locator('[data-testid="plan-enterprise"]');

    // Billing Toggle
    this.billingToggle = page.locator('[data-testid="billing-toggle"]');
    this.monthlyOption = page.getByRole('button', { name: /monthly/i });
    this.annualOption = page.getByRole('button', { name: /annual|yearly/i });

    // Current Plan
    this.currentPlanBadge = page.locator('[data-testid="current-plan-badge"], .current-plan');

    // Actions
    this.upgradeToPro = page.getByRole('button', { name: /upgrade.*pro|get.*pro/i });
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
    return this.planCards.first().isVisible();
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
    return (await this.currentPlanBadge.textContent()) || '';
  }

  async getPlanCount(): Promise<number> {
    return this.planCards.count();
  }

  async getPackageCount(): Promise<number> {
    return this.packageCards.count();
  }
}
