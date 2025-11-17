/**
 * Step 3: Casters Selection Component
 *
 * Allows user to select:
 * - 1 host (required)
 * - 0+ guests (optional)
 *
 * Shows casters filtered by selected content areas and language
 */

'use client';

import React from 'react';
import { Label } from '@/components/ui/label';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { User, Volume2, Check } from 'lucide-react';
import type { WizardFormData, CasterReference } from '@/lib/types/wizard';
import { castersApi } from '@/lib/api/wizard-api';

export interface Step3CastersProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  casters: CasterReference[];
  isLoading?: boolean;
  errors?: Record<string, string[]>;
}

export function Step3Casters({
  formData,
  onChange,
  casters,
  isLoading = false,
  errors = {},
}: Step3CastersProps) {
  const [playingVoiceId, setPlayingVoiceId] = React.useState<number | null>(
    null
  );

  const handleSelectHost = (casterId: number) => {
    onChange({ hostId: casterId });
  };

  const handleToggleGuest = (casterId: number) => {
    const currentGuests = formData.guestIds || [];
    const isSelected = currentGuests.includes(casterId);

    if (isSelected) {
      onChange({
        guestIds: currentGuests.filter((id) => id !== casterId),
      });
    } else {
      onChange({
        guestIds: [...currentGuests, casterId],
      });
    }
  };

  const handlePlayVoice = (casterId: number) => {
    // TODO: Implement voice preview
    setPlayingVoiceId(casterId);
    setTimeout(() => setPlayingVoiceId(null), 3000);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Host Selection */}
      <div className="space-y-4">
        <div>
          <Label className="text-base">
            Select Host <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-gray-600 mt-1">
            Choose one caster to be the main host of your podcast
          </p>
        </div>

        {errors.hostId && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-md">
            <p className="text-sm text-red-800">{errors.hostId[0]}</p>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {casters.map((caster) => {
            const isSelected = formData.hostId === caster.casterRefId;
            const isGuest = formData.guestIds?.includes(caster.casterRefId) || false;

            return (
              <Card
                key={caster.casterRefId}
                className={`relative cursor-pointer transition-all ${
                  isSelected
                    ? 'border-blue-600 bg-blue-50 shadow-md'
                    : isGuest
                    ? 'opacity-50'
                    : 'hover:border-blue-400 hover:shadow-sm'
                }`}
                onClick={() =>
                  !isGuest && handleSelectHost(caster.casterRefId)
                }
                role="radio"
                aria-checked={isSelected}
                aria-disabled={isGuest}
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    !isGuest && handleSelectHost(caster.casterRefId);
                  }
                }}
              >
                <div className="p-4 flex items-start gap-4">
                  {isSelected && (
                    <div className="absolute top-3 right-3 w-6 h-6 bg-blue-600 rounded-full flex items-center justify-center">
                      <Check className="w-4 h-4 text-white" />
                    </div>
                  )}

                  <Avatar className="w-16 h-16">
                    <AvatarImage
                      src={
                        caster.avatarUrl ||
                        castersApi.getAvatarUrl(caster.casterRefId)
                      }
                      alt={caster.casterName}
                    />
                    <AvatarFallback>
                      <User className="w-8 h-8" />
                    </AvatarFallback>
                  </Avatar>

                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-base text-gray-900">
                      {caster.casterName}
                    </h3>
                    <p className="text-sm text-gray-600 mt-1 line-clamp-2">
                      {caster.casterBio}
                    </p>
                    {caster.expertiseAreas &&
                      caster.expertiseAreas.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {caster.expertiseAreas.slice(0, 3).map((area) => (
                            <Badge
                              key={area}
                              variant="secondary"
                              className="text-xs"
                            >
                              {area}
                            </Badge>
                          ))}
                        </div>
                      )}
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      className="mt-2"
                      onClick={(e) => {
                        e.stopPropagation();
                        handlePlayVoice(caster.casterRefId);
                      }}
                    >
                      <Volume2 className="w-4 h-4 mr-2" />
                      {playingVoiceId === caster.casterRefId
                        ? 'Playing...'
                        : 'Preview Voice'}
                    </Button>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Guest Selection */}
      <div className="space-y-4">
        <div>
          <Label className="text-base">Select Guests (Optional)</Label>
          <p className="text-sm text-gray-600 mt-1">
            Choose additional casters to join as guests
          </p>
          <p className="text-sm text-blue-600 mt-2">
            {formData.guestIds?.length || 0} guest(s) selected
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {casters.map((caster) => {
            const isHost = formData.hostId === caster.casterRefId;
            const isSelected = formData.guestIds?.includes(caster.casterRefId) || false;

            if (isHost) return null;

            return (
              <Card
                key={caster.casterRefId}
                className={`relative cursor-pointer transition-all ${
                  isSelected
                    ? 'border-green-600 bg-green-50 shadow-md'
                    : 'hover:border-green-400 hover:shadow-sm'
                }`}
                onClick={() => handleToggleGuest(caster.casterRefId)}
                role="checkbox"
                aria-checked={isSelected}
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    handleToggleGuest(caster.casterRefId);
                  }
                }}
              >
                <div className="p-4 flex items-start gap-4">
                  {isSelected && (
                    <div className="absolute top-3 right-3 w-6 h-6 bg-green-600 rounded-full flex items-center justify-center">
                      <Check className="w-4 h-4 text-white" />
                    </div>
                  )}

                  <Avatar className="w-16 h-16">
                    <AvatarImage
                      src={
                        caster.avatarUrl ||
                        castersApi.getAvatarUrl(caster.casterRefId)
                      }
                      alt={caster.casterName}
                    />
                    <AvatarFallback>
                      <User className="w-8 h-8" />
                    </AvatarFallback>
                  </Avatar>

                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-base text-gray-900">
                      {caster.casterName}
                    </h3>
                    <p className="text-sm text-gray-600 mt-1 line-clamp-2">
                      {caster.casterBio}
                    </p>
                    {caster.expertiseAreas &&
                      caster.expertiseAreas.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {caster.expertiseAreas.slice(0, 3).map((area) => (
                            <Badge
                              key={area}
                              variant="secondary"
                              className="text-xs"
                            >
                              {area}
                            </Badge>
                          ))}
                        </div>
                      )}
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      </div>

      {casters.length === 0 && (
        <div className="text-center py-12">
          <p className="text-gray-600">
            No casters available for selected content areas
          </p>
        </div>
      )}
    </div>
  );
}
