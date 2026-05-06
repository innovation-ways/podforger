/**
 * Schedules Page Object
 *
 * Page object for schedule management with calendar view
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

export class SchedulesPage extends BasePage {
  // Main Container
  readonly scheduleCalendar: Locator;
  readonly agendaView: Locator;

  // View Controls
  readonly monthViewButton: Locator;
  readonly weekViewButton: Locator;
  readonly dayViewButton: Locator;

  // Mobile View Toggle
  readonly mobileViewToggle: Locator;
  readonly calendarToggleButton: Locator;
  readonly agendaToggleButton: Locator;

  // Calendar Navigation
  readonly todayButton: Locator;
  readonly previousButton: Locator;
  readonly nextButton: Locator;

  // Schedule Events (calendar cards and agenda items)
  readonly scheduleEventCards: Locator;
  readonly agendaEventItems: Locator;

  // Empty State
  readonly emptyState: Locator;

  // Create Schedule
  readonly createScheduleButton: Locator;
  readonly createScheduleDialog: Locator;

  // Side Panel
  readonly sidePanel: Locator;

  constructor(page: Page) {
    super(page);

    // Main Container
    this.scheduleCalendar = page.locator('[data-testid="schedule-calendar"]');
    this.agendaView = page.locator('[data-testid="agenda-view"]');

    // View Controls - buttons in toolbar
    this.monthViewButton = page.getByRole('button', { name: /^month$/i });
    this.weekViewButton = page.getByRole('button', { name: /^week$/i });
    this.dayViewButton = page.getByRole('button', { name: /^day$/i });

    // Mobile View Toggle
    this.mobileViewToggle = page.locator('[data-testid="mobile-view-toggle"]');
    this.calendarToggleButton = page.locator('[data-testid="calendar-toggle-btn"]');
    this.agendaToggleButton = page.locator('[data-testid="agenda-toggle-btn"]');

    // Calendar Navigation
    this.todayButton = page.getByRole('button', { name: /today/i });
    this.previousButton = page.locator('button[aria-label="Previous"]');
    this.nextButton = page.locator('button[aria-label="Next"]');

    // Schedule Events
    this.scheduleEventCards = page.locator('[data-testid="schedule-event-card"]');
    this.agendaEventItems = page.locator('[data-testid="agenda-event-item"]');

    // Empty State - when no schedules
    this.emptyState = page.locator('text=/no scheduled events/i');

    // Create Schedule
    this.createScheduleButton = page.getByRole('button', { name: /create schedule/i });
    this.createScheduleDialog = page.locator('[role="dialog"]');

    // Side Panel
    this.sidePanel = page.locator('[data-testid="schedule-side-panel"]');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/schedules');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    // Wait for page to load, then check for main calendar container
    await this.page.waitForLoadState('load');
    await this.page.waitForTimeout(1500); // Wait longer for calendar to render
    const hasCalendar = await this.scheduleCalendar.isVisible().catch(() => false);
    return hasCalendar;
  }

  // View Controls
  async switchToMonthView(): Promise<void> {
    await this.monthViewButton.click();
    await this.page.waitForTimeout(300);
  }

  async switchToWeekView(): Promise<void> {
    await this.weekViewButton.click();
    await this.page.waitForTimeout(300);
  }

  async switchToDayView(): Promise<void> {
    await this.dayViewButton.click();
    await this.page.waitForTimeout(300);
  }

  async switchToAgendaView(): Promise<void> {
    // On mobile, use the agenda toggle button
    if (await this.agendaToggleButton.isVisible().catch(() => false)) {
      await this.agendaToggleButton.click();
      await this.page.waitForTimeout(300);
    }
  }

  // Navigation
  async goToToday(): Promise<void> {
    await this.todayButton.click();
  }

  async goToPrevious(): Promise<void> {
    await this.previousButton.click();
  }

  async goToNext(): Promise<void> {
    await this.nextButton.click();
  }

  // Schedule Events - count events visible in calendar or agenda
  async getScheduleCount(): Promise<number> {
    // Try calendar event cards first
    const cardCount = await this.scheduleEventCards.count();
    if (cardCount > 0) return cardCount;

    // Otherwise try agenda items
    const agendaCount = await this.agendaEventItems.count();
    return agendaCount;
  }

  async clickSchedule(index: number): Promise<void> {
    // Try calendar event cards first
    if (await this.scheduleEventCards.nth(index).isVisible().catch(() => false)) {
      await this.scheduleEventCards.nth(index).click();
    } else if (await this.agendaEventItems.nth(index).isVisible().catch(() => false)) {
      await this.agendaEventItems.nth(index).click();
    }
    await this.page.waitForTimeout(300);
  }

  // Create Schedule
  async openCreateDialog(): Promise<void> {
    await this.createScheduleButton.click();
    await this.createScheduleDialog.waitFor({ state: 'visible' });
  }

  async clickCreateSchedule(): Promise<void> {
    await this.createScheduleButton.click();
    await this.createScheduleDialog.waitFor({ state: 'visible', timeout: 5000 });
  }

  // Side Panel
  async isSidePanelOpen(): Promise<boolean> {
    return this.sidePanel.isVisible();
  }

  async hasEmptyState(): Promise<boolean> {
    return this.emptyState.isVisible().catch(() => false);
  }

  async hasCalendarView(): Promise<boolean> {
    return this.scheduleCalendar.isVisible();
  }

  async hasCalendarEvents(): Promise<boolean> {
    const cardCount = await this.scheduleEventCards.count();
    const agendaCount = await this.agendaEventItems.count();
    return cardCount > 0 || agendaCount > 0;
  }

  async nextMonth(): Promise<void> {
    await this.nextButton.click();
    await this.page.waitForTimeout(300);
  }

  async previousMonth(): Promise<void> {
    await this.previousButton.click();
    await this.page.waitForTimeout(300);
  }
}

// =========================================================
// Create Schedule Dialog
// =========================================================

export class CreateScheduleDialog extends BasePage {
  readonly dialog: Locator;

  // Step 1: Podcast Search/List
  readonly searchInput: Locator;
  readonly podcastListItems: Locator;

  // Step 2: Configuration
  readonly descriptionInput: Locator;
  readonly activeSwitch: Locator;
  readonly backButton: Locator;

  // Actions
  readonly createButton: Locator;
  readonly cancelButton: Locator;

  // Validation
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    this.dialog = page.locator('[role="dialog"]');

    // Step 1: Podcast search and list - podcasts are buttons
    this.searchInput = this.dialog.locator('input[placeholder*="Search"]');
    this.podcastListItems = this.dialog.locator('button').filter({ has: page.locator('img') });

    // Step 2: Configuration
    this.descriptionInput = this.dialog.locator('#description');
    this.activeSwitch = this.dialog.locator('#is-active');
    this.backButton = this.dialog.getByRole('button', { name: /back/i });

    // Actions
    this.createButton = this.dialog.getByRole('button', { name: /create schedule/i });
    this.cancelButton = this.dialog.getByRole('button', { name: /cancel/i });

    // Validation
    this.errorMessage = this.dialog.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    throw new Error('CreateScheduleDialog cannot be navigated to directly. Use SchedulesPage.openCreateDialog()');
  }

  async isDisplayed(): Promise<boolean> {
    return this.dialog.isVisible();
  }

  /**
   * Select podcast by clicking on it in the list (Step 1)
   * @param podcastName - Name of the podcast to select
   */
  async selectPodcastByName(podcastName: string): Promise<void> {
    // Wait for podcast list to load
    await this.page.waitForTimeout(500);

    // Click on the podcast button containing the name
    const podcastButton = this.dialog.locator('button').filter({ hasText: podcastName }).first();
    await podcastButton.waitFor({ state: 'visible', timeout: 10000 });
    await podcastButton.click();

    // Wait for step 2 to appear (Configure Schedule title)
    await this.dialog.getByText('Configure Schedule').waitFor({ state: 'visible', timeout: 5000 });
  }

  /**
   * Select podcast by ID (uses the name lookup internally)
   */
  async selectPodcast(podcastIdOrName: number | string): Promise<void> {
    // Wait for dialog to load
    await this.page.waitForTimeout(500);

    // Click on the first available podcast if it's a number (can't look up by ID in UI)
    if (typeof podcastIdOrName === 'number') {
      const firstPodcast = this.dialog.locator('button').filter({ has: this.page.locator('img') }).first();
      if (await firstPodcast.isVisible().catch(() => false)) {
        await firstPodcast.click();
        await this.page.waitForTimeout(300);
        return;
      }
    }

    // Otherwise select by name
    await this.selectPodcastByName(String(podcastIdOrName));
  }

  /**
   * Set frequency using the ScheduleFrequencySelect component
   */
  async setFrequency(frequency: string): Promise<void> {
    // The frequency is set via tabs - Daily, Weekdays, Weekly, Custom
    const frequencyButton = this.dialog.getByRole('tab', { name: new RegExp(frequency, 'i') });
    if (await frequencyButton.isVisible().catch(() => false)) {
      await frequencyButton.click();
      await this.page.waitForTimeout(200);
    }
  }

  /**
   * Set time for schedule
   */
  async setTime(time: string): Promise<void> {
    // Time selection is handled within ScheduleFrequencySelect
    // Look for hour/minute inputs or time picker
    const timeInput = this.dialog.locator('input[type="time"], [data-testid="time-input"]');
    if (await timeInput.isVisible().catch(() => false)) {
      await timeInput.fill(time);
    }
  }

  async setDescription(description: string): Promise<void> {
    await this.descriptionInput.fill(description);
  }

  async toggleActive(active: boolean): Promise<void> {
    const isChecked = await this.activeSwitch.isChecked();
    if (isChecked !== active) {
      await this.activeSwitch.click();
    }
  }

  async create(): Promise<void> {
    await this.createButton.click();
    // Wait for dialog to close or for success indicator
    try {
      await this.dialog.waitFor({ state: 'hidden', timeout: 10000 });
    } catch {
      // If dialog doesn't close, check for toast/error message
      await this.page.waitForTimeout(500);
    }
  }

  async cancel(): Promise<void> {
    // Close button in dialog header (X button)
    const closeButton = this.dialog.locator('button[aria-label*="close" i], button:has(svg[class*="close"]), [role="dialog"] > button').first();
    if (await closeButton.isVisible().catch(() => false)) {
      await closeButton.click();
    } else {
      // Press escape to close
      await this.page.keyboard.press('Escape');
    }
    await this.dialog.waitFor({ state: 'hidden', timeout: 5000 });
  }

  async hasValidationError(): Promise<boolean> {
    return this.errorMessage.isVisible().catch(() => false);
  }

  async hasTimezoneSelector(): Promise<boolean> {
    // Timezone is displayed as info text, not a selector in this dialog
    const timezoneText = this.dialog.locator('text=/timezone|tz/i');
    return timezoneText.isVisible().catch(() => false);
  }

  async submit(): Promise<void> {
    await this.createButton.click();
  }

  async goBack(): Promise<void> {
    await this.backButton.click();
    await this.page.waitForTimeout(200);
  }
}

