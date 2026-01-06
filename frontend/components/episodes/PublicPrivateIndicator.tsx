/**
 * F025: PublicPrivateIndicator Component
 * Visual indicator showing episode's public/private status
 */

'use client';

import { Globe, Lock } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface PublicPrivateIndicatorProps {
  isPublic: boolean;
  /** F025: Timestamp when the episode was made public */
  publicPublishedDate?: string | null;
  variant?: 'default' | 'compact' | 'detailed';
  className?: string;
}

export function PublicPrivateIndicator({
  isPublic,
  publicPublishedDate,
  variant = 'default',
  className,
}: PublicPrivateIndicatorProps) {
  // Format published date for display
  const formatPublishedDate = (dateString: string | null | undefined): string => {
    if (!dateString) return 'Not published';

    try {
      const date = new Date(dateString);
      return `Published on ${date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })}`;
    } catch (error) {
      return 'Not published';
    }
  };
  if (variant === 'compact') {
    return (
      <Badge
        variant={isPublic ? 'default' : 'secondary'}
        className={cn('gap-1', className)}
        role="status"
        aria-label={isPublic ? 'Episode is public' : 'Episode is private'}
      >
        {isPublic ? (
          <>
            <Globe className="h-3 w-3" aria-hidden="true" />
            Public
          </>
        ) : (
          <>
            <Lock className="h-3 w-3" aria-hidden="true" />
            Private
          </>
        )}
      </Badge>
    );
  }

  if (variant === 'detailed') {
    const dateText = isPublic ? formatPublishedDate(publicPublishedDate) : 'Not published';

    return (
      <div
        className={cn(
          'flex items-center gap-2 rounded-md border px-3 py-2',
          isPublic ? 'border-green-200 bg-green-50' : 'border-gray-200 bg-gray-50',
          className
        )}
        role="status"
        aria-label={isPublic ? `Episode is public. ${dateText}` : `Episode is private. ${dateText}`}
      >
        {isPublic ? (
          <>
            <Globe className="h-4 w-4 text-green-600" aria-hidden="true" />
            <div>
              <div className="text-sm font-medium text-green-900">Public Episode</div>
              <div className="text-xs text-green-700">{dateText}</div>
            </div>
          </>
        ) : (
          <>
            <Lock className="h-4 w-4 text-gray-600" aria-hidden="true" />
            <div>
              <div className="text-sm font-medium text-gray-900">Private Episode</div>
              <div className="text-xs text-gray-700">{dateText}</div>
            </div>
          </>
        )}
      </div>
    );
  }

  // Default variant
  const dateText = isPublic ? formatPublishedDate(publicPublishedDate) : 'Not published';

  return (
    <div
      className={cn('flex items-center gap-2', className)}
      role="status"
      aria-label={isPublic ? `Episode is public. ${dateText}` : `Episode is private. ${dateText}`}
    >
      {isPublic ? (
        <>
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-green-100">
            <Globe className="h-4 w-4 text-green-600" aria-hidden="true" />
          </div>
          <div>
            <div className="text-sm font-medium">Public</div>
            <div className="text-xs text-muted-foreground">{dateText}</div>
          </div>
        </>
      ) : (
        <>
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gray-100">
            <Lock className="h-4 w-4 text-gray-600" aria-hidden="true" />
          </div>
          <div>
            <div className="text-sm font-medium">Private</div>
            <div className="text-xs text-muted-foreground">{dateText}</div>
          </div>
        </>
      )}
    </div>
  );
}
