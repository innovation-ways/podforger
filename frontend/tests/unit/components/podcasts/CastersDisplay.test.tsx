/**
 * CastersDisplay Component Tests
 *
 * Tests for the enhanced casters display component.
 * Includes tests for:
 * - Display of host and guest casters
 * - Enhanced identification info (bio, personality, expertise)
 * - Loading states
 * - Empty states
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the useCaster hook
vi.mock('@/lib/hooks/useCasters', () => ({
  useCaster: vi.fn(),
}));

import { useCaster } from '@/lib/hooks/useCasters';
import { CastersDisplay } from '@/components/podcasts/CastersDisplay';

const mockedUseCaster = vi.mocked(useCaster);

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

describe('CastersDisplay', () => {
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
    guestCasterIds: [2, 3],
    contentAreaIds: [1, 2],
    segmentMix: null,
    isActive: true,
    isPublic: false,
    lastEpisodeDate: null,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  const mockHostCaster = {
    casterId: 1,
    casterName: 'Alex Chen',
    casterBio: 'Tech journalist with 10 years of experience covering AI and emerging technologies.',
    personalityTraits: 'Analytical, curious, articulate',
    expertiseAreas: ['Artificial Intelligence', 'Machine Learning', 'Tech Policy'],
    languageCode: 'EN',
    voiceProvider: 'vibevoice',
    voiceFilename: 'alex_voice.wav',
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  const mockGuestCaster1 = {
    casterId: 2,
    casterName: 'Jordan Rivera',
    casterBio: 'Software engineer and open source advocate.',
    personalityTraits: 'Enthusiastic, technical, friendly',
    expertiseAreas: ['Software Development', 'Open Source', 'DevOps', 'Cloud Computing'],
    languageCode: 'EN',
    voiceProvider: 'vibevoice',
    voiceFilename: 'jordan_voice.wav',
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  const mockGuestCaster2 = {
    casterId: 3,
    casterName: 'Sam Taylor',
    casterBio: 'Product manager focusing on user experience.',
    personalityTraits: 'Empathetic, strategic, collaborative',
    expertiseAreas: ['Product Management', 'UX Design'],
    languageCode: 'EN',
    voiceProvider: 'vibevoice',
    voiceFilename: 'sam_voice.wav',
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
    updatedDate: '2025-01-01T00:00:00Z',
  };

  beforeEach(() => {
    vi.clearAllMocks();
    // Setup default mock behavior
    mockedUseCaster.mockImplementation((casterId: number) => {
      const casters: Record<number, typeof mockHostCaster> = {
        1: mockHostCaster,
        2: mockGuestCaster1,
        3: mockGuestCaster2,
      };
      return {
        data: casters[casterId],
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useCaster>;
    });
  });

  describe('Component Structure', () => {
    it('should render the Casters card with correct title', () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('Casters')).toBeInTheDocument();
    });

    it('should display total caster count', () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // 1 host + 2 guests = 3 casters
      expect(screen.getByText('3 casters')).toBeInTheDocument();
    });

    it('should show singular form for single caster', () => {
      const singleCasterPodcast = {
        ...basePodcast,
        guestCasterIds: [],
      };

      render(<CastersDisplay podcast={singleCasterPodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('1 caster')).toBeInTheDocument();
    });
  });

  describe('Host Caster Display', () => {
    it('should display host caster name', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Alex Chen')).toBeInTheDocument();
      });
    });

    it('should display Host badge for host caster', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        // Should have "Host" label in the section header
        expect(screen.getByText('Host')).toBeInTheDocument();
      });
    });

    it('should display host caster bio', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText(/Tech journalist with 10 years/)).toBeInTheDocument();
      });
    });

    it('should display host personality traits', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText(/Analytical, curious, articulate/)).toBeInTheDocument();
      });
    });

    it('should display host expertise areas as badges', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Artificial Intelligence')).toBeInTheDocument();
        expect(screen.getByText('Machine Learning')).toBeInTheDocument();
        expect(screen.getByText('Tech Policy')).toBeInTheDocument();
      });
    });

    it('should display language code badge', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        // Should have EN badges for all casters
        const enBadges = screen.getAllByText('EN');
        expect(enBadges.length).toBeGreaterThan(0);
      });
    });
  });

  describe('Guest Casters Display', () => {
    it('should display guest casters section with count', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Guests (2)')).toBeInTheDocument();
      });
    });

    it('should display guest caster names', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Jordan Rivera')).toBeInTheDocument();
        expect(screen.getByText('Sam Taylor')).toBeInTheDocument();
      });
    });

    it('should show +N badge when guest has more than 3 expertise areas', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        // Jordan has 4 expertise areas, so should show +1
        expect(screen.getByText('+1')).toBeInTheDocument();
      });
    });
  });

  describe('Empty States', () => {
    it('should show empty state when no casters configured', () => {
      const noCastersPodcast = {
        ...basePodcast,
        hostCasterId: null,
        guestCasterIds: [],
      };

      render(<CastersDisplay podcast={noCastersPodcast} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('No casters configured')).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('should show loading skeleton while fetching caster data', () => {
      mockedUseCaster.mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
        isError: false,
        isFetching: true,
        isSuccess: false,
        refetch: vi.fn(),
      } as ReturnType<typeof useCaster>);

      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Check for loading skeleton (animate-pulse class)
      const skeletons = document.querySelectorAll('.animate-pulse');
      expect(skeletons.length).toBeGreaterThan(0);
    });
  });

  describe('Test IDs', () => {
    it('should have correct test IDs for host caster', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByTestId('host-caster')).toBeInTheDocument();
      });
    });

    it('should have correct test IDs for guest casters section', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByTestId('guest-casters')).toBeInTheDocument();
      });
    });
  });
});
