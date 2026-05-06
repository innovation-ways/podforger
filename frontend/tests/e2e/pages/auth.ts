/**
 * Authentication Page Objects
 *
 * Page objects for authentication flows:
 * - LoginPage
 * - RegisterPage
 * - ForgotPasswordPage
 * - ResetPasswordPage
 * - SignOutPage
 */

import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from '../fixtures';

// =========================================================
// Login Page
// =========================================================

export class LoginPage extends BasePage {
  // Locators
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly signInButton: Locator;
  readonly forgotPasswordLink: Locator;
  readonly registerLink: Locator;
  readonly errorMessage: Locator;
  readonly googleSignInButton: Locator;

  constructor(page: Page) {
    super(page);
    this.emailInput = page.locator('#email');
    this.passwordInput = page.locator('#password');
    this.signInButton = page.getByRole('button', { name: /sign in/i });
    this.forgotPasswordLink = page.getByRole('link', { name: /forgot.*password/i });
    this.registerLink = page.getByRole('link', { name: /sign up|register|create.*account/i });
    this.errorMessage = page.locator('[role="alert"], .error-message, .text-red-500');
    this.googleSignInButton = page.getByRole('button', { name: /google/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/auth/signin');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.emailInput.isVisible();
  }

  /**
   * Fill login form
   */
  async fillCredentials(email: string, password: string): Promise<void> {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
  }

  /**
   * Submit login form
   */
  async submit(): Promise<void> {
    await this.signInButton.click();
  }

  /**
   * Complete login flow
   */
  async login(email: string, password: string): Promise<void> {
    await this.fillCredentials(email, password);
    await Promise.all([
      this.page.waitForURL(/dashboard/, { timeout: 30000 }),
      this.submit(),
    ]);
  }

  /**
   * Attempt login expecting failure
   * Returns error message text, or URL error parameter, or indication of failure
   */
  async loginExpectingError(email: string, password: string): Promise<string> {
    await this.fillCredentials(email, password);
    await this.submit();

    // Wait a moment for the page to respond
    await this.page.waitForTimeout(2000);

    // Check for URL error parameter (NextAuth redirects with ?error=CredentialsSignin)
    const url = this.page.url();
    const urlParams = new URL(url).searchParams;
    const errorParam = urlParams.get('error');

    if (errorParam) {
      // Map NextAuth error codes to user-friendly messages
      if (errorParam === 'CredentialsSignin') {
        return 'Invalid email or password';
      }
      return errorParam;
    }

    // Check for visible error message
    try {
      const isVisible = await this.errorMessage.isVisible();
      if (isVisible) {
        const text = await this.errorMessage.innerText();
        if (text) return text;
      }
    } catch {
      // Ignore
    }

    // Check for any [role="alert"] element
    try {
      const alertElement = this.page.locator('[role="alert"]').first();
      if (await alertElement.isVisible()) {
        const text = await alertElement.innerText();
        if (text) return text;
      }
    } catch {
      // Ignore
    }

    // If still on signin page, that's an error indication
    if (url.includes('signin')) {
      return 'Login failed - still on signin page';
    }

    return '';
  }

  /**
   * Navigate to forgot password
   */
  async goToForgotPassword(): Promise<void> {
    await this.forgotPasswordLink.click();
    await this.page.waitForURL(/forgot-password|reset-password/);
  }

  /**
   * Navigate to registration
   */
  async goToRegister(): Promise<void> {
    await this.registerLink.click();
    await this.page.waitForURL(/register|signup/);
  }
}

// =========================================================
// Register Page
// =========================================================

export class RegisterPage extends BasePage {
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly confirmPasswordInput: Locator;
  readonly firstNameInput: Locator;
  readonly lastNameInput: Locator;
  readonly termsCheckbox: Locator;
  readonly submitButton: Locator;
  readonly errorMessage: Locator;
  readonly signInLink: Locator;

  constructor(page: Page) {
    super(page);
    this.emailInput = page.locator('#email, [name="email"]');
    this.passwordInput = page.locator('#password, [name="password"]');
    this.confirmPasswordInput = page.locator('#confirmPassword, [name="confirmPassword"]');
    this.firstNameInput = page.locator('#firstName, [name="firstName"]');
    this.lastNameInput = page.locator('#lastName, [name="lastName"]');
    this.termsCheckbox = page.locator('#terms, [name="terms"]');
    this.submitButton = page.getByRole('button', { name: /sign up|register|create/i });
    this.errorMessage = page.locator('[role="alert"], .error-message');
    this.signInLink = page.getByRole('link', { name: /sign in|login/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/auth/register');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.emailInput.isVisible();
  }

  /**
   * Fill registration form
   */
  async fillForm(data: {
    email: string;
    password: string;
    confirmPassword?: string;
    firstName?: string;
    lastName?: string;
    acceptTerms?: boolean;
  }): Promise<void> {
    await this.emailInput.fill(data.email);
    await this.passwordInput.fill(data.password);

    if (await this.confirmPasswordInput.isVisible()) {
      await this.confirmPasswordInput.fill(data.confirmPassword || data.password);
    }

    if (data.firstName && (await this.firstNameInput.isVisible())) {
      await this.firstNameInput.fill(data.firstName);
    }

    if (data.lastName && (await this.lastNameInput.isVisible())) {
      await this.lastNameInput.fill(data.lastName);
    }

    if (data.acceptTerms !== false && (await this.termsCheckbox.isVisible())) {
      await this.termsCheckbox.check();
    }
  }

  /**
   * Submit registration form
   */
  async submit(): Promise<void> {
    await this.submitButton.click();
  }

  /**
   * Complete registration flow
   */
  async register(data: {
    email: string;
    password: string;
    firstName?: string;
    lastName?: string;
  }): Promise<void> {
    await this.fillForm(data);
    await Promise.all([
      this.page.waitForURL(/dashboard|verify|confirmation/, { timeout: 15000 }),
      this.submit(),
    ]);
  }
}

// =========================================================
// Forgot Password Page
// =========================================================

export class ForgotPasswordPage extends BasePage {
  readonly emailInput: Locator;
  readonly submitButton: Locator;
  readonly successMessage: Locator;
  readonly errorMessage: Locator;
  readonly backToLoginLink: Locator;

  constructor(page: Page) {
    super(page);
    this.emailInput = page.locator('#email, [name="email"]');
    this.submitButton = page.getByRole('button', { name: /send|reset|submit/i });
    this.successMessage = page.locator('.success-message, [role="status"]');
    this.errorMessage = page.locator('[role="alert"], .error-message');
    this.backToLoginLink = page.getByRole('link', { name: /back.*login|sign in/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/auth/forgot-password');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.emailInput.isVisible();
  }

  /**
   * Request password reset
   */
  async requestReset(email: string): Promise<void> {
    await this.emailInput.fill(email);
    await this.submitButton.click();
  }

  /**
   * Wait for success message
   */
  async waitForSuccess(): Promise<void> {
    await this.successMessage.waitFor({ state: 'visible', timeout: 5000 });
  }
}

// =========================================================
// Reset Password Page
// =========================================================

export class ResetPasswordPage extends BasePage {
  readonly newPasswordInput: Locator;
  readonly confirmPasswordInput: Locator;
  readonly submitButton: Locator;
  readonly successMessage: Locator;
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);
    this.newPasswordInput = page.locator('#newPassword, #password, [name="newPassword"]');
    this.confirmPasswordInput = page.locator('#confirmPassword, [name="confirmPassword"]');
    this.submitButton = page.getByRole('button', { name: /reset|update|change/i });
    this.successMessage = page.locator('.success-message, [role="status"]');
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(token: string): Promise<void> {
    await this.page.goto(`/auth/reset-password?token=${token}`);
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    return this.newPasswordInput.isVisible();
  }

  /**
   * Reset password with new password
   */
  async resetPassword(newPassword: string): Promise<void> {
    await this.newPasswordInput.fill(newPassword);
    if (await this.confirmPasswordInput.isVisible()) {
      await this.confirmPasswordInput.fill(newPassword);
    }
    await this.submitButton.click();
  }
}

// =========================================================
// Sign Out Page
// =========================================================

export class SignOutPage extends BasePage {
  readonly signOutButton: Locator;
  readonly cancelButton: Locator;

  constructor(page: Page) {
    super(page);
    this.signOutButton = page.getByRole('button', { name: /sign out|log out|yes/i });
    this.cancelButton = page.getByRole('button', { name: /cancel|no|back/i });
  }

  async goto(): Promise<void> {
    await this.page.goto('/auth/signout');
    // Wait for sign out button instead of networkidle (avoids timeout with polling/long requests)
    await this.signOutButton.waitFor({ state: 'visible', timeout: 10000 });
  }

  /**
   * Override waitForReady to avoid networkidle timeout
   */
  protected async waitForReady(): Promise<void> {
    await this.signOutButton.waitFor({ state: 'visible', timeout: 10000 });
  }

  async isDisplayed(): Promise<boolean> {
    return this.signOutButton.isVisible();
  }

  /**
   * Confirm sign out
   */
  async confirmSignOut(): Promise<void> {
    await Promise.all([
      this.page.waitForURL(/signin|login|\/$/),
      this.signOutButton.click(),
    ]);
  }

  /**
   * Cancel sign out
   */
  async cancelSignOut(): Promise<void> {
    await this.cancelButton.click();
  }
}
