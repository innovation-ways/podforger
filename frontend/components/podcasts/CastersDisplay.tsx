/**
 * CastersDisplay Component
 * Displays host and guest casters for a podcast
 */

'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Mic, Users } from 'lucide-react';
import { useCaster } from '@/lib/hooks/useCasters';
import { Podcast } from '@/lib/types/wizard';

interface CastersDisplayProps {
  podcast: Podcast;
}

function CasterCard({
  casterId,
  isHost,
}: {
  casterId: number;
  isHost: boolean;
}) {
  const { data: caster, isLoading } = useCaster(casterId);

  if (isLoading) {
    return (
      <div className="animate-pulse bg-gray-200 dark:bg-gray-700 rounded-lg h-20 w-full" />
    );
  }

  if (!caster) {
    return null;
  }

  return (
    <div
      className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-700 rounded-lg"
      data-testid={isHost ? 'host-caster' : `guest-caster-${casterId}`}
    >
      <div className="flex-shrink-0">
        <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center">
          <Mic className="w-6 h-6 text-white" />
        </div>
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <p className="font-medium text-gray-900 dark:text-white truncate">
            {caster.casterName}
          </p>
          {isHost && (
            <Badge
              variant="secondary"
              className="bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200 text-xs"
            >
              Host
            </Badge>
          )}
        </div>
        <p className="text-xs text-gray-600 dark:text-gray-300 mb-1">
          {caster.voiceProvider}: {caster.voiceFilename}
        </p>
        {caster.personalityTraits && (
          <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-2">
            {caster.personalityTraits}
          </p>
        )}
      </div>
    </div>
  );
}

export function CastersDisplay({ podcast }: CastersDisplayProps) {
  return (
    <Card data-testid="casters-display">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Users className="w-5 h-5" />
          Casters
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Host Caster */}
        {podcast.hostCasterId && (
          <div>
            <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Host
            </p>
            <CasterCard casterId={podcast.hostCasterId} isHost={true} />
          </div>
        )}

        {/* Guest Casters */}
        {podcast.guestCasterIds.length > 0 && (
          <div data-testid="guest-casters">
            <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Guests ({podcast.guestCasterIds.length})
            </p>
            <div className="space-y-2">
              {podcast.guestCasterIds.map(casterId => (
                <CasterCard key={casterId} casterId={casterId} isHost={false} />
              ))}
            </div>
          </div>
        )}

        {podcast.guestCasterIds.length === 0 && (
          <p className="text-sm text-gray-500 dark:text-gray-400">
            No guest casters configured
          </p>
        )}
      </CardContent>
    </Card>
  );
}
