/**
 * CastersDisplay Component
 *
 * Displays host and guest casters for a podcast with Spotify-inspired design.
 * Shows caster avatars with clickable popovers for detailed information.
 */

'use client';

import { useState } from 'react';
import Image from 'next/image';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Mic, Users, User, Sparkles, Award, Volume2 } from 'lucide-react';
import { useCaster } from '@/lib/hooks/useCasters';
import { Podcast } from '@/lib/types/wizard';

// Default caster avatar
const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

interface CastersDisplayProps {
  podcast: Podcast;
}

interface CasterCardProps {
  casterId: number;
  isHost: boolean;
}

function CasterCard({ casterId, isHost }: CasterCardProps) {
  const { data: caster, isLoading } = useCaster(casterId);
  const [imageError, setImageError] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  if (isLoading) {
    return (
      <div className="animate-pulse bg-secondary/50 rounded-xl h-32 w-full" />
    );
  }

  if (!caster) {
    return null;
  }

  // Use default avatar (CasterResponse type doesn't have avatarUrl field)
  const avatarUrl = imageError ? DEFAULT_CASTER_AVATAR : DEFAULT_CASTER_AVATAR;

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger asChild>
        <button
          className={`
            w-full flex items-start gap-4 p-4 rounded-xl
            bg-secondary/30 border border-border
            transition-all duration-300
            hover:bg-secondary/50 hover:border-primary/30
            hover:shadow-[0_0_20px_rgba(29,185,84,0.1)]
            cursor-pointer group text-left
          `}
          data-testid={isHost ? 'host-caster' : `guest-caster-${casterId}`}
        >
          {/* Avatar */}
          <div className="relative flex-shrink-0">
            <div className="relative w-16 h-16 rounded-full overflow-hidden ring-2 ring-border group-hover:ring-primary/50 transition-all">
              <Image
                src={avatarUrl}
                alt={caster.casterName}
                fill
                className="object-cover"
                onError={() => setImageError(true)}
                unoptimized
              />
            </div>
            {isHost && (
              <div className="absolute -bottom-1 -right-1 w-5 h-5 rounded-full bg-primary flex items-center justify-center">
                <Mic className="w-3 h-3 text-primary-foreground" />
              </div>
            )}
          </div>

          {/* Info - Enhanced to show more identification */}
          <div className="flex-1 min-w-0 space-y-2">
            {/* Name and badges row */}
            <div className="flex items-center gap-2 flex-wrap">
              <p className="font-semibold text-foreground group-hover:text-primary transition-colors">
                {caster.casterName}
              </p>
              <Badge
                variant="secondary"
                className={isHost ? "bg-primary/20 text-primary border-primary/30 text-xs" : "bg-secondary text-secondary-foreground text-xs"}
              >
                <Mic className="w-3 h-3 mr-1" />
                {isHost ? 'Host' : 'Guest'}
              </Badge>
              {caster.languageCode && (
                <Badge variant="outline" className="text-xs uppercase">
                  {caster.languageCode}
                </Badge>
              )}
            </div>

            {/* Bio - show first line */}
            {caster.casterBio && (
              <p className="text-body-sm text-muted-foreground line-clamp-2">
                {caster.casterBio}
              </p>
            )}

            {/* Personality traits */}
            {caster.personalityTraits && (
              <div className="flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-amber-500 flex-shrink-0" />
                <p className="text-body-sm text-muted-foreground line-clamp-1">
                  {caster.personalityTraits}
                </p>
              </div>
            )}

            {/* Expertise areas - show as badges */}
            {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
              <div className="flex items-center gap-2 flex-wrap">
                <Award className="w-3.5 h-3.5 text-primary flex-shrink-0" />
                <div className="flex flex-wrap gap-1">
                  {caster.expertiseAreas.slice(0, 3).map((area, index) => (
                    <Badge
                      key={index}
                      variant="secondary"
                      className="text-xs bg-secondary/50"
                    >
                      {area}
                    </Badge>
                  ))}
                  {caster.expertiseAreas.length > 3 && (
                    <Badge variant="secondary" className="text-xs bg-secondary/50">
                      +{caster.expertiseAreas.length - 3}
                    </Badge>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Expand indicator */}
          <div className="text-muted-foreground group-hover:text-primary transition-colors flex-shrink-0 mt-1">
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5l7 7-7 7"
              />
            </svg>
          </div>
        </button>
      </PopoverTrigger>

      <PopoverContent
        className="w-96 p-0 bg-popover border-border"
        align="start"
        side="right"
      >
        <div className="p-6 space-y-5">
          {/* Header with avatar and name */}
          <div className="flex items-start gap-5">
            <div className="relative w-20 h-20 rounded-xl overflow-hidden ring-2 ring-primary/30 flex-shrink-0">
              <Image
                src={avatarUrl}
                alt={caster.casterName}
                fill
                className="object-cover"
                onError={() => setImageError(true)}
                unoptimized
              />
            </div>
            <div>
              <h4 className="text-display-sm text-foreground mb-2">
                {caster.casterName}
              </h4>
              <div className="flex items-center gap-2">
                <Badge
                  variant={isHost ? 'default' : 'secondary'}
                  className={isHost ? 'bg-primary text-primary-foreground' : ''}
                >
                  <Mic className="h-3 w-3 mr-1" />
                  {isHost ? 'Host' : 'Guest'}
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
            <div className="p-4 rounded-lg bg-secondary/30 border border-border">
              <p className="text-body-sm text-muted-foreground leading-relaxed">
                {caster.casterBio}
              </p>
            </div>
          )}

          {/* Personality Traits */}
          {caster.personalityTraits && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <span className="text-body-sm font-medium text-foreground">
                  Personality
                </span>
              </div>
              <p className="text-body-sm text-muted-foreground">
                {caster.personalityTraits}
              </p>
            </div>
          )}

          {/* Expertise Areas */}
          {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Award className="h-4 w-4 text-primary" />
                <span className="text-body-sm font-medium text-foreground">
                  Expertise
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                {caster.expertiseAreas.map((area, index) => (
                  <Badge
                    key={index}
                    variant="secondary"
                    className="bg-secondary text-secondary-foreground"
                  >
                    {area}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Voice Info */}
          <div className="pt-4 border-t border-border">
            <div className="flex items-center gap-2 text-muted-foreground">
              <Volume2 className="h-4 w-4" />
              <span className="text-body-sm">
                {caster.voiceProvider}: {caster.voiceFilename}
              </span>
            </div>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}

export function CastersDisplay({ podcast }: CastersDisplayProps) {
  const totalCasters = (podcast.hostCasterId ? 1 : 0) + podcast.guestCasterIds.length;

  return (
    <Card data-testid="casters-display" className="sonic-card border-border">
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10">
            <Users className="w-5 h-5 text-primary" />
          </div>
          <span className="text-display-sm">Casters</span>
          <Badge variant="secondary" className="ml-auto">
            {totalCasters} {totalCasters === 1 ? 'caster' : 'casters'}
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Host Caster */}
        {podcast.hostCasterId && (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <span className="text-label text-primary">Host</span>
              <div className="h-px flex-1 bg-border" />
            </div>
            <CasterCard casterId={podcast.hostCasterId} isHost={true} />
          </div>
        )}

        {/* Guest Casters */}
        {podcast.guestCasterIds.length > 0 && (
          <div data-testid="guest-casters">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-label text-muted-foreground">
                Guests ({podcast.guestCasterIds.length})
              </span>
              <div className="h-px flex-1 bg-border" />
            </div>
            <div className="space-y-3">
              {podcast.guestCasterIds.map(casterId => (
                <CasterCard key={casterId} casterId={casterId} isHost={false} />
              ))}
            </div>
          </div>
        )}

        {/* Empty state */}
        {totalCasters === 0 && (
          <div className="text-center py-8">
            <User className="w-12 h-12 text-muted-foreground/50 mx-auto mb-3" />
            <p className="text-body-sm text-muted-foreground">
              No casters configured
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
