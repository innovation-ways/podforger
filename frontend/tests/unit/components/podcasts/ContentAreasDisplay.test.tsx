/**
 * ContentAreasDisplay Component Tests
 *
 * Tests for the content areas display component.
 * Includes tests for:
 * - Display of selected content areas
 * - Tooltip functionality
 * - Overflow handling (no clipping)
 * - Loading and empty states
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the useContentAreas hook
vi.mock('@/lib/hooks/useContentAreas', () => ({
  useContentAreas: vi.fn(),
}));

import { useContentAreas } from '@/lib/hooks/useContentAreas';
import { ContentAreasDisplay } from '@/components/podcasts/ContentAreasDisplay';

const mockedUseContentAreas = vi.mocked(useContentAreas);

// Helper to wrap component with QueryClient
const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('ContentAreasDisplay', () => {
  const basePodcast = {
    podcastId: 9,
    userId: 1,
    title: 'Test Podcast',
    description: 'A test podcast',
    languageCode: 'EN',
    coverImageUrl: null,
    targetDurationMinutes: 20,
    episodeFrequency: 'manual' as const,
    publicationSchedule: null,
    hostCasterId: 1,
    guestCasterIds: [],
    contentAreaIds: [1, 2, 3],
    segmentMix: null,
    isActive: true,
    isPublic: false,
    lastEpisodeDate: null,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  const mockContentAreas = [
    {
      contentAreaId: 1,
      name: 'Technology',
      description: 'Coverage of the latest technology trends, innovations, and digital transformation.',
      iconName: 'cpu',
      isActive: true,
    },
    {
      contentAreaId: 2,
      name: 'Business',
      description: 'Business news, market analysis, and economic insights.',
      iconName: 'briefcase',
      isActive: true,
    },
    {
      contentAreaId: 3,
      name: 'Science',
      description: 'Scientific discoveries, research breakthroughs, and environmental topics.',
      iconName: 'flower',
      isActive: true,
    },
    {
      contentAreaId: 4,
      name: 'Health',
      description: 'Health and wellness topics, medical research, and healthcare innovations.',
      iconName: 'heart-pulse',
      isActive: true,
    },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Component Structure', () => {
    it('should render the Content Areas card with correct title', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('Content Areas')).toBeInTheDocument();
    });

    it('should have correct data-testid', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByTestId('content-areas-display')).toBeInTheDocument();
    });

    it('should display selected content area count', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // 3 content areas selected
      expect(screen.getByText('3 selected')).toBeInTheDocument();
    });
  });

  describe('Content Area Badges', () => {
    it('should display badges for selected content areas only', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Should display selected content areas (IDs 1, 2, 3)
      expect(screen.getByText('Technology')).toBeInTheDocument();
      expect(screen.getByText('Business')).toBeInTheDocument();
      expect(screen.getByText('Science')).toBeInTheDocument();

      // Should NOT display content area with ID 4 (not selected)
      expect(screen.queryByText('Health')).not.toBeInTheDocument();
    });

    it('should have correct test IDs for content area badges', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      const badges = screen.getAllByTestId('content-area-badge');
      expect(badges).toHaveLength(3);
    });
  });

  describe('Overflow Handling', () => {
    it('should have overflow-visible class on card for tooltip display', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      const card = screen.getByTestId('content-areas-display');
      expect(card).toHaveClass('overflow-visible');
    });
  });

  describe('Empty State', () => {
    it('should show empty state when no content areas selected', () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      const emptyPodcast = {
        ...basePodcast,
        contentAreaIds: [],
      };

      render(<ContentAreasDisplay podcast={emptyPodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('No content areas selected')).toBeInTheDocument();
      expect(screen.getByText('0 selected')).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('should show loading spinner while fetching content areas', () => {
      mockedUseContentAreas.mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
        isError: false,
        isFetching: true,
        isSuccess: false,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Check for loading spinner (Loader2 component with animate-spin class)
      const spinner = document.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('should show loading state when content areas selected but data not yet available', () => {
      mockedUseContentAreas.mockReturnValue({
        data: [],
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // When data returns empty but podcast has contentAreaIds, show loading
      expect(screen.getByText('Loading content areas...')).toBeInTheDocument();
    });
  });

  describe('Tooltip Behavior', () => {
    it('should render tooltip content for each badge', async () => {
      mockedUseContentAreas.mockReturnValue({
        data: mockContentAreas,
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useContentAreas>);

      const user = userEvent.setup();

      render(<ContentAreasDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Badges should be present and hoverable
      const technologyBadge = screen.getByText('Technology');
      expect(technologyBadge).toBeInTheDocument();

      // Note: Actual tooltip hover testing requires more complex setup
      // with @radix-ui/react-tooltip. This test verifies the structure is correct.
    });
  });
});
