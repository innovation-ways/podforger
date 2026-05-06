/**
 * EpisodeGenerationFloatingCard Component Tests
 *
 * F107: Manual Episode Generation Progress Feedback
 *
 * Tests for the floating progress card that shows real-time
 * feedback during manual episode generation.
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, act, fireEvent, waitFor } from '@testing-library/react';
import React from 'react';

// Component under test
import { EpisodeGenerationFloatingCard } from '@/components/episodes/EpisodeGenerationFloatingCard';

// Types
import type { EpisodeStatusResponse } from '@/lib/types/episode';

// ============================================================================
// Mocks
// ============================================================================

// Mock next/navigation
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

// Mock the entire context module
const mockStopTracking = vi.fn();
const mockActiveGeneration = {
  episodeId: 123,
  podcastId: 456,
  podcastName: 'Test Podcast',
  episodeNumber: 5,
  startedAt: Date.now(),
};

let currentActiveGeneration: typeof mockActiveGeneration | null = null;

vi.mock('@/lib/contexts/EpisodeGenerationContext', () => ({
  useEpisodeGeneration: () => ({
    activeGeneration: currentActiveGeneration,
    stopTracking: mockStopTracking,
    isTracking: currentActiveGeneration !== null,
  }),
  EpisodeGenerationProvider: ({ children }: { children: React.ReactNode }) => children,
}));

// Mock useEpisodeStatus hook
const mockStatusData = { current: null as EpisodeStatusResponse | null };
const mockRetryEpisode = vi.fn();

vi.mock('@/lib/hooks/useEpisodes', () => ({
  useEpisodeStatus: () => ({
    data: mockStatusData.current,
    isLoading: false,
    error: null,
  }),
  useRetryEpisode: () => ({
    mutate: mockRetryEpisode,
    isPending: false,
  }),
}));

// ============================================================================
// Test Data
// ============================================================================

const mockStatusPending: EpisodeStatusResponse = {
  episodeId: 123,
  status: 'pending',
  totalSegments: 10,
  completedSegments: 0,
  progressPercent: 0,
};

const mockStatusGenerating: EpisodeStatusResponse = {
  episodeId: 123,
  status: 'writing_script',
  totalSegments: 10,
  completedSegments: 5,
  progressPercent: 50,
};

const mockStatusCompleted: EpisodeStatusResponse = {
  episodeId: 123,
  status: 'completed',
  totalSegments: 10,
  completedSegments: 10,
  progressPercent: 100,
};

const mockStatusFailed: EpisodeStatusResponse = {
  episodeId: 123,
  status: 'failed',
  totalSegments: 10,
  completedSegments: 3,
  progressPercent: 30,
};

// ============================================================================
// Tests
// ============================================================================

describe('EpisodeGenerationFloatingCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    currentActiveGeneration = null;
    mockStatusData.current = null;
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  // ==========================================================================
  // Rendering Tests
  // ==========================================================================

  describe('rendering', () => {
    it('should not render when no active generation', () => {
      currentActiveGeneration = null;
      mockStatusData.current = null;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.queryByTestId('episode-generation-floating-card')).not.toBeInTheDocument();
    });

    it('should render when there is an active generation', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByTestId('episode-generation-floating-card')).toBeInTheDocument();
    });

    it('should display podcast name', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText('Test Podcast')).toBeInTheDocument();
    });

    it('should display episode number', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText(/Episode #5/)).toBeInTheDocument();
    });

    it('should display current status label', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText(/Writing Script/i)).toBeInTheDocument();
    });

    it('should display progress percentage', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText(/50%/)).toBeInTheDocument();
    });
  });

  // ==========================================================================
  // Status States Tests
  // ==========================================================================

  describe('status states', () => {
    it('should show generating state with spinner for in-progress statuses', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByTestId('generation-spinner')).toBeInTheDocument();
    });

    it('should show completed state when status is completed', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusCompleted;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText(/Episode Ready/i)).toBeInTheDocument();
      expect(screen.getByTestId('completed-icon')).toBeInTheDocument();
    });

    it('should show failed state when status is failed', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusFailed;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByText(/Generation Failed/i)).toBeInTheDocument();
      expect(screen.getByTestId('failed-icon')).toBeInTheDocument();
    });

    it('should show View Episode button in completed state', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusCompleted;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByRole('button', { name: /View Episode/i })).toBeInTheDocument();
    });

    it('should show Retry button in failed state', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusFailed;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByRole('button', { name: /Retry/i })).toBeInTheDocument();
    });
  });

  // ==========================================================================
  // Interaction Tests
  // ==========================================================================

  describe('interactions', () => {
    it('should call stopTracking when dismiss button clicked', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      const dismissButton = screen.getByTestId('dismiss-button');
      fireEvent.click(dismissButton);

      expect(mockStopTracking).toHaveBeenCalled();
    });

    it('should toggle minimized state when minimize button clicked', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      // Initially expanded
      expect(screen.getByTestId('card-content')).toBeInTheDocument();

      // Click minimize
      const minimizeButton = screen.getByTestId('minimize-button');
      fireEvent.click(minimizeButton);

      // Should be collapsed
      expect(screen.queryByTestId('card-content')).not.toBeInTheDocument();

      // Click again to expand
      fireEvent.click(minimizeButton);

      // Should be expanded
      expect(screen.getByTestId('card-content')).toBeInTheDocument();
    });

    it('should navigate to episode detail when "View Episode" clicked', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusCompleted;

      render(<EpisodeGenerationFloatingCard />);

      const viewButton = screen.getByRole('button', { name: /View Episode/i });
      fireEvent.click(viewButton);

      expect(mockPush).toHaveBeenCalledWith('/podcasts/456/episodes/123');
    });

    it('should dismiss on Escape key press', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      // Simulate Escape key
      fireEvent.keyDown(document, { key: 'Escape' });

      expect(mockStopTracking).toHaveBeenCalled();
    });

    it('should call retry when Retry button clicked', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusFailed;

      render(<EpisodeGenerationFloatingCard />);

      const retryButton = screen.getByRole('button', { name: /Retry/i });
      fireEvent.click(retryButton);

      expect(mockRetryEpisode).toHaveBeenCalledWith(123);
    });
  });

  // ==========================================================================
  // Auto-dismiss Tests
  // ==========================================================================

  describe('auto-dismiss', () => {
    it('should auto-dismiss 10 seconds after completion', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusCompleted;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByTestId('episode-generation-floating-card')).toBeInTheDocument();

      // Fast-forward 10 seconds
      act(() => {
        vi.advanceTimersByTime(10000);
      });

      expect(mockStopTracking).toHaveBeenCalled();
    });

    it('should not auto-dismiss on failed state', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusFailed;

      render(<EpisodeGenerationFloatingCard />);

      // Fast-forward 10 seconds
      act(() => {
        vi.advanceTimersByTime(10000);
      });

      // stopTracking should NOT have been called automatically
      expect(mockStopTracking).not.toHaveBeenCalled();
    });

    it('should cancel auto-dismiss timer on manual dismiss', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusCompleted;

      render(<EpisodeGenerationFloatingCard />);

      // Fast-forward 5 seconds (before auto-dismiss)
      act(() => {
        vi.advanceTimersByTime(5000);
      });

      // Manual dismiss
      const dismissButton = screen.getByTestId('dismiss-button');
      fireEvent.click(dismissButton);

      // stopTracking should have been called once (manual dismiss)
      expect(mockStopTracking).toHaveBeenCalledTimes(1);

      // Fast-forward remaining time - should not call stopTracking again
      act(() => {
        vi.advanceTimersByTime(5000);
      });

      // Still only 1 call
      expect(mockStopTracking).toHaveBeenCalledTimes(1);
    });
  });

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  describe('accessibility', () => {
    it('should have role="status" for screen readers', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByRole('status')).toBeInTheDocument();
    });

    it('should have aria-live="polite"', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      const card = screen.getByTestId('episode-generation-floating-card');
      expect(card).toHaveAttribute('aria-live', 'polite');
    });

    it('should have accessible button labels', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = mockStatusGenerating;

      render(<EpisodeGenerationFloatingCard />);

      expect(screen.getByLabelText(/Dismiss/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/Minimize/i)).toBeInTheDocument();
    });
  });

  // ==========================================================================
  // Progress Percentage Mapping Tests
  // ==========================================================================

  describe('progress percentage mapping', () => {
    // Note: completed and failed statuses don't show percentage - they have different UI states
    const statusPercentageMap = [
      { status: 'pending', expected: 0 },
      { status: 'generating_content', expected: 15 },
      { status: 'generating_topics', expected: 30 },
      { status: 'writing_script', expected: 50 },
      { status: 'generating_audio', expected: 70 },
      { status: 'processing_audio', expected: 85 },
      { status: 'concatenating_audio', expected: 95 },
    ];

    statusPercentageMap.forEach(({ status, expected }) => {
      it(`should show ${expected}% for ${status} status`, () => {
        currentActiveGeneration = mockActiveGeneration;
        mockStatusData.current = {
          episodeId: 123,
          status: status as any,
          totalSegments: 10,
          completedSegments: 5,
          progressPercent: expected,
        };

        render(<EpisodeGenerationFloatingCard />);

        expect(screen.getByText(new RegExp(`${expected}%`))).toBeInTheDocument();
      });
    });

    it('should show 100% progress visually in completed state (via success indicator)', () => {
      currentActiveGeneration = mockActiveGeneration;
      mockStatusData.current = {
        episodeId: 123,
        status: 'completed' as any,
        totalSegments: 10,
        completedSegments: 10,
        progressPercent: 100,
      };

      render(<EpisodeGenerationFloatingCard />);

      // Completed state shows success indicator instead of percentage
      expect(screen.getByTestId('completed-icon')).toBeInTheDocument();
      expect(screen.getByText(/Episode Ready/i)).toBeInTheDocument();
    });
  });
});
