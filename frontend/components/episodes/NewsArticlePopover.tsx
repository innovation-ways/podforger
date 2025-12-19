/**
 * NewsArticlePopover Component
 *
 * F093: Episode Segment Enhancement
 * Popover component for news segment articles.
 * Shows source domain, title, and on hover/click displays:
 * - Article summary/description
 * - Author (if available)
 * - "Published on [date]" footer
 */

'use client';

import { Newspaper, ExternalLink } from 'lucide-react';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import type { NewsArticle } from '@/lib/types/episode';

interface NewsArticlePopoverProps {
  article: NewsArticle;
}

/**
 * Format date string for display
 */
function formatDate(dateStr: string | null): string {
  if (!dateStr) return 'Unknown date';
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

export function NewsArticlePopover({ article }: NewsArticlePopoverProps) {
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          className="flex items-center gap-2 w-full text-left cursor-pointer hover:bg-muted/50 p-2 rounded transition-colors group"
          data-testid="news-article-item"
          aria-label={`View details for ${article.title}`}
        >
          <Newspaper className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0" />
          <div className="flex-1 min-w-0">
            <span className="text-sm font-medium line-clamp-1 group-hover:text-primary transition-colors">
              {article.title}
            </span>
            <span className="text-xs text-muted-foreground ml-2">
              {article.source}
            </span>
          </div>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 p-4" side="right" align="start">
        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-sm leading-snug">
              {article.title}
            </h4>
            <div className="flex items-center gap-2 mt-1 flex-wrap">
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-primary hover:underline flex items-center gap-1"
                aria-label={`Open ${article.title} in new tab`}
              >
                <span>{article.source}</span>
                <ExternalLink className="h-3 w-3" />
              </a>
              {article.author && (
                <span className="text-xs text-muted-foreground">
                  by {article.author}
                </span>
              )}
            </div>
          </div>

          {article.summary && (
            <p className="text-sm text-muted-foreground leading-relaxed">
              {article.summary}
            </p>
          )}

          <div className="text-xs text-muted-foreground pt-2 border-t">
            Published on {formatDate(article.publishedDate)}
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}
