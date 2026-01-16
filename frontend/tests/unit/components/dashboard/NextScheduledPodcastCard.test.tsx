/**
 * NextScheduledPodcastCard Component Tests
 *
 * Tests for the NextScheduledPodcastCard component, focusing on:
 * - F107: Generate Now button triggering episode generation with progress tracking
 * - Proper integration with useGenerateEpisode and startTracking
 *
 * Coverage target: 80%+
 */
import { describe, it, expect, vi, beforeEach, Mock } from 'vitest';
import { screen, fireEvent, waitFor } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { NextScheduledPodcastCard } from '@/components/dashboard/NextScheduledPodcastCard';
import { useAllUserSchedules } from '@/lib/hooks/useSchedules';
import { useGenerateEpisode } from '@/lib/hooks/useEpisodes';
import { useEpisodeGeneration } from '@/lib/contexts/EpisodeGenerationContext';

// Mock the hooks
vi.mock('@/lib/hooks/useSchedules');
vi.mock('@/lib/hooks/useEpisodes');
vi.mock('@/lib/contexts/EpisodeGenerationContext');

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    back: vi.fn(),
    forward: vi.fn(),
    refresh: vi.fn(),
    prefetch: vi.fn(),
  }),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

// Mock sonner toast
const mockToastError = vi.fn();
vi.mock('sonner', () => ({
  toast: {
    error: (msg: string) => mockToastError(msg),
  },
}));

// Mock NoScheduledEpisodeEmptyState to avoid SessionProvider requirement
vi.mock('@/components/dashboard/NoScheduledEpisodeEmptyState', () => ({
  NoScheduledEpisodeEmptyState: () => <div data-testid="no-scheduled-episode-empty-state">No schedules</div>,
}));

// Sample schedule data
const mockSchedule = {
  scheduleId: 16,
  podcastId: 13,
  podcastTitle: 'Test Podcast',
  podcastCoverUrl: '/covers/test.jpg',
  description: 'Daily episode generation',
  cronExpression: '0 8 * * *',
  isActive: true,
  nextRun: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // Tomorrow
  pauseReason: null,
};

// Mock mutation function
const mockMutate = vi.fn();
const mockStartTracking = vi.fn();
const mockQueryClient = {
  invalidateQueries: vi.fn(),
};

// Mock useQueryClient
vi.mock('@tanstack/react-query', async () => {
  const actual = await vi.importActual('@tanstack/react-query');
  return {
    ...actual,
    useQueryClient: () => mockQueryClient,
  };
});

