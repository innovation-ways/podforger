/**
 * BasicInfoStep Component Tests
 *
 * Tests for the BasicInfoStep component in podcast creation wizard:
 * - Title field rendering and validation
 * - Description field rendering and validation
 * - AI Generation Instructions (descriptionLlm) field - F095
 * - Language selector
 * - Cover image upload
 * - Character counters
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi, describe, test, expect, beforeEach } from 'vitest';
import { BasicInfoStep } from '@/components/podcasts/wizard/BasicInfoStep';
import { toast } from 'sonner';

// Mock sonner toast
vi.mock('sonner', () => ({
  toast: {
    info: vi.fn(),
    error: vi.fn(),
    success: vi.fn(),
  },
}));

// Mock CoverImageUpload component
vi.mock('@/components/podcasts/wizard/CoverImageUpload', () => ({
  CoverImageUpload: ({ value, preview, onChange }: any) => (
    <div data-testid="cover-image-upload">
      <button
        data-testid="upload-button"
        onClick={() => onChange(null, null)}
      >
        Upload
      </button>
    </div>
  ),
}));

// Mock lucide-react icons
vi.mock('lucide-react', async () => {
  const actual = await vi.importActual('lucide-react');
  return {
    ...actual,
    Check: () => <span data-testid="check-icon">Check</span>,
  };
});

const mockFormData = {
  title: '',
  description: '',
  descriptionLlm: '',
  language: 'en',
  coverImageFile: undefined,
  coverImagePreview: undefined,
};

describe('BasicInfoStep', () => {
  const mockOnChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Title Field', () => {
    test('should render title input', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('title-input')).toBeInTheDocument();
    });

    test('should show character counter for title', () => {
      render(
        <BasicInfoStep
          data={{ ...mockFormData, title: 'Test Title' }}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('title-counter')).toHaveTextContent('10 / 100');
    });

    test('should call onChange when typing in title', async () => {
      const user = userEvent.setup();

      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const titleInput = screen.getByTestId('title-input');
      await user.type(titleInput, 'New Podcast');

      expect(mockOnChange).toHaveBeenCalledWith('title', expect.any(String));
    });

    test('should show error for title field', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{ title: 'Title is required' }}
        />
      );

      expect(screen.getByTestId('title-error')).toHaveTextContent('Title is required');
    });
  });

  describe('Description Field', () => {
    test('should render description textarea', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-input')).toBeInTheDocument();
    });

    test('should show character counter for description', () => {
      render(
        <BasicInfoStep
          data={{ ...mockFormData, description: 'A podcast about technology' }}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-counter')).toHaveTextContent('26 / 500');
    });

    test('should call onChange when typing in description', async () => {
      const user = userEvent.setup();

      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const descriptionInput = screen.getByTestId('description-input');
      await user.type(descriptionInput, 'A great podcast');

      expect(mockOnChange).toHaveBeenCalledWith('description', expect.any(String));
    });

    test('should show error for description field', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{ description: 'Description is required' }}
        />
      );

      expect(screen.getByTestId('description-error')).toHaveTextContent('Description is required');
    });
  });

  describe('AI Generation Instructions Field (descriptionLlm) - F095', () => {
    test('should render AI Generation Instructions textarea', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-llm-input')).toBeInTheDocument();
    });

    test('should render with correct label', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByText('AI Generation Instructions')).toBeInTheDocument();
    });

    test('should show hint text explaining the field', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByText(/private instructions for ai episode generation/i)).toBeInTheDocument();
      expect(screen.getByText(/only visible to you/i)).toBeInTheDocument();
      expect(screen.getByText(/never be shown to subscribers/i)).toBeInTheDocument();
    });

    test('should have maxLength of 5000', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const descriptionLlmInput = screen.getByTestId('description-llm-input');
      expect(descriptionLlmInput).toHaveAttribute('maxLength', '5000');
    });

    test('should show character counter', () => {
      render(
        <BasicInfoStep
          data={{ ...mockFormData, descriptionLlm: 'Test content' }}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-llm-counter')).toHaveTextContent('12 / 5000');
    });

    test('should show 0 / 5000 when empty', () => {
      render(
        <BasicInfoStep
          data={{ ...mockFormData, descriptionLlm: '' }}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-llm-counter')).toHaveTextContent('0 / 5000');
    });

    test('should handle undefined descriptionLlm gracefully', () => {
      render(
        <BasicInfoStep
          data={{ ...mockFormData, descriptionLlm: undefined }}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('description-llm-counter')).toHaveTextContent('0 / 5000');
    });

    test('should call onChange when typing in AI Generation Instructions', async () => {
      const user = userEvent.setup();

      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const descriptionLlmInput = screen.getByTestId('description-llm-input');
      await user.type(descriptionLlmInput, 'Focus on tech news');

      expect(mockOnChange).toHaveBeenCalledWith('descriptionLlm', expect.any(String));
    });

    test('should show error for descriptionLlm field', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{ descriptionLlm: 'Instructions too long' }}
        />
      );

      expect(screen.getByTestId('description-llm-error')).toHaveTextContent('Instructions too long');
    });

    test('should NOT have required asterisk (optional field)', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const label = screen.getByText('AI Generation Instructions');
      const labelParent = label.closest('label') || label.parentElement;

      // Check that there's no red asterisk (required indicator) in the label
      const asterisk = labelParent?.querySelector('.text-red-500');
      expect(asterisk).toBeNull();
    });

    test('should have helpful placeholder text', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const descriptionLlmInput = screen.getByTestId('description-llm-input');
      expect(descriptionLlmInput).toHaveAttribute('placeholder');
      expect(descriptionLlmInput.getAttribute('placeholder')).toMatch(/focus|tone|jargon/i);
    });
  });

  describe('Language Selector', () => {
    test('should render language selector', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('language-select')).toBeInTheDocument();
    });

    test('should default to English', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByText('English')).toBeInTheDocument();
    });
  });

  describe('Cover Image Upload', () => {
    test('should render cover image upload component', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('cover-image-upload')).toBeInTheDocument();
    });
  });

  describe('Wizard Step Container', () => {
    test('should render with correct test id', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      expect(screen.getByTestId('wizard-step-1')).toBeInTheDocument();
    });
  });

  describe('Field Order', () => {
    test('should render fields in correct order: Title, Description, AI Instructions, Language, Cover Image', () => {
      render(
        <BasicInfoStep
          data={mockFormData}
          onChange={mockOnChange}
          errors={{}}
        />
      );

      const container = screen.getByTestId('wizard-step-1');
      const children = Array.from(container.children);

      // Verify the order by checking text content of labels/headings
      const labels = children.map(child => child.textContent);

      // Title should come before Description
      const titleIndex = labels.findIndex(text => text?.includes('Podcast Title'));
      const descriptionIndex = labels.findIndex(text => text?.includes('Description') && !text?.includes('AI'));
      const aiInstructionsIndex = labels.findIndex(text => text?.includes('AI Generation Instructions'));
      const languageIndex = labels.findIndex(text => text?.includes('Language'));
      const coverImageIndex = labels.findIndex(text => text?.includes('Cover Image'));

      expect(titleIndex).toBeLessThan(descriptionIndex);
      expect(descriptionIndex).toBeLessThan(aiInstructionsIndex);
      expect(aiInstructionsIndex).toBeLessThan(languageIndex);
      expect(languageIndex).toBeLessThan(coverImageIndex);
    });
  });
});
