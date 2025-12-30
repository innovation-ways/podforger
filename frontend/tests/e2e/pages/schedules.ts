/**
 * Schedules Page Object
 *
 * Page object for schedule management with calendar view
 */

import { Page, Locator } from '@playwright/test';
import { BasePage } from '../fixtures';

export class SchedulesPage extends BasePage {
  // View Controls
  readonly viewToggle: Locator;
  readonly monthViewButton: Locator;
  readonly weekViewButton: Locator;
  readonly dayViewButton: Locator;
  readonly agendaViewButton: Locator;
  readonly listViewButton: Locator;

  // Calendar Navigation
  readonly todayButton: Locator;
  readonly previousButton: Locator;
  readonly nextButton: Locator;
  readonly currentPeriodLabel: Locator;

  // Calendar Grid
  readonly calendarGrid: Locator;
  readonly calendarDays: Locator;
  readonly scheduleEvents: Locator;

  // Schedule List
  readonly scheduleList: Locator;
  readonly scheduleItems: Locator;
  readonly emptyState: Locator;

  // Create Schedule
  readonly createScheduleButton: Locator;
  readonly createScheduleDialog: Locator;

  // Side Panel
  readonly sidePanel: Locator;
  readonly sidePanelCloseButton: Locator;

  // Stats
  readonly statsBar: Locator;
  readonly activeCount: Locator;
  readonly pausedCount: Locator;
  readonly totalCount: Locator;

  // Filters
  readonly podcastFilter: Locator;
  readonly statusFilter: Locator;

  // Timezone
  readonly timezoneSelector: Locator;

  constructor(page: Page) {
    super(page);

    // View Controls
    this.viewToggle = page.locator('[data-testid="view-toggle"], .view-toggle');
    this.monthViewButton = page.getByRole('button', { name: /month/i });
    this.weekViewButton = page.getByRole('button', { name: /week/i });
    this.dayViewButton = page.getByRole('button', { name: /day/i });
    this.agendaViewButton = page.getByRole('button', { name: /agenda/i });
    this.listViewButton = page.getByRole('button', { name: /list/i });

    // Calendar Navigation
    this.todayButton = page.getByRole('button', { name: /today/i });
    this.previousButton = page.locator('[data-testid="prev-button"], button[aria-label*="previous" i]');
    this.nextButton = page.locator('[data-testid="next-button"], button[aria-label*="next" i]');
    this.currentPeriodLabel = page.locator('[data-testid="current-period"], .current-period');

    // Calendar Grid
    this.calendarGrid = page.locator('[data-testid="calendar-grid"], .calendar-grid, [class*="calendar"]');
    this.calendarDays = page.locator('[data-testid="calendar-day"], .calendar-day');
    this.scheduleEvents = page.locator('[data-testid="schedule-event"], .schedule-event, [class*="event"]');

    // Schedule List
    this.scheduleList = page.locator('[data-testid="schedule-list"], .schedule-list');
    this.scheduleItems = page.locator('[data-testid="schedule-item"], .schedule-item');
    this.emptyState = page.locator('[data-testid="empty-state"], .empty-state');

    // Create Schedule
    this.createScheduleButton = page.getByRole('button', { name: /create.*schedule|new.*schedule|add.*schedule/i });
    this.createScheduleDialog = page.locator('[data-testid="create-schedule-dialog"], [role="dialog"]');

    // Side Panel
    this.sidePanel = page.locator('[data-testid="side-panel"], .side-panel, aside');
    this.sidePanelCloseButton = page.locator('[data-testid="close-panel"], button[aria-label*="close" i]');

    // Stats
    this.statsBar = page.locator('[data-testid="stats-bar"], .stats-bar');
    this.activeCount = page.locator('[data-testid="active-count"]');
    this.pausedCount = page.locator('[data-testid="paused-count"]');
    this.totalCount = page.locator('[data-testid="total-count"]');

    // Filters
    this.podcastFilter = page.locator('[data-testid="podcast-filter"]');
    this.statusFilter = page.locator('[data-testid="status-filter"]');

    // Timezone
    this.timezoneSelector = page.locator('[data-testid="timezone-selector"], .timezone-selector');
  }

