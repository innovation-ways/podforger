/**
 * ScheduleSelector Component Tests (F058)
 *
 * Tests for the schedule selector with dynamic fields:
 * - Frequency dropdown (daily/weekly/monthly/manual)
 * - Day of week selector (shown only for weekly)
 * - Time selector (hidden for manual)
 * - Form validation
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi } from 'vitest';
import { ScheduleSelector } from '@/components/podcasts/ScheduleSelector';

const mockSchedule = {
  frequency: 'daily' as const,
  day_of_week: null,
  time_of_day: '09:00',
};

describe('ScheduleSelector', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('🔴 RED: Basic Rendering', () => {
    test('should render frequency dropdown', () => {
      // Act
      render(<ScheduleSelector value={mockSchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/frequency/i)).toBeInTheDocument();
      expect(screen.getByText(/daily/i)).toBeInTheDocument();
    });

    test('should render all frequency options', () => {
      // Act
      render(<ScheduleSelector value={mockSchedule} onChange={vi.fn()} />);

      // Assert - Click to open dropdown
      const frequencySelect = screen.getByLabelText(/frequency/i);
      fireEvent.click(frequencySelect);

      expect(screen.getByRole('option', { name: /daily/i })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: /weekly/i })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: /monthly/i })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: /manual/i })).toBeInTheDocument();
    });
  });

  describe('🔴 RED: Dynamic Field Visibility - Weekly', () => {
    test('should show day selector when frequency is weekly', () => {
      // Arrange
      const weeklySchedule = {
        frequency: 'weekly' as const,
        day_of_week: 0,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={weeklySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/day of week/i)).toBeInTheDocument();
    });

    test('should NOT show day selector when frequency is daily', () => {
      // Arrange
      const dailySchedule = {
        frequency: 'daily' as const,
        day_of_week: null,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={dailySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.queryByLabelText(/day of week/i)).not.toBeInTheDocument();
    });

    test('should NOT show day selector when frequency is monthly', () => {
      // Arrange
      const monthlySchedule = {
        frequency: 'monthly' as const,
        day_of_week: null,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={monthlySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.queryByLabelText(/day of week/i)).not.toBeInTheDocument();
    });

    test('should NOT show day selector when frequency is manual', () => {
      // Arrange
      const manualSchedule = {
        frequency: 'manual' as const,
        day_of_week: null,
        time_of_day: null,
      };

      // Act
      render(<ScheduleSelector value={manualSchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.queryByLabelText(/day of week/i)).not.toBeInTheDocument();
    });
  });

  describe('🔴 RED: Dynamic Field Visibility - Time', () => {
    test('should show time selector when frequency is daily', () => {
      // Arrange
      const dailySchedule = {
        frequency: 'daily' as const,
        day_of_week: null,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={dailySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/time/i)).toBeInTheDocument();
    });

    test('should show time selector when frequency is weekly', () => {
      // Arrange
      const weeklySchedule = {
        frequency: 'weekly' as const,
        day_of_week: 0,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={weeklySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/time/i)).toBeInTheDocument();
    });

    test('should show time selector when frequency is monthly', () => {
      // Arrange
      const monthlySchedule = {
        frequency: 'monthly' as const,
        day_of_week: null,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={monthlySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/time/i)).toBeInTheDocument();
    });

    test('should NOT show time selector when frequency is manual', () => {
      // Arrange
      const manualSchedule = {
        frequency: 'manual' as const,
        day_of_week: null,
        time_of_day: null,
      };

      // Act
      render(<ScheduleSelector value={manualSchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.queryByLabelText(/time/i)).not.toBeInTheDocument();
    });
  });

  describe('🔴 RED: Change Handlers', () => {
    test('should call onChange when frequency changes', () => {
      // Arrange
      const onChange = vi.fn();

      // Act
      render(<ScheduleSelector value={mockSchedule} onChange={onChange} />);

      const frequencySelect = screen.getByLabelText(/frequency/i);
      fireEvent.change(frequencySelect, { target: { value: 'weekly' } });

      // Assert
      expect(onChange).toHaveBeenCalledWith({
        frequency: 'weekly',
        day_of_week: 0, // Default to Monday
        time_of_day: '09:00',
      });
    });

    test('should call onChange when day of week changes', () => {
      // Arrange
      const onChange = vi.fn();
      const weeklySchedule = {
        frequency: 'weekly' as const,
        day_of_week: 0,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={weeklySchedule} onChange={onChange} />);

      const daySelect = screen.getByLabelText(/day of week/i);
      fireEvent.change(daySelect, { target: { value: '3' } }); // Thursday

      // Assert
      expect(onChange).toHaveBeenCalledWith({
        frequency: 'weekly',
        day_of_week: 3,
        time_of_day: '09:00',
      });
    });

    test('should call onChange when time changes', () => {
      // Arrange
      const onChange = vi.fn();

      // Act
      render(<ScheduleSelector value={mockSchedule} onChange={onChange} />);

      const timeInput = screen.getByLabelText(/time/i);
      fireEvent.change(timeInput, { target: { value: '14:30' } });

      // Assert
      expect(onChange).toHaveBeenCalledWith({
        frequency: 'daily',
        day_of_week: null,
        time_of_day: '14:30',
      });
    });

    test('should clear day_of_week and time_of_day when switching to manual', () => {
      // Arrange
      const onChange = vi.fn();

      // Act
      render(<ScheduleSelector value={mockSchedule} onChange={onChange} />);

      const frequencySelect = screen.getByLabelText(/frequency/i);
      fireEvent.change(frequencySelect, { target: { value: 'manual' } });

      // Assert
      expect(onChange).toHaveBeenCalledWith({
        frequency: 'manual',
        day_of_week: null,
        time_of_day: null,
      });
    });
  });

  describe('🔴 RED: Accessibility', () => {
    test('should have proper ARIA labels', () => {
      // Arrange
      const weeklySchedule = {
        frequency: 'weekly' as const,
        day_of_week: 0,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={weeklySchedule} onChange={vi.fn()} />);

      // Assert
      expect(screen.getByLabelText(/frequency/i)).toHaveAttribute('aria-label');
      expect(screen.getByLabelText(/day of week/i)).toHaveAttribute('aria-label');
      expect(screen.getByLabelText(/time/i)).toHaveAttribute('aria-label');
    });

    test('should be keyboard navigable', () => {
      // Arrange
      const weeklySchedule = {
        frequency: 'weekly' as const,
        day_of_week: 0,
        time_of_day: '09:00',
      };

      // Act
      render(<ScheduleSelector value={weeklySchedule} onChange={vi.fn()} />);

      // Assert - All inputs should be focusable
      const frequencySelect = screen.getByLabelText(/frequency/i);
      const daySelect = screen.getByLabelText(/day of week/i);
      const timeInput = screen.getByLabelText(/time/i);

      expect(frequencySelect.tagName).toBe('SELECT');
      expect(daySelect.tagName).toBe('SELECT');
      expect(timeInput.tagName).toBe('INPUT');
    });
  });
});
