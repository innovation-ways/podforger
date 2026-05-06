/**
 * EpisodeConfigStep Component Tests
 *
 * Tests for episode configuration step in podcast creation wizard:
 * - Toggle button visibility when disabled
 * - Segment card styling
 * - Content segment validation (News/Topics - at least one must be enabled)
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach } from 'vitest';
import { EpisodeConfigStep } from '@/components/podcasts/wizard/EpisodeConfigStep';
import { toast } from 'sonner';

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    info: vi.fn(),
    error: vi.fn(),
    success: vi.fn(),
  },
}));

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

    test('Topics segment toggle should be enabled (not disabled)', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const topicsToggle = screen.getByTestId('segment-toggle-topics');
      // Topics toggle should be enabled (we removed the required: true)
      expect(topicsToggle).not.toBeDisabled();
    });

    test('News and Topics segments should show Content badge', () => {
      render(
        <EpisodeConfigStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Both News and Topics are content segments and should show "Content" badge
      const contentBadges = screen.getAllByText('Content');
      expect(contentBadges).toHaveLength(2);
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

    test('should allow toggling Topics segment when News is enabled', () => {
      // Both News and Topics are enabled
      const dataWithBothEnabled = {
        ...mockFormData,
        segmentMix: {
          ...mockFormData.segmentMix,
          includeNews: true,
          includeTopics: true,
        },
      };

      render(
        <EpisodeConfigStep
          data={dataWithBothEnabled}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Topics toggle should be clickable
      const topicsToggle = screen.getByTestId('segment-toggle-topics');
      fireEvent.click(topicsToggle);

      // onChange should be called to disable Topics
      expect(mockOnChange).toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeTopics: false,
      }));
    });

    test('should show toast and prevent toggle when trying to disable the last content segment (Topics)', () => {
      // Only Topics is enabled (News is disabled)
      const dataWithOnlyTopics = {
        ...mockFormData,
        segmentMix: {
          ...mockFormData.segmentMix,
          includeNews: false,
          includeTopics: true,
        },
      };

      render(
        <EpisodeConfigStep
          data={dataWithOnlyTopics}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Try to toggle Topics off
      const topicsToggle = screen.getByTestId('segment-toggle-topics');
      fireEvent.click(topicsToggle);

      // onChange should NOT be called since Topics is the only content segment
      expect(mockOnChange).not.toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeTopics: false,
      }));

      // Toast should be shown
      expect(toast.info).toHaveBeenCalledWith(
        'At least one content segment required',
        expect.objectContaining({
          description: 'Your podcast must have either News or Topics enabled to generate content.',
        })
      );
    });

    test('should show toast and prevent toggle when trying to disable the last content segment (News)', () => {
      // Only News is enabled (Topics is disabled)
      const dataWithOnlyNews = {
        ...mockFormData,
        segmentMix: {
          ...mockFormData.segmentMix,
          includeNews: true,
          includeTopics: false,
        },
      };

      render(
        <EpisodeConfigStep
          data={dataWithOnlyNews}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // Try to toggle News off
      const newsToggle = screen.getByTestId('segment-toggle-news');
      fireEvent.click(newsToggle);

      // onChange should NOT be called since News is the only content segment
      expect(mockOnChange).not.toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeNews: false,
      }));

      // Toast should be shown
      expect(toast.info).toHaveBeenCalledWith(
        'At least one content segment required',
        expect.objectContaining({
          description: 'Your podcast must have either News or Topics enabled to generate content.',
        })
      );
    });

    test('should allow toggling News segment when Topics is enabled', () => {
      // Both News and Topics are enabled
      const dataWithBothEnabled = {
        ...mockFormData,
        segmentMix: {
          ...mockFormData.segmentMix,
          includeNews: true,
          includeTopics: true,
        },
      };

      render(
        <EpisodeConfigStep
          data={dataWithBothEnabled}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      // News toggle should be clickable
      const newsToggle = screen.getByTestId('segment-toggle-news');
      fireEvent.click(newsToggle);

      // onChange should be called to disable News
      expect(mockOnChange).toHaveBeenCalledWith('segmentMix', expect.objectContaining({
        includeNews: false,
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
