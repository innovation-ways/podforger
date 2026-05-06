/**
 * NewsArticlePopover Component Tests
 *
 * F093: Episode Segment Enhancement
 * Tests for news article popover component.
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { NewsArticlePopover } from '@/components/episodes/NewsArticlePopover';
import type { NewsArticle } from '@/lib/types/episode';

const mockArticle: NewsArticle = {
  articleId: 501,
  title: 'AI Breakthrough in Medical Diagnosis',
  source: 'techcrunch.com',
  url: 'https://techcrunch.com/2025/12/15/ai-medical-diagnosis',
  author: 'Sarah Chen',
  publishedDate: '2025-12-15T08:00:00Z',
  summary: 'Researchers have developed a new AI system capable of diagnosing rare diseases with 95% accuracy.',
  articleOrder: 1,
};

describe('NewsArticlePopover', () => {
  describe('Trigger Button', () => {
    test('should render article item with title and source', () => {
      render(<NewsArticlePopover article={mockArticle} />);

      expect(screen.getByTestId('news-article-item')).toBeInTheDocument();
      expect(screen.getByText('AI Breakthrough in Medical Diagnosis')).toBeInTheDocument();
      expect(screen.getByText('techcrunch.com')).toBeInTheDocument();
    });

    test('should have accessible aria-label', () => {
      render(<NewsArticlePopover article={mockArticle} />);

      const button = screen.getByTestId('news-article-item');
      expect(button).toHaveAttribute('aria-label', expect.stringContaining('AI Breakthrough'));
    });

    test('should display newspaper icon', () => {
      render(<NewsArticlePopover article={mockArticle} />);

      // The Newspaper icon from lucide-react should be rendered as SVG
      const button = screen.getByTestId('news-article-item');
      const svg = button.querySelector('svg');
      expect(svg).toBeInTheDocument();
    });
  });

  describe('Popover Content', () => {
    test('should show popover on click', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
      });
    });

    test('should display title in popover', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        // The title should appear twice - once in trigger, once in popover
        const titles = screen.getAllByText('AI Breakthrough in Medical Diagnosis');
        expect(titles.length).toBeGreaterThanOrEqual(2);
      });
    });

    test('should display author in popover', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByText(/by Sarah Chen/)).toBeInTheDocument();
      });
    });

    test('should display summary in popover', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByText(/Researchers have developed/)).toBeInTheDocument();
      });
    });

    test('should display published date in popover', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByText(/Published on December 15, 2025/)).toBeInTheDocument();
      });
    });

    test('should have external link with correct attributes', async () => {
      render(<NewsArticlePopover article={mockArticle} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        const link = screen.getByRole('link');
        expect(link).toHaveAttribute('href', 'https://techcrunch.com/2025/12/15/ai-medical-diagnosis');
        expect(link).toHaveAttribute('target', '_blank');
        expect(link).toHaveAttribute('rel', expect.stringContaining('noopener'));
        expect(link).toHaveAttribute('rel', expect.stringContaining('noreferrer'));
      });
    });
  });

  describe('Edge Cases', () => {
    test('should handle missing author', async () => {
      const articleWithoutAuthor: NewsArticle = {
        ...mockArticle,
        author: null,
      };

      render(<NewsArticlePopover article={articleWithoutAuthor} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        expect(screen.queryByText(/^by/)).not.toBeInTheDocument();
      });
    });

    test('should handle missing summary', async () => {
      const articleWithoutSummary: NewsArticle = {
        ...mockArticle,
        summary: null,
      };

      render(<NewsArticlePopover article={articleWithoutSummary} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByRole('dialog')).toBeInTheDocument();
        expect(screen.queryByText(/Researchers have developed/)).not.toBeInTheDocument();
      });
    });

    test('should handle missing published date', async () => {
      const articleWithoutDate: NewsArticle = {
        ...mockArticle,
        publishedDate: null,
      };

      render(<NewsArticlePopover article={articleWithoutDate} />);

      fireEvent.click(screen.getByTestId('news-article-item'));

      await waitFor(() => {
        expect(screen.getByText(/Published on Unknown date/)).toBeInTheDocument();
      });
    });

    test('should handle long titles with line-clamp', () => {
      const articleWithLongTitle: NewsArticle = {
        ...mockArticle,
        title: 'This is an extremely long article title that should be truncated in the trigger button display using CSS line-clamp property for better UX',
      };

      render(<NewsArticlePopover article={articleWithLongTitle} />);

      const titleSpan = screen.getByText(/This is an extremely long article title/);
      expect(titleSpan.className).toContain('line-clamp-1');
    });
  });
});
