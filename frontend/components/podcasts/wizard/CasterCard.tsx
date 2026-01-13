/**
 * Caster Card Component - Spotify-inspired Design
 *
 * Displays caster with avatar, voice preview, and elegant selection UI.
 * Features circular avatar with play button overlay for voice samples.
 * - Clicking avatar: plays/pauses voice sample
 * - Clicking caster info (name/bio): opens details popup
 * - Clicking selection button: selects/deselects caster
 */

'use client';

import { useState, useRef, useCallback, useEffect } from 'react';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { Play, Pause, Check, Mic, Volume2, VolumeX, Sparkles, Award } from 'lucide-react';
import { cn } from '@/lib/utils';
import { castersApi } from '@/lib/api/wizard-api';
import { toast } from 'sonner';
import { getPersonalityTraitsText } from '@/lib/utils/personality-traits';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import { Badge } from '@/components/ui/badge';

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
    hasVoiceSample?: boolean;
    profilePic?: string | null;  // F108: Profile picture filename
  };
  mode: 'host' | 'guest';
  selected: boolean;
  disabled?: boolean;
  onSelect: () => void;
}

export function CasterCard({ caster, mode, selected, disabled, onSelect }: CasterCardProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [avatarHovered, setAvatarHovered] = useState(false);
  const [imageError, setImageError] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioError, setAudioError] = useState(false);
  const [showDetails, setShowDetails] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  const casterId = caster.casterId || caster.casterRefId || 0;
  const casterName = caster.casterName || caster.name || 'Unknown Caster';

  // F108: Build avatar URL - prefer profilePic for direct static file access
  // This avoids backend redirect issues where backend serves frontend static files
  const getAvatarUrl = (): string => {
    if (imageError) {
      return DEFAULT_CASTER_AVATAR;
    }

    // F108: Use profilePic for direct static file access (preferred)
    if (caster.profilePic) {
      return `/assets/caster_pics/${caster.profilePic}`;
    }

    // Fallback: try avatarUrl from API response
    if (caster.avatarUrl) {
      return caster.avatarUrl;
    }

    // Final fallback: default avatar
    return DEFAULT_CASTER_AVATAR;
  };

  const avatarUrl = getAvatarUrl();

  // Check if caster has a voice sample available
  // Use strict equality to ensure we only show play button when hasVoiceSample is explicitly true
  const hasVoiceSample = caster.hasVoiceSample === true;

  // Build voice sample URL only if voice sample is available
  // Always uses Next.js proxy at /api/casters/[id]/voice-sample (configured in next.config.ts rewrites)
  // We ignore caster.voiceSampleUrl from backend as it points to backend directly which causes CORS issues
  const voiceSampleUrl = hasVoiceSample
    ? castersApi.getVoiceSampleUrl(casterId)
    : null;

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
    e.preventDefault();

    // Don't try to play if no voice sample URL is available
    if (!voiceSampleUrl || !audioRef.current) {
      toast.error('Voice sample not available', {
        description: `No voice preview available for ${casterName}`,
      });
      return;
    }

    // Don't try to play if we already know audio failed
    if (audioError) {
      toast.error('Voice sample not available', {
        description: `No voice preview available for ${casterName}`,
      });
      return;
    }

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
          setAudioError(true);
          toast.error('Voice sample not available', {
            description: `Could not load voice preview for ${casterName}`,
          });
        });
    }
  }, [isPlaying, audioError, casterName, voiceSampleUrl]);

  const handleAudioEnded = () => {
    setIsPlaying(false);
  };

  const handleAudioError = () => {
    setAudioLoading(false);
    setIsPlaying(false);
    setAudioError(true);
  };

  // Handle selection indicator click
  const handleSelectClick = (e: React.MouseEvent | React.ChangeEvent) => {
    e.stopPropagation();
    if (!disabled) {
      onSelect();
    }
  };

  return (
    <Popover open={showDetails} onOpenChange={setShowDetails}>
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        whileHover={{ scale: disabled ? 1 : 1.02 }}
        transition={{ duration: 0.2 }}
        className={cn(
          'group relative p-4 rounded-xl transition-all duration-300',
          'bg-gradient-to-br from-secondary/40 to-secondary/20',
          'border border-border/50',
          'hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5',
          selected && 'border-primary ring-2 ring-primary/30 bg-primary/5',
          disabled && 'opacity-40 cursor-not-allowed hover:border-border/50'
        )}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        data-testid={`caster-card-${casterId}`}
      >
        <div className="flex items-center gap-4">
          {/* Avatar with Play Button Overlay - ONLY controls audio */}
          <div
            className="relative flex-shrink-0 cursor-pointer"
            onMouseEnter={() => setAvatarHovered(true)}
            onMouseLeave={() => setAvatarHovered(false)}
            onClick={hasVoiceSample ? handlePlayPause : undefined}
          >
            <motion.div
              className={cn(
                'relative w-16 h-16 rounded-full overflow-hidden',
                'ring-2 ring-border/50 transition-all duration-300',
                selected && 'ring-primary ring-offset-2 ring-offset-background',
                (avatarHovered || isHovered) && !disabled && 'ring-primary/50'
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

              {/* Play Button Overlay - only show when voice sample is available */}
              <AnimatePresence>
                {(avatarHovered || isPlaying) && !disabled && hasVoiceSample && (
                  <motion.div
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.8 }}
                    transition={{ duration: 0.15 }}
                    className={cn(
                      'absolute inset-0 flex items-center justify-center',
                      'bg-black/60 backdrop-blur-sm',
                      'transition-colors hover:bg-black/70',
                      audioError && 'bg-black/40'
                    )}
                    data-testid={`play-voice-${casterId}`}
                    aria-label={audioError ? 'Voice sample not available' : isPlaying ? 'Pause voice sample' : 'Play voice sample'}
                  >
                    {audioLoading ? (
                      <motion.div
                        className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full"
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                      />
                    ) : audioError ? (
                      <VolumeX className="w-6 h-6 text-white/60" />
                    ) : isPlaying ? (
                      <Pause className="w-6 h-6 text-white" fill="white" />
                    ) : (
                      <Play className="w-6 h-6 text-white ml-0.5" fill="white" />
                    )}
                  </motion.div>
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

            {/* Selection Indicator on Avatar */}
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

          {/* Caster Info - Opens popup on click */}
          <PopoverTrigger asChild>
            <div className="flex-1 min-w-0 space-y-1 cursor-pointer">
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
                  {typeof caster.personalityTraits === 'object' && caster.personalityTraits !== null && 'description' in caster.personalityTraits
                    ? (caster.personalityTraits as { description: string }).description
                    : typeof caster.personalityTraits === 'string'
                    ? caster.personalityTraits
                    : caster.casterBio}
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

              {/* Click hint */}
              <p className="text-[10px] text-muted-foreground/60 mt-1">
                Click for details
              </p>
            </div>
          </PopoverTrigger>

          {/* Selection Button */}
          <div className="flex-shrink-0">
            {mode === 'host' ? (
              <div className="relative">
                <input
                  type="radio"
                  name="host-caster"
                  value={casterId}
                  checked={selected}
                  onChange={handleSelectClick}
                  className="absolute inset-0 w-8 h-8 opacity-0 cursor-pointer z-10"
                  disabled={disabled}
                  data-testid={`host-radio-${casterId}`}
                  aria-label={`Select ${casterName} as host`}
                />
                <motion.div
                  className={cn(
                    'w-8 h-8 rounded-full border-2 flex items-center justify-center transition-all pointer-events-none',
                    selected
                      ? 'bg-primary border-primary'
                      : 'border-muted-foreground/30',
                    disabled && 'cursor-not-allowed'
                  )}
                  whileTap={{ scale: 0.9 }}
                  data-testid={`select-caster-${casterId}`}
                  aria-hidden="true"
                >
                  {selected ? (
                    <motion.div
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                    >
                      <Check className="w-4 h-4 text-primary-foreground" />
                    </motion.div>
                  ) : (
                    <span className="text-xs text-muted-foreground">+</span>
                  )}
                </motion.div>
              </div>
            ) : (
              <div className="relative">
                <input
                  type="checkbox"
                  checked={selected}
                  onChange={handleSelectClick}
                  className="absolute inset-0 w-8 h-8 opacity-0 cursor-pointer z-10"
                  disabled={disabled}
                  data-testid={`guest-checkbox-${casterId}`}
                  aria-label={selected ? `Deselect ${casterName}` : `Select ${casterName} as guest`}
                />
                <motion.div
                  className={cn(
                    'w-8 h-8 rounded-md border-2 flex items-center justify-center transition-all pointer-events-none',
                    selected
                      ? 'bg-primary border-primary'
                      : 'border-muted-foreground/30',
                    disabled && 'cursor-not-allowed'
                  )}
                  whileTap={{ scale: 0.9 }}
                  aria-hidden="true"
                >
                  {selected ? (
                    <motion.div
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                    >
                      <Check className="w-4 h-4 text-primary-foreground" />
                    </motion.div>
                  ) : (
                    <span className="text-xs text-muted-foreground">+</span>
                  )}
                </motion.div>
              </div>
            )}
          </div>
        </div>

        {/* Voice Hint */}
        {!avatarHovered && !isPlaying && (
          <div className="absolute bottom-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity">
            <div className="flex items-center gap-1 text-[10px] text-muted-foreground">
              {!hasVoiceSample || audioError ? (
                <>
                  <VolumeX className="w-3 h-3" />
                  <span>No preview</span>
                </>
              ) : (
                <>
                  <Volume2 className="w-3 h-3" />
                  <span>Click avatar to preview</span>
                </>
              )}
            </div>
          </div>
        )}

        {/* Hidden Audio Element - only render if voice sample URL exists */}
        {voiceSampleUrl && (
          <audio
            ref={audioRef}
            src={voiceSampleUrl}
            onEnded={handleAudioEnded}
            onError={handleAudioError}
            preload="none"
          />
        )}
      </motion.div>

      {/* Popup Content - Matches CasterPopover from episode details */}
      <PopoverContent className="w-80" align="start">
        <div className="space-y-4">
          {/* Header with avatar and name */}
          <div className="flex items-start gap-4">
            <div className="relative w-16 h-16 rounded-full overflow-hidden bg-muted flex-shrink-0">
              <Image
                src={avatarUrl}
                alt={casterName}
                fill
                className="object-cover"
                unoptimized
              />
            </div>
            <div>
              <h4 className="font-semibold text-lg">{casterName}</h4>
              <div className="flex items-center gap-2 mt-1">
                <Badge
                  variant={mode === 'host' ? 'default' : 'secondary'}
                  className="capitalize"
                >
                  <Mic className="h-3 w-3 mr-1" />
                  {mode}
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

          {/* Voice Provider */}
          {caster.voiceProvider && (
            <div className="text-xs text-muted-foreground border-t pt-2">
              Voice: {caster.voiceProvider}
            </div>
          )}

          {/* Select Button in Popup */}
          <div className="border-t pt-3">
            <button
              onClick={(e) => {
                e.stopPropagation();
                if (!disabled) {
                  onSelect();
                  setShowDetails(false);
                }
              }}
              className={cn(
                'w-full py-2 px-4 rounded-lg font-medium transition-colors',
                selected
                  ? 'bg-primary/10 text-primary hover:bg-primary/20'
                  : 'bg-primary text-primary-foreground hover:bg-primary/90',
                disabled && 'opacity-50 cursor-not-allowed'
              )}
              disabled={disabled}
            >
              {selected ? `Selected as ${mode}` : `Select as ${mode}`}
            </button>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}
