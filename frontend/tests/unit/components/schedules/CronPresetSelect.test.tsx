/**
 * Tests for CronPresetSelect component and cronToHuman utility function
 * Coverage target: 80%+
 *
 * These tests verify:
 * 1. cronToHuman correctly converts cron expressions to human-readable format
 * 2. Daily, weekly, monthly, and yearly patterns are handled correctly
 * 3. Edge cases and invalid cron expressions are handled gracefully
 * 4. Timezone handling works correctly
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from '@tests/utils/test-utils';
import { CronPresetSelect, cronToHuman, CRON_PRESETS } from '@/components/schedules/CronPresetSelect';

describe('cronToHuman utility function', () => {
  describe('daily patterns', () => {
    it('converts daily cron to human-readable format', () => {
      expect(cronToHuman('0 9 * * *')).toBe('Daily at 09:00 AM UTC');
      expect(cronToHuman('0 18 * * *')).toBe('Daily at 06:00 PM UTC');
      expect(cronToHuman('30 14 * * *')).toBe('Daily at 02:30 PM UTC');
    });

    it('handles midnight and noon correctly', () => {
      expect(cronToHuman('0 0 * * *')).toBe('Daily at 12:00 AM UTC');
      expect(cronToHuman('0 12 * * *')).toBe('Daily at 12:00 PM UTC');
    });

    it('handles multiple hours (twice daily)', () => {
      const result = cronToHuman('0 9,18 * * *');
      expect(result).toContain('Daily at');
      expect(result).toContain('and');
    });

    it('handles hourly intervals', () => {
      expect(cronToHuman('0 */6 * * *')).toBe('Every 6 hours at minute 0');
      expect(cronToHuman('0 */12 * * *')).toBe('Every 12 hours at minute 0');
    });
  });

  describe('weekly patterns', () => {
    it('converts weekly cron to human-readable format', () => {
      expect(cronToHuman('0 9 * * 1')).toBe('Every Monday at 09:00 AM UTC');
      expect(cronToHuman('0 17 * * 5')).toBe('Every Friday at 05:00 PM UTC');
      expect(cronToHuman('0 10 * * 0')).toBe('Every Sunday at 10:00 AM UTC');
    });

    it('handles all days of the week', () => {
      const days = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
      days.forEach((day, index) => {
        const result = cronToHuman(`0 9 * * ${index}`);
        expect(result).toContain(`Every ${day}`);
      });
    });
  });

  describe('monthly patterns', () => {
    it('converts monthly cron to human-readable format', () => {
      expect(cronToHuman('0 9 1 * *')).toBe('Monthly on the 1st at 09:00 AM UTC');
      expect(cronToHuman('0 9 15 * *')).toBe('Monthly on the 15th at 09:00 AM UTC');
      expect(cronToHuman('0 18 28 * *')).toBe('Monthly on the 28th at 06:00 PM UTC');
    });

    it('handles ordinal suffixes correctly', () => {
      expect(cronToHuman('0 9 1 * *')).toContain('1st');
      expect(cronToHuman('0 9 2 * *')).toContain('2nd');
      expect(cronToHuman('0 9 3 * *')).toContain('3rd');
      expect(cronToHuman('0 9 4 * *')).toContain('4th');
      expect(cronToHuman('0 9 11 * *')).toContain('11th');
      expect(cronToHuman('0 9 12 * *')).toContain('12th');
      expect(cronToHuman('0 9 13 * *')).toContain('13th');
      expect(cronToHuman('0 9 21 * *')).toContain('21st');
      expect(cronToHuman('0 9 22 * *')).toContain('22nd');
      expect(cronToHuman('0 9 23 * *')).toContain('23rd');
    });

    it('handles different times for monthly schedules', () => {
      expect(cronToHuman('0 0 1 * *')).toBe('Monthly on the 1st at 12:00 AM UTC');
      expect(cronToHuman('30 14 1 * *')).toBe('Monthly on the 1st at 02:30 PM UTC');
    });
  });

  describe('yearly patterns', () => {
    it('converts yearly cron to human-readable format', () => {
      expect(cronToHuman('0 9 1 1 *')).toBe('Yearly on January 1st at 09:00 AM UTC');
      expect(cronToHuman('0 9 1 6 *')).toBe('Yearly on June 1st at 09:00 AM UTC');
      expect(cronToHuman('0 9 25 12 *')).toBe('Yearly on December 25th at 09:00 AM UTC');
    });

    it('handles all months correctly', () => {
      const months = ['January', 'February', 'March', 'April', 'May', 'June',
                      'July', 'August', 'September', 'October', 'November', 'December'];
      months.forEach((month, index) => {
        const result = cronToHuman(`0 9 1 ${index + 1} *`);
        expect(result).toContain(month);
      });
    });
  });

  describe('timezone handling', () => {
    it('displays UTC timezone by default', () => {
      expect(cronToHuman('0 9 * * *')).toContain('UTC');
    });

    it('handles custom timezone parameter', () => {
      // Note: The actual time conversion depends on the timezone
      // The important thing is it should include the timezone abbreviation
      const result = cronToHuman('0 9 * * *', 'America/New_York');
      expect(result).toBeDefined();
      expect(typeof result).toBe('string');
    });
  });

  describe('edge cases and invalid inputs', () => {
    it('returns raw cron for invalid format (wrong number of parts)', () => {
      expect(cronToHuman('* * *')).toBe('* * *');
      expect(cronToHuman('0 9 * * * *')).toBe('0 9 * * * *');
      expect(cronToHuman('')).toBe('');
    });

    it('handles complex cron expressions by returning raw format', () => {
      // Step values in day-of-month field
      expect(cronToHuman('0 9 */5 * *')).toBe('0 9 */5 * *');
    });

    it('handles cron expressions with ranges', () => {
      // These might fall through to raw format if not explicitly handled
      const result = cronToHuman('0 9 1-5 * *');
      expect(typeof result).toBe('string');
    });
  });
});

