/**
 * CastersDisplay Component Tests
 *
 * Tests for the enhanced casters display component.
 * Includes tests for:
 * - Display of host and guest casters
 * - Enhanced identification info (bio, personality, expertise)
 * - Loading states
 * - Empty states
 * - Popover functionality for caster details
 */

import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock the useCasters hook (note: component uses useCasters, not useCaster)
vi.mock('@/lib/hooks/useCasters', () => ({
  useCasters: vi.fn(),
}));

import { useCasters } from '@/lib/hooks/useCasters';
import { CastersDisplay } from '@/components/podcasts/CastersDisplay';

const mockedUseCasters = vi.mocked(useCasters);

// Helper to wrap component with QueryClient
function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  function QueryWrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  }
  QueryWrapper.displayName = 'QueryWrapper';
  return QueryWrapper;
}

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
    // Setup default mock behavior - returns all casters in items array
    mockedUseCasters.mockReturnValue({
      data: {
        items: [mockHostCaster, mockGuestCaster1, mockGuestCaster2],
        total: 3,
      },
      isLoading: false,
      error: null,
      isError: false,
      isFetching: false,
      isSuccess: true,
      refetch: vi.fn(),
    } as ReturnType<typeof useCasters>);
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
      mockedUseCasters.mockReturnValue({
        data: undefined,
        isLoading: true,
        error: null,
        isError: false,
        isFetching: true,
        isSuccess: false,
        refetch: vi.fn(),
      } as ReturnType<typeof useCasters>);

      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Check for loading skeleton (animate-pulse class)
      const skeletons = document.querySelectorAll('.animate-pulse');
      expect(skeletons.length).toBeGreaterThan(0);
    });
  });

  describe('Caster Not Found Fallback', () => {
    it('should show fallback card when caster is not in the casters list', () => {
      // Return empty items - casters won't be found
      mockedUseCasters.mockReturnValue({
        data: {
          items: [],
          total: 0,
        },
        isLoading: false,
        error: null,
        isError: false,
        isFetching: false,
        isSuccess: true,
        refetch: vi.fn(),
      } as ReturnType<typeof useCasters>);

      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      // Should show fallback with caster ID
      expect(screen.getByText('Caster #1')).toBeInTheDocument();
      expect(screen.getAllByText('Caster details not available').length).toBeGreaterThan(0);
    });
  });

  describe('Popover Functionality', () => {
    it('should render caster cards as clickable buttons', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        const hostButton = screen.getByTestId('host-caster');
        expect(hostButton.tagName.toLowerCase()).toBe('button');
      });
    });

    it('should show popover content when caster card is clicked', async () => {
      render(<CastersDisplay podcast={basePodcast} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByTestId('host-caster')).toBeInTheDocument();
      });

      // Click on host caster card
      const hostCard = screen.getByTestId('host-caster');
      fireEvent.click(hostCard);

      // Popover should open with detailed info
      await waitFor(() => {
        // The popover shows a larger avatar and detailed info
        // Check for personality section header
        expect(screen.getByText('Personality')).toBeInTheDocument();
        expect(screen.getByText('Expertise')).toBeInTheDocument();
      });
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
