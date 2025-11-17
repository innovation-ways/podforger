/**
 * Content Area Card Component
 * Displays content area information with checkbox selection
 */

'use client';

import { useMemo } from 'react';
import { Card } from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import { ContentArea } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';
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
        <Checkbox
          checked={selected}
          disabled={disabled}
          onCheckedChange={() => !disabled && onSelect()}
          data-testid={`content-area-checkbox-${contentArea.contentAreaId}`}
          aria-label={`Select ${contentArea.name} content area`}
          className="mt-1"
        />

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
