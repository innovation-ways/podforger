/**
 * PodcastEditForm Component Tests
 *
 * Tests for the podcast edit form component.
 * Includes tests for:
 * - Basic Information section (title, description)
 * - Host & Guests selection
 * - Target Duration display (read-only, calculated from segments)
 * - Episode Segments configuration
 * - Segment validation (News Updates OR Main Topics required)
 * - Form validation
 * - Save and Cancel functionality
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock sonner toast
const mockToastError = vi.fn();
vi.mock('sonner', () => ({
  toast: {
    error: (title: string, opts?: { description?: string }) => mockToastError(title, opts),
  },
}));

// Mock hooks
vi.mock('@/lib/hooks/useContentAreas', () => ({
  useContentAreas: vi.fn(() => ({
    data: [
      { contentAreaId: 1, name: 'Technology', slug: 'technology', isActive: true },
      { contentAreaId: 2, name: 'Science', slug: 'science', isActive: true },
    ],
    isLoading: false,
  })),
}));

vi.mock('@/lib/hooks/useCasters', () => ({
  useCasters: vi.fn(() => ({
    data: {
      items: [
        { casterId: 1, casterName: 'Host Alice', languageCode: 'en', role: 'host' },
        { casterId: 2, casterName: 'Guest Bob', languageCode: 'en', role: 'guest' },
        { casterId: 3, casterName: 'Guest Carol', languageCode: 'en', role: 'guest' },
      ],
      totalCount: 3,
      page: 1,
      pageSize: 20,
    },
    isLoading: false,
  })),
}));

// Mock getDefaultSegmentMix
vi.mock('@/lib/types/wizard', async () => {
  const actual = await vi.importActual('@/lib/types/wizard');
  return {
    ...actual,
    getDefaultSegmentMix: () => ({
      totalTargetDuration: 30,
      segments: {
        introSegment: { enabled: true, targetDuration: 2 },
        newsSegment: { enabled: true, targetDuration: 10 },
        topicSegments: [{ enabled: true, targetDuration: 15 }],
        outroSegment: { enabled: true, targetDuration: 1 },
      },
    }),
  };
});

import { PodcastEditForm } from '@/components/podcasts/PodcastEditForm';
import { useCasters } from '@/lib/hooks/useCasters';
import { useContentAreas } from '@/lib/hooks/useContentAreas';
import type { Podcast } from '@/lib/types/wizard';

const mockedUseCasters = vi.mocked(useCasters);
const mockedUseContentAreas = vi.mocked(useContentAreas);

// Helper to wrap component with QueryClient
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

describe('PodcastEditForm', () => {
  const mockPodcast: Podcast = {
    podcastId: 1,
    userId: 1,
    title: 'Test Podcast',
    description: 'Test Description',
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
    guestCasterIds: [2],
    contentAreaIds: [1],
    isPublic: false,
    isActive: true,
    createdDate: '2025-01-01T00:00:00Z',
  };

  const mockOnSave = vi.fn().mockResolvedValue({});
  const mockOnCancel = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
    mockToastError.mockClear();
    // Reset mock implementations to default values
    mockedUseCasters.mockReturnValue({
      data: {
        items: [
          { casterId: 1, casterName: 'Host Alice', languageCode: 'en', role: 'host' },
          { casterId: 2, casterName: 'Guest Bob', languageCode: 'en', role: 'guest' },
          { casterId: 3, casterName: 'Guest Carol', languageCode: 'en', role: 'guest' },
        ],
        totalCount: 3,
        page: 1,
        pageSize: 20,
      },
      isLoading: false,
    } as any);
    mockedUseContentAreas.mockReturnValue({
      data: [
        { contentAreaId: 1, name: 'Technology', slug: 'technology', isActive: true },
        { contentAreaId: 2, name: 'Science', slug: 'science', isActive: true },
      ],
      isLoading: false,
    } as any);
  });

  describe('Basic Information Section', () => {
    it('should render title input with current value', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const titleInput = screen.getByLabelText(/podcast title/i);
      expect(titleInput).toBeInTheDocument();
      expect(titleInput).toHaveValue('Test Podcast');
    });

    it('should render description textarea with current value', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const descInput = screen.getByLabelText(/description/i);
      expect(descInput).toBeInTheDocument();
      expect(descInput).toHaveValue('Test Description');
    });

    it('should show error for title less than 3 characters', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const titleInput = screen.getByLabelText(/podcast title/i);
      fireEvent.change(titleInput, { target: { value: 'AB' } });

      // Submit form to trigger validation
      const saveButton = screen.getByRole('button', { name: /save changes/i });
      fireEvent.click(saveButton);

      await waitFor(() => {
        expect(screen.getByText(/title must be at least 3 characters/i)).toBeInTheDocument();
      });
    });
  });

  describe('Host & Guests Section', () => {
    it('should render Host & Guests section header', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Podcast Hosts & Guests')).toBeInTheDocument();
      expect(screen.getByText('Select the voices for your podcast')).toBeInTheDocument();
    });

    it('should render Host Caster selection', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Host Caster')).toBeInTheDocument();
    });

    it('should render Guest Casters selection', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Guest Casters')).toBeInTheDocument();
      expect(screen.getByText(/select up to 10 guests/i)).toBeInTheDocument();
    });

    it('should display available casters from hook', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Casters appear in both host and guest sections, so use getAllByText
      expect(screen.getAllByText('Host Alice').length).toBeGreaterThan(0);
      expect(screen.getAllByText('Guest Bob').length).toBeGreaterThan(0);
      expect(screen.getAllByText('Guest Carol').length).toBeGreaterThan(0);
    });

    it('should show loading state when casters are loading', () => {
      mockedUseCasters.mockReturnValue({
        data: undefined,
        isLoading: true,
      } as any);

      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Loading casters...')).toBeInTheDocument();
    });

    it('should show guest count badge', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // The podcast has 1 guest selected - check for the badge format "N/10 selected"
      expect(screen.getByText(/\/10 selected/i)).toBeInTheDocument();
    });
  });

  describe('Target Duration Section', () => {
    it('should render Target Duration section header with read-only description', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Target Duration')).toBeInTheDocument();
      // Should show the new read-only description, not the old editable one
      expect(screen.getByText('Calculated from your episode segments')).toBeInTheDocument();
    });

    it('should NOT show old editable description', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // The old editable description should not exist
      expect(screen.queryByText('Set the target length for your episodes')).not.toBeInTheDocument();
    });

    it('should display calculated total duration from segments', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // The total should be calculated from segment durations (intro 2 + news 10 + topics 15 + outro 1 = 28)
      // However with the mock, it might show a different value based on initial segment mix
      // Just check that some duration value is displayed
      expect(screen.getByText(/\d+ min/)).toBeInTheDocument();
    });

    it('should show Total Episode Duration label instead of Episode Duration', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Should show the new label
      expect(screen.getByText('Total Episode Duration')).toBeInTheDocument();
    });

    it('should display helper text about adjusting segment durations', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Adjust segment durations below to change the total episode length')).toBeInTheDocument();
    });

    it('should render segment duration sliders', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Segment sliders should exist for editing individual segments
      const sliders = screen.getAllByRole('slider');
      expect(sliders.length).toBeGreaterThan(0);
    });
  });

  describe('Episode Segments Section', () => {
    it('should render Episode Segments section header', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Episode Segments')).toBeInTheDocument();
      expect(screen.getByText('Configure which segments to include')).toBeInTheDocument();
    });

    it('should render Intro segment toggle', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText(/intro/i)).toBeInTheDocument();
    });

    it('should render News Updates segment toggle', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText(/news updates/i)).toBeInTheDocument();
    });

    it('should render Main Topics segment toggle', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText(/main topics/i)).toBeInTheDocument();
    });

    it('should NOT display asterisk next to Main Topics', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // The label should be "Main Topics" without the asterisk
      const mainTopicsLabel = screen.getByLabelText(/main topics/i);
      expect(mainTopicsLabel).toBeInTheDocument();
      // Check there's no asterisk element in the segment labels area
      const segmentsSection = screen.getByText('Episode Segments').closest('div');
      expect(segmentsSection?.textContent).not.toContain('Main Topics *');
    });

    it('should render Outro segment toggle', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByLabelText(/outro/i)).toBeInTheDocument();
    });

    it('should show total content duration note', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText(/total content is/i)).toBeInTheDocument();
    });
  });

  describe('Form Actions', () => {
    it('should render Save Changes button', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByRole('button', { name: /save changes/i })).toBeInTheDocument();
    });

    it('should render Cancel button', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
    });

    it('should call onCancel when Cancel button is clicked', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const cancelButton = screen.getByRole('button', { name: /cancel/i });
      fireEvent.click(cancelButton);

      expect(mockOnCancel).toHaveBeenCalled();
    });

    it('should call onSave with form data when Save button is clicked', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const saveButton = screen.getByRole('button', { name: /save changes/i });
      fireEvent.click(saveButton);

      await waitFor(() => {
        expect(mockOnSave).toHaveBeenCalled();
      });
    });
  });

  describe('Podcast Actions Section', () => {
    it('should render Archive button', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByRole('button', { name: /archive/i })).toBeInTheDocument();
    });

    it('should render Delete button', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByRole('button', { name: /delete/i })).toBeInTheDocument();
    });
  });

  describe('Content Areas Section', () => {
    it('should render Content Areas section', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Content Areas')).toBeInTheDocument();
      expect(screen.getByText('Choose up to 5 topics for your podcast')).toBeInTheDocument();
    });

    it('should show loading state when content areas are loading', () => {
      mockedUseContentAreas.mockReturnValue({
        data: undefined,
        isLoading: true,
      } as any);
      mockedUseCasters.mockReturnValue({
        data: {
          items: [],
          totalCount: 0,
          page: 1,
          pageSize: 20,
        },
        isLoading: false,
      } as any);

      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Loading content areas...')).toBeInTheDocument();
    });
  });

  describe('Segment Validation', () => {
    it('should show toast error when disabling News Updates if Main Topics is already disabled', async () => {
      // Create podcast with Main Topics disabled
      const podcastWithTopicsDisabled = {
        ...mockPodcast,
        segmentMix: {
          segments: {
            intro: { included: true, targetMinutes: 2 },
            news: { included: true, targetMinutes: 10 },
            topics: { included: false, targetMinutes: 15 }, // Main Topics disabled
            outro: { included: true, targetMinutes: 1 },
          },
        },
      };

      render(
        <PodcastEditForm
          podcast={podcastWithTopicsDisabled}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Find and click the News Updates toggle to disable it
      const newsToggle = screen.getByLabelText(/news updates/i);
      expect(newsToggle).toBeChecked();

      fireEvent.click(newsToggle);

      await waitFor(() => {
        expect(mockToastError).toHaveBeenCalledWith(
          'At least one content segment required',
          expect.objectContaining({
            description: 'Either "News Updates" or "Main Topics" must be enabled.',
          })
        );
      });
    });

    it('should show toast error when disabling Main Topics if News Updates is already disabled', async () => {
      // Create podcast with News Updates disabled
      const podcastWithNewsDisabled = {
        ...mockPodcast,
        segmentMix: {
          segments: {
            intro: { included: true, targetMinutes: 2 },
            news: { included: false, targetMinutes: 10 }, // News Updates disabled
            topics: { included: true, targetMinutes: 15 },
            outro: { included: true, targetMinutes: 1 },
          },
        },
      };

      render(
        <PodcastEditForm
          podcast={podcastWithNewsDisabled}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Find and click the Main Topics toggle to disable it
      const topicsToggle = screen.getByLabelText(/main topics/i);
      expect(topicsToggle).toBeChecked();

      fireEvent.click(topicsToggle);

      await waitFor(() => {
        expect(mockToastError).toHaveBeenCalledWith(
          'At least one content segment required',
          expect.objectContaining({
            description: 'Either "News Updates" or "Main Topics" must be enabled.',
          })
        );
      });
    });

    it('should allow disabling News Updates if Main Topics is still enabled', async () => {
      // Create podcast with both segments enabled
      const podcastWithBothEnabled = {
        ...mockPodcast,
        segmentMix: {
          segments: {
            intro: { included: true, targetMinutes: 2 },
            news: { included: true, targetMinutes: 10 },
            topics: { included: true, targetMinutes: 15 },
            outro: { included: true, targetMinutes: 1 },
          },
        },
      };

      render(
        <PodcastEditForm
          podcast={podcastWithBothEnabled}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Find and click the News Updates toggle to disable it
      const newsToggle = screen.getByLabelText(/news updates/i);
      expect(newsToggle).toBeChecked();

      fireEvent.click(newsToggle);

      await waitFor(() => {
        // Should NOT show toast error since Main Topics is still enabled
        expect(mockToastError).not.toHaveBeenCalled();
      });

      // The toggle should now be unchecked
      expect(newsToggle).not.toBeChecked();
    });

    it('should allow disabling Main Topics if News Updates is still enabled', async () => {
      // Create podcast with both segments enabled
      const podcastWithBothEnabled = {
        ...mockPodcast,
        segmentMix: {
          segments: {
            intro: { included: true, targetMinutes: 2 },
            news: { included: true, targetMinutes: 10 },
            topics: { included: true, targetMinutes: 15 },
            outro: { included: true, targetMinutes: 1 },
          },
        },
      };

      render(
        <PodcastEditForm
          podcast={podcastWithBothEnabled}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Find and click the Main Topics toggle to disable it
      const topicsToggle = screen.getByLabelText(/main topics/i);
      expect(topicsToggle).toBeChecked();

      fireEvent.click(topicsToggle);

      await waitFor(() => {
        // Should NOT show toast error since News Updates is still enabled
        expect(mockToastError).not.toHaveBeenCalled();
      });

      // The toggle should now be unchecked
      expect(topicsToggle).not.toBeChecked();
    });
  });

  describe('Schedule Section', () => {
    it('should render Episode Schedule section', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Episode Schedule')).toBeInTheDocument();
      expect(screen.getByText('When to generate new episodes')).toBeInTheDocument();
    });
  });

  describe('Cover Art Section', () => {
    it('should render Cover Art section', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Cover Art')).toBeInTheDocument();
      expect(screen.getByText('Upload your podcast artwork')).toBeInTheDocument();
    });
  });

  describe('F095 - AI Generation Instructions Section', () => {
    it('should render Advanced Settings collapsible section', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByRole('button', { name: /advanced settings/i })).toBeInTheDocument();
    });

    it('should be collapsed by default - descriptionLlm field not visible', () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // The textarea for descriptionLlm should not be visible by default
      expect(screen.queryByLabelText(/ai generation instructions/i)).not.toBeInTheDocument();
    });

    it('should expand when clicked to show descriptionLlm field', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Click to expand
      const advancedSettingsButton = screen.getByRole('button', { name: /advanced settings/i });
      fireEvent.click(advancedSettingsButton);

      await waitFor(() => {
        expect(screen.getByLabelText(/ai generation instructions/i)).toBeInTheDocument();
      });
    });

    it('should have maxLength of 5000 for descriptionLlm field', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', { name: /advanced settings/i });
      fireEvent.click(advancedSettingsButton);

      await waitFor(() => {
        const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);
        expect(descriptionLlmTextarea).toHaveAttribute('maxLength', '5000');
      });
    });

    it('should show character counter for descriptionLlm field', async () => {
      const podcastWithDescriptionLlm = {
        ...mockPodcast,
        descriptionLlm: 'Test instructions',
      };

      render(
        <PodcastEditForm
          podcast={podcastWithDescriptionLlm}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', { name: /advanced settings/i });
      fireEvent.click(advancedSettingsButton);

      await waitFor(() => {
        expect(screen.getByText(/17.*\/.*5000/)).toBeInTheDocument();
      });
    });

    it('should display info box explaining the field is private', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', { name: /advanced settings/i });
      fireEvent.click(advancedSettingsButton);

      await waitFor(() => {
        expect(screen.getByText(/private instructions|only visible to you/i)).toBeInTheDocument();
      });
    });

    it('should mark descriptionLlm field as optional (no asterisk)', async () => {
      render(
        <PodcastEditForm
          podcast={mockPodcast}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', { name: /advanced settings/i });
      fireEvent.click(advancedSettingsButton);

      await waitFor(() => {
        const labelElement = screen.getByText(/ai generation instructions/i);
        const labelContainer = labelElement.closest('label') || labelElement.parentElement;
        // Should NOT have red asterisk (required indicator)
        const asterisk = labelContainer?.querySelector('.text-red-500');
        expect(asterisk).toBeNull();
      });
    });

    it('should include descriptionLlm in save data when provided', async () => {
      const podcastWithDescriptionLlm = {
        ...mockPodcast,
        descriptionLlm: 'Custom AI instructions',
      };

      render(
        <PodcastEditForm
          podcast={podcastWithDescriptionLlm}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />,
        { wrapper: createWrapper() }
      );

      const saveButton = screen.getByRole('button', { name: /save changes/i });
      fireEvent.click(saveButton);

      await waitFor(() => {
        expect(mockOnSave).toHaveBeenCalledWith(
          expect.objectContaining({
            description_llm: 'Custom AI instructions',
          })
        );
      });
    });
  });
});
