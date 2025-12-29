/**
 * Tests for MobileViewToggle component
 * F099: Schedule Calendar View
 */
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MobileViewToggle } from '@/components/schedules/MobileViewToggle';

describe('MobileViewToggle', () => {
  const mockOnViewChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders without crashing', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );
    expect(screen.getByText('Calendar')).toBeInTheDocument();
  });

  it('renders both calendar and agenda buttons', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    expect(screen.getByText('Calendar')).toBeInTheDocument();
    expect(screen.getByText('Agenda')).toBeInTheDocument();
  });

  it('shows calendar button as active when view is calendar', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    const calendarBtn = screen.getByTestId('calendar-toggle-btn');
    expect(calendarBtn).toHaveClass('bg-primary');
    expect(calendarBtn).toHaveAttribute('aria-pressed', 'true');
  });

  it('shows agenda button as active when view is agenda', () => {
    render(
      <MobileViewToggle
        view="agenda"
        onViewChange={mockOnViewChange}
      />
    );

    const agendaBtn = screen.getByTestId('agenda-toggle-btn');
    expect(agendaBtn).toHaveClass('bg-primary');
    expect(agendaBtn).toHaveAttribute('aria-pressed', 'true');
  });

  it('calls onViewChange with "calendar" when calendar button is clicked', async () => {
    const user = userEvent.setup();

    render(
      <MobileViewToggle
        view="agenda"
        onViewChange={mockOnViewChange}
      />
    );

    await user.click(screen.getByTestId('calendar-toggle-btn'));
    expect(mockOnViewChange).toHaveBeenCalledWith('calendar');
  });

  it('calls onViewChange with "agenda" when agenda button is clicked', async () => {
    const user = userEvent.setup();

    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    await user.click(screen.getByTestId('agenda-toggle-btn'));
    expect(mockOnViewChange).toHaveBeenCalledWith('agenda');
  });

  it('has correct aria-label for calendar button', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    const calendarBtn = screen.getByTestId('calendar-toggle-btn');
    expect(calendarBtn).toHaveAttribute('aria-label', 'Calendar view');
  });

  it('has correct aria-label for agenda button', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    const agendaBtn = screen.getByTestId('agenda-toggle-btn');
    expect(agendaBtn).toHaveAttribute('aria-label', 'Agenda view');
  });

  it('has md:hidden class for desktop hiding', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    const container = screen.getByTestId('mobile-view-toggle');
    expect(container).toHaveClass('md:hidden');
  });

  it('has data-testid for testing', () => {
    render(
      <MobileViewToggle
        view="calendar"
        onViewChange={mockOnViewChange}
      />
    );

    expect(screen.getByTestId('mobile-view-toggle')).toBeInTheDocument();
  });
});
