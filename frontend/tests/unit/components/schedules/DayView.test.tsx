/**
 * Tests for DayView component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DayView } from '@/components/schedules/DayView';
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

describe('DayView', () => {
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
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );
    expect(screen.getByText('15')).toBeInTheDocument();
  });

  it('displays the day header with correct date', () => {
    render(
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('15')).toBeInTheDocument();
    expect(screen.getByText('Sunday')).toBeInTheDocument();
    expect(screen.getByText(/June 2025/i)).toBeInTheDocument();
  });

  it('shows "Today" badge when viewing current day', () => {
    render(
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Today')).toBeInTheDocument();
  });

  it('does not show "Today" badge for non-current days', () => {
    const otherDate = new Date('2025-06-20T12:00:00.000Z');

    render(
      <DayView
        currentDate={otherDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.queryByText('Today')).not.toBeInTheDocument();
  });

  it('renders time labels for all 24 hours', () => {
    render(
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('00:00')).toBeInTheDocument();
    expect(screen.getByText('12:00')).toBeInTheDocument();
    expect(screen.getByText('23:00')).toBeInTheDocument();
  });

  it('renders events for the day', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <DayView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  it('does not render events from other days', () => {
    const events = [
      createMockEvent(new Date('2025-06-16T09:00:00.000Z'), 'event-1'), // Tomorrow
    ];

    render(
      <DayView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.queryByText('Test Podcast')).not.toBeInTheDocument();
  });

  it('calls onEventClick when event is clicked', async () => {
    const user = userEvent.setup();
    const events = [createMockEvent(new Date('2025-06-15T09:00:00.000Z'))];

    render(
      <DayView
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

  it('shows selected state for selected event', () => {
    const events = [createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1')];

    render(
      <DayView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId="event-1"
      />
    );

    const eventCard = screen.getByRole('button');
    expect(eventCard).toHaveClass('ring-2');
  });

  it('renders multiple events on the same day', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
      createMockEvent(new Date('2025-06-15T14:00:00.000Z'), 'event-2'),
      createMockEvent(new Date('2025-06-15T18:00:00.000Z'), 'event-3'),
    ];

    render(
      <DayView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getAllByText('Test Podcast')).toHaveLength(3);
  });

  it('has scrollable content', () => {
    render(
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const scrollContainer = document.querySelector('.overflow-auto');
    expect(scrollContainer).toBeInTheDocument();
  });

  it('applies primary color for today header', () => {
    render(
      <DayView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const dayNumber = screen.getByText('15');
    expect(dayNumber).toHaveClass('text-primary');
  });
});
