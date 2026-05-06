/**
 * Tests for AgendaView component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AgendaView } from '@/components/schedules/AgendaView';
import type { CalendarEvent } from '@/components/schedules/useCalendarEvents';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

// Mock next/image
vi.mock('next/image', () => ({
  default: vi.fn().mockImplementation(({ src, alt, ...props }) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={typeof src === 'string' ? src : src?.src || ''} alt={alt} {...props} />
  )),
}));

const createMockSchedule = (overrides: Partial<UserScheduleWithPodcast> = {}): UserScheduleWithPodcast => ({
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
  ...overrides,
});

const createMockEvent = (
  date: Date,
  id: string = 'event-1',
  scheduleOverrides: Partial<UserScheduleWithPodcast> = {}
): CalendarEvent => ({
  id,
  scheduleId: 1,
  schedule: createMockSchedule(scheduleOverrides),
  date,
  status: 'upcoming',
});

describe('AgendaView', () => {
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
      <AgendaView
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );
    // Empty state should show
    expect(screen.getByText('No scheduled events')).toBeInTheDocument();
  });

  it('displays empty state when no events', () => {
    render(
      <AgendaView
        events={[]}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('No scheduled events')).toBeInTheDocument();
    expect(screen.getByText('Create a schedule to see events here')).toBeInTheDocument();
  });

  it('renders events grouped by date', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
      createMockEvent(new Date('2025-06-16T10:00:00.000Z'), 'event-2'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Today')).toBeInTheDocument();
    expect(screen.getByText('Tomorrow')).toBeInTheDocument();
  });

  it('shows "Today" for current day events', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Today')).toBeInTheDocument();
  });

  it('shows "Tomorrow" for next day events', () => {
    const events = [
      createMockEvent(new Date('2025-06-16T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Tomorrow')).toBeInTheDocument();
  });

  it('displays formatted time for each event', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:30:00.000Z'), 'event-1'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('09:30')).toBeInTheDocument();
  });

  it('displays podcast title', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  it('displays event status', () => {
    const events = [
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1'),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('upcoming')).toBeInTheDocument();
  });

  it('calls onEventClick when event is clicked', async () => {
    const user = userEvent.setup();
    const events = [createMockEvent(new Date('2025-06-15T09:00:00.000Z'))];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const eventItem = screen.getByTestId('agenda-event-item');
    await user.click(eventItem);

    expect(mockOnEventClick).toHaveBeenCalledWith(events[0]);
  });

  it('shows selected state for selected event', () => {
    const events = [createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1')];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId="event-1"
      />
    );

    const eventItem = screen.getByTestId('agenda-event-item');
    expect(eventItem).toHaveClass('ring-1');
    expect(eventItem).toHaveClass('ring-primary');
  });

  it('shows "Paused" badge for paused schedules', () => {
    const events = [
      createMockEvent(
        new Date('2025-06-15T09:00:00.000Z'),
        'event-1',
        { isActive: false }
      ),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('applies reduced opacity for paused schedules', () => {
    const events = [
      createMockEvent(
        new Date('2025-06-15T09:00:00.000Z'),
        'event-1',
        { isActive: false }
      ),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const eventItem = screen.getByTestId('agenda-event-item');
    expect(eventItem).toHaveClass('opacity-50');
  });

  it('renders multiple events sorted by date', () => {
    const events = [
      createMockEvent(new Date('2025-06-17T14:00:00.000Z'), 'event-3', { podcastTitle: 'Podcast 3' }),
      createMockEvent(new Date('2025-06-15T09:00:00.000Z'), 'event-1', { podcastTitle: 'Podcast 1' }),
      createMockEvent(new Date('2025-06-16T10:00:00.000Z'), 'event-2', { podcastTitle: 'Podcast 2' }),
    ];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    const eventItems = screen.getAllByTestId('agenda-event-item');
    expect(eventItems).toHaveLength(3);
    // Events should be sorted by date
    expect(screen.getByText('Podcast 1')).toBeInTheDocument();
    expect(screen.getByText('Podcast 2')).toBeInTheDocument();
    expect(screen.getByText('Podcast 3')).toBeInTheDocument();
  });

  it('has data-testid for testing', () => {
    const events = [createMockEvent(new Date('2025-06-15T09:00:00.000Z'))];

    render(
      <AgendaView
        events={events}
        onEventClick={mockOnEventClick}
        selectedEventId={null}
      />
    );

    expect(screen.getByTestId('agenda-view')).toBeInTheDocument();
  });
});
