/**
 * PodcastListSidebar Component Tests (F058)
 *
 * Tests for the sidebar podcast list with:
 * - Rendering podcast list items with thumbnails
 * - Filter tabs (All / Active / Archived)
 * - Selected podcast highlighting
 * - Responsive behavior
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { PodcastListSidebar } from '@/components/podcasts/PodcastListSidebar';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the API hooks
vi.mock('@/lib/hooks/usePodcasts', () => ({
  usePodcasts: vi.fn(),
}));

const mockPodcasts = [
  {
    podcast_id: 1,
    title: 'Tech News Daily',
    cover_image_url: '/covers/podcast-1.jpg',
    episode_stats: {
      total: 42,
      completed: 40,
      last_generated_date: '2025-11-10T10:00:00Z',
    },
    is_active: true,
    is_public: true,
  },
  {
    podcast_id: 2,
    title: 'Business Weekly',
    cover_image_url: '/covers/podcast-2.jpg',
    episode_stats: {
      total: 15,
      completed: 15,
      last_generated_date: '2025-11-09T09:00:00Z',
    },
    is_active: true,
    is_public: false,
  },
  {
    podcast_id: 3,
    title: 'Archived Podcast',
    cover_image_url: '/covers/podcast-3.jpg',
    episode_stats: {
      total: 10,
      completed: 10,
      last_generated_date: '2025-10-01T08:00:00Z',
    },
    is_active: false,
    is_public: true,
  },
];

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

describe('PodcastListSidebar', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('🔴 RED: Basic Rendering', () => {
    test('should render filter tabs (All, Active, Archived)', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(screen.getByRole('tab', { name: /all/i })).toBeInTheDocument();
      expect(screen.getByRole('tab', { name: /active/i })).toBeInTheDocument();
      expect(screen.getByRole('tab', { name: /archived/i })).toBeInTheDocument();
    });

    test('should render podcast list items', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
        expect(screen.getByText('Business Weekly')).toBeInTheDocument();
        expect(screen.getByText('Archived Podcast')).toBeInTheDocument();
      });
    });

    test('should display podcast thumbnails', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const images = screen.getAllByRole('img');
        expect(images.length).toBeGreaterThanOrEqual(3);
        expect(images[0]).toHaveAttribute('alt', 'Tech News Daily');
      });
    });

    test('should display episode counts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText(/42 episodes/i)).toBeInTheDocument();
        expect(screen.getByText(/15 episodes/i)).toBeInTheDocument();
      });
    });

    test('should display last generated date', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText(/Last: Nov 10/i)).toBeInTheDocument();
      });
    });
  });

  describe('🔴 RED: Filter Behavior', () => {
    test('should render filter tabs in correct order (Active, Archived, All)', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="active" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      const tabs = screen.getAllByRole('tab');
      expect(tabs).toHaveLength(3);
      expect(tabs[0]).toHaveTextContent('Active');
      expect(tabs[1]).toHaveTextContent('Archived');
      expect(tabs[2]).toHaveTextContent('All');
    });

    test('should call onFilterChange when filter tab clicked', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });
      const onFilterChange = vi.fn();

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={onFilterChange} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      const activeTab = screen.getByRole('tab', { name: /active/i });
      fireEvent.click(activeTab);

      // Assert
      expect(onFilterChange).toHaveBeenCalledWith('active');
    });

    test('should show only active podcasts when active filter selected', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => p.is_active),
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="active" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
        expect(screen.getByText('Business Weekly')).toBeInTheDocument();
        expect(screen.queryByText('Archived Podcast')).not.toBeInTheDocument();
      });
    });
  });

  describe('🔴 RED: Selection Highlighting', () => {
    test('should highlight selected podcast', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={1} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const selectedItem = screen.getByText('Tech News Daily').closest('a');
        expect(selectedItem).toHaveClass('bg-primary-50'); // or similar selected styling
      });
    });

    test('should not highlight when no podcast selected', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const items = screen.getAllByRole('link');
        items.forEach((item) => {
          expect(item).not.toHaveClass('bg-primary-50');
        });
      });
    });
  });

  describe('🔴 RED: Loading and Error States', () => {
    test('should show loading skeleton while fetching', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(screen.getByTestId('sidebar-skeleton')).toBeInTheDocument();
    });

    test('should show error message on fetch failure', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: undefined,
        isLoading: false,
        error: new Error('Failed to fetch podcasts'),
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(screen.getByText(/failed to load podcasts/i)).toBeInTheDocument();
    });

    test('should show empty state when no podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: [],
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      expect(screen.getByText(/no podcasts found/i)).toBeInTheDocument();
    });
  });

  describe('🔴 RED: Responsive Behavior', () => {
    test('should have mobile-friendly styling classes', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      const { container } = render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      const sidebar = container.firstChild as HTMLElement;
      expect(sidebar).toHaveClass('overflow-y-auto'); // Scrollable
    });
  });

  describe('🔴 RED: Filter Preservation in Navigation', () => {
    test('should preserve "all" filter in podcast links', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const links = screen.getAllByRole('link');
        // Each podcast link should include ?filter=all
        links.forEach((link) => {
          expect(link).toHaveAttribute('href', expect.stringContaining('?filter=all'));
        });
      });
    });

    test('should preserve "active" filter in podcast links', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => p.is_active),
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="active" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const links = screen.getAllByRole('link');
        // Each podcast link should include ?filter=active
        links.forEach((link) => {
          expect(link).toHaveAttribute('href', expect.stringContaining('?filter=active'));
        });
      });
    });

    test('should preserve "archived" filter in podcast links', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => !p.is_active),
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="archived" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const links = screen.getAllByRole('link');
        // Each podcast link should include ?filter=archived
        links.forEach((link) => {
          expect(link).toHaveAttribute('href', expect.stringContaining('?filter=archived'));
        });
      });
    });

    test('should maintain correct filter when user changes filters', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act - Initial render with "all" filter
      const { rerender } = render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Verify initial state
      await waitFor(() => {
        const links = screen.getAllByRole('link');
        links.forEach((link) => {
          expect(link).toHaveAttribute('href', expect.stringContaining('?filter=all'));
        });
      });

      // Act - Rerender with "active" filter (simulating filter change)
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => p.is_active),
        isLoading: false,
        error: null,
      });

      rerender(
        <PodcastListSidebar filter="active" onFilterChange={vi.fn()} selectedPodcastId={null} />
      );

      // Assert - Links should now have "active" filter
      await waitFor(() => {
        const links = screen.getAllByRole('link');
        links.forEach((link) => {
          expect(link).toHaveAttribute('href', expect.stringContaining('?filter=active'));
        });
      });
    });
  });

  describe('🔴 RED: Public/Private Icon Display', () => {
    test('should display Globe icon for public podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => p.is_public),
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const globeIcons = screen.queryAllByTestId('globe-icon');
        expect(globeIcons.length).toBeGreaterThan(0);
      });
    });

    test('should display Lock icon for private podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts.filter((p) => !p.is_public),
        isLoading: false,
        error: null,
      });

      // Act
      render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        const lockIcons = screen.queryAllByTestId('lock-icon');
        expect(lockIcons.length).toBeGreaterThan(0);
      });
    });

    test('should show correct tooltip for public podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: [mockPodcasts[0]], // Tech News Daily - public
        isLoading: false,
        error: null,
      });

      // Act
      const { container } = render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText('Tech News Daily')).toBeInTheDocument();
      });

      // Verify the icon container has the correct styling for public
      const iconContainer = container.querySelector('.bg-emerald-500\\/15');
      expect(iconContainer).toBeInTheDocument();
    });

    test('should show correct tooltip for private podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: [mockPodcasts[1]], // Business Weekly - private
        isLoading: false,
        error: null,
      });

      // Act
      const { container } = render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        expect(screen.getByText('Business Weekly')).toBeInTheDocument();
      });

      // Verify the icon container has the correct styling for private
      const iconContainer = container.querySelector('.bg-muted\\/50');
      expect(iconContainer).toBeInTheDocument();
    });

    test('should display both public and private icons when showing mixed podcasts', async () => {
      // Arrange
      const { usePodcasts } = await import('@/lib/hooks/usePodcasts');
      (usePodcasts as any).mockReturnValue({
        data: mockPodcasts,
        isLoading: false,
        error: null,
      });

      // Act
      const { container } = render(
        <PodcastListSidebar filter="all" onFilterChange={vi.fn()} selectedPodcastId={null} />,
        { wrapper: createWrapper() }
      );

      // Assert
      await waitFor(() => {
        // Should have at least one public podcast (emerald background)
        const publicIcons = container.querySelectorAll('.bg-emerald-500\\/15');
        expect(publicIcons.length).toBeGreaterThan(0);

        // Should have at least one private podcast (muted background)
        const privateIcons = container.querySelectorAll('.bg-muted\\/50');
        expect(privateIcons.length).toBeGreaterThan(0);
      });
    });
  });
});
