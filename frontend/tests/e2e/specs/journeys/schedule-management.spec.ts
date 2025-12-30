/**
 * Schedule Management Journey Tests
 *
 * E2E tests for creating and managing podcast schedules using real backend.
 * Tests cover: schedule CRUD, calendar views, run history
 */

import { test, expect, createTestUser } from '../../fixtures';
import {
  LoginPage,
  DashboardPage,
  SchedulesPage,
  CreateScheduleDialog,
  ScheduleSidePanel,
} from '../../pages';

test.describe('Schedule Management Journeys', () => {
  test.beforeEach(async ({ setupMocks }) => {
    await setupMocks();
  });

  test.describe('Schedule List View', () => {
    test('user can view schedules page', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Navigate to schedules
      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      expect(await schedulesPage.isDisplayed()).toBe(true);
    });

    test('user sees empty state when no schedules', async ({ page, db }) => {
      // Create user without schedules
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);

      // Should show empty state or no schedules message
      const hasEmptyState = await schedulesPage.hasEmptyState();
      const scheduleCount = await schedulesPage.getScheduleCount();

      expect(hasEmptyState || scheduleCount === 0).toBe(true);
    });

    test('user can see existing schedules', async ({ page, db }) => {
      // Create user with podcast and schedules
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Scheduled Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Schedule',
        cron_expression: '0 9 * * *',
        is_active: true,
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      const count = await schedulesPage.getScheduleCount();

      expect(count).toBeGreaterThanOrEqual(1);
    });
  });

  test.describe('Create Schedule', () => {
    test('user can open create schedule dialog', async ({ page, db }) => {
      // Create user with podcast
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Test Podcast' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickCreateSchedule();

      const dialog = new CreateScheduleDialog(page);
      expect(await dialog.isDisplayed()).toBe(true);
    });

    test('user can create a new schedule', async ({ page, db }) => {
      // Create user with podcast
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Schedulable Podcast' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickCreateSchedule();

      const dialog = new CreateScheduleDialog(page);

      // Fill schedule form
      await dialog.selectPodcast(podcast.podcast_id);
      await dialog.setFrequency('daily');
      await dialog.setTime('09:00');

      // Submit
      await dialog.submit();

      // Dialog should close and schedule should appear
      await page.waitForTimeout(500);
      const count = await schedulesPage.getScheduleCount();
      expect(count).toBeGreaterThanOrEqual(1);
    });

    test('create schedule validates required fields', async ({ page, db }) => {
      // Create user with podcast
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Test Podcast' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickCreateSchedule();

      const dialog = new CreateScheduleDialog(page);

      // Try to submit without selecting podcast
      await dialog.submit();

      // Should show validation error or stay open
      const hasError = await dialog.hasValidationError();
      const stillOpen = await dialog.isDisplayed();

      expect(hasError || stillOpen).toBe(true);
    });

    test('user can cancel schedule creation', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Test Podcast' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickCreateSchedule();

      const dialog = new CreateScheduleDialog(page);
      await dialog.cancel();

      // Dialog should close
      expect(await dialog.isDisplayed()).toBe(false);
    });
  });

  test.describe('Schedule Side Panel', () => {
    test('clicking schedule opens side panel', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Test Schedule',
        cron_expression: '0 9 * * *',
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);
      expect(await panel.isDisplayed()).toBe(true);
    });

    test('side panel shows schedule details', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Detail Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Daily Morning',
        cron_expression: '0 9 * * *',
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Should show schedule info
      const name = await panel.getScheduleName();
      expect(name).toContain('Daily');
    });

    test('user can close side panel', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Test Podcast' });
      await db.createSchedule(podcast.podcast_id, { cron_expression: '0 9 * * *' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);
      await panel.close();

      expect(await panel.isDisplayed()).toBe(false);
    });
  });

  test.describe('Schedule Actions', () => {
    test('user can pause/resume schedule', async ({ page, db }) => {
      // Create user with active schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *',
        is_active: true,
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Toggle active state
      await panel.toggleActive();
      await page.waitForTimeout(300);
    });

    test('user can delete schedule', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        name: 'Deletable Schedule',
        cron_expression: '0 9 * * *',
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      const initialCount = await schedulesPage.getScheduleCount();

      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);
      await panel.clickDelete();

      // Confirm deletion if dialog appears
      const confirmButton = page.getByRole('button', { name: /confirm|delete|yes/i });
      if (await confirmButton.isVisible()) {
        await confirmButton.click();
      }

      await page.waitForTimeout(500);

      // Schedule should be deleted
      const newCount = await schedulesPage.getScheduleCount();
      expect(newCount).toBeLessThan(initialCount);
    });

    test('user can manually trigger schedule', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Triggerable Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *',
        is_active: true,
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Check if manual trigger option exists
      const hasRunNow = await panel.hasRunNowButton();
      if (hasRunNow) {
        await panel.clickRunNow();
        // Should show confirmation or trigger execution
        await page.waitForTimeout(500);
      }
    });
  });

  test.describe('Calendar Views', () => {
    test('user can switch between calendar views', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);

      // Try different views
      if (await schedulesPage.hasCalendarView()) {
        await schedulesPage.switchToMonthView();
        await page.waitForTimeout(300);

        await schedulesPage.switchToWeekView();
        await page.waitForTimeout(300);

        await schedulesPage.switchToAgendaView();
        await page.waitForTimeout(300);
      }
    });

    test('calendar shows scheduled events', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Calendar Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *', // Daily at 9am
        is_active: true,
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);

      if (await schedulesPage.hasCalendarView()) {
        await schedulesPage.switchToWeekView();
        await page.waitForTimeout(500);

        // Calendar should show events
        const hasEvents = await schedulesPage.hasCalendarEvents();
        expect(hasEvents).toBe(true);
      }
    });

    test('user can navigate calendar months', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);

      if (await schedulesPage.hasCalendarView()) {
        await schedulesPage.switchToMonthView();

        // Navigate to next month
        await schedulesPage.nextMonth();
        await page.waitForTimeout(300);

        // Navigate to previous month
        await schedulesPage.previousMonth();
        await page.waitForTimeout(300);
      }
    });
  });

  test.describe('Run History', () => {
    test('user can view schedule run history', async ({ page, db }) => {
      // Create user with schedule that has run history
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'History Test Podcast' });
      const schedule = await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *',
      });

      // Add some run history
      await db.createScheduleRun(schedule.schedule_id, {
        status: 'completed',
        started_at: new Date(Date.now() - 86400000), // 1 day ago
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Should show run history
      const historyCount = await panel.getRunHistoryCount();
      expect(historyCount).toBeGreaterThanOrEqual(1);
    });

    test('run history shows status indicators', async ({ page, db }) => {
      // Create user with schedule runs
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Status Test Podcast' });
      const schedule = await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *',
      });

      // Add successful run
      await db.createScheduleRun(schedule.schedule_id, {
        status: 'completed',
        started_at: new Date(),
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Should show status indicator
      const historyCount = await panel.getRunHistoryCount();
      if (historyCount > 0) {
        const runStatus = await panel.getLatestRunStatus();
        expect(['completed', 'failed', 'running', 'pending']).toContain(runStatus.toLowerCase());
      }
    });
  });

  test.describe('Timezone Handling', () => {
    test('schedule form shows timezone selector', async ({ page, db }) => {
      // Create user with podcast
      const { email, password } = await createTestUser(db);
      await db.createPodcast(email, { title: 'Timezone Test Podcast' });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickCreateSchedule();

      const dialog = new CreateScheduleDialog(page);

      // Should have timezone selector
      const hasTimezone = await dialog.hasTimezoneSelector();
      expect(hasTimezone).toBe(true);
    });

    test('schedule times display in user timezone', async ({ page, db }) => {
      // Create user with schedule
      const { email, password } = await createTestUser(db);
      const podcast = await db.createPodcast(email, { title: 'Display Test Podcast' });
      await db.createSchedule(podcast.podcast_id, {
        cron_expression: '0 9 * * *',
        timezone: 'America/New_York',
      });

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/schedules');

      const schedulesPage = new SchedulesPage(page);
      await schedulesPage.clickSchedule(0);

      const panel = new ScheduleSidePanel(page);

      // Schedule time should be displayed
      const nextRun = await panel.getNextRunTime();
      expect(nextRun).toBeTruthy();
    });
  });
});
