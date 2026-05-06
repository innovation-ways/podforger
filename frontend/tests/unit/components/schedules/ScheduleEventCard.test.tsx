/**
 * Tests for ScheduleEventCard component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScheduleEventCard } from '@/components/schedules/ScheduleEventCard';
import type { CalendarEvent } from '@/components/schedules/useCalendarEvents';
import type { UserScheduleWithPodcast } from '@/lib/hooks/useSchedules';

const createMockSchedule = (
  overrides: Partial<UserScheduleWithPodcast> = {}
): UserScheduleWithPodcast => ({
  scheduleId: 1,
  podcastId: 1,
  podcastTitle: 'Test Podcast',
  podcastCoverUrl: 'https://example.com/cover.jpg',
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
  overrides: Partial<CalendarEvent> = {}
): CalendarEvent => ({
  id: 'event-1',
  scheduleId: 1,
  schedule: createMockSchedule(),
  date: new Date('2025-06-15T09:00:00.000Z'),
  status: 'upcoming',
  ...overrides,
});

describe('ScheduleEventCard', () => {
  const mockOnClick = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  it('displays podcast title', () => {
    const event = createMockEvent({
      schedule: createMockSchedule({ podcastTitle: 'My Awesome Podcast' }),
    });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.getByText('My Awesome Podcast')).toBeInTheDocument();
  });

  it('displays event time', () => {
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.getByText('09:00')).toBeInTheDocument();
  });

  it('calls onClick when clicked', async () => {
    const user = userEvent.setup();
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={false}
      />
    );

    const card = screen.getByRole('button');
    await user.click(card);

    expect(mockOnClick).toHaveBeenCalled();
  });

  it('shows selected state when isSelected is true', () => {
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={true}
      />
    );

    const card = screen.getByRole('button');
    expect(card).toHaveClass('ring-2');
  });

  it('shows paused badge for inactive schedules', () => {
    const event = createMockEvent({
      schedule: createMockSchedule({ isActive: false }),
    });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('does not show paused badge for active schedules', () => {
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.queryByText('Paused')).not.toBeInTheDocument();
  });

  it('applies different styles for upcoming status', () => {
    const event = createMockEvent({ status: 'upcoming' });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    const card = screen.getByRole('button');
    expect(card).toHaveClass('border-blue-500/40');
  });

  it('applies different styles for completed status', () => {
    const event = createMockEvent({ status: 'completed' });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    const card = screen.getByRole('button');
    expect(card).toHaveClass('bg-secondary');
  });

  it('applies running animation for running status', () => {
    const event = createMockEvent({ status: 'running' });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    const card = screen.getByRole('button');
    expect(card).toHaveClass('animate-pulse');
  });

  it('shows fallback icon when no cover image', () => {
    const event = createMockEvent({
      schedule: createMockSchedule({ podcastCoverUrl: null }),
    });
    render(
      <ScheduleEventCard
        event={event}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    // Should have radio icon as fallback
    expect(screen.getByTestId('fallback-icon')).toBeInTheDocument();
  });

  it('has accessible button role', () => {
    render(
      <ScheduleEventCard
        event={createMockEvent()}
        onClick={mockOnClick}
        isSelected={false}
      />
    );
    expect(screen.getByRole('button')).toBeInTheDocument();
  });
});
