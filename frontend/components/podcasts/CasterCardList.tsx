/**
 * CasterCardList Component (F058)
 *
 * Container for caster selection with multi-select support
 * Features: Loading states, empty state, grid layout
 */

'use client';

import { Users } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';
import { CasterCard } from './CasterCard';
import { useCasters } from '@/lib/hooks/useCasters';

interface CasterCardListProps {
  selectedIds: number[];
  onChange: (ids: number[]) => void;
  maxSelection?: number;
}

export function CasterCardList({
  selectedIds,
  onChange,
  maxSelection,
}: CasterCardListProps) {
  const { data: casters, isLoading, error } = useCasters();

  const handleToggle = (casterId: number) => {
    const isCurrentlySelected = selectedIds.includes(casterId);

    if (isCurrentlySelected) {
      // Remove from selection
      onChange(selectedIds.filter((id) => id !== casterId));
    } else {
      // Add to selection (check max limit)
      if (maxSelection && selectedIds.length >= maxSelection) {
        // Don't allow more selections
        return;
      }
      onChange([...selectedIds, casterId]);
    }
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <Skeleton key={i} className="h-48 w-full" />
        ))}
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="p-8 text-center">
        <Users className="w-12 h-12 mx-auto mb-3 text-slate-300 dark:text-slate-700" />
        <p className="text-slate-600 dark:text-slate-400 mb-2">
          Failed to load casters
        </p>
        <p className="text-sm text-slate-500 dark:text-slate-500">
          {error instanceof Error ? error.message : 'Unknown error'}
        </p>
      </div>
    );
  }

  // Handle response object or direct array
  const casterItems = (casters as any)?.items || casters || [];

  // Empty state
  if (!casterItems || casterItems.length === 0) {
    return (
      <div className="p-8 text-center">
        <Users className="w-12 h-12 mx-auto mb-3 text-slate-300 dark:text-slate-700" />
        <p className="text-slate-600 dark:text-slate-400">
          No casters available
        </p>
      </div>
    );
  }

  // Filter to active casters only
  const activeCasters = casterItems.filter((c: any) => c.isActive);

  return (
    <div className="space-y-3">
      {/* Selection info */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-600 dark:text-slate-400">
          {selectedIds.length} selected
          {maxSelection && ` (max ${maxSelection})`}
        </p>
        {maxSelection && selectedIds.length >= maxSelection && (
          <p className="text-xs text-amber-600 dark:text-amber-400">
            Maximum selection reached
          </p>
        )}
      </div>

      {/* Caster grid */}
      <div
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
        data-testid="caster-card-list"
      >
        {activeCasters.map((caster: any) => (
          <CasterCard
            key={caster.casterId}
            caster={caster}
            isSelected={selectedIds.includes(caster.casterId)}
            onToggle={handleToggle}
          />
        ))}
      </div>

      {/* Help text */}
      <p className="text-xs text-slate-500 dark:text-slate-400 mt-4">
        Select podcast hosts (casters) to give your podcast its unique voice and personality.
        Each caster has distinct speaking styles and areas of expertise.
      </p>
    </div>
  );
}
