/**
 * ReferencePopover Component Tests
 *
 * F093: Episode Segment Enhancement
 * Tests for topic research reference popover component.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { ReferencePopover } from '@/components/episodes/ReferencePopover';
import type { TopicReference } from '@/lib/types/episode';

const mockReference: TopicReference = {
  resultId: 101,
  title: 'The Hidden Health Costs of Energy Drinks',
  source: 'healthline.com',
  url: 'https://www.healthline.com/nutrition/energy-drinks',
  summary: 'Energy drinks have been linked to several health concerns including heart palpitations, anxiety, and sleep disturbances.',
  fetchedDate: '2025-12-17T10:30:00Z',
  relevanceScore: 85,
};

describe('ReferencePopover', () => {
  describe('Trigger Button', () => {
    test('should render reference item with title and source', () => {
      render(<ReferencePopover reference={mockReference} />);

      expect(screen.getByTestId('reference-item')).toBeInTheDocument();
      expect(screen.getByText('The Hidden Health Costs of Energy Drinks')).toBeInTheDocument();
      expect(screen.getByText('healthline.com')).toBeInTheDocument();
    });

    test('should have accessible aria-label', () => {
      render(<ReferencePopover reference={mockReference} />);

      const button = screen.getByTestId('reference-item');
      expect(button).toHaveAttribute('aria-label', expect.stringContaining('The Hidden Health Costs of Energy Drinks'));
    });

    test('should apply hover styles correctly', () => {
      render(<ReferencePopover reference={mockReference} />);

      const button = screen.getByTestId('reference-item');
      expect(button.className).toContain('hover:bg-muted/50');
    });
  });

  describe('Popover Content', () => {
    test('should show popover on click', async () => {
      render(<ReferencePopover reference={mockReference} />);

      const button = screen.getByTestId('reference-item');
      fireEvent.click(button);

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });
    });

    test('should display title in popover', async () => {
      render(<ReferencePopover reference={mockReference} />);

      fireEvent.click(screen.getByTestId('reference-item'));

      await waitFor(() => {
        // The title should appear twice - once in trigger, once in popover
        const titles = screen.getAllByText('The Hidden Health Costs of Energy Drinks');
        expect(titles.length).toBeGreaterThanOrEqual(2);
      });
    });

    test('should display summary in popover', async () => {
      render(<ReferencePopover reference={mockReference} />);

      fireEvent.click(screen.getByTestId('reference-item'));

      await waitFor(() => {
        expect(screen.getByText(/Energy drinks have been linked/)).toBeInTheDocument();
      });
    });

    test('should display fetched date in popover', async () => {
      render(<ReferencePopover reference={mockReference} />);

      fireEvent.click(screen.getByTestId('reference-item'));

      await waitFor(() => {
        expect(screen.getByText(/Article retrieved on December 17, 2025/)).toBeInTheDocument();
      });
    });

    test('should have external link with correct attributes', async () => {
      render(<ReferencePopover reference={mockReference} />);

      fireEvent.click(screen.getByTestId('reference-item'));

      await waitFor(() => {
        const link = screen.getByRole('link');
        expect(link).toHaveAttribute('href', 'https://www.healthline.com/nutrition/energy-drinks');
        expect(link).toHaveAttribute('target', '_blank');
        expect(link).toHaveAttribute('rel', expect.stringContaining('noopener'));
        expect(link).toHaveAttribute('rel', expect.stringContaining('noreferrer'));
      });
    });
  });

  describe('Edge Cases', () => {
    test('should handle missing summary', async () => {
      const refWithoutSummary: TopicReference = {
        ...mockReference,
        summary: null,
      };

      render(<ReferencePopover reference={refWithoutSummary} />);

      fireEvent.click(screen.getByTestId('reference-item'));

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        // Should not crash, summary section should not be visible
        expect(screen.queryByText(/Energy drinks/)).not.toBeInTheDocument();
      });
    });

    test('should handle long titles with line-clamp', () => {
      const refWithLongTitle: TopicReference = {
        ...mockReference,
        title: 'This is an extremely long title that should be truncated in the trigger button display using CSS line-clamp property',
      };

      render(<ReferencePopover reference={refWithLongTitle} />);

      const titleSpan = screen.getByText(/This is an extremely long title/);
      expect(titleSpan.className).toContain('line-clamp-1');
    });
  });
});
