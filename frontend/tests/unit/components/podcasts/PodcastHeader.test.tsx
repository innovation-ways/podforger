/**
 * PodcastHeader Component Tests
 *
 * Tests for the podcast header component.
 * Includes tests for:
 * - Header displays podcast information correctly
 * - Edit button shows "Edit Podcast" text
 * - Edit button is hidden when in edit mode
 * - Edit toggle callback is triggered on click
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { PodcastHeader } from '@/components/podcasts/PodcastHeader';
import type { Podcast } from '@/lib/types/wizard';

// Mock getCoverImageUrl utility
vi.mock('@/lib/utils/cover-image', () => ({
  getCoverImageUrl: vi.fn((url: string | null | undefined) => url || null),
}));

describe('PodcastHeader', () => {
  const mockPodcast: Podcast = {
    podcastId: 1,
    userId: 1,
    title: 'Test Podcast Title',
    description: 'This is a test podcast description',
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
    guestCasterIds: [2, 3],
    contentAreaIds: [1, 2],
    isPublic: false,
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
    episodeStats: {
      total: 10,
      published: 8,
      draft: 1,
      generating: 1,
    },
  };

  const mockToggleEdit = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Podcast Information Display', () => {
    it('should display podcast title', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Test Podcast Title');
    });

    it('should display podcast description', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByText('This is a test podcast description')).toBeInTheDocument();
    });

    it('should display "No description provided" when description is empty', () => {
      const podcastNoDesc = { ...mockPodcast, description: '' };
      render(
        <PodcastHeader
          podcast={podcastNoDesc}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByText('No description provided')).toBeInTheDocument();
    });

    it('should display podcast status badge', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByText('active')).toBeInTheDocument();
    });

    it('should display language code when available', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByText('EN')).toBeInTheDocument();
    });

    it('should display episode count when stats available', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      expect(screen.getByText('10 episodes')).toBeInTheDocument();
    });
  });

  describe('Edit Button', () => {
    it('should display "Edit Podcast" button with text when not in edit mode', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      const editButton = screen.getByRole('button', { name: /edit podcast/i });
      expect(editButton).toBeInTheDocument();
      expect(screen.getByText('Edit Podcast')).toBeInTheDocument();
    });

    it('should hide edit button when in edit mode', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={true}
          onToggleEdit={mockToggleEdit}
        />
      );

      const editButton = screen.queryByRole('button', { name: /edit podcast/i });
      expect(editButton).not.toBeInTheDocument();
    });

    it('should call onToggleEdit when edit button is clicked', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      const editButton = screen.getByRole('button', { name: /edit podcast/i });
      fireEvent.click(editButton);

      expect(mockToggleEdit).toHaveBeenCalledTimes(1);
    });

    it('should have accessible label for edit button', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      const editButton = screen.getByRole('button', { name: /edit podcast/i });
      expect(editButton).toHaveAttribute('aria-label', 'Edit podcast settings');
    });
  });

  describe('Cover Image', () => {
    it('should display cover image when URL is provided', () => {
      const podcastWithCover = { ...mockPodcast, coverImageUrl: 'https://example.com/cover.jpg' };
      render(
        <PodcastHeader
          podcast={podcastWithCover}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      const coverImage = screen.getByRole('img', { name: 'Test Podcast Title' });
      expect(coverImage).toBeInTheDocument();
      expect(coverImage).toHaveAttribute('src', 'https://example.com/cover.jpg');
    });

    it('should display microphone icon when no cover image', () => {
      render(
        <PodcastHeader
          podcast={mockPodcast}
          isEditMode={false}
          onToggleEdit={mockToggleEdit}
        />
      );

      // The Mic icon should be rendered when there's no cover image
      const coverImage = screen.queryByRole('img', { name: 'Test Podcast Title' });
      expect(coverImage).not.toBeInTheDocument();
    });
  });
});
