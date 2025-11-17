/**
 * Podcast Wizard Page Object
 *
 * Page object pattern for podcast creation wizard interactions
 */

import { Page, Locator } from '@playwright/test';

export class PodcastWizardPage {
  readonly page: Page;
  readonly titleInput: Locator;
  readonly descriptionInput: Locator;
  readonly languageSelect: Locator;
  readonly nextButton: Locator;
  readonly backButton: Locator;
  readonly submitButton: Locator;
  readonly currentStep: Locator;

  constructor(page: Page) {
    this.page = page;
    this.titleInput = page.locator('[name="title"]');
    this.descriptionInput = page.locator('[name="description"]');
    this.languageSelect = page.locator('[name="language"]');
    this.nextButton = page.locator('button:has-text("Next")');
    this.backButton = page.locator('button:has-text("Back")');
    this.submitButton = page.locator('button:has-text("Create Podcast")');
    this.currentStep = page.locator('[data-testid="wizard-step"]');
  }

  async goto() {
    await this.page.goto('/podcasts/create');
  }

  async fillBasicInfo(title: string, description: string, language: string) {
    await this.titleInput.fill(title);
    await this.descriptionInput.fill(description);
    await this.languageSelect.selectOption(language);
  }

  async clickNext() {
    await this.nextButton.click();
  }

  async clickBack() {
    await this.backButton.click();
  }

  async clickSubmit() {
    await this.submitButton.click();
  }

  async getCurrentStep(): Promise<string | null> {
    return await this.currentStep.getAttribute('data-step');
  }

  async uploadCoverImage(filePath: string) {
    const fileInput = this.page.locator('input[type="file"][name="coverImage"]');
    await fileInput.setInputFiles(filePath);
  }

  async selectFrequency(frequency: string) {
    await this.page.locator(`[data-testid="frequency-${frequency}"]`).click();
  }

  async setPublicationTime(time: string) {
    await this.page.locator('[name="timeOfDay"]').fill(time);
  }

  async selectHost(casterName: string) {
    await this.page.locator(`[data-testid="caster-${casterName}"]`).click();
  }

  async selectContentAreas(areas: string[]) {
    for (const area of areas) {
      await this.page.locator(`[data-testid="content-area-${area}"]`).check();
    }
  }
}