describe('CRON_PRESETS constant', () => {
  it('contains expected preset values', () => {
    expect(CRON_PRESETS).toBeDefined();
    expect(Array.isArray(CRON_PRESETS)).toBe(true);
    expect(CRON_PRESETS.length).toBeGreaterThan(0);
  });

  it('has all required properties for each preset', () => {
    CRON_PRESETS.forEach((preset) => {
      expect(preset).toHaveProperty('label');
      expect(preset).toHaveProperty('value');
      expect(preset).toHaveProperty('description');
    });
  });

  it('includes common schedule types', () => {
    const values = CRON_PRESETS.map((p) => p.value);
    expect(values).toContain('0 9 * * *'); // Daily at 9 AM
    expect(values).toContain('custom'); // Custom option
  });
});

describe('CronPresetSelect component', () => {
  const mockOnChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders without crashing', () => {
    renderWithProviders(
      <CronPresetSelect value="0 9 * * *" onChange={mockOnChange} />
    );
    expect(screen.getByText(/Schedule Frequency/i)).toBeInTheDocument();
  });

  it('displays human-readable description of current value', () => {
    renderWithProviders(
      <CronPresetSelect value="0 9 * * *" onChange={mockOnChange} />
    );
    expect(screen.getByText(/Daily at 09:00 AM UTC/i)).toBeInTheDocument();
  });

  it('displays monthly cron as human-readable text', () => {
    renderWithProviders(
      <CronPresetSelect value="0 9 1 * *" onChange={mockOnChange} />
    );
    expect(screen.getByText(/Monthly on the 1st at 09:00 AM UTC/i)).toBeInTheDocument();
  });

  it('shows custom input when custom preset is selected', async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <CronPresetSelect value="0 30 8 * *" onChange={mockOnChange} />
    );

    // Custom value should show custom input
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/min hour day month weekday/i)).toBeInTheDocument();
    });
  });

  it('calls onChange when preset is selected', async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <CronPresetSelect value="0 9 * * *" onChange={mockOnChange} />
    );

    // Open the select dropdown
    const selectTrigger = screen.getByRole('combobox');
    await user.click(selectTrigger);

    // Select a different preset
    const option = await screen.findByText(/Daily at 6:00 PM/i);
    await user.click(option);

    expect(mockOnChange).toHaveBeenCalledWith('0 18 * * *');
  });

  it('handles timezone prop correctly', () => {
    renderWithProviders(
      <CronPresetSelect
        value="0 9 * * *"
        onChange={mockOnChange}
        timezone="America/New_York"
      />
    );
    // Should render without errors
    expect(screen.getByText(/Schedule Frequency/i)).toBeInTheDocument();
  });

  it('displays error message when error prop is provided', () => {
    renderWithProviders(
      <CronPresetSelect
        value="0 9 * * *"
        onChange={mockOnChange}
        error="Invalid cron expression"
      />
    );
    expect(screen.getByText(/Invalid cron expression/i)).toBeInTheDocument();
  });
});
