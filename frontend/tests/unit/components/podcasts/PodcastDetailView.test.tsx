/**
 * PodcastDetailView Component Tests
 *
 * Tests for the main podcast detail view component.
 * Includes tests for:
 * - Conditional rendering: edit form OR episodes list (not both)
 * - Edit mode toggle functionality
 * - Episode click navigation
 * - Save handling
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the child components
vi.mock('@/components/podcasts/PodcastHeader', () => ({
  PodcastHeader: ({ podcast, isEditMode, onToggleEdit }: any) => (
    <div data-testid="podcast-header">
      <span data-testid="header-title">{podcast.title}</span>
      <span data-testid="header-edit-mode">{isEditMode ? 'edit' : 'view'}</span>
      <button data-testid="toggle-edit" onClick={onToggleEdit}>Toggle Edit</button>
    </div>
  ),
}));

vi.mock('@/components/podcasts/EpisodesList', () => ({
  EpisodesList: ({ podcastId, episodes, isLoading, onEpisodeClick }: any) => (
    <div data-testid="episodes-list">
      <span data-testid="episodes-count">{episodes.length} episodes</span>
      <span data-testid="episodes-loading">{isLoading ? 'loading' : 'loaded'}</span>
      {episodes.map((ep: any) => (
        <button
          key={ep.id}
          data-testid={`episode-${ep.id}`}
          onClick={() => onEpisodeClick(ep.id)}
        >
          {ep.title}
        </button>
      ))}
    </div>
  ),
}));

vi.mock('@/components/podcasts/PodcastEditForm', () => ({
  PodcastEditForm: ({ podcast, onSave, onCancel }: any) => (
    <div data-testid="podcast-edit-form">
      <span data-testid="form-podcast-title">{podcast.title}</span>
      <button data-testid="save-button" onClick={() => onSave({
        title: 'Updated Title',
        description: 'Updated Description',
        schedule: {
          frequency: 'weekly',
          dayOfWeek: 1,
          timeOfDay: '09:00',
        },
        content_area_ids: [1, 2],
      })}>
        Save
      </button>
      <button data-testid="cancel-button" onClick={onCancel}>
        Cancel
      </button>
    </div>
  ),
}));

// Mock the useUpdatePodcast hook
vi.mock('@/lib/hooks/usePodcasts', () => ({
  useUpdatePodcast: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({}),
    isPending: false,
  })),
}));

// Mock useRouter
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

import { PodcastDetailView } from '@/components/podcasts/PodcastDetailView';
import { useUpdatePodcast } from '@/lib/hooks/usePodcasts';
import type { Podcast } from '@/lib/types/wizard';
import type { EpisodeListItem } from '@/lib/types/episode';

const mockedUseUpdatePodcast = vi.mocked(useUpdatePodcast);

// Helper to wrap component with QueryClient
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

describe('PodcastDetailView', () => {
  const mockPodcast: Podcast = {
    podcastId: 1,
    userId: 1,
    title: 'Test Podcast',
    description: 'Test Description',
    language: 'en',
    status: 'active',
    targetDurationMinutes: 30,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: 'weekly',
    publicationSchedule: {
      dayOfWeek: 1,
      timeOfDay: '09:00',
    },
    hostCasterId: 1,
    guestCasterIds: [],
    contentAreaIds: [1],
    isPublic: false,
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
  };

  const mockEpisodes: EpisodeListItem[] = [
    {
      id: 1,
      title: 'Episode 1',
      podcastId: 1,
      status: 'completed',
      createdDate: '2025-01-01T00:00:00Z',
    } as EpisodeListItem,
    {
      id: 2,
      title: 'Episode 2',
      podcastId: 1,
      status: 'completed',
      createdDate: '2025-01-02T00:00:00Z',
    } as EpisodeListItem,
  ];

  const mockMutateAsync = vi.fn().mockResolvedValue({});

  beforeEach(() => {
    vi.clearAllMocks();
    mockedUseUpdatePodcast.mockReturnValue({
      mutateAsync: mockMutateAsync,
      isPending: false,
    } as any);
  });

  describe('Conditional Rendering', () => {
    it('should show episodes list and NOT edit form by default (view mode)', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Should show episodes list
      expect(screen.getByTestId('episodes-list')).toBeInTheDocument();
      // Should NOT show edit form
      expect(screen.queryByTestId('podcast-edit-form')).not.toBeInTheDocument();
    });

    it('should show edit form and NOT episodes list when in edit mode', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Toggle to edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));

      // Should show edit form
      expect(screen.getByTestId('podcast-edit-form')).toBeInTheDocument();
      // Should NOT show episodes list
      expect(screen.queryByTestId('episodes-list')).not.toBeInTheDocument();
    });

    it('should toggle between edit form and episodes list (no double rendering)', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Initially in view mode
      expect(screen.getByTestId('episodes-list')).toBeInTheDocument();
      expect(screen.queryByTestId('podcast-edit-form')).not.toBeInTheDocument();

      // Toggle to edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));
      expect(screen.queryByTestId('episodes-list')).not.toBeInTheDocument();
      expect(screen.getByTestId('podcast-edit-form')).toBeInTheDocument();

      // Toggle back to view mode
      fireEvent.click(screen.getByTestId('toggle-edit'));
      expect(screen.getByTestId('episodes-list')).toBeInTheDocument();
      expect(screen.queryByTestId('podcast-edit-form')).not.toBeInTheDocument();
    });
  });

  describe('Header Integration', () => {
    it('should render header with podcast data', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('podcast-header')).toBeInTheDocument();
      expect(screen.getByTestId('header-title')).toHaveTextContent('Test Podcast');
    });

    it('should pass correct edit mode state to header', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Initially in view mode
      expect(screen.getByTestId('header-edit-mode')).toHaveTextContent('view');

      // Toggle to edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));
      expect(screen.getByTestId('header-edit-mode')).toHaveTextContent('edit');
    });
  });

  describe('Episodes List Integration', () => {
    it('should pass episodes to episodes list', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('episodes-count')).toHaveTextContent('2 episodes');
    });

    it('should pass loading state to episodes list', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={true}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('episodes-loading')).toHaveTextContent('loading');
    });

    it('should navigate to episode detail on episode click', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      fireEvent.click(screen.getByTestId('episode-1'));

      expect(mockPush).toHaveBeenCalledWith('/podcasts/1/episodes/1?from=podcast');
    });
  });

  describe('Edit Form Integration', () => {
    it('should pass podcast to edit form', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Enter edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));

      expect(screen.getByTestId('form-podcast-title')).toHaveTextContent('Test Podcast');
    });

    it('should call updatePodcast on save', async () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Enter edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));

      // Click save
      fireEvent.click(screen.getByTestId('save-button'));

      expect(mockMutateAsync).toHaveBeenCalled();
    });

    it('should exit edit mode on cancel', () => {
      render(
        <PodcastDetailView
          podcast={mockPodcast}
          episodes={mockEpisodes}
          isLoadingEpisodes={false}
          podcastId={1}
        />,
        { wrapper: createWrapper() }
      );

      // Enter edit mode
      fireEvent.click(screen.getByTestId('toggle-edit'));
      expect(screen.getByTestId('podcast-edit-form')).toBeInTheDocument();

      // Click cancel
      fireEvent.click(screen.getByTestId('cancel-button'));

      // Should be back in view mode
      expect(screen.queryByTestId('podcast-edit-form')).not.toBeInTheDocument();
      expect(screen.getByTestId('episodes-list')).toBeInTheDocument();
    });
  });
});