// =========================================================
// Schedule Side Panel
// =========================================================

export class ScheduleSidePanel extends BasePage {
  readonly panel: Locator;
  readonly backdrop: Locator;

  // Schedule Info - displayed in the panel content
  readonly podcastTitle: Locator;
  readonly statusToggle: Locator;
  readonly statusIndicator: Locator;

  // Actions
  readonly generateEpisodeButton: Locator;
  readonly podcastSettingsLink: Locator;

  // Close
  readonly closeButton: Locator;

  constructor(page: Page) {
    super(page);

    this.panel = page.locator('[data-testid="schedule-side-panel"]');
    this.backdrop = page.locator('[data-testid="side-panel-backdrop"]');

    // Schedule Info - title is in h4
    this.podcastTitle = this.panel.locator('h4');
    this.statusToggle = this.panel.locator('[data-testid="status-toggle"]');
    this.statusIndicator = this.panel.locator('.rounded-full.bg-emerald-500, .rounded-full.bg-amber-500');

    // Actions
    this.generateEpisodeButton = this.panel.locator('[data-testid="generate-episode-btn"]');
    this.podcastSettingsLink = this.panel.locator('[data-testid="settings-link"]');

    // Close - button with aria-label
    this.closeButton = this.panel.locator('button[aria-label="Close panel"]');
  }