  async goto(): Promise<void> {
    await this.page.goto('/dashboard/schedules');
    await this.waitForReady();
  }

  async isDisplayed(): Promise<boolean> {
    const hasCalendar = await this.calendarGrid.isVisible().catch(() => false);
    const hasList = await this.scheduleList.isVisible().catch(() => false);
    const hasEmpty = await this.emptyState.isVisible().catch(() => false);
    return hasCalendar || hasList || hasEmpty;
  }

  // View Controls
  async switchToMonthView(): Promise<void> {
    await this.monthViewButton.click();
  }

  async switchToWeekView(): Promise<void> {
    await this.weekViewButton.click();
  }

  async switchToDayView(): Promise<void> {
    await this.dayViewButton.click();
  }

  async switchToAgendaView(): Promise<void> {
    await this.agendaViewButton.click();
  }

  async switchToListView(): Promise<void> {
    await this.listViewButton.click();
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

  async getCurrentPeriod(): Promise<string> {
    return (await this.currentPeriodLabel.textContent()) || '';
  }

  // Schedule Events
  async getEventCount(): Promise<number> {
    return this.scheduleEvents.count();
  }

  async clickEvent(index: number): Promise<void> {
    await this.scheduleEvents.nth(index).click();
  }

  async clickEventByTitle(title: string): Promise<void> {
    await this.scheduleEvents.filter({ hasText: title }).first().click();
  }

  // Schedule List
  async getScheduleCount(): Promise<number> {
    return this.scheduleItems.count();
  }

  async clickSchedule(index: number): Promise<void> {
    await this.scheduleItems.nth(index).click();
  }

  // Create Schedule
  async openCreateDialog(): Promise<void> {
    await this.createScheduleButton.click();
    await this.createScheduleDialog.waitFor({ state: 'visible' });
  }

  // Stats
  async getActiveScheduleCount(): Promise<number> {
    const text = await this.activeCount.textContent();
    return parseInt(text || '0', 10);
  }

  async getPausedScheduleCount(): Promise<number> {
    const text = await this.pausedCount.textContent();
    return parseInt(text || '0', 10);
  }

  // Side Panel
  async isSidePanelOpen(): Promise<boolean> {
    return this.sidePanel.isVisible();
  }

  async closeSidePanel(): Promise<void> {
    await this.sidePanelCloseButton.click();
  }

  async hasEmptyState(): Promise<boolean> {
    return this.emptyState.isVisible();
  }

  async clickCreateSchedule(): Promise<void> {
    await this.createScheduleButton.click();
  }

  async hasCalendarView(): Promise<boolean> {
    return this.calendarGrid.isVisible();
  }

  async hasCalendarEvents(): Promise<boolean> {
    const count = await this.scheduleEvents.count();
    return count > 0;
  }

  async nextMonth(): Promise<void> {
    await this.nextButton.click();
  }

  async previousMonth(): Promise<void> {
    await this.previousButton.click();
  }
}

// =========================================================
// Create Schedule Dialog
// =========================================================

export class CreateScheduleDialog extends BasePage {
  readonly dialog: Locator;

  // Form Fields
  readonly podcastSelect: Locator;
  readonly frequencySelect: Locator;
  readonly cronInput: Locator;
  readonly timezoneSelect: Locator;
  readonly descriptionInput: Locator;

  // Preset Buttons
  readonly dailyPreset: Locator;
  readonly weekdaysPreset: Locator;
  readonly weeklyPreset: Locator;

  // Actions
  readonly createButton: Locator;
  readonly cancelButton: Locator;

  // Validation
  readonly errorMessage: Locator;

