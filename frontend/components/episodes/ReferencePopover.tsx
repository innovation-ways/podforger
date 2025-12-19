/**
 * ReferencePopover Component
 *
 * F093: Episode Segment Enhancement
 * Popover component for topic research references.
 * Shows source domain, title, and on hover/click displays:
 * - Full summary text
 * - "Article retrieved on [date]" footer
 */

'use client';

import { ExternalLink } from 'lucide-react';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import type { TopicReference } from '@/lib/types/episode';

interface ReferencePopoverProps {
  reference: TopicReference;
}

/**
 * Format date string for display
 */
function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

export function ReferencePopover({ reference }: ReferencePopoverProps) {
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          className="flex items-center gap-2 w-full text-left cursor-pointer hover:bg-muted/50 p-2 rounded transition-colors group"
          data-testid="reference-item"
          aria-label={`View details for ${reference.title}`}
        >
          <ExternalLink className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0" />
          <div className="flex-1 min-w-0">
            <span className="text-sm font-medium line-clamp-1 group-hover:text-primary transition-colors">
              {reference.title}
            </span>
            <span className="text-xs text-muted-foreground ml-2">
              {reference.source}
            </span>
          </div>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 p-4" side="right" align="start">
        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-sm leading-snug">
              {reference.title}
            </h4>
            <a
              href={reference.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-primary hover:underline flex items-center gap-1 mt-1"
              aria-label={`Open ${reference.title} in new tab`}
            >
              <span>{reference.source}</span>
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>

          {reference.summary && (
            <p className="text-sm text-muted-foreground leading-relaxed">
              {reference.summary}
            </p>
          )}

          <div className="text-xs text-muted-foreground pt-2 border-t">
            Article retrieved on {formatDate(reference.fetchedDate)}
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}
