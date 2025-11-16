/**
 * Step 4: Content Areas - Select 1-5 Content Areas
 */

'use client';

import { Label } from '@/components/ui/label';
import { ContentAreaCard } from './ContentAreaCard';
import { contentAreasApi } from '@/lib/api/wizard-api';
import { Loader2 } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';

interface ContentAreasStepProps {
  data: {
    contentAreaIds: number[];
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
}

export function ContentAreasStep({ data, onChange, errors }: ContentAreasStepProps) {
  // Fetch content areas from wizard API
  const { data: contentAreasResponse, isLoading, error } = useQuery({
    queryKey: ['wizard-content-areas'],
    queryFn: () => contentAreasApi.list(),
  });

  // Extract content areas array from response
  const contentAreas = contentAreasResponse?.contentAreas || [];

  const handleToggle = (contentAreaId: number) => {
    const isCurrentlySelected = data.contentAreaIds.includes(contentAreaId);

    if (isCurrentlySelected) {
      // Remove from selection
      onChange('contentAreaIds', data.contentAreaIds.filter(id => id !== contentAreaId));
    } else {
      // Add to selection (if not already at max)
      if (data.contentAreaIds.length < 5) {
        onChange('contentAreaIds', [...data.contentAreaIds, contentAreaId]);
      }
    }
  };

  const selectedCount = data.contentAreaIds.length;
  const maxAreasReached = selectedCount >= 5;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12" data-testid="wizard-step-4">
        <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12" data-testid="wizard-step-4">
        <p className="text-red-500">Failed to load content areas. Please try again.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="wizard-step-4">
      <div>
        <div className="flex items-center justify-between mb-3">
          <Label>
            Select Content Areas <span className="text-red-500">*</span>
          </Label>
          <span className="text-sm text-muted-foreground" data-testid="selection-counter">
            Selected: {selectedCount}/5
          </span>
        </div>
        <p className="text-sm text-muted-foreground mb-6">
          Choose 1-5 content areas for your podcast. These will determine the topics covered in your episodes.
        </p>

        <div
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
          data-testid="content-areas-grid"
        >
          {contentAreas?.map((area) => {
            const isSelected = data.contentAreaIds.includes(area.contentAreaId);
            const isDisabled = !isSelected && maxAreasReached;

            return (
              <ContentAreaCard
                key={area.contentAreaId}
                contentArea={area}
                selected={isSelected}
                disabled={isDisabled}
                onSelect={() => handleToggle(area.contentAreaId)}
              />
            );
          })}
        </div>

        {errors.contentAreaIds && (
          <p className="text-sm text-red-500 mt-4" data-testid="content-areas-error">
            {errors.contentAreaIds}
          </p>
        )}
      </div>
    </div>
  );
}
