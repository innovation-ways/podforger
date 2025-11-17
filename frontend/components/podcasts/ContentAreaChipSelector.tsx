/**
 * ContentAreaChipSelector Component (F058)
 *
 * Visual chip selector for content areas with max 5 enforcement.
 * Displays selected chips (with remove) and available chips (clickable).
 *
 * Design Doc: F058-Frontend-Enhanced-Podcast-View.md Section 5.4
 *
 * Fixed: Removed nested Button component to prevent HTML validation errors
 */

'use client';

import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { X } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { ContentArea } from '@/lib/types/wizard';

interface ContentAreaChipSelectorProps {
  allContentAreas: ContentArea[];
  selectedIds: number[];
  onChange: (selectedIds: number[]) => void;
  maxAreas?: number;
  disabled?: boolean;
}

export function ContentAreaChipSelector({
  allContentAreas,
  selectedIds,
  onChange,
  maxAreas = 5,
  disabled = false,
}: ContentAreaChipSelectorProps) {
  const [hoveredChip, setHoveredChip] = useState<number | null>(null);

  // Split into selected and available
  // Note: API returns content_area_id (snake_case) not contentAreaId (camelCase)
  const getAreaId = (area: ContentArea): number => {
    return (area as any).content_area_id ?? area.contentAreaId;
  };

  const selectedAreas = allContentAreas.filter((area) => {
    const areaId = getAreaId(area);
    return selectedIds.includes(areaId);
  });

  const availableAreas = allContentAreas.filter((area) => {
    const areaId = getAreaId(area);
    return !selectedIds.includes(areaId);
  });

  // Check if max reached
  const isMaxReached = selectedIds.length >= maxAreas;

  // Handle adding a content area
  const handleAdd = (areaId: number) => {
    if (disabled || isMaxReached) return;

    onChange([...selectedIds, areaId]);
  };

  // Handle removing a content area
  const handleRemove = (areaId: number) => {
    if (disabled) return;

    onChange(selectedIds.filter((id) => id !== areaId));
  };

  return (
    <div className="space-y-6">
      {/* Selected Chips Section */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-sm font-medium text-gray-900 dark:text-white">
            Selected Content Areas
          </h4>
          <span className="text-sm text-gray-500 dark:text-gray-400">
            {selectedIds.length}/{maxAreas} selected
          </span>
        </div>

        {selectedAreas.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {selectedAreas.map((area) => (
              <SelectedChip
                key={(area as any).content_area_id || area.contentAreaId}
                area={area}
                onRemove={handleRemove}
                disabled={disabled}
              />
            ))}
          </div>
        ) : (
          <div className="p-4 border-2 border-dashed rounded-lg text-center text-sm text-gray-500 dark:text-gray-400">
            No content areas selected. Choose from available options below.
          </div>
        )}
      </div>

      {/* Available Chips Section */}
      <div>
        <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-3">
          Available Content Areas
        </h4>

        <div className="flex flex-wrap gap-2">
          {availableAreas.map((area) => {
            const isDisabled = isMaxReached;
            const areaId = (area as any).content_area_id || area.contentAreaId;

            return (
              <TooltipProvider key={areaId}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <div
                      onMouseEnter={() => setHoveredChip(areaId)}
                      onMouseLeave={() => setHoveredChip(null)}
                    >
                      <AvailableChip
                        area={area}
                        onClick={handleAdd}
                        disabled={disabled || isDisabled}
                      />
                    </div>
                  </TooltipTrigger>
                  {isDisabled && hoveredChip === areaId && (
                    <TooltipContent>
                      <p className="text-xs">Maximum {maxAreas} content areas allowed</p>
                    </TooltipContent>
                  )}
                </Tooltip>
              </TooltipProvider>
            );
          })}
        </div>

        {availableAreas.length === 0 && (
          <p className="text-sm text-gray-500 dark:text-gray-400 italic">
            All content areas are selected
          </p>
        )}
      </div>

      {/* Informational Note */}
      <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg border border-blue-200 dark:border-blue-800">
        <p className="text-xs text-blue-900 dark:text-blue-100">
          <strong>Note:</strong> Select up to {maxAreas} content areas for your podcast. These areas
          determine which topics your podcast will cover. You can change this selection at any time.
        </p>
      </div>
    </div>
  );
}

/**
 * Selected Chip Component (with remove button)
 */
function SelectedChip({
  area,
  onRemove,
  disabled,
}: {
  area: ContentArea;
  onRemove: (id: number) => void;
  disabled: boolean;
}) {
  const areaId = (area as any).content_area_id || area.contentAreaId;
  return (
    <div
      className={cn(
        'relative inline-flex items-center px-3 py-1.5 pr-8 text-sm font-medium rounded-md border-2',
        'bg-primary-50 dark:bg-primary-900/20 border-primary-500',
        'hover:bg-primary-100 dark:hover:bg-primary-900/30',
        'transition-colors duration-150',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      aria-label={`${area.name} - Selected`}
    >
      <span className="mr-2 text-base">{area.iconName || '📁'}</span>
      <span className="text-sm font-medium">{area.name}</span>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onRemove(areaId);
        }}
        className="absolute right-1 top-1/2 -translate-y-1/2 p-0.5 hover:bg-primary-200 dark:hover:bg-primary-800 rounded transition-colors"
        aria-label={`Remove ${area.name}`}
        disabled={disabled}
      >
        <X className="h-3 w-3" />
      </button>
    </div>
  );
}

/**
 * Available Chip Component (clickable)
 */
function AvailableChip({
  area,
  onClick,
  disabled,
}: {
  area: ContentArea;
  onClick: (id: number) => void;
  disabled: boolean;
}) {
  const areaId = (area as any).content_area_id || area.contentAreaId;
  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      onClick={() => onClick(areaId)}
      className={cn(
        'bg-white dark:bg-gray-800 border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-700',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      aria-label={`Add ${area.name}`}
      disabled={disabled}
    >
      <span className="mr-2 text-base">{area.iconName || '📁'}</span>
      <span className="text-sm font-medium">{area.name}</span>
    </Button>
  );
}
