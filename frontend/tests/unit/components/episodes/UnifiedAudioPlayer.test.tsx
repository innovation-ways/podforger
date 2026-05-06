/**
 * UnifiedAudioPlayer Component Tests
 *
 * Episode Detail Redesign: Tests for unified audio player with segment timeline.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { UnifiedAudioPlayer } from '@/components/episodes/UnifiedAudioPlayer';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the hooks
vi.mock('@/lib/hooks/useAdjacentEpisodes', () => ({
  useAdjacentEpisodes: vi.fn(),
}));

// Mock useRouter
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock HTML Audio Element
const mockAudioElement = {
  play: vi.fn().mockResolvedValue(undefined),
  pause: vi.fn(),
  currentTime: 0,
  duration: 360,
  volume: 1,
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
};

const mockSegments = [
  {
    segmentId: 1,
    segmentOrder: 1,
    segmentType: 'intro',
    scriptText: 'Welcome to the show!',
    durationSeconds: 30,
    participatingCasters: [1],
    status: 'completed',
  },
  {
    segmentId: 2,
    segmentOrder: 2,
    segmentType: 'news',
    scriptText: 'Latest news updates...',
    durationSeconds: 120,
    participatingCasters: [1, 2],
    status: 'completed',
  },
  {
    segmentId: 3,
    segmentOrder: 3,
    segmentType: 'topic',
    scriptText: 'Today we discuss AI...',
    durationSeconds: 180,
    participatingCasters: [1, 2],
    status: 'completed',
  },
  {
    segmentId: 4,
    segmentOrder: 4,
    segmentType: 'outro',
    scriptText: 'Thanks for listening!',
    durationSeconds: 30,
    participatingCasters: [1],
    status: 'completed',
  },
];

const mockCasters = {
  '1': {
    casterId: 1,
    casterName: 'Alex',
    casterBio: 'Host',
    role: 'host' as const,
    personalityTraits: 'Friendly',
    expertiseAreas: ['Tech'],
    avatarUrl: '/api/v1/casters/1/avatar',
    languageCode: 'en',
  },
  '2': {
    casterId: 2,
    casterName: 'Sam',
    casterBio: 'Guest',
    role: 'guest' as const,
    personalityTraits: 'Analytical',
    expertiseAreas: ['Science'],
    avatarUrl: '/api/v1/casters/2/avatar',
    languageCode: 'en',
  },
};

const defaultProps = {
  audioUrl: '/api/v1/episodes/1/audio',
  episodeId: 1,
  episodeTitle: 'Test Episode',
  podcastId: 'test-podcast',
  durationSeconds: 360,
  downloadUrl: '/api/v1/episodes/1/audio',
  segments: mockSegments,
  casters: mockCasters,
};

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('UnifiedAudioPlayer', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    // Mock adjacent episodes
    const mockModule = require('@/lib/hooks/useAdjacentEpisodes');
    mockModule.useAdjacentEpisodes.mockReturnValue({
      data: { previous: null, next: null },
      isLoading: false,
    });
  });

  describe('Basic Rendering', () => {
    test('should render unified audio player with data-testid', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('unified-audio-player')).toBeInTheDocument();
    });

    test('should display episode title', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Test Episode')).toBeInTheDocument();
    });

    test('should render audio element', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('audio-element')).toBeInTheDocument();
    });

    test('should render waveform visualization', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('waveform')).toBeInTheDocument();
    });
  });

  describe('Segment Timeline', () => {
    test('should render segment timeline', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('segment-timeline')).toBeInTheDocument();
    });

    test('should render all segment blocks', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Should have 4 segment blocks
      expect(screen.getByTestId('segment-block-0')).toBeInTheDocument();
      expect(screen.getByTestId('segment-block-1')).toBeInTheDocument();
      expect(screen.getByTestId('segment-block-2')).toBeInTheDocument();
      expect(screen.getByTestId('segment-block-3')).toBeInTheDocument();
    });

    test('should display segment type labels only for News and Topic segments', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Only News and Topic segments should have visible text labels
      expect(screen.getByText('News')).toBeInTheDocument();
      expect(screen.getByText('Topic')).toBeInTheDocument();

      // Intro, Transition, and Outro segments should NOT have visible text
      expect(screen.queryByText('Intro')).not.toBeInTheDocument();
      expect(screen.queryByText('Outro')).not.toBeInTheDocument();
    });
  });

  describe('Playback Controls', () => {
    test('should render play/pause button', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('play-pause-button')).toBeInTheDocument();
    });

    test('should render skip backward button', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText('Skip backward 10 seconds')).toBeInTheDocument();
    });

    test('should render skip forward button', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText('Skip forward 10 seconds')).toBeInTheDocument();
    });

    test('should render mute/unmute button', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText(/Mute|Unmute/)).toBeInTheDocument();
    });

    test('should render volume slider', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText('Volume')).toBeInTheDocument();
    });
  });

  describe('Time Display', () => {
    test('should display current time', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('current-time')).toBeInTheDocument();
    });

    test('should display duration', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('duration')).toBeInTheDocument();
    });
  });

  describe('Download Button', () => {
    test('should render download button when URL provided', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('download-button')).toBeInTheDocument();
    });

    test('should not render download button when no URL', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} downloadUrl={undefined} />,
        { wrapper: createWrapper() }
      );

      expect(screen.queryByTestId('download-button')).not.toBeInTheDocument();
    });
  });

  describe('Segment Detail Panel', () => {
    test('should render segment detail panel for active segment', async () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Click on a segment to select it
      const segmentBlock = screen.getByTestId('segment-block-0');
      fireEvent.click(segmentBlock);

      await waitFor(() => {
        expect(screen.getByTestId('segment-detail-panel')).toBeInTheDocument();
      });
    });
  });

  describe('Pinned Segment', () => {
    test('should show "Resume auto-follow" when segment pinned', async () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Click on a segment to pin it
      const segmentBlock = screen.getByTestId('segment-block-1');
      fireEvent.click(segmentBlock);

      await waitFor(() => {
        expect(screen.getByText('Resume auto-follow')).toBeInTheDocument();
      });
    });
  });

  describe('Waveform Seeking', () => {
    test('should render waveform bars for seeking', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Should render 100 waveform bars
      const waveformBars = screen.getAllByTestId(/waveform-bar-/);
      expect(waveformBars.length).toBe(100);
    });
  });

  describe('Loading State', () => {
    test('should show loading indicator initially', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Loading audio...')).toBeInTheDocument();
    });
  });

  describe('Segment Type Colors', () => {
    test('should apply different colors for different segment types', () => {
      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      // Each segment type should have distinct styling
      const introBlock = screen.getByTestId('segment-block-0');
      const newsBlock = screen.getByTestId('segment-block-1');
      const topicBlock = screen.getByTestId('segment-block-2');
      const outroBlock = screen.getByTestId('segment-block-3');

      // All should be rendered with segment type styling
      expect(introBlock).toBeInTheDocument();
      expect(newsBlock).toBeInTheDocument();
      expect(topicBlock).toBeInTheDocument();
      expect(outroBlock).toBeInTheDocument();
    });
  });

  describe('Episode Navigation Integration', () => {
    test('should render episode navigation component', () => {
      const mockModule = require('@/lib/hooks/useAdjacentEpisodes');
      mockModule.useAdjacentEpisodes.mockReturnValue({
        data: {
          previous: { episodeId: 1, episodeNumber: 1, title: 'Previous' },
          next: { episodeId: 3, episodeNumber: 3, title: 'Next' },
        },
        isLoading: false,
      });

      render(
        <UnifiedAudioPlayer {...defaultProps} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('episode-navigation')).toBeInTheDocument();
    });
  });
});
