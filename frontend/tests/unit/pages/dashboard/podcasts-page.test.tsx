/**
 * Enhanced Podcasts Page Tests
 *
 * Tests for the main podcasts page with:
 * - Default filter selection
 * - Filter state management
 * - URL-based filter state
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import EnhancedPodcastsPage from '@/app/(dashboard)/dashboard/podcasts/page';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock Next.js navigation
const mockPush = vi.fn();
const mockSearchParams = {
  get: vi.fn(),
};

vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
  useParams: () => ({}),
  useSearchParams: () => mockSearchParams,
}));

// Mock the PodcastListSidebar component
vi.mock('@/components/podcasts/PodcastListSidebar', () => ({
  PodcastListSidebar: ({ filter, onFilterChange }: any) => (
    <div data-testid="podcast-list-sidebar" data-filter={filter}>
      <button onClick={() => onFilterChange('active')}>Active</button>
      <button onClick={() => onFilterChange('archived')}>Archived</button>
      <button onClick={() => onFilterChange('all')}>All</button>
    </div>
  ),
}));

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

describe('EnhancedPodcastsPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockSearchParams.get.mockReturnValue(null);
  });

  describe('🔴 RED: Default Filter Selection', () => {
    test('should default to "active" filter when no URL parameter', async () => {
      // Arrange
      mockSearchParams.get.mockReturnValue(null);

      // Act
      render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Assert
      await waitFor(() => {
        const sidebar = screen.getByTestId('podcast-list-sidebar');
        expect(sidebar).toHaveAttribute('data-filter', 'active');
      });
    });

    test('should use URL parameter when provided', async () => {
      // Arrange
      mockSearchParams.get.mockReturnValue('archived');

      // Act
      render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Assert
      await waitFor(() => {
        const sidebar = screen.getByTestId('podcast-list-sidebar');
        expect(sidebar).toHaveAttribute('data-filter', 'archived');
      });
    });

    test('should use URL parameter "all" when provided', async () => {
      // Arrange
      mockSearchParams.get.mockReturnValue('all');

      // Act
      render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Assert
      await waitFor(() => {
        const sidebar = screen.getByTestId('podcast-list-sidebar');
        expect(sidebar).toHaveAttribute('data-filter', 'all');
      });
    });
  });

  describe('🔴 RED: Filter Change Behavior', () => {
    test('should update URL when filter changes', async () => {
      // Arrange
      mockSearchParams.get.mockReturnValue('active');
      mockPush.mockClear();

      // Act
      const { getByText } = render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Click archived filter
      const archivedButton = getByText('Archived');
      archivedButton.click();

      // Assert
      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/dashboard/podcasts?filter=archived');
      });
    });

    test('should update URL when switching to all filter', async () => {
      // Arrange
      mockSearchParams.get.mockReturnValue('active');
      mockPush.mockClear();

      // Act
      const { getByText } = render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Click all filter
      const allButton = getByText('All');
      allButton.click();

      // Assert
      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/dashboard/podcasts?filter=all');
      });
    });
  });

  describe('🔴 RED: Page Rendering', () => {
    test('should render the page with podcast list sidebar', async () => {
      // Act
      render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Assert
      expect(screen.getByTestId('enhanced-podcasts-page')).toBeInTheDocument();
      expect(screen.getByTestId('podcast-list-sidebar')).toBeInTheDocument();
    });

    test('should render empty state message', async () => {
      // Act
      render(<EnhancedPodcastsPage />, { wrapper: createWrapper() });

      // Assert
      expect(screen.getByText('Select a podcast')).toBeInTheDocument();
      expect(screen.getByText(/choose a podcast from the list/i)).toBeInTheDocument();
    });
  });
});
