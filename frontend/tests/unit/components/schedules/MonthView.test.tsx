/**
 * Tests for MonthView component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MonthView } from '@/components/schedules/MonthView';
import type { CalendarEvent } from '@/components/schedules/useCalendarEvents';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

const createMockSchedule = (): UserScheduleWithPodcast => ({
  scheduleId: 1,
  podcastId: 1,
  podcastTitle: 'Test Podcast',
  podcastCoverUrl: null,
  description: 'Daily news podcast',
  cronExpression: '0 9 * * *',
  isActive: true,
  pauseReason: null,
  nextRun: new Date('2025-06-15T09:00:00.000Z').toISOString(),
  lastRun: new Date('2025-06-14T09:00:00.000Z').toISOString(),
  lastRunStatus: 'success',
  runCount: 10,
  userTimezone: 'UTC',
  consecutiveFailures: 0,
  lastErrorMessage: null,
});

const createMockEvent = (
  date: Date,
  id: string = 'event-1'
): CalendarEvent => ({
  id,
  scheduleId: 1,
  schedule: createMockSchedule(),
  date,
  status: 'upcoming',
});

describe('MonthView', () => {
  const fixedDate = new Date('2025-06-15T12:00:00.000Z');
  const mockOnEventClick = vi.fn();

  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(fixedDate);
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders without crashing', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );
    expect(screen.getByText('Sun')).toBeInTheDocument();
  });

  it('renders 7 weekday headers', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Sun')).toBeInTheDocument();
    expect(screen.getByText('Mon')).toBeInTheDocument();
    expect(screen.getByText('Tue')).toBeInTheDocument();
    expect(screen.getByText('Wed')).toBeInTheDocument();
    expect(screen.getByText('Thu')).toBeInTheDocument();
    expect(screen.getByText('Fri')).toBeInTheDocument();
    expect(screen.getByText('Sat')).toBeInTheDocument();
  });

  it('renders day numbers for the month', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    // June has 30 days, so should have numbers 1-30
    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('15')).toBeInTheDocument();
    expect(screen.getByText('30')).toBeInTheDocument();
  });

  it('highlights today with primary background', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    // Today is June 15, 2025
    const dayNumber = screen.getByText('15');
    expect(dayNumber).toHaveClass('bg-primary');
  });

  it('renders events on the correct day', () => {
    const events = [
      createMockEvent(new Date('2025-06-20T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <MonthView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  it('calls onEventClick when event is clicked', async () => {
    const user = userEvent.setup();
    const events = [createMockEvent(new Date('2025-06-20T09:00:00.000Z'))];

    render(
      <MonthView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const eventCard = screen.getByText('Test Podcast');
    await user.click(eventCard);

    expect(mockOnEventClick).toHaveBeenCalledWith(events[0]);
  });

  it('shows "+N more" indicator when there are more than 3 events on a day', () => {
    const events = [
      createMockEvent(new Date('2025-06-20T08:00:00.000Z'), 'event-1'),
      createMockEvent(new Date('2025-06-20T09:00:00.000Z'), 'event-2'),
      createMockEvent(new Date('2025-06-20T10:00:00.000Z'), 'event-3'),
      createMockEvent(new Date('2025-06-20T11:00:00.000Z'), 'event-4'),
      createMockEvent(new Date('2025-06-20T12:00:00.000Z'), 'event-5'),
    ];

    render(
      <MonthView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    // Should show 3 events + "+2 more"
    expect(screen.getByText('+2 more')).toBeInTheDocument();
  });

  it('shows selected state for selected event', () => {
    const events = [createMockEvent(new Date('2025-06-20T09:00:00.000Z'), 'event-1')];

    render(
      <MonthView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId="event-1"
      />
    );

    const eventCard = screen.getByRole('button');
    expect(eventCard).toHaveClass('ring-2');
  });

  it('applies different styles for days outside current month', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    // Days from previous or next month should have muted style
    // The calendar grid includes days from adjacent months to fill the grid
    const dayContainer = document.querySelector('.bg-muted\\/30');
    expect(dayContainer).toBeInTheDocument();
  });

  it('has scrollable content', () => {
    render(
      <MonthView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const scrollContainer = document.querySelector('.overflow-auto');
    expect(scrollContainer).toBeInTheDocument();
  });
});
