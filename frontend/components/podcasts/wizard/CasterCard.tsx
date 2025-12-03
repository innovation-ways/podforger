/**
 * Caster Card Component - Spotify-inspired Design
 *
 * Displays caster with avatar, voice preview, and elegant selection UI.
 * Features circular avatar with play button overlay for voice samples.
 */

'use client';

import { useState, useRef, useCallback, useEffect } from 'react';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { Play, Pause, Check, Mic, User, Volume2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import { castersApi } from '@/lib/api/wizard-api';

// Default caster avatar
const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

interface CasterCardProps {
  caster: {
    casterId?: number;
    casterRefId?: number;
    casterName?: string;
    name?: string;
    casterBio?: string;
    personalityTraits?: string;
    expertiseAreas?: string[];
    voiceFilename?: string;
    voiceProvider?: string;
    languageCode?: string;
    avatarUrl?: string;
    voiceSampleUrl?: string;
  };
  mode: 'host' | 'guest';
  selected: boolean;
  disabled?: boolean;
  onSelect: () => void;
}

export function CasterCard({ caster, mode, selected, disabled, onSelect }: CasterCardProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [imageError, setImageError] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const casterId = caster.casterId || caster.casterRefId || 0;
  const casterName = caster.casterName || caster.name || 'Unknown Caster';

  // Build avatar URL - use API endpoint or fallback to default
  const avatarUrl = imageError
    ? DEFAULT_CASTER_AVATAR
    : (caster.avatarUrl || castersApi.getAvatarUrl(casterId) || DEFAULT_CASTER_AVATAR);

  // Build voice sample URL
  const voiceSampleUrl = caster.voiceSampleUrl || castersApi.getVoiceSampleUrl(casterId);

  // Stop audio when unmounting or when another card starts playing
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
      }
    };
  }, []);

  const handlePlayPause = useCallback((e: React.MouseEvent) => {
    e.stopPropagation();

    if (!audioRef.current) return;

    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      setAudioLoading(true);
      audioRef.current.play()
        .then(() => {
          setIsPlaying(true);
          setAudioLoading(false);
        })
        .catch((err) => {
          console.warn('Could not play voice sample:', err);
          setAudioLoading(false);
        });
    }
  }, [isPlaying]);

  const handleAudioEnded = () => {
    setIsPlaying(false);
  };

  const handleAudioError = () => {
    setAudioLoading(false);
    setIsPlaying(false);
  };

  const handleCardClick = () => {
    if (!disabled) {
      onSelect();
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: disabled ? 1 : 1.02 }}
      transition={{ duration: 0.2 }}
      className={cn(
        'group relative p-4 rounded-xl cursor-pointer transition-all duration-300',
        'bg-gradient-to-br from-secondary/40 to-secondary/20',
        'border border-border/50',
        'hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5',
        selected && 'border-primary ring-2 ring-primary/30 bg-primary/5',
        disabled && 'opacity-40 cursor-not-allowed hover:border-border/50'
      )}
      onClick={handleCardClick}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      data-testid={`caster-card-${casterId}`}
    >
      <div className="flex items-center gap-4">
        {/* Avatar with Play Button Overlay */}
        <div className="relative flex-shrink-0">
          <motion.div
            className={cn(
              'relative w-16 h-16 rounded-full overflow-hidden',
              'ring-2 ring-border/50 transition-all duration-300',
              selected && 'ring-primary ring-offset-2 ring-offset-background',
              isHovered && !disabled && 'ring-primary/50'
            )}
            whileHover={{ scale: 1.05 }}
          >
            <Image
              src={avatarUrl}
              alt={casterName}
              fill
              className="object-cover"
              onError={() => setImageError(true)}
              unoptimized
            />

            {/* Play Button Overlay */}
            <AnimatePresence>
              {(isHovered || isPlaying) && !disabled && (
                <motion.button
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                  transition={{ duration: 0.15 }}
                  onClick={handlePlayPause}
                  className={cn(
                    'absolute inset-0 flex items-center justify-center',
                    'bg-black/60 backdrop-blur-sm',
                    'transition-colors hover:bg-black/70'
                  )}
                  data-testid={`play-voice-${casterId}`}
                  aria-label={isPlaying ? 'Pause voice sample' : 'Play voice sample'}
                >
                  {audioLoading ? (
                    <motion.div
                      className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full"
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                    />
                  ) : isPlaying ? (
                    <Pause className="w-6 h-6 text-white" fill="white" />
                  ) : (
                    <Play className="w-6 h-6 text-white ml-0.5" fill="white" />
                  )}
                </motion.button>
              )}
            </AnimatePresence>

            {/* Playing Indicator Ring */}
            {isPlaying && (
              <motion.div
                className="absolute inset-0 rounded-full border-2 border-primary"
                initial={{ scale: 1 }}
                animate={{ scale: [1, 1.15, 1], opacity: [1, 0.5, 1] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              />
            )}
          </motion.div>

          {/* Selection Indicator */}
          <AnimatePresence>
            {selected && (
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                exit={{ scale: 0 }}
                className={cn(
                  'absolute -bottom-1 -right-1 w-6 h-6 rounded-full',
                  'bg-primary flex items-center justify-center',
                  'shadow-lg shadow-primary/30'
                )}
              >
                {mode === 'host' ? (
                  <Mic className="w-3.5 h-3.5 text-primary-foreground" />
                ) : (
                  <Check className="w-3.5 h-3.5 text-primary-foreground" />
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Caster Info */}
        <div className="flex-1 min-w-0 space-y-1">
          <div className="flex items-center gap-2">
            <h4 className={cn(
              'font-semibold text-base truncate transition-colors',
              selected ? 'text-primary' : 'text-foreground group-hover:text-primary'
            )}>
              {casterName}
            </h4>
            {caster.languageCode && (
              <span className="flex-shrink-0 text-[10px] uppercase font-medium px-1.5 py-0.5 rounded bg-secondary text-muted-foreground">
                {caster.languageCode}
              </span>
            )}
          </div>

          {/* Personality/Bio Preview */}
          {(caster.personalityTraits || caster.casterBio) && (
            <p className="text-sm text-muted-foreground line-clamp-1">
              {caster.personalityTraits || caster.casterBio}
            </p>
          )}

          {/* Expertise Tags */}
          {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-1.5">
              {caster.expertiseAreas.slice(0, 3).map((area, idx) => (
                <span
                  key={idx}
                  className="text-[10px] px-2 py-0.5 rounded-full bg-primary/10 text-primary font-medium"
                >
                  {area}
                </span>
              ))}
              {caster.expertiseAreas.length > 3 && (
                <span className="text-[10px] px-2 py-0.5 text-muted-foreground">
                  +{caster.expertiseAreas.length - 3}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Selection State Indicator */}
        <div className="flex-shrink-0">
          <motion.div
            className={cn(
              'w-6 h-6 rounded-full border-2 flex items-center justify-center transition-all',
              selected
                ? 'bg-primary border-primary'
                : 'border-muted-foreground/30 group-hover:border-primary/50',
              mode === 'guest' && 'rounded-md'
            )}
            whileTap={{ scale: 0.9 }}
          >
            {selected && (
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
              >
                <Check className="w-3.5 h-3.5 text-primary-foreground" />
              </motion.div>
            )}
          </motion.div>
        </div>
      </div>

      {/* Voice Hint */}
      {!isHovered && !isPlaying && (
        <div className="absolute bottom-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
            <Volume2 className="w-3 h-3" />
            <span>Preview voice</span>
          </div>
        </div>
      )}

      {/* Hidden Audio Element */}
      <audio
        ref={audioRef}
        src={voiceSampleUrl}
        onEnded={handleAudioEnded}
        onError={handleAudioError}
        preload="none"
      />
    </motion.div>
  );
}
