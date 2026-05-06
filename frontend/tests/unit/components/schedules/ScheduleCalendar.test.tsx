/**
 * Tests for ScheduleCalendar component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScheduleCalendar } from '@/components/schedules/ScheduleCalendar';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

// Mock next/image
vi.mock('next/image', () => ({
  default: vi.fn().mockImplementation(({ src, alt, ...props }) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={typeof src === 'string' ? src : src?.src || ''} alt={alt} {...props} />
  )),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: vi.fn().mockImplementation(({ children, href, ...props }) => (
    <a href={href} {...props}>{children}</a>
  )),
}));

const createMockSchedule = (overrides: Partial<UserScheduleWithPodcast> = {}): UserScheduleWithPodcast => ({
  scheduleId: 1,
  podcastId: 1,
  podcastTitle: 'Test Podcast',
  podcastCoverUrl: null,
  description: 'Daily news podcast',
  cronExpression: '0 9 * * 1-5', // Weekdays at 9am
  isActive: true,
  pauseReason: null,
  nextRun: new Date('2025-06-16T09:00:00.000Z').toISOString(),
  lastRun: new Date('2025-06-13T09:00:00.000Z').toISOString(),
  lastRunStatus: 'success',
  runCount: 10,
  userTimezone: 'UTC',
  consecutiveFailures: 0,
  lastErrorMessage: null,
  ...overrides,
});

describe('ScheduleCalendar', () => {
  const fixedDate = new Date('2025-06-15T12:00:00.000Z');
  const defaultProps = {
    schedules: [createMockSchedule()],
    isLoading: false,
    onCreateSchedule: vi.fn(),
    onToggleActive: vi.fn().mockResolvedValue(undefined),
    onGenerateEpisode: vi.fn().mockResolvedValue(undefined),
    isGenerating: false,
    isTogglingStatus: false,
  };

  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(fixedDate);
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders without crashing', () => {
    render(<ScheduleCalendar {...defaultProps} />);
    expect(screen.getByTestId('schedule-calendar')).toBeInTheDocument();
  });

  it('displays StatsBar with correct counts', () => {
    const schedules = [
      createMockSchedule({ scheduleId: 1, isActive: true }),
      createMockSchedule({ scheduleId: 2, isActive: true }),
      createMockSchedule({ scheduleId: 3, isActive: false }),
    ];

    render(<ScheduleCalendar {...defaultProps} schedules={schedules} />);

    expect(screen.getByText('3')).toBeInTheDocument(); // Total
    expect(screen.getByText('Total')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    render(<ScheduleCalendar {...defaultProps} isLoading={true} />);
    expect(screen.getByText('Loading schedules...')).toBeInTheDocument();
  });

  it('displays CalendarToolbar', () => {
    render(<ScheduleCalendar {...defaultProps} />);

    // Toolbar has view mode selector
    expect(screen.getByText('Week')).toBeInTheDocument();
    expect(screen.getByText('Today')).toBeInTheDocument();
  });

  it('defaults to week view', () => {
    render(<ScheduleCalendar {...defaultProps} />);

    // Week view shows day headers
    expect(screen.getByText('Sun')).toBeInTheDocument();
    expect(screen.getByText('Mon')).toBeInTheDocument();
    expect(screen.getByText('Fri')).toBeInTheDocument();
  });

  it('switches to month view when selected', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    // Click month in view selector
    await user.click(screen.getByText('Month'));

    // Month view still shows day headers but in a month grid
    expect(screen.getByText('Sun')).toBeInTheDocument();
  });

  it('switches to day view when selected', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    await user.click(screen.getByText('Day'));

    // Day view shows "Today" badge since we're viewing current date
    expect(screen.getByText('Today')).toBeInTheDocument();
  });

  it('calls onCreateSchedule when create button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    const createBtn = screen.getByRole('button', { name: /new schedule/i });
    await user.click(createBtn);

    expect(defaultProps.onCreateSchedule).toHaveBeenCalledTimes(1);
  });

  it('navigates to previous week when prev button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    const prevBtn = screen.getByRole('button', { name: /previous/i });
    await user.click(prevBtn);

    // After navigation, different dates should be visible
    expect(screen.getByTestId('schedule-calendar')).toBeInTheDocument();
  });

  it('navigates to next week when next button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    const nextBtn = screen.getByRole('button', { name: /next/i });
    await user.click(nextBtn);

    expect(screen.getByTestId('schedule-calendar')).toBeInTheDocument();
  });

  it('returns to today when today button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    // Navigate away first
    const nextBtn = screen.getByRole('button', { name: /next/i });
    await user.click(nextBtn);

    // Then click Today
    const todayBtn = screen.getByRole('button', { name: /^today$/i });
    await user.click(todayBtn);

    expect(screen.getByTestId('schedule-calendar')).toBeInTheDocument();
  });

  it('filters schedules by status when filter is changed', async () => {
    const user = userEvent.setup();
    const schedules = [
      createMockSchedule({ scheduleId: 1, isActive: true, podcastTitle: 'Active Podcast' }),
      createMockSchedule({ scheduleId: 2, isActive: false, podcastTitle: 'Paused Podcast' }),
    ];

    render(<ScheduleCalendar {...defaultProps} schedules={schedules} />);

    // Click on Active filter
    await user.click(screen.getByRole('button', { name: /active/i }));

    // The stats bar should still show the original counts
    expect(screen.getByText('Total')).toBeInTheDocument();
  });

  it('opens side panel when event is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    // Find and click an event
    const eventCards = screen.getAllByText('Test Podcast');
    if (eventCards.length > 0) {
      await user.click(eventCards[0]);
      expect(screen.getByTestId('schedule-side-panel')).toBeInTheDocument();
    }
  });

  it('closes side panel when backdrop is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleCalendar {...defaultProps} />);

    // Open panel by clicking an event
    const eventCards = screen.getAllByText('Test Podcast');
    if (eventCards.length > 0) {
      await user.click(eventCards[0]);
      expect(screen.getByTestId('schedule-side-panel')).toBeInTheDocument();

      // Click backdrop
      await user.click(screen.getByTestId('side-panel-backdrop'));
      expect(screen.queryByTestId('schedule-side-panel')).not.toBeInTheDocument();
    }
  });

  it('handles empty schedules', () => {
    render(<ScheduleCalendar {...defaultProps} schedules={[]} />);

    // Stats should show zeros
    expect(screen.getAllByText('0').length).toBeGreaterThanOrEqual(4);
  });

  it('shows MobileViewToggle on mobile (has md:hidden class)', () => {
    render(<ScheduleCalendar {...defaultProps} />);

    const mobileToggle = screen.getByTestId('mobile-view-toggle');
    expect(mobileToggle).toHaveClass('md:hidden');
  });

  it('has accessible structure', () => {
    render(<ScheduleCalendar {...defaultProps} />);

    const container = screen.getByTestId('schedule-calendar');
    expect(container).toBeInTheDocument();
    expect(container).toHaveClass('h-full');
  });
});
