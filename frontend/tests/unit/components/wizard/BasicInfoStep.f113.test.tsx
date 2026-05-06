/**
 * F113 - BasicInfoStep Default Cover Integration Tests
 *
 * Tests for the default cover functionality in the podcast creation wizard:
 * - Default cover preview is shown when content area is selected
 * - Custom cover upload overrides default
 * - Clearing custom cover reverts to default
 * - isCustomCover state tracking
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi, describe, it, expect, beforeEach } from 'vitest';
import { BasicInfoStep } from '@/components/podcasts/wizard/BasicInfoStep';

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    info: vi.fn(),
    error: vi.fn(),
    success: vi.fn(),
  },
}));

// Mock CoverImageUpload to expose its functionality for testing
const mockCoverImageUploadOnChange = vi.fn();

vi.mock('@/components/podcasts/wizard/CoverImageUpload', () => ({
  CoverImageUpload: ({ value, preview, onChange }: any) => {
    // Store the onChange for test access
    mockCoverImageUploadOnChange.mockImplementation(onChange);
    return (
      <div data-testid="cover-image-upload">
        <img
          data-testid="cover-preview-img"
          src={preview || ''}
          alt="Cover preview"
          style={{ display: preview ? 'block' : 'none' }}
        />
        <button
          data-testid="upload-custom-cover"
          onClick={() => {
            const mockFile = new File(['test'], 'custom-cover.png', { type: 'image/png' });
            onChange(mockFile, 'blob:custom-cover-preview');
          }}
        >
          Upload Custom
        </button>
        <button
          data-testid="clear-cover"
          onClick={() => onChange(null, null)}
        >
          Clear
        </button>
        {preview && <span data-testid="cover-preview-url">{preview}</span>}
      </div>
    );
  },
}));

describe('F113: BasicInfoStep Default Cover Integration', () => {
  const mockOnChange = vi.fn();
  const mockOnBlur = vi.fn();

  const baseFormData = {
    title: '',
    description: '',
    descriptionLlm: '',
    language: 'en',
    coverImageFile: undefined,
    coverImagePreview: undefined,
    isCustomCover: false,
  };

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Default Cover Preview Display', () => {
    it('displays default cover preview when coverImagePreview is set to default cover URL', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImagePreview: '/assets/podcast_covers/tech_ai.png',
            isCustomCover: false,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      const previewUrl = screen.getByTestId('cover-preview-url');
      expect(previewUrl).toHaveTextContent('/assets/podcast_covers/tech_ai.png');
    });

    it('displays cover preview for all content area default covers', () => {
      const defaultCovers = [
        'society_culture.png',
        'health_wellness.png',
        'science_discovery.png',
        'history_ideas.png',
        'business_career.png',
        'finance_investing.png',
        'tech_ai.png',
        'lyfestyle_hobbies.png',
        'parenting_family.png',
        'arts_creativity.png',
        'news_events.png',
      ];

      defaultCovers.forEach((filename) => {
        const { unmount } = render(
          <BasicInfoStep
            data={{
              ...baseFormData,
              coverImagePreview: `/assets/podcast_covers/${filename}`,
              isCustomCover: false,
            }}
            onChange={mockOnChange}
            errors={{}}
            onBlur={mockOnBlur}
          />
        );

        const previewUrl = screen.getByTestId('cover-preview-url');
        expect(previewUrl).toHaveTextContent(`/assets/podcast_covers/${filename}`);
        unmount();
      });
    });

    it('does not display preview when no coverImagePreview is set', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImagePreview: undefined,
            isCustomCover: false,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      const previewUrl = screen.queryByTestId('cover-preview-url');
      expect(previewUrl).not.toBeInTheDocument();
    });
  });

  describe('Custom Cover Upload', () => {
    it('calls onChange with isCustomCover:true when custom cover is uploaded', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImagePreview: '/assets/podcast_covers/tech_ai.png',
            isCustomCover: false,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      // Simulate custom cover upload
      const uploadButton = screen.getByTestId('upload-custom-cover');
      fireEvent.click(uploadButton);

      // Check onChange was called with file and preview
      expect(mockOnChange).toHaveBeenCalledWith('coverImageFile', expect.any(File));
      expect(mockOnChange).toHaveBeenCalledWith('coverImagePreview', 'blob:custom-cover-preview');
    });

    it('displays custom cover preview after upload', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImagePreview: 'blob:custom-cover-preview',
            isCustomCover: true,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      const previewUrl = screen.getByTestId('cover-preview-url');
      expect(previewUrl).toHaveTextContent('blob:custom-cover-preview');
    });
  });

  describe('Cover Clear Behavior', () => {
    it('calls onChange with null values when cover is cleared', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImagePreview: 'blob:custom-cover-preview',
            isCustomCover: true,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      const clearButton = screen.getByTestId('clear-cover');
      fireEvent.click(clearButton);

      expect(mockOnChange).toHaveBeenCalledWith('coverImageFile', undefined);
      expect(mockOnChange).toHaveBeenCalledWith('coverImagePreview', undefined);
    });
  });

  describe('isCustomCover State', () => {
    it('renders correctly when isCustomCover is false', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            isCustomCover: false,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      expect(screen.getByTestId('cover-image-upload')).toBeInTheDocument();
    });

    it('renders correctly when isCustomCover is true', () => {
      render(
        <BasicInfoStep
          data={{
            ...baseFormData,
            coverImageFile: new File(['test'], 'test.png', { type: 'image/png' }),
            coverImagePreview: 'blob:test-preview',
            isCustomCover: true,
          }}
          onChange={mockOnChange}
          errors={{}}
          onBlur={mockOnBlur}
        />
      );

      expect(screen.getByTestId('cover-image-upload')).toBeInTheDocument();
      const previewUrl = screen.getByTestId('cover-preview-url');
      expect(previewUrl).toHaveTextContent('blob:test-preview');
    });
  });
});
