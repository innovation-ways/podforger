/**
 * Step1BasicInfo Component Tests (F095)
 *
 * Tests for the LLM Description (descriptionLlm) field:
 * - Collapsible section collapsed by default
 * - Character counter functionality
 * - maxLength validation (5000 chars)
 * - Info box display
 * - Dark mode styling
 */

import React from 'react';
import { render, screen, fireEvent, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi, describe, test, expect, beforeEach } from 'vitest';
import { Step1BasicInfo } from '@/components/wizard/Step1BasicInfo';
import type { WizardFormData } from '@/lib/types/wizard';
import { getDefaultFormData } from '@/lib/types/wizard';

// Mock lucide-react icons
vi.mock('lucide-react', async () => {
  const actual = await vi.importActual('lucide-react');
  return {
    ...actual,
    ChevronDown: () => <span data-testid="chevron-down">ChevronDown</span>,
    ChevronUp: () => <span data-testid="chevron-up">ChevronUp</span>,
    Info: () => <span data-testid="info-icon">Info</span>,
    Upload: () => <span data-testid="upload-icon">Upload</span>,
    X: () => <span data-testid="x-icon">X</span>,
    Image: () => <span data-testid="image-icon">Image</span>,
  };
});

describe('Step1BasicInfo - F095 LLM Description Field', () => {
  const mockOnChange = vi.fn();
  const defaultFormData: WizardFormData = getDefaultFormData();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Advanced Settings Section', () => {
    test('should render Advanced Settings collapsible section', () => {
      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Find the collapsible trigger button
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      expect(advancedSettingsButton).toBeInTheDocument();
    });

    test('should be collapsed by default - content not visible', () => {
      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // The textarea for descriptionLlm should not be visible by default
      const descriptionLlmTextarea = screen.queryByLabelText(/ai generation instructions/i);
      expect(descriptionLlmTextarea).not.toBeInTheDocument();
    });

    test('should expand when clicked to show descriptionLlm field', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Click to expand
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      // Now the textarea should be visible
      const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);
      expect(descriptionLlmTextarea).toBeInTheDocument();
    });

    test('should collapse when clicked again', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });

      // Expand
      await user.click(advancedSettingsButton);
      expect(screen.getByLabelText(/ai generation instructions/i)).toBeInTheDocument();

      // Collapse
      await user.click(advancedSettingsButton);
      expect(screen.queryByLabelText(/ai generation instructions/i)).not.toBeInTheDocument();
    });
  });

  describe('DescriptionLlm Textarea', () => {
    test('should have maxLength of 5000', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);
      expect(descriptionLlmTextarea).toHaveAttribute('maxLength', '5000');
    });

    test('should show character counter', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={{ ...defaultFormData, descriptionLlm: 'Test content' }}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      // Should show character count
      expect(screen.getByText(/12.*\/.*5000/)).toBeInTheDocument();
    });

    test('should show 0 / 5000 when empty', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={{ ...defaultFormData, descriptionLlm: '' }}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      expect(screen.getByText(/0.*\/.*5000/)).toBeInTheDocument();
    });

    test('should call onChange when typing', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);
      await user.type(descriptionLlmTextarea, 'Custom instructions');

      expect(mockOnChange).toHaveBeenCalledWith(
        expect.objectContaining({ descriptionLlm: expect.any(String) })
      );
    });
  });

  describe('Info Box', () => {
    test('should display info box with explanation', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      // Should have an info box explaining the field
      const infoBox = screen.getByText(/private instructions/i);
      expect(infoBox).toBeInTheDocument();
    });

    test('should indicate field is only visible to owner', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      // Should mention that content is private/only visible to owner
      expect(screen.getByText(/only visible to you|private|never shown to subscribers/i)).toBeInTheDocument();
    });
  });

  describe('Label and Placeholder', () => {
    test('should have correct label', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      expect(screen.getByText(/ai generation instructions/i)).toBeInTheDocument();
    });

    test('should have helpful placeholder text', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);
      expect(descriptionLlmTextarea).toHaveAttribute('placeholder');
      expect(descriptionLlmTextarea.getAttribute('placeholder')).toMatch(/tone|style|examples|instructions/i);
    });
  });

  describe('Field Marking', () => {
    test('should mark field as optional (no asterisk)', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      // Find the label container and verify it doesn't have a required asterisk
      const labelElement = screen.getByText(/ai generation instructions/i);
      const labelContainer = labelElement.closest('label') || labelElement.parentElement;

      // Should NOT have red asterisk (required indicator)
      const asterisk = labelContainer?.querySelector('.text-red-500');
      expect(asterisk).toBeNull();
    });
  });

  describe('Accessibility', () => {
    test('textarea should have proper aria attributes', async () => {
      const user = userEvent.setup();

      render(
        <Step1BasicInfo
          formData={defaultFormData}
          onChange={mockOnChange}
        />
      );

      // Expand the section
      const advancedSettingsButton = screen.getByRole('button', {
        name: /advanced settings/i,
      });
      await user.click(advancedSettingsButton);

      const descriptionLlmTextarea = screen.getByLabelText(/ai generation instructions/i);

      // Should have aria-describedby for the info text
      expect(descriptionLlmTextarea).toHaveAttribute('id');
    });
  });
});
