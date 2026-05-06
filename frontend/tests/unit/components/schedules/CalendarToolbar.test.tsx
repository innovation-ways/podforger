/**
 * Tests for CalendarToolbar component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CalendarToolbar } from '@/components/schedules/CalendarToolbar';
import type { ViewMode } from '@/components/schedules/calendar-utils';
import type { StatusFilter } from '@/components/schedules/useCalendarEvents';

describe('CalendarToolbar', () => {
  const mockOnViewModeChange = vi.fn();
  const mockOnStatusFilterChange = vi.fn();
  const mockOnNavigate = vi.fn();
  const mockOnCreateSchedule = vi.fn();

  const defaultProps = {
    viewMode: 'week' as ViewMode,
    onViewModeChange: mockOnViewModeChange,
    statusFilter: 'all' as StatusFilter,
    onStatusFilterChange: mockOnStatusFilterChange,
    currentDate: new Date('2025-06-15T12:00:00.000Z'),
    onNavigate: mockOnNavigate,
    onCreateSchedule: mockOnCreateSchedule,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(<CalendarToolbar {...defaultProps} />);
    expect(screen.getByText(/Create Schedule/i)).toBeInTheDocument();
  });

  it('displays current date label', () => {
    render(<CalendarToolbar {...defaultProps} />);
    expect(screen.getByText(/June 2025/i)).toBeInTheDocument();
  });

  it('calls onNavigate with prev when clicking previous button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const prevButton = screen.getByRole('button', { name: /previous/i });
    await user.click(prevButton);

    expect(mockOnNavigate).toHaveBeenCalledWith('prev');
  });

  it('calls onNavigate with next when clicking next button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const nextButton = screen.getByRole('button', { name: /next/i });
    await user.click(nextButton);

    expect(mockOnNavigate).toHaveBeenCalledWith('next');
  });

  it('calls onNavigate with today when clicking today button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const todayButton = screen.getByRole('button', { name: /today/i });
    await user.click(todayButton);

    expect(mockOnNavigate).toHaveBeenCalledWith('today');
  });

  it('calls onCreateSchedule when clicking create button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const createButton = screen.getByRole('button', { name: /Create Schedule/i });
    await user.click(createButton);

    expect(mockOnCreateSchedule).toHaveBeenCalled();
  });

  it('shows correct view mode as selected', () => {
    render(<CalendarToolbar {...defaultProps} viewMode="month" />);

    const monthButton = screen.getByRole('button', { name: /month/i });
    expect(monthButton).toHaveClass('bg-primary');
  });

  it('calls onViewModeChange when clicking view mode button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const monthButton = screen.getByRole('button', { name: /month/i });
    await user.click(monthButton);

    expect(mockOnViewModeChange).toHaveBeenCalledWith('month');
  });

  it('shows correct status filter as selected', () => {
    render(<CalendarToolbar {...defaultProps} statusFilter="active" />);

    const activeButton = screen.getByRole('button', { name: /^active$/i });
    expect(activeButton).toHaveClass('bg-secondary');
  });

  it('calls onStatusFilterChange when clicking filter button', async () => {
    const user = userEvent.setup();
    render(<CalendarToolbar {...defaultProps} />);

    const pausedButton = screen.getByRole('button', { name: /^paused$/i });
    await user.click(pausedButton);

    expect(mockOnStatusFilterChange).toHaveBeenCalledWith('paused');
  });

  it('has accessible buttons with aria-labels', () => {
    render(<CalendarToolbar {...defaultProps} />);

    expect(screen.getByRole('button', { name: /previous/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /next/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /today/i })).toBeInTheDocument();
  });
});