describe('NextScheduledPodcastCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    // Default mock for useEpisodeGeneration
    vi.mocked(useEpisodeGeneration).mockReturnValue({
      activeGeneration: null,
      startTracking: mockStartTracking,
      stopTracking: vi.fn(),
      isTracking: false,
    });

    // Default mock for useGenerateEpisode
    vi.mocked(useGenerateEpisode).mockReturnValue({
      mutate: mockMutate,
      isPending: false,
      isError: false,
      error: null,
      data: undefined,
      variables: undefined,
      isSuccess: false,
      isIdle: true,
      status: 'idle',
      mutateAsync: vi.fn(),
      reset: vi.fn(),
      context: undefined,
      failureCount: 0,
      failureReason: null,
      submittedAt: 0,
    } as unknown as ReturnType<typeof useGenerateEpisode>);
  });

  describe('rendering', () => {
    it('should render loading state when schedules are loading', () => {
      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      expect(screen.getByTestId('next-scheduled-podcast-card-loading')).toBeInTheDocument();
    });

    it('should render error state when there is an error', () => {
      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: new Error('Failed to load'),
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      expect(screen.getByTestId('next-scheduled-podcast-card-error')).toBeInTheDocument();
    });

    it('should render empty state when no active schedules', () => {
      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: [],
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      // Should show the empty state component
      expect(screen.queryByTestId('next-scheduled-podcast-card')).not.toBeInTheDocument();
      expect(screen.getByTestId('no-scheduled-episode-empty-state')).toBeInTheDocument();
    });

    it('should render podcast info when schedule exists', () => {
      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: [mockSchedule],
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      expect(screen.getByTestId('next-scheduled-podcast-card')).toBeInTheDocument();
      expect(screen.getByText('Test Podcast')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /generate now/i })).toBeInTheDocument();
    });
  });

  describe('Generate Now button - F107', () => {
    beforeEach(() => {
      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: [mockSchedule],
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);
    });

    it('should call generateEpisode.mutate with podcast ID when clicked', () => {
      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockMutate).toHaveBeenCalledWith(
        { podcastId: 13 },
        expect.objectContaining({
          onSuccess: expect.any(Function),
          onError: expect.any(Function),
        })
      );
    });

    it('should call startTracking on successful generation', async () => {
      // Capture the onSuccess callback
      mockMutate.mockImplementation((params, options) => {
        // Simulate successful response
        options.onSuccess({
          episodeId: 100,
          episodeNumber: 5,
          podcastId: 13,
          status: 'processing',
        });
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockStartTracking).toHaveBeenCalledWith(
        100, // episodeId
        13,  // podcastId
        'Test Podcast', // podcastTitle
        5    // episodeNumber
      );
    });

    it('should NOT call startTracking if episodeId is missing', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onSuccess({
          episodeId: null,
          episodeNumber: 5,
        });
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockStartTracking).not.toHaveBeenCalled();
    });

    it('should invalidate queries on successful generation', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onSuccess({
          episodeId: 100,
          episodeNumber: 5,
        });
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith({
        queryKey: ['all-user-schedules'],
      });
      expect(mockQueryClient.invalidateQueries).toHaveBeenCalledWith({
        queryKey: ['schedule-history', 16],
      });
    });

    it('should show error toast for rate limit (429)', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onError(new Error('429 Too Many Requests'));
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockToastError).toHaveBeenCalledWith(
        'Episode generation already in progress. Please wait.'
      );
    });

    it('should show error toast for EPISODE_GENERATION_IN_PROGRESS', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onError(new Error('EPISODE_GENERATION_IN_PROGRESS'));
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockToastError).toHaveBeenCalledWith(
        'Episode generation already in progress. Please wait.'
      );
    });

    it('should show error toast for PODCAST_READONLY', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onError(new Error('PODCAST_READONLY'));
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockToastError).toHaveBeenCalledWith(
        'This podcast is read-only. Upgrade to Pro to generate episodes.'
      );
    });

    it('should show generic error toast for other errors', () => {
      mockMutate.mockImplementation((params, options) => {
        options.onError(new Error('Network error'));
      });

      renderWithProviders(<NextScheduledPodcastCard />);

      const generateButton = screen.getByRole('button', { name: /generate now/i });
      fireEvent.click(generateButton);

      expect(mockToastError).toHaveBeenCalledWith(
        'Failed to generate episode: Network error'
      );
    });

    it('should show loading state when generation is pending', () => {
      vi.mocked(useGenerateEpisode).mockReturnValue({
        mutate: mockMutate,
        isPending: true,
        isError: false,
        error: null,
        data: undefined,
        variables: undefined,
        isSuccess: false,
        isIdle: false,
        status: 'pending',
        mutateAsync: vi.fn(),
        reset: vi.fn(),
        context: undefined,
        failureCount: 0,
        failureReason: null,
        submittedAt: Date.now(),
      } as unknown as ReturnType<typeof useGenerateEpisode>);

      renderWithProviders(<NextScheduledPodcastCard />);

      const button = screen.getByRole('button', { name: /generating/i });
      expect(button).toBeDisabled();
    });
  });

  describe('schedule selection', () => {
    it('should display the schedule with the soonest next run time', () => {
      const schedules = [
        {
          ...mockSchedule,
          scheduleId: 1,
          podcastTitle: 'Later Podcast',
          nextRun: new Date(Date.now() + 48 * 60 * 60 * 1000).toISOString(), // 2 days
        },
        {
          ...mockSchedule,
          scheduleId: 2,
          podcastTitle: 'Sooner Podcast',
          nextRun: new Date(Date.now() + 12 * 60 * 60 * 1000).toISOString(), // 12 hours
        },
      ];

      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: schedules,
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      // Should show the sooner podcast
      expect(screen.getByText('Sooner Podcast')).toBeInTheDocument();
      expect(screen.queryByText('Later Podcast')).not.toBeInTheDocument();
    });

    it('should skip inactive schedules', () => {
      const schedules = [
        {
          ...mockSchedule,
          scheduleId: 1,
          podcastTitle: 'Inactive Podcast',
          isActive: false,
          nextRun: new Date(Date.now() + 1 * 60 * 60 * 1000).toISOString(), // 1 hour
        },
        {
          ...mockSchedule,
          scheduleId: 2,
          podcastTitle: 'Active Podcast',
          isActive: true,
          nextRun: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // 24 hours
        },
      ];

      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: schedules,
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      // Should show the active podcast, not the inactive one
      expect(screen.getByText('Active Podcast')).toBeInTheDocument();
      expect(screen.queryByText('Inactive Podcast')).not.toBeInTheDocument();
    });

    it('should skip paused schedules', () => {
      const schedules = [
        {
          ...mockSchedule,
          scheduleId: 1,
          podcastTitle: 'Paused Podcast',
          isActive: true,
          pauseReason: 'user_paused',
          nextRun: new Date(Date.now() + 1 * 60 * 60 * 1000).toISOString(), // 1 hour
        },
        {
          ...mockSchedule,
          scheduleId: 2,
          podcastTitle: 'Active Podcast',
          isActive: true,
          pauseReason: null,
          nextRun: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // 24 hours
        },
      ];

      vi.mocked(useAllUserSchedules).mockReturnValue({
        data: schedules,
        isLoading: false,
        error: null,
      } as ReturnType<typeof useAllUserSchedules>);

      renderWithProviders(<NextScheduledPodcastCard />);

      // Should show the active non-paused podcast
      expect(screen.getByText('Active Podcast')).toBeInTheDocument();
      expect(screen.queryByText('Paused Podcast')).not.toBeInTheDocument();
    });
  });
});
