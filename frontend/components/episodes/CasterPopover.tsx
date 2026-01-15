/**
 * CasterPopover Component
 *
 * Episode Detail Redesign: Caster avatar with clickable popup showing full details.
 * Shows avatar image, name, and on click displays bio, personality traits, expertise areas.
 */

'use client';

import { useState } from 'react';
import Image from 'next/image';
import { User, Mic, Sparkles, Award } from 'lucide-react';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Badge } from '@/components/ui/badge';
import type { CasterInfo } from '@/lib/types/episode';
import { getPersonalityTraitsText } from '@/lib/utils/personality-traits';
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';
import { getCasterAvatarUrl } from '@/lib/api/episodes';

interface CasterPopoverProps {
  caster: CasterInfo;
}

/**
 * Get caster avatar URL with fallback logic.
 * F105: Prioritizes profilePic field, falls back to backend avatar endpoint.
 */
function getAvatarUrl(caster: CasterInfo, imageError: boolean): string {
  if (imageError) {
    return DEFAULT_CASTER_AVATAR;
  }
  // F105: Use profilePic if available (new pattern)
  if (caster.profilePic) {
    return getCasterImageUrl(caster.profilePic);
  }
  // Fallback: Use backend avatar endpoint with absolute URL
  return getCasterAvatarUrl(caster.casterId);
}

export function CasterPopover({ caster }: CasterPopoverProps) {
  const [imageError, setImageError] = useState(false);

  // F105: Use profilePic with fallback
  const avatarUrl = getAvatarUrl(caster, imageError);

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          data-testid={`caster-avatar-${caster.casterId}`}
          className="flex items-center gap-2 px-3 py-2 rounded-lg bg-muted/50 hover:bg-muted transition-colors cursor-pointer"
        >
          <div className="relative w-8 h-8 rounded-full overflow-hidden bg-muted">
            {avatarUrl ? (
              <Image
                src={avatarUrl}
                alt={caster.casterName}
                fill
                className="object-cover"
                onError={() => setImageError(true)}
                unoptimized // Skip Next.js image optimization for external/API URLs
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center bg-muted">
                <User className="h-4 w-4 text-muted-foreground" />
              </div>
            )}
          </div>
          <span className="text-sm font-medium">{caster.casterName}</span>
          <Badge variant="outline" className="text-xs capitalize">
            {caster.role}
          </Badge>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80" align="start">
        <div className="space-y-4">
          {/* Header with avatar and name */}
          <div className="flex items-start gap-4">
            <div className="relative w-16 h-16 rounded-full overflow-hidden bg-muted flex-shrink-0">
              {avatarUrl ? (
                <Image
                  src={avatarUrl}
                  alt={caster.casterName}
                  fill
                  className="object-cover"
                  onError={() => setImageError(true)}
                  unoptimized
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center bg-muted">
                  <User className="h-8 w-8 text-muted-foreground" />
                </div>
              )}
            </div>
            <div>
              <h4 className="font-semibold text-lg">{caster.casterName}</h4>
              <div className="flex items-center gap-2 mt-1">
                <Badge
                  variant={caster.role === 'host' ? 'default' : 'secondary'}
                  className="capitalize"
                >
                  <Mic className="h-3 w-3 mr-1" />
                  {caster.role}
                </Badge>
                {caster.languageCode && (
                  <Badge variant="outline" className="text-xs uppercase">
                    {caster.languageCode}
                  </Badge>
                )}
              </div>
            </div>
          </div>

          {/* Bio */}
          {caster.casterBio && (
            <div>
              <p className="text-sm text-muted-foreground">{caster.casterBio}</p>
            </div>
          )}

          {/* Personality Traits */}
          {getPersonalityTraitsText(caster.personalityTraits) && (
            <div>
              <div className="flex items-center gap-1 mb-2">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <span className="text-sm font-medium">Personality</span>
              </div>
              <p className="text-sm text-muted-foreground">
                {getPersonalityTraitsText(caster.personalityTraits)}
              </p>
            </div>
          )}

          {/* Expertise Areas */}
          {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
            <div>
              <div className="flex items-center gap-1 mb-2">
                <Award className="h-4 w-4 text-primary" />
                <span className="text-sm font-medium">Expertise</span>
              </div>
              <div className="flex flex-wrap gap-1">
                {caster.expertiseAreas.map((area, index) => (
                  <Badge key={index} variant="secondary" className="text-xs">
                    {area}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