  async goto(): Promise<void> {
    throw new Error('ScheduleSidePanel cannot be navigated to directly. Click a schedule to open.');
  }

  async isDisplayed(): Promise<boolean> {
    await this.page.waitForTimeout(300);
    return this.panel.isVisible().catch(() => false);
  }

  async getScheduleName(): Promise<string> {
    // The panel shows podcast title, not schedule name
    return (await this.podcastTitle.textContent()) || '';
  }

  async getScheduleStatus(): Promise<string> {
    // Check if schedule is active (emerald dot) or paused (amber dot)
    const isActive = await this.panel.locator('.rounded-full.bg-emerald-500').isVisible().catch(() => false);
    return isActive ? 'active' : 'paused';
  }

  async getNextRunTime(): Promise<string> {
    // Next Run is shown in a DetailRow
    const nextRunRow = this.panel.locator('text=/Next Run/i').locator('..').locator('..');
    const value = await nextRunRow.locator('.text-primary').textContent();
    return value || '';
  }

  async toggleActive(): Promise<void> {
    await this.statusToggle.click();
    await this.page.waitForTimeout(300);
  }

  async hasRunNowButton(): Promise<boolean> {
    return this.generateEpisodeButton.isVisible();
  }

  async clickRunNow(): Promise<void> {
    await this.generateEpisodeButton.click();

    // Handle confirmation dialog
    const confirmDialog = this.page.locator('[data-testid="generate-confirm-dialog"]');
    if (await confirmDialog.isVisible().catch(() => false)) {
      const confirmButton = this.page.locator('[data-testid="confirm-btn"]');
      await confirmButton.click();
    }
  }

  async close(): Promise<void> {
    await this.closeButton.click();
    await this.panel.waitFor({ state: 'hidden', timeout: 5000 });
  }

  async closeByClickingBackdrop(): Promise<void> {
    await this.backdrop.click();
    await this.panel.waitFor({ state: 'hidden', timeout: 5000 });
  }

  async clickDelete(): Promise<void> {
    // No delete button in the current side panel design
    // Schedule deletion would be done from podcast settings
    throw new Error('Delete not available in side panel. Use podcast settings.');
  }

  // Run history is not displayed in the side panel in current design
  async getRunHistoryCount(): Promise<number> {
    // The side panel shows last run info but not a full history list
    return 0;
  }

  async getLatestRunStatus(): Promise<string> {
    // Last Run is shown in a DetailRow
    const lastRunRow = this.panel.locator('text=/Last Run/i').locator('..').locator('..');
    const value = await lastRunRow.locator('.text-emerald-500, .text-red-400').textContent().catch(() => '');
    return value || '';
  }
}
