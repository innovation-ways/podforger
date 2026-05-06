/**
 * ReviewStep Component Tests
 *
 * Tests for review step in podcast creation wizard:
 * - No Save as Draft button (removed)
 * - Create Podcast button functionality
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { vi, describe, test, expect, beforeEach } from 'vitest';
import { ReviewStep } from '@/components/podcasts/wizard/ReviewStep';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    back: vi.fn(),
  }),
}));

// Mock usePodcasts hooks
vi.mock('@/lib/hooks/usePodcasts', () => ({
  useCreatePodcast: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
  useUploadCoverImage: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}));

// Mock wizard API
vi.mock('@/lib/api/wizard-api', () => ({
  castersApi: {
    listReferences: vi.fn().mockResolvedValue({ casters: [], total: 0 }),
  },
  contentAreasApi: {
    list: vi.fn().mockResolvedValue({ contentAreas: [], total: 0 }),
  },
}));

const mockFormData = {
  title: 'Test Podcast',
  description: 'A test podcast description',
  descriptionLlm: '', // F095: AI Generation Instructions
  language: 'en',
  coverImageUrl: undefined,
  coverImageFile: undefined,
  coverImagePreview: undefined,
  targetDurationMinutes: 15,
  segmentMix: {
    includeIntro: true,
    includeNews: true,
    includeTopics: true,
    includeOutro: true,
  },
  episodeFrequency: 'weekly' as const,
  publicationSchedule: {
    dayOfWeek: 1,
    timeOfDay: '09:00',
  },
  hostCasterId: 1,
  guestCasterIds: [2, 3],
  contentAreaIds: [1, 2],
};

// Create a wrapper with QueryClientProvider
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

describe('ReviewStep', () => {
  const mockOnEditStep = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Action Buttons', () => {
    test('should render Create Podcast button', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('create-podcast-button')).toBeInTheDocument();
      expect(screen.getByText('Create Podcast')).toBeInTheDocument();
    });

    test('should NOT render Save as Draft button', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      // Save as Draft button should be removed
      expect(screen.queryByTestId('save-draft-button')).not.toBeInTheDocument();
      expect(screen.queryByText('Save as Draft')).not.toBeInTheDocument();
    });
  });

  describe('Review Sections', () => {
    test('should display Basic Information section', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Basic Information')).toBeInTheDocument();
      expect(screen.getByTestId('review-title')).toHaveTextContent('Test Podcast');
      expect(screen.getByTestId('review-description')).toHaveTextContent('A test podcast description');
    });

    test('should display AI Generation Instructions when provided - F095', () => {
      const dataWithLlmInstructions = {
        ...mockFormData,
        descriptionLlm: 'Focus on tech news with a conversational tone',
      };

      render(
        <ReviewStep data={dataWithLlmInstructions} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('AI Generation Instructions:')).toBeInTheDocument();
      expect(screen.getByTestId('review-description-llm')).toHaveTextContent('Focus on tech news with a conversational tone');
    });

    test('should NOT display AI Generation Instructions when empty - F095', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.queryByText('AI Generation Instructions:')).not.toBeInTheDocument();
      expect(screen.queryByTestId('review-description-llm')).not.toBeInTheDocument();
    });

    test('should NOT display AI Generation Instructions when undefined - F095', () => {
      const dataWithUndefinedLlm = {
        ...mockFormData,
        descriptionLlm: undefined,
      };

      render(
        <ReviewStep data={dataWithUndefinedLlm as any} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.queryByText('AI Generation Instructions:')).not.toBeInTheDocument();
      expect(screen.queryByTestId('review-description-llm')).not.toBeInTheDocument();
    });

    test('should display Episode Configuration section', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Episode Configuration')).toBeInTheDocument();
      expect(screen.getByTestId('review-duration')).toHaveTextContent('15 minutes');
      expect(screen.getByTestId('review-frequency')).toHaveTextContent('weekly');
    });

    test('should display Content Areas section', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Content Areas')).toBeInTheDocument();
    });

    test('should display Casters section', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByText('Casters')).toBeInTheDocument();
    });
  });

  describe('Edit Buttons', () => {
    test('should render edit button for Basic Info', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('edit-basic-info')).toBeInTheDocument();
    });

    test('should render edit button for Episode Config', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('edit-episode-config')).toBeInTheDocument();
    });

    test('should render edit button for Content Areas', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('edit-content-areas')).toBeInTheDocument();
    });

    test('should render edit button for Casters', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('edit-casters')).toBeInTheDocument();
    });
  });

  describe('Segments Display', () => {
    test('should display segment badges when enabled', () => {
      render(
        <ReviewStep data={mockFormData} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      expect(screen.getByTestId('review-segments')).toBeInTheDocument();
      // Should show Intro, News, Topics, Outro badges
      expect(screen.getByText('Intro')).toBeInTheDocument();
      expect(screen.getByText('News')).toBeInTheDocument();
      expect(screen.getByText('Topics')).toBeInTheDocument();
      expect(screen.getByText('Outro')).toBeInTheDocument();
    });

    test('should not display disabled segments', () => {
      const dataWithDisabledSegments = {
        ...mockFormData,
        segmentMix: {
          includeIntro: true,
          includeNews: false,
          includeTopics: true,
          includeOutro: false,
        },
      };

      render(
        <ReviewStep data={dataWithDisabledSegments} onEditStep={mockOnEditStep} />,
        { wrapper: createWrapper() }
      );

      // Should only show enabled segments
      expect(screen.getByText('Intro')).toBeInTheDocument();
      expect(screen.getByText('Topics')).toBeInTheDocument();
      // Should not show disabled segments
      const segments = screen.getByTestId('review-segments');
      expect(segments).not.toHaveTextContent('News');
      expect(segments).not.toHaveTextContent('Outro');
    });
  });
});
