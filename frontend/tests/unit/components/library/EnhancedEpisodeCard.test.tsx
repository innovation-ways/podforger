/**
 * EnhancedEpisodeCard Component Tests
 *
 * Tests for the library episode card component ensuring proper title display
 * without truncation for better readability.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { EnhancedEpisodeCard } from '@/components/library/EnhancedEpisodeCard';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock next/image
vi.mock('next/image', () => ({
  default: (props: { src: string; alt: string; fill?: boolean; className?: string }) =>
    React.createElement('img', {
      src: props.src,
      alt: props.alt,
      className: props.className,
      'data-testid': 'episode-cover-image',
    }),
}));

// Mock next/link
vi.mock('next/link', () => ({
  default: ({ children, href, className }: { children: React.ReactNode; href: string; className?: string }) =>
    React.createElement('a', { href, className, 'data-testid': 'episode-link' }, children),
}));

// ============================================================================
// Mock Data
// ============================================================================

const mockEpisode = {
  episode_id: 1,
  title: 'Test Episode Title',
  description: 'A short description of the episode.',
  audio_duration_seconds: 1200,
  audio_file_path: '/audio/ep1.mp3',
  published_date: '2025-12-06T08:00:00Z',
  is_public: true,
  podcast_id: 1,
  podcast: {
    title: 'Test Podcast',
    cover_image_url: '/covers/test.jpg',
  },
  creator: {
    full_name: 'Test Creator',
  },
};

const mockLongTitleEpisode = {
  episode_id: 2,
  title: 'Dec 13: AWS AI Frenzy: Are Enterprises Truly Ready?, eSIM: The Future of Travel Connectivity is Here, and More Breaking News Updates',
  description: 'This episode covers multiple topics about AI and connectivity.',
  audio_duration_seconds: 1500,
  audio_file_path: '/audio/ep2.mp3',
  published_date: '2025-12-13T10:00:00Z',
  is_public: true,
  podcast_id: 1,
  podcast: {
    title: 'Tech News Daily',
    cover_image_url: '/covers/tech.jpg',
  },
  creator: {
    full_name: 'Tech Reporter',
  },
};

const mockVeryLongTitleEpisode = {
  episode_id: 3,
  title: 'Dec 13: Breaking Barriers: Real-Time Translation is Here, ChatGPT\'s Reign: AI Dominance, Rivals, and Washington\'s Watch, Plus Additional Coverage of Technology Trends and Industry Updates That Matter to Everyone',
  description: 'Comprehensive coverage of AI developments and their impact on various industries.',
  audio_duration_seconds: 1800,
  audio_file_path: '/audio/ep3.mp3',
  published_date: '2025-12-13T14:00:00Z',
  is_public: true,
  podcast_id: 1,
  podcast: {
    title: 'Daily Tech Update',
    cover_image_url: '/covers/daily.jpg',
  },
  creator: {
    full_name: 'Daily Reporter',
  },
};

// ============================================================================
// Tests
// ============================================================================

describe('EnhancedEpisodeCard', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // ============================================================================
  // Title Display Tests
  // ============================================================================

  describe('Title Display', () => {
    it('should render episode title', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      expect(screen.getByText('Test Episode Title')).toBeInTheDocument();
    });

    it('should NOT have line-clamp class on title for full display', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
      expect(title).not.toHaveClass('line-clamp-3');
    });

    it('should have break-words class for proper word wrapping', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title).toHaveClass('break-words');
    });

    it('should display long titles completely without truncation', () => {
      render(<EnhancedEpisodeCard episode={mockLongTitleEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockLongTitleEpisode.title);
      expect(title).not.toHaveClass('line-clamp-1');
      expect(title).not.toHaveClass('line-clamp-2');
    });

    it('should display very long titles completely without truncation', () => {
      render(<EnhancedEpisodeCard episode={mockVeryLongTitleEpisode} />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockVeryLongTitleEpisode.title);
      // Ensure no truncation classes on title
      expect(title.className).not.toContain('line-clamp');
      expect(title.className).not.toContain('truncate');
    });

    it('should display title fully in featured mode', () => {
      render(<EnhancedEpisodeCard episode={mockVeryLongTitleEpisode} featured />);
      const title = screen.getByRole('heading', { level: 3 });
      expect(title.textContent).toBe(mockVeryLongTitleEpisode.title);
      expect(title.className).not.toContain('line-clamp');
    });
  });

  // ============================================================================
  // Basic Rendering Tests
  // ============================================================================

  describe('Basic Rendering', () => {
    it('should render podcast title', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      expect(screen.getByText('Test Podcast')).toBeInTheDocument();
    });

    it('should render creator name', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      expect(screen.getByText(/Test Creator/)).toBeInTheDocument();
    });

    it('should render description', () => {
      render(<EnhancedEpisodeCard episode={mockEpisode} />);
      expect(screen.getByText(/A short description/)).toBeInTheDocument();
    });
  });
});
