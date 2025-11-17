/**
 * ContentAreaChipSelector Component Tests (F058)
 *
 * Tests for content area selector with max 5 enforcement:
 * - Selected chips display
 * - Available chips display
 * - Max 5 selection enforcement
 * - Add/remove functionality
 * - Tooltip on max reached
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi } from 'vitest';
import { ContentAreaChipSelector } from '@/components/podcasts/ContentAreaChipSelector';

const mockContentAreas = [
  { content_area_id: 1, name: 'Technology', slug: 'technology', icon_name: '🔬' },
  { content_area_id: 2, name: 'Business', slug: 'business', icon_name: '💼' },
  { content_area_id: 3, name: 'Sports', slug: 'sports', icon_name: '⚽' },
  { content_area_id: 4, name: 'Entertainment', slug: 'entertainment', icon_name: '🎬' },
  { content_area_id: 5, name: 'Health', slug: 'health', icon_name: '🏥' },
  { content_area_id: 6, name: 'Politics', slug: 'politics', icon_name: '🏛️' },
  { content_area_id: 7, name: 'Science', slug: 'science', icon_name: '🧪' },
];

describe('ContentAreaChipSelector', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('🔴 RED: Basic Rendering', () => {
    test('should render selected chips section', () => {
      // Arrange
      const selectedIds = [1, 2];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText(/selected/i)).toBeInTheDocument();
      expect(screen.getByText(/2\/5/i)).toBeInTheDocument(); // Counter
    });

    test('should render available chips section', () => {
      // Arrange
      const selectedIds = [1];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText(/available/i)).toBeInTheDocument();
    });

    test('should display selected chips with checkmark', () => {
      // Arrange
      const selectedIds = [1, 2];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText('Technology')).toBeInTheDocument();
      expect(screen.getByText('Business')).toBeInTheDocument();

      // Should have remove buttons (X icons)
      const removeButtons = screen.getAllByRole('button', { name: /remove/i });
      expect(removeButtons.length).toBe(2);
    });

    test('should display available chips', () => {
      // Arrange
      const selectedIds = [1, 2];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText('Sports')).toBeInTheDocument();
      expect(screen.getByText('Entertainment')).toBeInTheDocument();
      expect(screen.getByText('Health')).toBeInTheDocument();
    });

    test('should display icons for all chips', () => {
      // Arrange
      const selectedIds = [1];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText('🔬')).toBeInTheDocument(); // Technology
      expect(screen.getByText('💼')).toBeInTheDocument(); // Business
    });
  });

  describe('🔴 RED: Max 5 Enforcement', () => {
    test('should disable available chips when 5 selected', () => {
      // Arrange
      const selectedIds = [1, 2, 3, 4, 5]; // 5 selected

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      const availableChips = screen.getAllByRole('button').filter((btn) =>
        btn.textContent?.includes('Politics') || btn.textContent?.includes('Science')
      );
      availableChips.forEach((chip) => {
        expect(chip).toBeDisabled();
      });
    });

    test('should NOT disable available chips when less than 5 selected', () => {
      // Arrange
      const selectedIds = [1, 2, 3]; // 3 selected

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      const sportsChip = screen.getByText('Sports').closest('button');
      expect(sportsChip).not.toBeDisabled();
    });

    test('should show tooltip when hovering over disabled chip', async () => {
      // Arrange
      const selectedIds = [1, 2, 3, 4, 5]; // 5 selected

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      const politicsChip = screen.getByText('Politics').closest('button');
      if (politicsChip) {
        fireEvent.mouseEnter(politicsChip);
      }

      // Assert
      expect(await screen.findByText(/maximum 5 content areas/i)).toBeInTheDocument();
    });

    test('should display counter showing selected/max', () => {
      // Arrange
      const selectedIds = [1, 2, 3]; // 3 selected

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      expect(screen.getByText(/3\/5 selected/i)).toBeInTheDocument();
    });
  });

  describe('🔴 RED: Add/Remove Functionality', () => {
    test('should call onChange when adding a chip', () => {
      // Arrange
      const selectedIds = [1];
      const onChange = vi.fn();

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={onChange}
          maxAreas={5}
        />
      );

      const businessChip = screen.getByText('Business').closest('button');
      if (businessChip) {
        fireEvent.click(businessChip);
      }

      // Assert
      expect(onChange).toHaveBeenCalledWith([1, 2]); // Added Business (id: 2)
    });

    test('should call onChange when removing a chip', () => {
      // Arrange
      const selectedIds = [1, 2];
      const onChange = vi.fn();

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={onChange}
          maxAreas={5}
        />
      );

      // Find and click remove button for Technology
      const removeButtons = screen.getAllByRole('button', { name: /remove/i });
      fireEvent.click(removeButtons[0]);

      // Assert
      expect(onChange).toHaveBeenCalledWith([2]); // Removed Technology (id: 1)
    });

    test('should NOT add chip when max reached', () => {
      // Arrange
      const selectedIds = [1, 2, 3, 4, 5]; // 5 selected (max)
      const onChange = vi.fn();

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={onChange}
          maxAreas={5}
        />
      );

      const politicsChip = screen.getByText('Politics').closest('button');
      if (politicsChip) {
        fireEvent.click(politicsChip);
      }

      // Assert
      expect(onChange).not.toHaveBeenCalled(); // Should not allow adding 6th
    });

    test('should allow adding after removing when at max', () => {
      // Arrange
      const selectedIds = [1, 2, 3, 4, 5]; // 5 selected (max)
      const onChange = vi.fn();

      // Act
      const { rerender } = render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={onChange}
          maxAreas={5}
        />
      );

      // Remove one
      const removeButtons = screen.getAllByRole('button', { name: /remove/i });
      fireEvent.click(removeButtons[0]); // Remove first selected

      // Rerender with updated selection
      rerender(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={[2, 3, 4, 5]} // 4 selected now
          onChange={onChange}
          maxAreas={5}
        />
      );

      // Now add Politics (should work)
      const politicsChip = screen.getByText('Politics').closest('button');
      expect(politicsChip).not.toBeDisabled();
    });
  });

  describe('🔴 RED: Accessibility', () => {
    test('should have proper ARIA labels for chips', () => {
      // Arrange
      const selectedIds = [1];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      const techChip = screen.getByText('Technology').closest('button');
      expect(techChip).toHaveAttribute('aria-label');
    });

    test('should have proper role for chip buttons', () => {
      // Arrange
      const selectedIds = [1];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert
      const chips = screen.getAllByRole('button');
      expect(chips.length).toBeGreaterThan(0);
    });

    test('should be keyboard navigable', () => {
      // Arrange
      const selectedIds = [1];

      // Act
      render(
        <ContentAreaChipSelector
          allContentAreas={mockContentAreas}
          selectedIds={selectedIds}
          onChange={vi.fn()}
          maxAreas={5}
        />
      );

      // Assert - All chips should be buttons (keyboard accessible)
      const chips = screen.getAllByRole('button');
      chips.forEach((chip) => {
        expect(chip.tagName).toBe('BUTTON');
      });
    });
  });
});
