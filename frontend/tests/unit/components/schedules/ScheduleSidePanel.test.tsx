/**
 * Tests for ScheduleSidePanel component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScheduleSidePanel } from '@/components/schedules/ScheduleSidePanel';
import type { CalendarEvent } from '@/components/schedules/useCalendarEvents';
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
  cronExpression: '0 9 * * *',
  isActive: true,
  pauseReason: null,
  nextRun: new Date('2025-06-16T09:00:00.000Z').toISOString(),
  lastRun: new Date('2025-06-15T09:00:00.000Z').toISOString(),
  lastRunStatus: 'success',
  runCount: 10,
  userTimezone: 'America/New_York',
  consecutiveFailures: 0,
  lastErrorMessage: null,
  ...overrides,
});

const createMockEvent = (
  scheduleOverrides: Partial<UserScheduleWithPodcast> = {}
): CalendarEvent => ({
  id: 'event-1',
  scheduleId: 1,
  schedule: createMockSchedule(scheduleOverrides),
  date: new Date('2025-06-15T09:00:00.000Z'),
  status: 'upcoming',
});

describe('ScheduleSidePanel', () => {
  const fixedDate = new Date('2025-06-15T12:00:00.000Z');
  const defaultProps = {
    event: createMockEvent(),
    onClose: vi.fn(),
    onToggleActive: vi.fn(),
    onGenerateEpisode: vi.fn(),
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

  it('renders nothing when event is null', () => {
    const { container } = render(
      <ScheduleSidePanel
        {...defaultProps}
        event={null}
      />
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('renders panel when event is provided', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByTestId('schedule-side-panel')).toBeInTheDocument();
  });

  it('displays schedule details header', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('Schedule Details')).toBeInTheDocument();
  });

  it('displays podcast title', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('Test Podcast')).toBeInTheDocument();
  });

  it('displays podcast description', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('Daily news podcast')).toBeInTheDocument();
  });

  it('displays "No description" when description is null', () => {
    const event = createMockEvent({ description: null });
    render(<ScheduleSidePanel {...defaultProps} event={event} />);
    expect(screen.getByText('No description')).toBeInTheDocument();
  });

  it('displays cron expression', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('0 9 * * *')).toBeInTheDocument();
  });

  it('displays timezone', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('America/New_York')).toBeInTheDocument();
  });

  it('displays active status', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('Active')).toBeInTheDocument();
  });

  it('displays paused status when schedule is paused', () => {
    const event = createMockEvent({ isActive: false });
    render(<ScheduleSidePanel {...defaultProps} event={event} />);
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('displays run count', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByText('Total runs: 10')).toBeInTheDocument();
  });

  it('does not display run count when it is 0', () => {
    const event = createMockEvent({ runCount: 0 });
    render(<ScheduleSidePanel {...defaultProps} event={event} />);
    expect(screen.queryByText(/Total runs/)).not.toBeInTheDocument();
  });

  it('calls onClose when close button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    const closeBtn = screen.getByRole('button', { name: /close panel/i });
    await user.click(closeBtn);

    expect(defaultProps.onClose).toHaveBeenCalledTimes(1);
  });

  it('calls onClose when backdrop is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    await user.click(screen.getByTestId('side-panel-backdrop'));
    expect(defaultProps.onClose).toHaveBeenCalledTimes(1);
  });

  it('calls onToggleActive when status toggle is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    const toggle = screen.getByTestId('status-toggle');
    await user.click(toggle);

    expect(defaultProps.onToggleActive).toHaveBeenCalledWith(1, false);
  });

  it('disables toggle when isTogglingStatus is true', () => {
    render(<ScheduleSidePanel {...defaultProps} isTogglingStatus={true} />);

    const toggle = screen.getByTestId('status-toggle');
    expect(toggle).toBeDisabled();
  });

  it('shows generate episode button', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByTestId('generate-episode-btn')).toBeInTheDocument();
    expect(screen.getByText('Generate Episode Now')).toBeInTheDocument();
  });

  it('shows confirmation dialog when generate button is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    await user.click(screen.getByTestId('generate-episode-btn'));
    expect(screen.getByTestId('generate-confirm-dialog')).toBeInTheDocument();
  });

  it('calls onGenerateEpisode when confirmed in dialog', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    await user.click(screen.getByTestId('generate-episode-btn'));
    await user.click(screen.getByTestId('confirm-btn'));

    expect(defaultProps.onGenerateEpisode).toHaveBeenCalledWith(1);
  });

  it('closes confirmation dialog when cancel is clicked', async () => {
    const user = userEvent.setup();
    render(<ScheduleSidePanel {...defaultProps} />);

    await user.click(screen.getByTestId('generate-episode-btn'));
    expect(screen.getByTestId('generate-confirm-dialog')).toBeInTheDocument();

    await user.click(screen.getByTestId('cancel-btn'));
    expect(screen.queryByTestId('generate-confirm-dialog')).not.toBeInTheDocument();
  });

  it('disables generate button when isGenerating is true', () => {
    render(<ScheduleSidePanel {...defaultProps} isGenerating={true} />);

    const button = screen.getByTestId('generate-episode-btn');
    expect(button).toBeDisabled();
    expect(screen.getByText('Generating...')).toBeInTheDocument();
  });

  it('displays settings link', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByTestId('settings-link')).toBeInTheDocument();
    expect(screen.getByText('Podcast Settings')).toBeInTheDocument();
  });

  it('settings link has correct href', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    const link = screen.getByTestId('settings-link');
    expect(link).toHaveAttribute('href', '/dashboard/library/podcasts/1/settings');
  });

  it('displays pause reason when schedule is paused with reason', () => {
    const event = createMockEvent({ isActive: false, pauseReason: 'quota_exceeded' });
    render(<ScheduleSidePanel {...defaultProps} event={event} />);
    expect(screen.getByText(/Paused: quota exceeded/i)).toBeInTheDocument();
  });

  it('displays last run success status', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    // Last run status is shown via DetailRow
    expect(screen.getByText(/Success/)).toBeInTheDocument();
  });

  it('displays last run failed status', () => {
    const event = createMockEvent({ lastErrorMessage: 'API error' });
    render(<ScheduleSidePanel {...defaultProps} event={event} />);
    expect(screen.getByText(/Failed/)).toBeInTheDocument();
  });

  it('displays fallback cover when podcastCoverUrl is null', () => {
    render(<ScheduleSidePanel {...defaultProps} />);
    expect(screen.getByTestId('fallback-cover')).toBeInTheDocument();
  });

  it('has correct dialog role and aria attributes', () => {
    render(<ScheduleSidePanel {...defaultProps} />);

    const panel = screen.getByTestId('schedule-side-panel');
    expect(panel).toHaveAttribute('role', 'dialog');
    expect(panel).toHaveAttribute('aria-modal', 'true');
    expect(panel).toHaveAttribute('aria-labelledby', 'side-panel-title');
  });
});
