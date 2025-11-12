/**
 * ContentAreaChipSelector Component (F058)
 *
 * Visual chip selector for content areas with max 5 enforcement.
 * Displays selected chips (with remove) and available chips (clickable).
 *
 * Design Doc: F058-Frontend-Enhanced-Podcast-View.md Section 5.4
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

export interface ContentArea {
  content_area_id: number;
  name: string;
  slug: string;
  icon_name: string;
  description?: string;
}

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
  const selectedAreas = allContentAreas.filter((area) => selectedIds.includes(area.content_area_id));
  const availableAreas = allContentAreas.filter(
    (area) => !selectedIds.includes(area.content_area_id)
  );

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
                key={area.content_area_id}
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

            return (
              <TooltipProvider key={area.content_area_id}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <div
                      onMouseEnter={() => setHoveredChip(area.content_area_id)}
                      onMouseLeave={() => setHoveredChip(null)}
                    >
                      <AvailableChip
                        area={area}
                        onClick={handleAdd}
                        disabled={disabled || isDisabled}
                      />
                    </div>
                  </TooltipTrigger>
                  {isDisabled && hoveredChip === area.content_area_id && (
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
  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      className={cn(
        'relative pr-8 bg-primary-50 dark:bg-primary-900/20 border-2 border-primary-500 hover:bg-primary-100 dark:hover:bg-primary-900/30',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      aria-label={`${area.name} - Selected`}
      disabled={disabled}
    >
      <span className="mr-2 text-base">{area.icon_name}</span>
      <span className="text-sm font-medium">{area.name}</span>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onRemove(area.content_area_id);
        }}
        className="absolute right-1 top-1/2 -translate-y-1/2 p-0.5 hover:bg-primary-200 dark:hover:bg-primary-800 rounded"
        aria-label={`Remove ${area.name}`}
        disabled={disabled}
      >
        <X className="h-3 w-3" />
      </button>
    </Button>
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
  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      onClick={() => onClick(area.content_area_id)}
      className={cn(
        'bg-white dark:bg-gray-800 border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-700',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      aria-label={`Add ${area.name}`}
      disabled={disabled}
    >
      <span className="mr-2 text-base">{area.icon_name}</span>
      <span className="text-sm font-medium">{area.name}</span>
    </Button>
  );
}
