/**
 * Step 3: Casters - Select Host and Guest Casters
 */

'use client';

import { Label } from '@/components/ui/label';
import { RadioGroup } from '@/components/ui/radio-group';
import { CasterCard } from './CasterCard';
import { useCasters } from '@/lib/hooks/useCasters';
import { Loader2 } from 'lucide-react';

interface CastersStepProps {
  data: {
    hostCasterId?: number;
    guestCasterIds: number[];
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
}

export function CastersStep({ data, onChange, errors }: CastersStepProps) {
  const { data: casters, isLoading, error } = useCasters();

  // Handle response object or direct array
  const casterItems = (casters as any)?.items || casters || [];

  const handleHostSelect = (casterId: number) => {
    onChange('hostCasterId', casterId);

    // Remove from guests if selected as host
    if (data.guestCasterIds.includes(casterId)) {
      onChange('guestCasterIds', data.guestCasterIds.filter(id => id !== casterId));
    }
  };

  const handleGuestToggle = (casterId: number) => {
    const isCurrentlySelected = data.guestCasterIds.includes(casterId);

    if (isCurrentlySelected) {
      // Remove from guests
      onChange('guestCasterIds', data.guestCasterIds.filter(id => id !== casterId));
    } else {
      // Add to guests (if not already at max)
      if (data.guestCasterIds.length < 3) {
        onChange('guestCasterIds', [...data.guestCasterIds, casterId]);
      }
    }
  };

  const guestCount = data.guestCasterIds.length;
  const maxGuestsReached = guestCount >= 3;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12" data-testid="wizard-step-3">
        <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12" data-testid="wizard-step-3">
        <p className="text-red-500">Failed to load casters. Please try again.</p>
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="wizard-step-3">
      {/* Host Caster Selection */}
      <div>
        <Label className="mb-3 block">
          Select Host Caster <span className="text-red-500">*</span>
        </Label>
        <p className="text-sm text-muted-foreground mb-4">
          Choose the primary host for your podcast episodes
        </p>
        <RadioGroup
          value={data.hostCasterId?.toString()}
          onValueChange={(value) => handleHostSelect(parseInt(value))}
          className="space-y-3"
          data-testid="host-caster-selection"
        >
          {casterItems.map((caster: any) => (
            <CasterCard
              key={caster.casterId}
              caster={caster}
              mode="host"
              selected={data.hostCasterId === caster.casterId}
              onSelect={() => handleHostSelect(caster.casterId)}
            />
          ))}
        </RadioGroup>
        {errors.hostCasterId && (
          <p className="text-sm text-red-500 mt-2" data-testid="host-caster-error">
            {errors.hostCasterId}
          </p>
        )}
      </div>

      {/* Guest Casters Selection */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <Label>Select Guest Casters (Optional)</Label>
          <span className="text-sm text-muted-foreground" data-testid="guest-counter">
            Guests: {guestCount}/3
          </span>
        </div>
        <p className="text-sm text-muted-foreground mb-4">
          Optionally select up to 3 guest casters for your episodes
        </p>
        <div className="space-y-3" data-testid="guest-caster-selection">
          {casterItems.map((caster: any) => {
            const isHost = data.hostCasterId === caster.casterId;
            const isSelected = data.guestCasterIds.includes(caster.casterId);
            const isDisabled = isHost || (!isSelected && maxGuestsReached);

            return (
              <CasterCard
                key={caster.casterId}
                caster={caster}
                mode="guest"
                selected={isSelected}
                disabled={isDisabled}
                onSelect={() => handleGuestToggle(caster.casterId)}
              />
            );
          })}
        </div>
        {errors.guestCasterIds && (
          <p className="text-sm text-red-500 mt-2" data-testid="guest-casters-error">
            {errors.guestCasterIds}
          </p>
        )}
      </div>
    </div>
  );
}
