/**
 * PodcastDetailView Component Tests
 *
 * Tests for the main podcast detail view component.
 * Includes tests for:
 * - Conditional rendering: edit form OR episodes list (not both)
 * - Edit mode toggle functionality
 * - Episode click navigation
 * - Save handling
 * - Archive functionality with confirmation dialog
 * - Delete functionality with confirmation dialog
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
  PodcastEditForm: ({ podcast, onSave, onCancel, onArchive, onDelete, isArchiving, isDeleting }: any) => (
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
      <button
        data-testid="archive-button"
        onClick={onArchive}
        disabled={!onArchive || isArchiving}
      >
        {isArchiving ? 'Archiving...' : 'Archive'}
      </button>
      <button
        data-testid="delete-button"
        onClick={onDelete}
        disabled={!onDelete || isDeleting}
      >
        {isDeleting ? 'Deleting...' : 'Delete'}
      </button>
    </div>
  ),
}));

vi.mock('@/components/podcasts/ConfirmationDialog', () => ({
  ConfirmationDialog: ({ open, title, onConfirm, onCancel, isLoading }: any) =>
    open ? (
      <div data-testid="confirmation-dialog">
        <span data-testid="dialog-title">{title}</span>
        <button data-testid="dialog-confirm" onClick={onConfirm} disabled={isLoading}>
          {isLoading ? 'Processing...' : 'Confirm'}
        </button>
        <button data-testid="dialog-cancel" onClick={onCancel}>Cancel</button>
      </div>
    ) : null,
}));

// Mock the usePodcasts hooks
vi.mock('@/lib/hooks/usePodcasts', () => ({
  useUpdatePodcast: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({}),
    isPending: false,
  })),
  useTogglePodcastStatus: vi.fn(() => ({
    mutate: vi.fn(),
    isPending: false,
  })),
  useDeletePodcast: vi.fn(() => ({
    mutate: vi.fn(),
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
import { useUpdatePodcast, useTogglePodcastStatus, useDeletePodcast } from '@/lib/hooks/usePodcasts';
import type { Podcast } from '@/lib/types/wizard';
import type { EpisodeListItem } from '@/lib/types/episode';

const mockedUseUpdatePodcast = vi.mocked(useUpdatePodcast);
const mockedUseTogglePodcastStatus = vi.mocked(useTogglePodcastStatus);
const mockedUseDeletePodcast = vi.mocked(useDeletePodcast);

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
  const mockToggleStatusMutate = vi.fn();
  const mockDeleteMutate = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    mockedUseUpdatePodcast.mockReturnValue({
      mutateAsync: mockMutateAsync,
      isPending: false,
    } as any);
    mockedUseTogglePodcastStatus.mockReturnValue({
      mutate: mockToggleStatusMutate,
      isPending: false,
    } as any);
    mockedUseDeletePodcast.mockReturnValue({
      mutate: mockDeleteMutate,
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

  describe('Archive Functionality', () => {
    it('should show confirmation dialog when archive button is clicked', () => {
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

      // Click archive button
      fireEvent.click(screen.getByTestId('archive-button'));

      // Confirmation dialog should appear
      expect(screen.getByTestId('confirmation-dialog')).toBeInTheDocument();
      expect(screen.getByTestId('dialog-title')).toHaveTextContent('Archive Podcast');
    });

    it('should call toggleStatus.mutate with archived status when confirmed', () => {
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

      // Click archive button
      fireEvent.click(screen.getByTestId('archive-button'));

      // Confirm the archive
      fireEvent.click(screen.getByTestId('dialog-confirm'));

      expect(mockToggleStatusMutate).toHaveBeenCalledWith(
        { status: 'archived' },
        expect.any(Object)
      );
    });

    it('should close dialog when cancel is clicked', () => {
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

      // Click archive button
      fireEvent.click(screen.getByTestId('archive-button'));
      expect(screen.getByTestId('confirmation-dialog')).toBeInTheDocument();

      // Cancel the dialog
      fireEvent.click(screen.getByTestId('dialog-cancel'));

      // Dialog should be closed
      expect(screen.queryByTestId('confirmation-dialog')).not.toBeInTheDocument();
    });

    it('should pass isArchiving state to edit form', () => {
      mockedUseTogglePodcastStatus.mockReturnValue({
        mutate: mockToggleStatusMutate,
        isPending: true,
      } as any);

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

      // Archive button should show loading state
      expect(screen.getByTestId('archive-button')).toHaveTextContent('Archiving...');
    });
  });

  describe('Delete Functionality', () => {
    it('should show confirmation dialog when delete button is clicked', () => {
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

      // Click delete button
      fireEvent.click(screen.getByTestId('delete-button'));

      // Confirmation dialog should appear
      expect(screen.getByTestId('confirmation-dialog')).toBeInTheDocument();
      expect(screen.getByTestId('dialog-title')).toHaveTextContent('Delete Podcast');
    });

    it('should call deletePodcast.mutate with podcastId when confirmed', () => {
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

      // Click delete button
      fireEvent.click(screen.getByTestId('delete-button'));

      // Confirm the delete
      fireEvent.click(screen.getByTestId('dialog-confirm'));

      expect(mockDeleteMutate).toHaveBeenCalledWith(1, expect.any(Object));
    });

    it('should close dialog when cancel is clicked', () => {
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

      // Click delete button
      fireEvent.click(screen.getByTestId('delete-button'));
      expect(screen.getByTestId('confirmation-dialog')).toBeInTheDocument();

      // Cancel the dialog
      fireEvent.click(screen.getByTestId('dialog-cancel'));

      // Dialog should be closed
      expect(screen.queryByTestId('confirmation-dialog')).not.toBeInTheDocument();
    });

    it('should pass isDeleting state to edit form', () => {
      mockedUseDeletePodcast.mockReturnValue({
        mutate: mockDeleteMutate,
        isPending: true,
      } as any);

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

      // Delete button should show loading state
      expect(screen.getByTestId('delete-button')).toHaveTextContent('Deleting...');
    });
  });
});