  constructor(page: Page) {
    super(page);

    this.dialog = page.locator('[data-testid="create-schedule-dialog"], [role="dialog"]');

    // Form Fields
    this.podcastSelect = page.locator('[data-testid="podcast-select"], #podcast, [name="podcast"]');
    this.frequencySelect = page.locator('[data-testid="frequency-select"], #frequency, [name="frequency"]');
    this.cronInput = page.locator('[data-testid="cron-input"], #cron, [name="cron"]');
    this.timezoneSelect = page.locator('[data-testid="timezone-select"], #timezone, [name="timezone"]');
    this.descriptionInput = page.locator('[data-testid="description-input"], #description, [name="description"]');

    // Preset Buttons
    this.dailyPreset = page.getByRole('button', { name: /daily/i });
    this.weekdaysPreset = page.getByRole('button', { name: /weekdays/i });
    this.weeklyPreset = page.getByRole('button', { name: /weekly/i });

    // Actions
    this.createButton = page.getByRole('button', { name: /create|save/i });
    this.cancelButton = page.getByRole('button', { name: /cancel/i });

    // Validation
    this.errorMessage = page.locator('[role="alert"], .error-message');
  }

  async goto(): Promise<void> {
    // This is a dialog, not a page
    throw new Error('CreateScheduleDialog cannot be navigated to directly. Use SchedulesPage.openCreateDialog()');
  }

  async isDisplayed(): Promise<boolean> {
    return this.dialog.isVisible();
  }

  async selectPodcast(podcastName: string): Promise<void> {
    await this.podcastSelect.click();
    await this.page.getByRole('option', { name: podcastName }).click();
  }

  async selectFrequency(frequency: 'daily' | 'weekdays' | 'weekly' | 'custom'): Promise<void> {
    switch (frequency) {
      case 'daily':
        await this.dailyPreset.click();
        break;
      case 'weekdays':
        await this.weekdaysPreset.click();
        break;
      case 'weekly':
        await this.weeklyPreset.click();
        break;
      case 'custom':
        await this.frequencySelect.selectOption('custom');
        break;
    }
  }

  async setCronExpression(cron: string): Promise<void> {
    await this.cronInput.fill(cron);
  }

  async setDescription(description: string): Promise<void> {
    await this.descriptionInput.fill(description);
  }

  async create(): Promise<void> {
    await this.createButton.click();
    await this.dialog.waitFor({ state: 'hidden' });
  }

  async cancel(): Promise<void> {
    await this.cancelButton.click();
    await this.dialog.waitFor({ state: 'hidden' });
  }

  async fillAndCreate(data: {
    podcastName: string;
    frequency?: 'daily' | 'weekdays' | 'weekly' | 'custom';
    cronExpression?: string;
    description?: string;
  }): Promise<void> {
    await this.selectPodcast(data.podcastName);

    if (data.frequency) {
      await this.selectFrequency(data.frequency);
    }

    if (data.cronExpression) {
      await this.setCronExpression(data.cronExpression);
    }

    if (data.description) {
      await this.setDescription(data.description);
    }

    await this.create();
  }

  async hasValidationError(): Promise<boolean> {
    return this.errorMessage.isVisible();
  }

  async selectPodcast(podcastId: number | string): Promise<void> {
    await this.podcastSelect.click();
    // Try to select by ID first, then by name if that fails
    const option = this.page.locator(`[role="option"][data-value="${podcastId}"], [role="option"]:has-text("${podcastId}")`);
    if (await option.isVisible().catch(() => false)) {
      await option.click();
    } else {
      // Select first available option
      await this.page.locator('[role="option"]').first().click();
    }
  }

  async setFrequency(frequency: string): Promise<void> {
    switch (frequency.toLowerCase()) {
      case 'daily':
        await this.dailyPreset.click();
        break;
      case 'weekdays':
        await this.weekdaysPreset.click();
        break;
      case 'weekly':
        await this.weeklyPreset.click();
        break;
      default:
        await this.frequencySelect.selectOption(frequency);
    }
  }

  async setTime(time: string): Promise<void> {
    // Try time input if available
    const timeInput = this.page.locator('[data-testid="time-input"], #time, [name="time"], input[type="time"]');
    if (await timeInput.isVisible().catch(() => false)) {
      await timeInput.fill(time);
    }
  }

  async hasTimezoneSelector(): Promise<boolean> {
    return this.timezoneSelect.isVisible();
  }

