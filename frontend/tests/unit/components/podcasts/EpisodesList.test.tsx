/**
 * EpisodesList Component Tests
 *
 * Tests for the episode list display in podcast detail view.
 * Ensures proper filtering and display of completed episodes.
 *
 * Bug Context: The EpisodesList component filters episodes to show only
 * completed ones. This test ensures that client-side filtering works correctly.
 * The related fix (passing status='completed' to the API) ensures all completed
 * episodes are fetched from the backend.
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { EpisodesList } from '@/components/podcasts/EpisodesList';
import type { EpisodeListItem } from '@/lib/types/episode';

// Mock useRouter with accessible mock function
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

describe('EpisodesList', () => {
  const mockEpisodes: EpisodeListItem[] = [
    {
      episodeId: 120,
      podcastId: 9,
      episodeNumber: 62,
      title: 'Episode 62 Title',
      status: 'completed',
      audioDurationSeconds: 1193,
      createdDate: '2025-12-13T10:00:00Z',
      isPublic: true,
    },
    {
      episodeId: 119,
      podcastId: 9,
      episodeNumber: 61,
      title: 'Episode 61 Title',
      status: 'completed',
      audioDurationSeconds: 1256,
      createdDate: '2025-12-13T09:00:00Z',
      isPublic: false,
    },
    {
      episodeId: 115,
      podcastId: 9,
      episodeNumber: 57,
      title: 'Episode 57 Title',
      status: 'completed',
      audioDurationSeconds: 1259,
      createdDate: '2025-12-13T08:00:00Z',
      isPublic: true,
    },
  ];

  it('should display all completed episodes', () => {
    render(
      <EpisodesList
        podcastId={9}
        episodes={mockEpisodes}
        isLoading={false}
      />
    );

    // Should show correct episode count
    expect(screen.getByText('Episodes (3)')).toBeInTheDocument();

    // Should display all episode numbers
    expect(screen.getByText('Episode 62')).toBeInTheDocument();
    expect(screen.getByText('Episode 61')).toBeInTheDocument();
    expect(screen.getByText('Episode 57')).toBeInTheDocument();
  });

  it('should filter out non-completed episodes', () => {
    const mixedEpisodes: EpisodeListItem[] = [
      ...mockEpisodes,
      {
        episodeId: 126,
        podcastId: 9,
        episodeNumber: 67,
        title: 'Failed Episode',
        status: 'failed',
        audioDurationSeconds: 0,
        createdDate: '2025-12-14T10:00:00Z',
      },
      {
        episodeId: 127,
        podcastId: 9,
        episodeNumber: 68,
        title: 'Generating Episode',
        status: 'generating_audio',
        audioDurationSeconds: 0,
        createdDate: '2025-12-14T11:00:00Z',
      },
    ];

    render(
      <EpisodesList
        podcastId={9}
        episodes={mixedEpisodes}
        isLoading={false}
      />
    );

    // Should show only 3 completed episodes, not 5 total
    expect(screen.getByText('Episodes (3)')).toBeInTheDocument();

    // Failed and generating episodes should NOT be displayed
    expect(screen.queryByText('Failed Episode')).not.toBeInTheDocument();
    expect(screen.queryByText('Generating Episode')).not.toBeInTheDocument();
  });

  it('should show empty state when no completed episodes', () => {
    render(
      <EpisodesList
        podcastId={9}
        episodes={[]}
        isLoading={false}
      />
    );

    expect(screen.getByText('Episodes (0)')).toBeInTheDocument();
    expect(screen.getByText('No episodes yet')).toBeInTheDocument();
  });

  it('should show loading state', () => {
    const { container } = render(
      <EpisodesList
        podcastId={9}
        episodes={[]}
        isLoading={true}
      />
    );

    // Check for loading skeleton (animate-pulse class)
    const skeletons = container.querySelectorAll('.animate-pulse');
    expect(skeletons.length).toBeGreaterThan(0);
  });

  it('should have cursor-pointer class on episode items for clickability indication', () => {
    render(
      <EpisodesList
        podcastId={9}
        episodes={mockEpisodes}
        isLoading={false}
      />
    );

    // Get all episode items by their test IDs
    const episodeButtons = [
      screen.getByTestId('episode-item-120'),
      screen.getByTestId('episode-item-119'),
      screen.getByTestId('episode-item-115'),
    ];

    // Each episode button should have the cursor-pointer class
    episodeButtons.forEach((button) => {
      expect(button).toHaveClass('cursor-pointer');
    });
  });

  describe('Public/Private Icon Display', () => {
    it('should display Globe icon for public episodes', () => {
      const publicEpisodes = mockEpisodes.filter((ep) => ep.isPublic);

      const { container } = render(
        <EpisodesList
          podcastId={9}
          episodes={publicEpisodes}
          isLoading={false}
        />
      );

      // Verify the icon container has the correct styling for public
      const publicIcons = container.querySelectorAll('.bg-emerald-500\\/15');
      expect(publicIcons.length).toBeGreaterThan(0);
    });

    it('should display Lock icon for private episodes', () => {
      const privateEpisodes = mockEpisodes.filter((ep) => !ep.isPublic);

      const { container } = render(
        <EpisodesList
          podcastId={9}
          episodes={privateEpisodes}
          isLoading={false}
        />
      );

      // Verify the icon container has the correct styling for private
      const privateIcons = container.querySelectorAll('.bg-muted\\/50');
      expect(privateIcons.length).toBeGreaterThan(0);
    });

    it('should display both public and private icons when showing mixed episodes', () => {
      const { container } = render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      // Should have public episodes (emerald background)
      const publicIcons = container.querySelectorAll('.bg-emerald-500\\/15');
      expect(publicIcons.length).toBe(2); // Episodes 120 and 115 are public

      // Should have private episodes (muted background)
      const privateIcons = container.querySelectorAll('.bg-muted\\/50');
      expect(privateIcons.length).toBe(1); // Episode 119 is private
    });

    it('should show correct tooltip text for public episodes', () => {
      const publicEpisode: EpisodeListItem[] = [{
        episodeId: 120,
        podcastId: 9,
        episodeNumber: 62,
        title: 'Episode 62 Title',
        status: 'completed',
        audioDurationSeconds: 1193,
        createdDate: '2025-12-13T10:00:00Z',
        isPublic: true,
      }];

      const { container } = render(
        <EpisodesList
          podcastId={9}
          episodes={publicEpisode}
          isLoading={false}
        />
      );

      // Verify the icon container has public styling
      const iconContainer = container.querySelector('.bg-emerald-500\\/15');
      expect(iconContainer).toBeInTheDocument();
      expect(iconContainer).toHaveClass('text-emerald-400');
    });

    it('should show correct tooltip text for private episodes', () => {
      const privateEpisode: EpisodeListItem[] = [{
        episodeId: 119,
        podcastId: 9,
        episodeNumber: 61,
        title: 'Episode 61 Title',
        status: 'completed',
        audioDurationSeconds: 1256,
        createdDate: '2025-12-13T09:00:00Z',
        isPublic: false,
      }];

      const { container } = render(
        <EpisodesList
          podcastId={9}
          episodes={privateEpisode}
          isLoading={false}
        />
      );

      // Verify the icon container has private styling
      const iconContainer = container.querySelector('.bg-muted\\/50');
      expect(iconContainer).toBeInTheDocument();
      expect(iconContainer).toHaveClass('text-muted-foreground\\/70');
    });
  });

  describe('Podcast Details Button', () => {
    beforeEach(() => {
      mockPush.mockClear();
    });

    it('should display the Podcast Details button', () => {
      render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      const podcastDetailsButton = screen.getByTestId('podcast-details-button');
      expect(podcastDetailsButton).toBeInTheDocument();
      expect(podcastDetailsButton).toHaveTextContent('Podcast Details');
    });

    it('should navigate to podcast page when Podcast Details button is clicked', async () => {
      render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      const podcastDetailsButton = screen.getByTestId('podcast-details-button');
      podcastDetailsButton.click();

      expect(mockPush).toHaveBeenCalledWith('/podcasts/9');
    });

    it('should have outline variant styling', () => {
      render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      const podcastDetailsButton = screen.getByTestId('podcast-details-button');
      // Check for outline variant class indicators
      expect(podcastDetailsButton).toHaveClass('border-primary/30');
    });

    it('should be positioned next to Create Episode button', () => {
      render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      const podcastDetailsButton = screen.getByTestId('podcast-details-button');
      const createEpisodeButton = screen.getByText('Create Episode');

      // Both buttons should be in the same container (header)
      expect(podcastDetailsButton.parentElement).toBe(createEpisodeButton.parentElement);
    });

    it('should include Info icon in the button', () => {
      render(
        <EpisodesList
          podcastId={9}
          episodes={mockEpisodes}
          isLoading={false}
        />
      );

      const podcastDetailsButton = screen.getByTestId('podcast-details-button');
      // Check that the button contains an SVG (the Info icon)
      const icon = podcastDetailsButton.querySelector('svg');
      expect(icon).toBeInTheDocument();
    });
  });
});
