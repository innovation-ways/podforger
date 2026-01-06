/**
 * CasterDisplayCard Component
 *
 * Displays the currently selected host or guest casters in a clean,
 * Spotify-inspired card format. Clicking opens the selection dialog.
 *
 * Features:
 * - Circular avatar with hover effects
 * - Name and personality preview
 * - Voice sample indicator
 * - Click to edit functionality
 */

'use client';

import { useState, useRef, useCallback, useEffect } from 'react';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { castersApi } from '@/lib/api/wizard-api';
import type { CasterReference } from '@/lib/types/wizard';
import { getPersonalityTraitsText } from '@/lib/utils/personality-traits';
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';
import { cn } from '@/lib/utils';
import {
  Mic,
  Users,
  Play,
  Pause,
  Volume2,
  VolumeX,
  ChevronRight,
  Plus,
  X,
  Sparkles,
  Loader2,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';

interface CasterDisplayCardProps {
  mode: 'host' | 'guest';
  caster?: CasterReference | null;
  casters?: CasterReference[];
  onEdit: () => void;
  onRemove?: (casterId: number) => void;
  maxGuests?: number;
  isLoading?: boolean;
}

/**
 * Get caster avatar URL with fallback logic.
 * F105: Prioritizes profilePic field, falls back to API endpoint.
 */
function getAvatarUrl(caster: CasterReference | null | undefined, imageError: boolean): string {
  if (imageError || !caster) {
    return DEFAULT_CASTER_AVATAR;
  }
  // F105: Use profilePic if available (new pattern)
  if (caster.profilePic) {
    return getCasterImageUrl(caster.profilePic);
  }
  // Fallback: Use API endpoint (handles redirect to profile_pic or default)
  return castersApi.getAvatarUrl(caster.casterRefId);
}

// Mini avatar for guest list
function MiniCasterAvatar({
  caster,
  onRemove,
  index,
}: {
  caster: CasterReference;
  onRemove?: () => void;
  index: number;
}) {
  const [imageError, setImageError] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  // F105: Use profilePic with fallback
  const avatarUrl = getAvatarUrl(caster, imageError);

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.8, x: -10 }}
      animate={{ opacity: 1, scale: 1, x: 0 }}
      exit={{ opacity: 0, scale: 0.8, x: -10 }}
      transition={{ delay: index * 0.05 }}
      className="relative group"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className={cn(
        'relative w-10 h-10 rounded-full overflow-hidden ring-2 ring-background transition-all',
        isHovered && 'ring-primary/50 scale-110 z-10'
      )}>
        <Image
          src={avatarUrl}
          alt={caster.casterName}
          fill
          className="object-cover"
          onError={() => setImageError(true)}
          unoptimized
        />
      </div>

      {/* Remove button on hover */}
      <AnimatePresence>
        {isHovered && onRemove && (
          <motion.button
            initial={{ opacity: 0, scale: 0.5 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.5 }}
            onClick={(e) => {
              e.stopPropagation();
              onRemove();
            }}
            className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-destructive flex items-center justify-center shadow-lg z-20"
          >
            <X className="w-3 h-3 text-destructive-foreground" />
          </motion.button>
        )}
      </AnimatePresence>

      {/* Tooltip */}
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 5 }}
            className="absolute left-1/2 -translate-x-1/2 top-full mt-2 px-2 py-1 bg-popover text-popover-foreground text-xs rounded shadow-lg whitespace-nowrap z-30"
          >
            {caster.casterName}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export function CasterDisplayCard({
  mode,
  caster,
  casters = [],
  onEdit,
  onRemove,
  maxGuests = 10,
  isLoading = false,
}: CasterDisplayCardProps) {
  const [imageError, setImageError] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const isHost = mode === 'host';
  const hasCaster = isHost ? !!caster : casters.length > 0;

  // F105: Use profilePic with fallback
  const avatarUrl = getAvatarUrl(caster, imageError);

  const voiceSampleUrl = caster?.hasVoiceSample
    ? castersApi.getVoiceSampleUrl(caster.casterRefId)
    : null;

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  const handlePlayPause = useCallback((e: React.MouseEvent) => {
    e.stopPropagation();
    if (!voiceSampleUrl || !audioRef.current) return;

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
        .catch(() => {
          setAudioLoading(false);
        });
    }
  }, [isPlaying, voiceSampleUrl]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-6 rounded-xl bg-secondary/20 border border-dashed border-border/50">
        <Loader2 className="w-5 h-5 animate-spin text-primary mr-2" />
        <span className="text-sm text-muted-foreground">Loading casters...</span>
      </div>
    );
  }

  // Host mode - single caster display
  if (isHost) {
    return (
      <motion.button
        type="button"
        onClick={onEdit}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        className={cn(
          'w-full group relative p-4 rounded-xl text-left transition-all duration-300',
          'bg-gradient-to-br from-primary/5 via-secondary/30 to-secondary/20',
          'border border-border/50 backdrop-blur-sm',
          'hover:border-primary/40 hover:shadow-lg hover:shadow-primary/10',
          !hasCaster && 'border-dashed'
        )}
        whileHover={{ scale: 1.01 }}
        whileTap={{ scale: 0.99 }}
      >
        <div className="flex items-center gap-4">
          {/* Avatar */}
          <div className="relative flex-shrink-0">
            <div className={cn(
              'relative w-14 h-14 rounded-full overflow-hidden',
              'ring-2 ring-primary/30 transition-all duration-300',
              isHovered && 'ring-primary ring-offset-2 ring-offset-background'
            )}>
              {hasCaster ? (
                <Image
                  src={avatarUrl}
                  alt={caster?.casterName || 'Host'}
                  fill
                  className="object-cover"
                  onError={() => setImageError(true)}
                  unoptimized
                />
              ) : (
                <div className="w-full h-full bg-secondary/50 flex items-center justify-center">
                  <Plus className="w-6 h-6 text-muted-foreground" />
                </div>
              )}

              {/* Play overlay for voice preview */}
              <AnimatePresence>
                {isHovered && hasCaster && caster?.hasVoiceSample && (
                  <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    onClick={handlePlayPause}
                    className="absolute inset-0 flex items-center justify-center bg-black/60 backdrop-blur-sm"
                  >
                    {audioLoading ? (
                      <Loader2 className="w-5 h-5 text-white animate-spin" />
                    ) : isPlaying ? (
                      <Pause className="w-5 h-5 text-white" fill="white" />
                    ) : (
                      <Play className="w-5 h-5 text-white ml-0.5" fill="white" />
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Host indicator */}
            {hasCaster && (
              <div className="absolute -bottom-1 -right-1 w-5 h-5 rounded-full bg-primary flex items-center justify-center shadow-lg">
                <Mic className="w-3 h-3 text-primary-foreground" />
              </div>
            )}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            {hasCaster ? (
              <>
                <div className="flex items-center gap-2">
                  <h4 className="font-semibold text-foreground truncate">
                    {caster?.casterName}
                  </h4>
                  {caster?.languageCode && (
                    <Badge variant="secondary" className="text-[10px] uppercase">
                      {caster.languageCode}
                    </Badge>
                  )}
                </div>
                {caster && getPersonalityTraitsText(caster.personalityTraits) && (
                  <p className="text-sm text-muted-foreground line-clamp-1 mt-0.5">
                    {getPersonalityTraitsText(caster.personalityTraits)}
                  </p>
                )}
                <div className="flex items-center gap-2 mt-1.5 text-xs text-muted-foreground">
                  {caster?.hasVoiceSample ? (
                    <span className="flex items-center gap-1">
                      <Volume2 className="w-3 h-3" />
                      Voice preview available
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-muted-foreground/60">
                      <VolumeX className="w-3 h-3" />
                      No preview
                    </span>
                  )}
                </div>
              </>
            ) : (
              <>
                <p className="font-medium text-muted-foreground">No host selected</p>
                <p className="text-sm text-muted-foreground/60">Click to select a host caster</p>
              </>
            )}
          </div>

          {/* Edit indicator */}
          <div className="flex-shrink-0">
            <ChevronRight className={cn(
              'w-5 h-5 text-muted-foreground transition-all duration-300',
              isHovered && 'text-primary translate-x-1'
            )} />
          </div>
        </div>

        {/* Audio element */}
        {voiceSampleUrl && (
          <audio
            ref={audioRef}
            src={voiceSampleUrl}
            onEnded={() => setIsPlaying(false)}
            preload="none"
          />
        )}
      </motion.button>
    );
  }

  // Guest mode - multiple casters display
  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <Badge variant={casters.length >= maxGuests ? 'default' : 'secondary'} className={cn(
          casters.length >= maxGuests && 'bg-amber-500/20 text-amber-600 border-amber-500/30'
        )}>
          {casters.length}/{maxGuests} selected
        </Badge>
      </div>

      {/* Guest avatars row */}
      {hasCaster ? (
        <motion.div
          role="button"
          tabIndex={0}
          onClick={onEdit}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              onEdit();
            }
          }}
          className={cn(
            'w-full group p-4 rounded-xl text-left transition-all duration-300 cursor-pointer',
            'bg-gradient-to-br from-secondary/40 to-secondary/20',
            'border border-border/50 backdrop-blur-sm',
            'hover:border-primary/40 hover:shadow-lg hover:shadow-primary/5',
            'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2'
          )}
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
          aria-label={`Edit guest selection. ${casters.length} guests selected.`}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              {/* Stacked avatars */}
              <div className="flex -space-x-2">
                <AnimatePresence mode="popLayout">
                  {casters.slice(0, 5).map((c, idx) => (
                    <MiniCasterAvatar
                      key={c.casterRefId}
                      caster={c}
                      index={idx}
                      onRemove={onRemove ? () => onRemove(c.casterRefId) : undefined}
                    />
                  ))}
                </AnimatePresence>
                {casters.length > 5 && (
                  <div className="relative w-10 h-10 rounded-full bg-secondary border-2 border-background flex items-center justify-center text-xs font-medium text-muted-foreground">
                    +{casters.length - 5}
                  </div>
                )}
              </div>

              {/* Names */}
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-foreground truncate">
                  {casters.slice(0, 3).map(c => c.casterName).join(', ')}
                  {casters.length > 3 && ` +${casters.length - 3} more`}
                </p>
                <p className="text-xs text-muted-foreground">
                  Click to edit guest selection
                </p>
              </div>
            </div>

            <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-primary group-hover:translate-x-1 transition-all" />
          </div>
        </motion.div>
      ) : (
        <motion.button
          type="button"
          onClick={onEdit}
          className={cn(
            'w-full group p-4 rounded-xl text-left transition-all duration-300',
            'bg-secondary/20 border border-dashed border-border/50',
            'hover:border-primary/40 hover:bg-secondary/30'
          )}
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
        >
          <div className="flex items-center justify-center gap-3 py-2">
            <div className="w-10 h-10 rounded-full bg-secondary/50 flex items-center justify-center">
              <Plus className="w-5 h-5 text-muted-foreground group-hover:text-primary transition-colors" />
            </div>
            <div className="text-left">
              <p className="font-medium text-muted-foreground group-hover:text-foreground transition-colors">
                Add guest casters
              </p>
              <p className="text-xs text-muted-foreground/60">
                Build your guest pool (optional)
              </p>
            </div>
          </div>
        </motion.button>
      )}
    </div>
  );
}

export default CasterDisplayCard;
