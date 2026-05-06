/**
 * 🔴 RED PHASE: PodcastStatsCard Component Tests
 * F083: Public Library Subscriptions
 *
 * Tests for the podcast statistics card (Pro users)
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { PodcastStatsCard } from '@/components/library/PodcastStatsCard';
import type { MyPublicPodcast } from '@/src/types/api/subscriptions.generated';

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) => (
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'podcast-cover-image',
    })
  ),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockPodcastWithStats: MyPublicPodcast = {
  podcastId: 50,
  title: 'My Tech Show',
  coverImageUrl: '/covers/myshow.jpg',
  subscriberCount: 1500,
  totalPlayCount: 50000,
  episodeCount: 25,
  latestEpisodeAt: '2025-12-06T10:00:00Z',
};

const mockPodcastNoCover: MyPublicPodcast = {
  podcastId: 51,
  title: 'Science Weekly',
  coverImageUrl: null,
  subscriberCount: 250,
  totalPlayCount: 5000,
  episodeCount: 10,
  latestEpisodeAt: null,
};

const mockPodcastHighNumbers: MyPublicPodcast = {
  podcastId: 52,
  title: 'Popular Show',
  coverImageUrl: '/covers/popular.jpg',
  subscriberCount: 1500000,
  totalPlayCount: 50000000,
  episodeCount: 500,
  latestEpisodeAt: '2025-12-07T08:00:00Z',
};

// ============================================================================
// Tests
// ============================================================================

describe('PodcastStatsCard', () => {
  // ============================================================================
  // Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render podcast title', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      expect(screen.getByText('My Tech Show')).toBeInTheDocument();
    });

    it('should render episode count', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      expect(screen.getByText('25 episodes')).toBeInTheDocument();
    });

    it('should render subscriber count', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      // Should display formatted number
      expect(screen.getByText(/1,500|1.5K/)).toBeInTheDocument();
    });

    it('should render total play count', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      // Should display formatted number
      expect(screen.getByText(/50,000|50K/)).toBeInTheDocument();
    });

    it('should render Subscribers label', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      expect(screen.getByText('Subscribers')).toBeInTheDocument();
    });

    it('should render Total Plays label', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      expect(screen.getByText('Total Plays')).toBeInTheDocument();
    });

    it('should render cover image when available', () => {
      render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      const image = screen.getByTestId('podcast-cover-image');
      expect(image).toHaveAttribute('src', '/covers/myshow.jpg');
    });

    it('should render placeholder when no cover image', () => {
      render(<PodcastStatsCard podcast={mockPodcastNoCover} />);
      expect(screen.queryByTestId('podcast-cover-image')).not.toBeInTheDocument();
    });
  });

  // ============================================================================
  // Number Formatting Tests
  // ============================================================================

  describe('Number Formatting', () => {
    it('should format large subscriber counts', () => {
      render(<PodcastStatsCard podcast={mockPodcastHighNumbers} />);
      // Should show 1.5M or 1,500,000
      const text = screen.getByText(/1\.5M|1,500,000/);
      expect(text).toBeInTheDocument();
    });

    it('should format large play counts', () => {
      render(<PodcastStatsCard podcast={mockPodcastHighNumbers} />);
      // Should show 50M or 50,000,000
      const text = screen.getByText(/50M|50,000,000/);
      expect(text).toBeInTheDocument();
    });

    it('should handle zero subscribers', () => {
      const zeroSubsPodcast = { ...mockPodcastWithStats, subscriberCount: 0 };
      render(<PodcastStatsCard podcast={zeroSubsPodcast} />);
      expect(screen.getByText('0')).toBeInTheDocument();
    });

    it('should handle zero plays', () => {
      const zeroPlaysPodcast = { ...mockPodcastWithStats, totalPlayCount: 0 };
      render(<PodcastStatsCard podcast={zeroPlaysPodcast} />);
      // Should show 0 for plays
      const plays = screen.getAllByText('0');
      expect(plays.length).toBeGreaterThan(0);
    });
  });

  // ============================================================================
  // Edge Cases
  // ============================================================================

  describe('Edge Cases', () => {
    it('should handle podcast with no latest episode', () => {
      render(<PodcastStatsCard podcast={mockPodcastNoCover} />);
      // Should still render without errors
      expect(screen.getByText('Science Weekly')).toBeInTheDocument();
    });

    it('should render card structure correctly', () => {
      const { container } = render(<PodcastStatsCard podcast={mockPodcastWithStats} />);
      // Should have card structure
      expect(container.querySelector('[class*="card"]')).toBeTruthy();
    });
  });
});
