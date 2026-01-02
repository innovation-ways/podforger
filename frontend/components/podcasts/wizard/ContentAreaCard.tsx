/**
 * Content Area Card Component
 * Displays content area information with checkbox selection
 */

'use client';

import { useMemo } from 'react';
import { Card } from '@/components/ui/card';
import { ContentArea } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';
import { Check } from 'lucide-react';
import * as LucideIcons from 'lucide-react';

interface ContentAreaCardProps {
  contentArea: ContentArea;
  selected: boolean;
  disabled?: boolean;
  onSelect: () => void;
}

export function ContentAreaCard({ contentArea, selected, disabled, onSelect }: ContentAreaCardProps) {
  // Convert icon name (e.g., 'trending-up' -> 'TrendingUp') and memoize to avoid recreating on each render
  const IconComponent = useMemo(() => {
    const iconName = contentArea.iconName;
    if (!iconName) return LucideIcons.FileQuestion;

    // Convert kebab-case to PascalCase
    const pascalCase = iconName
      .split('-')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join('');

    return (LucideIcons as any)[pascalCase] || LucideIcons.FileQuestion;
  }, [contentArea.iconName]);

  return (
    <Card
      className={cn(
        'p-4 cursor-pointer transition-all',
        selected && 'border-primary ring-2 ring-primary',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      onClick={() => !disabled && onSelect()}
      data-testid={`content-area-card-${contentArea.contentAreaId}`}
    >
      <div className="flex items-start gap-3">
        {/* Native checkbox with visual overlay for E2E test compatibility */}
        <div className="relative mt-1">
          <input
            type="checkbox"
            checked={selected}
            disabled={disabled}
            onChange={() => !disabled && onSelect()}
            data-testid={`content-area-checkbox-${contentArea.contentAreaId}`}
            aria-label={`Select ${contentArea.name} content area`}
            className="absolute inset-0 w-5 h-5 opacity-0 cursor-pointer z-10"
          />
          <div
            className={cn(
              'w-5 h-5 rounded border-2 flex items-center justify-center transition-all pointer-events-none',
              selected ? 'bg-primary border-primary' : 'border-input bg-background',
              disabled && 'cursor-not-allowed opacity-50'
            )}
            aria-hidden="true"
          >
            {selected && <Check className="w-3 h-3 text-primary-foreground" />}
          </div>
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <IconComponent className="w-4 h-4 text-primary flex-shrink-0" />
            <h4 className="font-semibold text-sm">{contentArea.name}</h4>
          </div>
          <p className="text-xs text-muted-foreground line-clamp-2">
            {contentArea.description}
          </p>
        </div>
      </div>
    </Card>
  );
}
