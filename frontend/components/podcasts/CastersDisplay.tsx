/**
 * CastersDisplay Component
 *
 * Displays host and guest casters for a podcast with Spotify-inspired design.
 * Shows caster avatars with clickable popovers for detailed information.
 * Fetches all caster references and filters by the podcast's caster IDs.
 */

'use client';

import { useState, useMemo } from 'react';
import Image from 'next/image';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Mic, Users, User, Sparkles, Award, Volume2 } from 'lucide-react';
import { useCasters } from '@/lib/hooks/useCasters';
import { Podcast } from '@/lib/types/wizard';
import { Skeleton } from '@/components/ui/skeleton';
import { CASTER_ENDPOINTS } from '@/lib/api/endpoints';

// Default caster avatar
const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

// Base URL for API (used for avatar URLs)
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

interface CastersDisplayProps {
  podcast: Podcast;
}

// Extended caster type that handles both CasterResponse and CasterReferenceSummary
interface DisplayCaster {
  id: number;
  name: string;
  bio?: string | null;
  personality?: string | null;
  expertise?: string[] | null;
  languageCode?: string | null;
  voiceFilename?: string | null;
}

interface CasterCardProps {
  caster: DisplayCaster;
  isHost: boolean;
}

function CasterCard({ caster, isHost }: CasterCardProps) {
  const [imageError, setImageError] = useState(false);
  const [isOpen, setIsOpen] = useState(false);

  // Construct avatar URL using the API endpoint
  const avatarUrl = imageError
    ? DEFAULT_CASTER_AVATAR
    : `${API_BASE_URL}${CASTER_ENDPOINTS.AVATAR(caster.id)}`;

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
          data-testid={isHost ? 'host-caster' : `guest-caster-${caster.id}`}
        >
          {/* Avatar */}
          <div className="relative flex-shrink-0">
            <div className="relative w-16 h-16 rounded-full overflow-hidden ring-2 ring-border group-hover:ring-primary/50 transition-all">
              <Image
                src={avatarUrl}
                alt={caster.name}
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
                {caster.name}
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
            {caster.bio && (
              <p className="text-body-sm text-muted-foreground line-clamp-2">
                {caster.bio}
              </p>
            )}

            {/* Personality traits */}
            {caster.personality && (
              <div className="flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-amber-500 flex-shrink-0" />
                <p className="text-body-sm text-muted-foreground line-clamp-1">
                  {caster.personality}
                </p>
              </div>
            )}

            {/* Expertise areas - show as badges */}
            {caster.expertise && caster.expertise.length > 0 && (
              <div className="flex items-center gap-2 flex-wrap">
                <Award className="w-3.5 h-3.5 text-primary flex-shrink-0" />
                <div className="flex flex-wrap gap-1">
                  {caster.expertise.slice(0, 3).map((area, index) => (
                    <Badge
                      key={index}
                      variant="secondary"
                      className="text-xs bg-secondary/50"
                    >
                      {area}
                    </Badge>
                  ))}
                  {caster.expertise.length > 3 && (
                    <Badge variant="secondary" className="text-xs bg-secondary/50">
                      +{caster.expertise.length - 3}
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
                alt={caster.name}
                fill
                className="object-cover"
                onError={() => setImageError(true)}
                unoptimized
              />
            </div>
            <div>
              <h4 className="text-display-sm text-foreground mb-2">
                {caster.name}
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
          {caster.bio && (
            <div className="p-4 rounded-lg bg-secondary/30 border border-border">
              <p className="text-body-sm text-muted-foreground leading-relaxed">
                {caster.bio}
              </p>
            </div>
          )}

          {/* Personality Traits */}
          {caster.personality && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <span className="text-body-sm font-medium text-foreground">
                  Personality
                </span>
              </div>
              <p className="text-body-sm text-muted-foreground">
                {caster.personality}
              </p>
            </div>
          )}

          {/* Expertise Areas */}
          {caster.expertise && caster.expertise.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Award className="h-4 w-4 text-primary" />
                <span className="text-body-sm font-medium text-foreground">
                  Expertise
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                {caster.expertise.map((area, index) => (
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
          {caster.voiceFilename && (
            <div className="pt-4 border-t border-border">
              <div className="flex items-center gap-2 text-muted-foreground">
                <Volume2 className="h-4 w-4" />
                <span className="text-body-sm">
                  Voice: {caster.voiceFilename}
                </span>
              </div>
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}

// Loading skeleton for caster card
function CasterCardSkeleton() {
  return (
    <div className="flex items-start gap-4 p-4 rounded-xl bg-secondary/30 border border-border animate-pulse">
      <Skeleton className="w-16 h-16 rounded-full flex-shrink-0" />
      <div className="flex-1 space-y-2">
        <Skeleton className="h-5 w-32" />
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-3 w-full" />
      </div>
    </div>
  );
}

// Fallback card when caster not found
function CasterNotFoundCard({ casterId, isHost }: { casterId: number; isHost: boolean }) {
  return (
    <div className="flex items-start gap-4 p-4 rounded-xl bg-secondary/20 border border-border/50">
      <div className="relative w-16 h-16 rounded-full overflow-hidden ring-2 ring-border flex-shrink-0 bg-muted flex items-center justify-center">
        <User className="w-8 h-8 text-muted-foreground/50" />
      </div>
      <div className="flex-1 min-w-0 space-y-2">
        <div className="flex items-center gap-2">
          <p className="font-medium text-muted-foreground">
            Caster #{casterId}
          </p>
          <Badge
            variant="secondary"
            className={isHost ? "bg-primary/20 text-primary border-primary/30 text-xs" : "bg-secondary text-secondary-foreground text-xs"}
          >
            <Mic className="w-3 h-3 mr-1" />
            {isHost ? 'Host' : 'Guest'}
          </Badge>
        </div>
        <p className="text-body-sm text-muted-foreground/70 italic">
          Caster details not available
        </p>
      </div>
    </div>
  );
}

// Helper to normalize caster data from API response
function normalizeCaster(caster: Record<string, unknown>): DisplayCaster {
  // Handle both CasterResponse (casterId) and CasterReferenceSummary (casterRefId)
  const id = (caster.casterId as number) || (caster.casterRefId as number) || 0;

  return {
    id,
    name: (caster.casterName as string) || 'Unknown',
    bio: (caster.casterBio as string) || (caster.bio as string) || null,
    personality: (caster.personalityTraits as string) || (caster.personality as string) || null,
    expertise: (caster.expertiseAreas as string[]) || (caster.expertise as string[]) || null,
    languageCode: (caster.languageCode as string) || null,
    voiceFilename: (caster.voiceFilename as string) || null,
  };
}

export function CastersDisplay({ podcast }: CastersDisplayProps) {
  // Fetch all caster references
  const { data: allCasters, isLoading } = useCasters();

  // Memoize finding casters by ID
  const { hostCaster, guestCasters } = useMemo(() => {
    // Handle both `items` (CasterList) and `casters` property names
    const casterItems = (allCasters as Record<string, unknown>)?.items as Record<string, unknown>[]
                     || (allCasters as Record<string, unknown>)?.casters as Record<string, unknown>[]
                     || [];

    if (!casterItems || casterItems.length === 0) {
      return { hostCaster: null, guestCasters: [] };
    }

    // Find host caster by ID (check both casterId and casterRefId for compatibility)
    const host = podcast.hostCasterId
      ? casterItems.find(
          (c) => (c.casterId as number) === podcast.hostCasterId ||
                 (c.casterRefId as number) === podcast.hostCasterId
        )
      : null;

    // Find guest casters by IDs
    const guests = podcast.guestCasterIds
      .map((id) =>
        casterItems.find(
          (c) => (c.casterId as number) === id || (c.casterRefId as number) === id
        )
      )
      .filter((c): c is Record<string, unknown> => c !== undefined);

    return {
      hostCaster: host ? normalizeCaster(host) : null,
      guestCasters: guests.map(normalizeCaster),
    };
  }, [allCasters, podcast.hostCasterId, podcast.guestCasterIds]);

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
        {/* Loading state */}
        {isLoading && (
          <>
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="text-label text-primary">Host</span>
                <div className="h-px flex-1 bg-border" />
              </div>
              <CasterCardSkeleton />
            </div>
            {podcast.guestCasterIds.length > 0 && (
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <span className="text-label text-muted-foreground">
                    Guests ({podcast.guestCasterIds.length})
                  </span>
                  <div className="h-px flex-1 bg-border" />
                </div>
                <div className="space-y-3">
                  {podcast.guestCasterIds.map((id) => (
                    <CasterCardSkeleton key={id} />
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {/* Content when loaded */}
        {!isLoading && (
          <>
            {/* Host Caster */}
            {podcast.hostCasterId && (
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <span className="text-label text-primary">Host</span>
                  <div className="h-px flex-1 bg-border" />
                </div>
                {hostCaster ? (
                  <CasterCard caster={hostCaster} isHost={true} />
                ) : (
                  <CasterNotFoundCard casterId={podcast.hostCasterId} isHost={true} />
                )}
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
                  {podcast.guestCasterIds.map((id) => {
                    const guestCaster = guestCasters.find((c) => c.id === id);
                    return guestCaster ? (
                      <CasterCard key={id} caster={guestCaster} isHost={false} />
                    ) : (
                      <CasterNotFoundCard key={id} casterId={id} isHost={false} />
                    );
                  })}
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
          </>
        )}
      </CardContent>
    </Card>
  );
}
