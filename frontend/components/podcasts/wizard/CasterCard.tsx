/**
 * Caster Card Component
 * Displays caster information with radio (host) or checkbox (guest) selection
 */

'use client';

import { Card } from '@/components/ui/card';
import { RadioGroupItem } from '@/components/ui/radio-group';
import { Checkbox } from '@/components/ui/checkbox';
import { Caster } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';

interface CasterCardProps {
  caster: Caster;
  mode: 'host' | 'guest';
  selected: boolean;
  disabled?: boolean;
  onSelect: () => void;
}

export function CasterCard({ caster, mode, selected, disabled, onSelect }: CasterCardProps) {
  return (
    <Card
      className={cn(
        'p-4 cursor-pointer transition-all',
        selected && 'border-primary ring-2 ring-primary',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      onClick={() => !disabled && onSelect()}
      data-testid={`caster-card-${caster.casterId}`}
    >
      <div className="flex items-start gap-3">
        {mode === 'host' ? (
          <RadioGroupItem
            value={caster.casterId.toString()}
            disabled={disabled}
            data-testid={`host-radio-${caster.casterId}`}
            aria-label={`Select ${caster.casterName || caster.name} as host`}
            className="mt-1"
          />
        ) : (
          <Checkbox
            checked={selected}
            disabled={disabled}
            onCheckedChange={() => !disabled && onSelect()}
            data-testid={`guest-checkbox-${caster.casterId}`}
            aria-label={`Select ${caster.casterName || caster.name} as guest`}
            className="mt-1"
          />
        )}

        <div className="flex-1 min-w-0">
          <h4 className="font-semibold text-sm">{caster.casterName || caster.name}</h4>
          <p className="text-xs text-muted-foreground mt-1">
            Voice: {caster.voiceFilename} ({caster.voiceProvider})
          </p>
          {(caster.personalityTraits || caster.personalityPrompt) && (
            <p className="text-xs text-muted-foreground mt-2 line-clamp-2">
              {caster.personalityTraits || caster.personalityPrompt}
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}
