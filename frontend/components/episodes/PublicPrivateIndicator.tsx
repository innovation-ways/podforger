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
  variant?: 'default' | 'compact' | 'detailed';
  className?: string;
}

export function PublicPrivateIndicator({
  isPublic,
  variant = 'default',
  className,
}: PublicPrivateIndicatorProps) {
  if (variant === 'compact') {
    return (
      <Badge
        variant={isPublic ? 'default' : 'secondary'}
        className={cn('gap-1', className)}
      >
        {isPublic ? (
          <>
            <Globe className="h-3 w-3" />
            Public
          </>
        ) : (
          <>
            <Lock className="h-3 w-3" />
            Private
          </>
        )}
      </Badge>
    );
  }

  if (variant === 'detailed') {
    return (
      <div
        className={cn(
          'flex items-center gap-2 rounded-md border px-3 py-2',
          isPublic ? 'border-green-200 bg-green-50' : 'border-gray-200 bg-gray-50',
          className
        )}
      >
        {isPublic ? (
          <>
            <Globe className="h-4 w-4 text-green-600" />
            <div>
              <div className="text-sm font-medium text-green-900">Public Episode</div>
              <div className="text-xs text-green-700">Visible to all users</div>
            </div>
          </>
        ) : (
          <>
            <Lock className="h-4 w-4 text-gray-600" />
            <div>
              <div className="text-sm font-medium text-gray-900">Private Episode</div>
              <div className="text-xs text-gray-700">Only visible to you</div>
            </div>
          </>
        )}
      </div>
    );
  }

  // Default variant
  return (
    <div className={cn('flex items-center gap-2', className)}>
      {isPublic ? (
        <>
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-green-100">
            <Globe className="h-4 w-4 text-green-600" />
          </div>
          <div>
            <div className="text-sm font-medium">Public</div>
            <div className="text-xs text-muted-foreground">Visible to all users</div>
          </div>
        </>
      ) : (
        <>
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gray-100">
            <Lock className="h-4 w-4 text-gray-600" />
          </div>
          <div>
            <div className="text-sm font-medium">Private</div>
            <div className="text-xs text-muted-foreground">Only visible to you</div>
          </div>
        </>
      )}
    </div>
  );
}
