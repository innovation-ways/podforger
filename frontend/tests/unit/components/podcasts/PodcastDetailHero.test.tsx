/**
 * PodcastDetailHero Component Tests
 *
 * Tests for the Spotify-inspired hero section of podcast detail page.
 * Includes tests for:
 * - Display of podcast information
 * - Public/Private visibility badge
 * - Action buttons
 * - AI Generation Instructions toggle
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { PodcastDetailHero } from '@/components/podcasts/PodcastDetailHero';
import type { Podcast } from '@/lib/types/wizard';

// Mock useRouter
const mockPush = vi.fn();
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

describe('PodcastDetailHero', () => {
  const basePodcast: Podcast = {
    podcastId: 15,
    userId: 1,
    title: 'Test Podcast',
    description: 'A test podcast description for unit testing.',
    language: 'en',
    languageCode: 'EN',
    coverImageUrl: null,
    targetDurationMinutes: 20,
    episodeFrequency: 'manual',
    publicationSchedule: null,
    hostCasterId: 1,
    guestCasterIds: [2, 3],
    contentAreaIds: [1],
    segmentMix: null,
    isActive: true,
    isPublic: false,
    status: 'active',
    lastEpisodeDate: null,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  const mockOnArchive = vi.fn();
  const mockOnActivate = vi.fn();
  const mockOnDelete = vi.fn();
  const mockOnToggleActive = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    it('should render podcast title', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('podcast-title')).toHaveTextContent('Test Podcast');
    });

    it('should render podcast description', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('podcast-description')).toHaveTextContent(
        'A test podcast description for unit testing.'
      );
    });

    it('should render status badge', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('status-badge')).toHaveTextContent('Active');
    });
  });

  describe('Visibility Badge (Public/Private)', () => {
    it('should display Private badge with Lock icon for private podcasts', () => {
      const privatePodcast = { ...basePodcast, isPublic: false };

      render(
        <PodcastDetailHero
          podcast={privatePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      const visibilityBadge = screen.getByTestId('visibility-badge');
      expect(visibilityBadge).toBeInTheDocument();
      expect(visibilityBadge).toHaveTextContent('Private');
      // Check for muted styling (private)
      expect(visibilityBadge).toHaveClass('bg-muted/50');
    });

    it('should display Public badge with Globe icon for public podcasts', () => {
      const publicPodcast = { ...basePodcast, isPublic: true };

      render(
        <PodcastDetailHero
          podcast={publicPodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      const visibilityBadge = screen.getByTestId('visibility-badge');
      expect(visibilityBadge).toBeInTheDocument();
      expect(visibilityBadge).toHaveTextContent('Public');
      // Check for emerald styling (public)
      expect(visibilityBadge).toHaveClass('bg-emerald-500/15');
    });

    it('should include Lock icon SVG for private podcasts', () => {
      const privatePodcast = { ...basePodcast, isPublic: false };

      render(
        <PodcastDetailHero
          podcast={privatePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      const visibilityBadge = screen.getByTestId('visibility-badge');
      const icon = visibilityBadge.querySelector('svg');
      expect(icon).toBeInTheDocument();
    });

    it('should include Globe icon SVG for public podcasts', () => {
      const publicPodcast = { ...basePodcast, isPublic: true };

      render(
        <PodcastDetailHero
          podcast={publicPodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      const visibilityBadge = screen.getByTestId('visibility-badge');
      const icon = visibilityBadge.querySelector('svg');
      expect(icon).toBeInTheDocument();
    });

    it('should position visibility badge next to status badge', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      const statusBadge = screen.getByTestId('status-badge');
      const visibilityBadge = screen.getByTestId('visibility-badge');

      // Both badges should be in the same metadata row container
      expect(statusBadge.parentElement).toBe(visibilityBadge.parentElement?.parentElement?.parentElement);
    });
  });

  describe('Action Buttons', () => {
    it('should render Edit Podcast button', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('edit-podcast-button')).toBeInTheDocument();
    });

    it('should render Schedules button', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('schedules-button')).toBeInTheDocument();
    });

    it('should render Archive button for active podcasts', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('archive-podcast-button')).toBeInTheDocument();
    });

    it('should render Unarchive button for archived podcasts', () => {
      const archivedPodcast = { ...basePodcast, status: 'archived' as const };

      render(
        <PodcastDetailHero
          podcast={archivedPodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('activate-podcast-button')).toBeInTheDocument();
    });

    it('should render Delete button', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('delete-podcast-button')).toBeInTheDocument();
    });

    it('should call onArchive when Archive button is clicked', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      fireEvent.click(screen.getByTestId('archive-podcast-button'));
      expect(mockOnArchive).toHaveBeenCalled();
    });

    it('should call onDelete when Delete button is clicked', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      fireEvent.click(screen.getByTestId('delete-podcast-button'));
      expect(mockOnDelete).toHaveBeenCalled();
    });
  });

  describe('Activate Toggle', () => {
    it('should render activate toggle when onToggleActive is provided', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
          onToggleActive={mockOnToggleActive}
        />
      );

      expect(screen.getByTestId('activate-toggle')).toBeInTheDocument();
    });

    it('should not render activate toggle when onToggleActive is not provided', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.queryByTestId('activate-toggle')).not.toBeInTheDocument();
    });

    it('should show Enabled text when podcast is active', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
          onToggleActive={mockOnToggleActive}
        />
      );

      expect(screen.getByText('Enabled')).toBeInTheDocument();
    });

    it('should show Disabled text when podcast is not active', () => {
      const inactivePodcast = { ...basePodcast, isActive: false };

      render(
        <PodcastDetailHero
          podcast={inactivePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
          onToggleActive={mockOnToggleActive}
        />
      );

      expect(screen.getByText('Disabled')).toBeInTheDocument();
    });
  });

  describe('AI Generation Instructions (F095)', () => {
    it('should not show AI instructions section when descriptionLlm is not set', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.queryByTestId('ai-instructions-section')).not.toBeInTheDocument();
    });

    it('should show AI instructions toggle when descriptionLlm is set', () => {
      const podcastWithLlm = {
        ...basePodcast,
        descriptionLlm: 'Generate episodes focusing on AI news and trends.',
      };

      render(
        <PodcastDetailHero
          podcast={podcastWithLlm}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByTestId('ai-instructions-section')).toBeInTheDocument();
      expect(screen.getByText('AI Generation Instructions')).toBeInTheDocument();
    });

    it('should toggle AI instructions visibility when clicked', () => {
      const podcastWithLlm = {
        ...basePodcast,
        descriptionLlm: 'Generate episodes focusing on AI news and trends.',
      };

      render(
        <PodcastDetailHero
          podcast={podcastWithLlm}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      // Initially content should be hidden
      expect(screen.queryByText('Generate episodes focusing on AI news and trends.')).not.toBeInTheDocument();

      // Click to show
      fireEvent.click(screen.getByText('AI Generation Instructions'));

      // Content should now be visible
      expect(screen.getByText('Generate episodes focusing on AI news and trends.')).toBeInTheDocument();

      // Click to hide
      fireEvent.click(screen.getByText('AI Generation Instructions'));

      // Content should be hidden again
      expect(screen.queryByText('Generate episodes focusing on AI news and trends.')).not.toBeInTheDocument();
    });
  });

  describe('Metadata Display', () => {
    it('should display language', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByText('English')).toBeInTheDocument();
    });

    it('should display target duration', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByText('20 min target')).toBeInTheDocument();
    });

    it('should display created date', () => {
      render(
        <PodcastDetailHero
          podcast={basePodcast}
          onArchive={mockOnArchive}
          onActivate={mockOnActivate}
          onDelete={mockOnDelete}
        />
      );

      expect(screen.getByText(/Created/)).toBeInTheDocument();
    });
  });
});
