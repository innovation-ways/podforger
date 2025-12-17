/**
 * EpisodeConfigStep Component Tests
 *
 * Tests for episode configuration step in podcast creation wizard:
 * - Toggle button visibility when disabled
 * - Segment card styling
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach } from 'vitest';
import { EpisodeConfigStep } from '@/components/podcasts/wizard/EpisodeConfigStep';

const mockFormData = {
  targetDurationMinutes: 15,
  segmentMix: {
    includeIntro: true,
    includeNews: false,
    includeTopics: true,
    includeOutro: false,
  },
  episodeFrequency: 'weekly' as const,
  publicationSchedule: {
    dayOfWeek: 1,
    timeOfDay: '09:00',
  },
};

describe('EpisodeConfigStep', () => {
  const mockOnChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Segment Cards', () => {
    test('should render all segment cards', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('segment-card-intro')).toBeInTheDocument();
      expect(screen.getByTestId('segment-card-news')).toBeInTheDocument();
      expect(screen.getByTestId('segment-card-topics')).toBeInTheDocument();
      expect(screen.getByTestId('segment-card-outro')).toBeInTheDocument();
    });

    test('should render toggle switches for each segment', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('segment-toggle-intro')).toBeInTheDocument();
      expect(screen.getByTestId('segment-toggle-news')).toBeInTheDocument();
      expect(screen.getByTestId('segment-toggle-topics')).toBeInTheDocument();
      expect(screen.getByTestId('segment-toggle-outro')).toBeInTheDocument();
    });
  });

  describe('Toggle Visibility Styling', () => {
    test('enabled segment card should have primary border', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Intro is enabled
      const introCard = screen.getByTestId('segment-card-intro');
      expect(introCard).toHaveClass('border-primary/50');
    });

    test('disabled segment card should have visible green border (not opacity)', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // News is disabled
      const newsCard = screen.getByTestId('segment-card-news');

      // Should have green border for visibility (increased opacity)
      expect(newsCard).toHaveClass('border-primary/40');

      // Should NOT have opacity-60 (removed for better visibility)
      expect(newsCard).not.toHaveClass('opacity-60');
    });

    test('Topics segment should be required and toggle disabled', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const topicsToggle = screen.getByTestId('segment-toggle-topics');
      expect(topicsToggle).toBeDisabled();
    });

    test('disabled cards should still be visible (no opacity reduction)', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // News and Outro are disabled
      const newsCard = screen.getByTestId('segment-card-news');
      const outroCard = screen.getByTestId('segment-card-outro');

      // Cards should NOT have opacity-60
      expect(newsCard.className).not.toContain('opacity-60');
      expect(outroCard.className).not.toContain('opacity-60');
    });
  });

  describe('Total Duration Calculation', () => {
    test('should display auto-calculated total duration', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Should show "Target Episode Duration" section
      expect(screen.getByText('Target Episode Duration')).toBeInTheDocument();
      expect(screen.getByText('Auto-calculated from enabled segments')).toBeInTheDocument();
    });
  });

  describe('Segment Toggle Interaction', () => {
    test('should call onChange when non-required segment is toggled', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Toggle News (which is disabled)
      const newsToggle = screen.getByTestId('segment-toggle-news');
      fireEvent.click(newsToggle);

      expect(mockOnChange).toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeNews: true,
      }));
    });

    test('should not allow toggling required Topics segment', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Topics toggle should be disabled
      const topicsToggle = screen.getByTestId('segment-toggle-topics');
      fireEvent.click(topicsToggle);

      // onChange should not be called for Topics toggle
      expect(mockOnChange).not.toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeTopics: false,
      }));
    });
  });

  describe('Episode Frequency', () => {
    test('should render frequency options', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('episode-frequency')).toBeInTheDocument();
    });

    test('should display day of week selector for weekly frequency', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('day-of-week-select')).toBeInTheDocument();
    });

    test('should display time of day input', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('time-of-day-input')).toBeInTheDocument();
    });
  });

  describe('Segment Duration Slider', () => {
    test('should show duration slider for enabled segments', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Intro and Topics are enabled, should have duration sliders
      expect(screen.getByTestId('segment-duration-intro')).toBeInTheDocument();
      expect(screen.getByTestId('segment-duration-topics')).toBeInTheDocument();
    });

    test('should not show duration slider for disabled segments', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // News and Outro are disabled, should not have duration sliders
      expect(screen.queryByTestId('segment-duration-news')).not.toBeInTheDocument();
      expect(screen.queryByTestId('segment-duration-outro')).not.toBeInTheDocument();
    });
  });
});
