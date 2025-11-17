/**
 * Step 2: Content Areas Selection Component
 *
 * Allows user to select 1-3 content areas for their podcast
 */

'use client';

import React from 'react';
import { Label } from '@/components/ui/label';
import { Card } from '@/components/ui/card';
import { Check } from 'lucide-react';
import type { WizardFormData, ContentAreaResponse } from '@/lib/types/wizard';

export interface Step2ContentAreasProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  contentAreas: ContentAreaResponse[];
  isLoading?: boolean;
  errors?: Record<string, string[]>;
}

export function Step2ContentAreas({
  formData,
  onChange,
  contentAreas,
  isLoading = false,
  errors = {},
}: Step2ContentAreasProps) {
  const handleToggleContentArea = (id: number) => {
    const currentIds = formData.contentAreaIds;
    const isSelected = currentIds.includes(id);

    if (isSelected) {
      // Remove
      onChange({
        contentAreaIds: currentIds.filter((cid) => cid !== id),
      });
    } else {
      // Add (max 3)
      if (currentIds.length < 3) {
        onChange({
          contentAreaIds: [...currentIds, id],
        });
      }
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <Label className="text-base">
          Select Content Areas <span className="text-red-500">*</span>
        </Label>
        <p className="text-sm text-gray-600 mt-1">
          Choose 1 to 3 content areas for your podcast. These determine which
          casters and news sources are available.
        </p>
        <p className="text-sm text-blue-600 mt-2">
          {formData.contentAreaIds.length} / 3 selected
        </p>
      </div>

      {errors.contentAreaIds && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-md">
          <p className="text-sm text-red-800">{errors.contentAreaIds[0]}</p>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {contentAreas.map((area) => {
          const isSelected = formData.contentAreaIds.includes(area.contentAreaId);
          const isDisabled =
            !isSelected && formData.contentAreaIds.length >= 3;

          return (
            <Card
              key={area.contentAreaId}
              className={`relative cursor-pointer transition-all ${
                isSelected
                  ? 'border-blue-600 bg-blue-50 shadow-md'
                  : isDisabled
                  ? 'opacity-50 cursor-not-allowed'
                  : 'hover:border-blue-400 hover:shadow-sm'
              }`}
              onClick={() => !isDisabled && handleToggleContentArea(area.contentAreaId)}
              role="checkbox"
              aria-checked={isSelected}
              aria-disabled={isDisabled}
              tabIndex={0}
              onKeyDown={(e) => {
                if ((e.key === 'Enter' || e.key === ' ') && !isDisabled) {
                  e.preventDefault();
                  handleToggleContentArea(area.contentAreaId);
                }
              }}
            >
              <div className="p-6">
                {isSelected && (
                  <div className="absolute top-3 right-3 w-6 h-6 bg-blue-600 rounded-full flex items-center justify-center">
                    <Check className="w-4 h-4 text-white" />
                  </div>
                )}
                <h3 className="font-semibold text-lg text-gray-900 mb-2">
                  {area.name}
                </h3>
                {area.description && (
                  <p className="text-sm text-gray-600">{area.description}</p>
                )}
              </div>
            </Card>
          );
        })}
      </div>

      {contentAreas.length === 0 && (
        <div className="text-center py-12">
          <p className="text-gray-600">No content areas available</p>
        </div>
      )}
    </div>
  );
}
