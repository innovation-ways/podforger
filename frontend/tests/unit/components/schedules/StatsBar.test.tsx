/**
 * Tests for StatsBar component
 * F099: Schedule Calendar View
 */
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatsBar } from '@/components/schedules/StatsBar';

describe('StatsBar', () => {
  const defaultProps = {
    total: 10,
    active: 7,
    paused: 3,
    runningToday: 4,
  };

  it('renders without crashing', () => {
    render(<StatsBar {...defaultProps} />);
    expect(screen.getByText('Total')).toBeInTheDocument();
  });

  it('displays total count', () => {
    render(<StatsBar {...defaultProps} />);
    expect(screen.getByText('10')).toBeInTheDocument();
  });

  it('displays active count', () => {
    render(<StatsBar {...defaultProps} />);
    expect(screen.getByText('7')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
  });

  it('displays paused count', () => {
    render(<StatsBar {...defaultProps} />);
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('displays running today count', () => {
    render(<StatsBar {...defaultProps} />);
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText(/Running Today/i)).toBeInTheDocument();
  });

  it('handles zero values correctly', () => {
    render(
      <StatsBar
        total={0}
        active={0}
        paused={0}
        runningToday={0}
      />
    );
    const zeros = screen.getAllByText('0');
    expect(zeros.length).toBeGreaterThanOrEqual(4);
  });

  it('has accessible structure', () => {
    render(<StatsBar {...defaultProps} />);

    // Check for stat labels
    expect(screen.getByText('Total')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });
});