  async submit(): Promise<void> {
    await this.createButton.click();
  }
}

// =========================================================
// Schedule Side Panel
// =========================================================

export class ScheduleSidePanel extends BasePage {
  readonly panel: Locator;

  // Schedule Info
  readonly scheduleTitle: Locator;
  readonly podcastName: Locator;
  readonly cronExpression: Locator;
  readonly nextRunTime: Locator;
  readonly lastRunTime: Locator;
  readonly statusBadge: Locator;

  // Actions
  readonly editButton: Locator;
  readonly pauseButton: Locator;
  readonly resumeButton: Locator;
  readonly triggerButton: Locator;
  readonly deleteButton: Locator;

  // Run History
  readonly runHistorySection: Locator;
  readonly runHistoryItems: Locator;

  // Close
  readonly closeButton: Locator;

  constructor(page: Page) {
    super(page);

    this.panel = page.locator('[data-testid="schedule-side-panel"], .schedule-side-panel, aside');

    // Schedule Info
    this.scheduleTitle = page.locator('[data-testid="schedule-title"]');
    this.podcastName = page.locator('[data-testid="podcast-name"]');
    this.cronExpression = page.locator('[data-testid="cron-expression"]');
    this.nextRunTime = page.locator('[data-testid="next-run"]');
    this.lastRunTime = page.locator('[data-testid="last-run"]');
    this.statusBadge = page.locator('[data-testid="status-badge"]');

    // Actions
    this.editButton = page.getByRole('button', { name: /edit/i });
    this.pauseButton = page.getByRole('button', { name: /pause/i });
    this.resumeButton = page.getByRole('button', { name: /resume|activate/i });
    this.triggerButton = page.getByRole('button', { name: /trigger|run now/i });
    this.deleteButton = page.getByRole('button', { name: /delete/i });

    // Run History
    this.runHistorySection = page.locator('[data-testid="run-history"]');
    this.runHistoryItems = page.locator('[data-testid="run-history-item"]');

    // Close
    this.closeButton = page.locator('[data-testid="close-panel"], button[aria-label*="close" i]');
  }

  async goto(): Promise<void> {
    throw new Error('ScheduleSidePanel cannot be navigated to directly. Click a schedule to open.');
  }

  async isDisplayed(): Promise<boolean> {
    return this.panel.isVisible();
  }

  async getScheduleStatus(): Promise<string> {
    return (await this.statusBadge.textContent()) || '';
  }

  async getNextRunTime(): Promise<string> {
    return (await this.nextRunTime.textContent()) || '';
  }

  async pause(): Promise<void> {
    await this.pauseButton.click();
  }

  async resume(): Promise<void> {
    await this.resumeButton.click();
  }

  async triggerNow(): Promise<void> {
    await this.triggerButton.click();
  }

  async deleteSchedule(): Promise<void> {
    await this.deleteButton.click();
    await this.page.getByRole('button', { name: /confirm|yes/i }).click();
  }

  async close(): Promise<void> {
    await this.closeButton.click();
  }

  async getRunHistoryCount(): Promise<number> {
    return this.runHistoryItems.count();
  }

  async getScheduleName(): Promise<string> {
    return (await this.scheduleTitle.textContent()) || '';
  }

  async toggleActive(): Promise<void> {
    // Try pause button first, then resume button
    if (await this.pauseButton.isVisible().catch(() => false)) {
      await this.pauseButton.click();
    } else if (await this.resumeButton.isVisible().catch(() => false)) {
      await this.resumeButton.click();
    }
  }

  async clickDelete(): Promise<void> {
    await this.deleteButton.click();
  }

  async hasRunNowButton(): Promise<boolean> {
    return this.triggerButton.isVisible();
  }

  async clickRunNow(): Promise<void> {
    await this.triggerButton.click();
  }

  async getLatestRunStatus(): Promise<string> {
    const firstItem = this.runHistoryItems.first();
    if (await firstItem.isVisible().catch(() => false)) {
      const status = firstItem.locator('[data-testid="run-status"], .status, [class*="status"]');
      return (await status.textContent()) || '';
    }
    return '';
  }
}
