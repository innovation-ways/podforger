/**
 * CasterCard Component (F058)
 *
 * Individual caster card with voice sample player
 * Features: Selection state, bio, personality traits, voice playback
 */

'use client';

import { useState, useRef } from 'react';
import { Play, Pause, User, Check } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import type { Caster } from '@/lib/types/wizard';
import { getPersonalityTraitsText } from '@/lib/utils/personality-traits';
import { getCasterImageUrl } from '@/lib/utils/caster-image';

interface CasterCardProps {
  caster: Caster;
  isSelected: boolean;
  onToggle: (casterId: number) => void;
}

export function CasterCard({ caster, isSelected, onToggle }: CasterCardProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const handlePlayPause = (e: React.MouseEvent) => {
    e.stopPropagation(); // Prevent card click

    if (!audioRef.current) return;

    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.play();
      setIsPlaying(true);
    }
  };

  const handleAudioEnded = () => {
    setIsPlaying(false);
  };

  const voiceSampleUrl = caster.voiceSampleUrl || caster.sampleAudioUrl;

  return (
    <Card
      className={`
        relative cursor-pointer transition-all border-2
        ${isSelected
          ? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20'
          : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
        }
      `}
      onClick={() => onToggle(caster.casterId)}
      data-testid={`caster-card-${caster.casterId}`}
    >
      <CardContent className="p-4">
        {/* Selection indicator */}
        <div className="absolute top-3 right-3">
          <div
            className={`
              w-5 h-5 rounded-full border-2 flex items-center justify-center
              ${isSelected
                ? 'bg-purple-600 border-purple-600'
                : 'bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600'
              }
            `}
          >
            {isSelected && <Check className="w-3 h-3 text-white" />}
          </div>
        </div>

        {/* Caster info */}
        <div className="flex items-start gap-3 mb-3">
          {/* Avatar - use profilePic from static assets to avoid CORS issues */}
          <div className="flex-shrink-0">
            <div className="w-12 h-12 rounded-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center overflow-hidden">
              <img
                src={getCasterImageUrl(caster.profilePic)}
                alt={caster.casterName || caster.name || ''}
                className="w-full h-full object-cover"
                onError={(e) => {
                  // Hide broken image and show fallback icon
                  (e.target as HTMLImageElement).style.display = 'none';
                }}
              />
              <User className="w-6 h-6 text-white absolute" />
            </div>
          </div>

          {/* Name and bio */}
          <div className="flex-1 min-w-0 pr-6">
            <h4 className="font-semibold text-sm text-slate-900 dark:text-white mb-1">
              {caster.casterName || caster.name}
            </h4>
            {(caster.casterBio || caster.bio) && (
              <p className="text-xs text-slate-600 dark:text-slate-400 line-clamp-2">
                {caster.casterBio || caster.bio}
              </p>
            )}
          </div>
        </div>

        {/* Personality traits */}
        {getPersonalityTraitsText(caster.personalityTraits) && (
          <div className="mb-3">
            <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">
              {getPersonalityTraitsText(caster.personalityTraits)}
            </p>
          </div>
        )}

        {/* Expertise areas */}
        {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-3">
            {caster.expertiseAreas.slice(0, 3).map((area, index) => (
              <Badge
                key={index}
                variant="secondary"
                className="text-xs px-2 py-0.5"
              >
                {area}
              </Badge>
            ))}
            {caster.expertiseAreas.length > 3 && (
              <Badge
                variant="secondary"
                className="text-xs px-2 py-0.5"
              >
                +{caster.expertiseAreas.length - 3}
              </Badge>
            )}
          </div>
        )}

        {/* Voice sample player */}
        {voiceSampleUrl && (
          <div className="flex items-center gap-2">
            <button
              onClick={handlePlayPause}
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
              data-testid={`play-voice-sample-${caster.casterId}`}
            >
              {isPlaying ? (
                <>
                  <Pause className="w-3 h-3" />
                  Pause Voice
                </>
              ) : (
                <>
                  <Play className="w-3 h-3" />
                  Play Voice
                </>
              )}
            </button>
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {caster.languageCode.toUpperCase()}
            </span>
            <audio
              ref={audioRef}
              src={voiceSampleUrl}
              onEnded={handleAudioEnded}
              preload="none"
            />
          </div>
        )}

        {/* Language indicator if no voice sample */}
        {!voiceSampleUrl && (
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500 dark:text-slate-400">
              Language: {caster.languageCode.toUpperCase()}
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
