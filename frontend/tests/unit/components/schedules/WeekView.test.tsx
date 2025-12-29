/**
 * Tests for WeekView component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { WeekView } from '@/components/schedules/WeekView';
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

describe('WeekView', () => {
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
      <WeekView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );
    expect(screen.getByText('Sun')).toBeInTheDocument();
  });

  it('renders 7 day headers', () => {
    render(
      <WeekView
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

  it('renders time labels for all 24 hours', () => {
    render(
      <WeekView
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

  it('highlights today column', () => {
    render(
      <WeekView
        currentDate={fixedDate}
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    // Today is Sunday June 15, 2025
    // The today indicator should be visible
    const todayIndicator = document.querySelector('.animate-pulse');
    expect(todayIndicator).toBeInTheDocument();
  });

  it('renders events in the correct day column', () => {
    const events = [
      createMockEvent(new Date('2025-06-16T09:00:00.000Z'), 'event-1'), // Monday
    ];

    render(
      <WeekView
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
    const events = [createMockEvent(new Date('2025-06-16T09:00:00.000Z'))];

    render(
      <WeekView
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
    const events = [createMockEvent(new Date('2025-06-16T09:00:00.000Z'), 'event-1')];

    render(
      <WeekView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId="event-1"
      />
    );

    const eventCard = screen.getByRole('button', { name: '' });
    expect(eventCard).toHaveClass('ring-2');
  });

  it('renders multiple events on the same day', () => {
    const events = [
      createMockEvent(new Date('2025-06-16T09:00:00.000Z'), 'event-1'),
      createMockEvent(new Date('2025-06-16T14:00:00.000Z'), 'event-2'),
    ];

    render(
      <WeekView
        currentDate={fixedDate}
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getAllByText('Test Podcast')).toHaveLength(2);
  });

  it('has scrollable content', () => {
    render(
      <WeekView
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
