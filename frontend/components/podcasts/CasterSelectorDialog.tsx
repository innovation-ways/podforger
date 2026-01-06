/**
 * CasterSelectorDialog Component
 *
 * Spotify-inspired dialog for selecting podcast host or guest casters.
 * Features search, voice preview, and elegant card-based selection.
 *
 * Design: Dark theme with green primary accent, circular avatars,
 * smooth animations, and modern glass-morphism effects.
 */

'use client';

import { useState, useMemo, useRef, useCallback, useEffect } from 'react';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { useQuery } from '@tanstack/react-query';
import { getPersonalityTraitsText } from '@/lib/utils/personality-traits';
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { castersApi } from '@/lib/api/wizard-api';
import type { CasterReference } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';
import {
  Search,
  Mic,
  Users,
  Check,
  Play,
  Pause,
  Volume2,
  VolumeX,
  Loader2,
  Sparkles,
  Award,
  X,
} from 'lucide-react';

/**
 * Get caster avatar URL with fallback logic.
 * F105: Prioritizes profilePic field, falls back to API endpoint.
 */
function getAvatarUrl(caster: CasterReference, imageError: boolean): string {
  if (imageError) {
    return DEFAULT_CASTER_AVATAR;
  }
  // F105: Use profilePic if available (new pattern)
  if (caster.profilePic) {
    return getCasterImageUrl(caster.profilePic);
  }
  // Fallback: Use API endpoint (handles redirect to profile_pic or default)
  return castersApi.getAvatarUrl(caster.casterRefId);
}

interface CasterSelectorDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  mode: 'host' | 'guest';
  selectedId?: number | null; // For host mode (single selection)
  selectedIds?: number[]; // For guest mode (multiple selection)
  excludeIds?: number[]; // IDs to exclude (e.g., host ID when selecting guests)
  maxSelections?: number; // For guest mode
  onSelect: (id: number) => void; // For host mode
  onToggle?: (id: number) => void; // For guest mode
  onConfirm?: () => void; // Confirm multiple selections
}

// Individual caster card within the dialog
function CasterSelectCard({
  caster,
  mode,
  isSelected,
  isDisabled,
  onSelect,
}: {
  caster: CasterReference;
  mode: 'host' | 'guest';
  isSelected: boolean;
  isDisabled: boolean;
  onSelect: () => void;
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioError, setAudioError] = useState(false);
  const [imageError, setImageError] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  // F105: Use profilePic with fallback
  const avatarUrl = getAvatarUrl(caster, imageError);

  const voiceSampleUrl = caster.hasVoiceSample
    ? castersApi.getVoiceSampleUrl(caster.casterRefId)
    : null;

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
    if (!voiceSampleUrl || !audioRef.current || audioError) return;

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
          setAudioError(true);
        });
    }
  }, [isPlaying, audioError, voiceSampleUrl]);

  return (
    <motion.button
      type="button"
      disabled={isDisabled}
      onClick={onSelect}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: isDisabled ? 1 : 1.02 }}
      whileTap={{ scale: isDisabled ? 1 : 0.98 }}
      className={cn(
        'relative w-full p-4 rounded-xl text-left transition-all duration-300',
        'bg-gradient-to-br from-secondary/60 to-secondary/30',
        'border border-border/40 backdrop-blur-sm',
        'hover:border-primary/40 hover:shadow-lg hover:shadow-primary/5',
        isSelected && 'border-primary ring-2 ring-primary/30 bg-primary/10',
        isDisabled && 'opacity-40 cursor-not-allowed hover:border-border/40'
      )}
    >
      <div className="flex items-start gap-4">
        {/* Avatar with Voice Play Overlay */}
        <div className="relative flex-shrink-0">
          <div
            className={cn(
              'relative w-14 h-14 rounded-full overflow-hidden',
              'ring-2 ring-border/50 transition-all duration-300',
              isSelected && 'ring-primary ring-offset-2 ring-offset-background',
              isHovered && !isDisabled && 'ring-primary/50'
            )}
            onClick={voiceSampleUrl ? handlePlayPause : undefined}
          >
            <Image
              src={avatarUrl}
              alt={caster.casterName}
              fill
              className="object-cover"
              onError={() => setImageError(true)}
              unoptimized
            />

            {/* Play button overlay */}
            <AnimatePresence>
              {isHovered && !isDisabled && caster.hasVoiceSample && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.8 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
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

          {/* Selection indicator */}
          <AnimatePresence>
            {isSelected && (
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                exit={{ scale: 0 }}
                className="absolute -bottom-1 -right-1 w-5 h-5 rounded-full bg-primary flex items-center justify-center shadow-lg"
              >
                <Check className="w-3 h-3 text-primary-foreground" />
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0 space-y-1.5">
          <div className="flex items-center gap-2">
            <h4 className={cn(
              'font-semibold text-sm truncate transition-colors',
              isSelected ? 'text-primary' : 'text-foreground'
            )}>
              {caster.casterName}
            </h4>
            {caster.languageCode && (
              <span className="flex-shrink-0 text-[10px] uppercase font-medium px-1.5 py-0.5 rounded bg-secondary text-muted-foreground">
                {caster.languageCode}
              </span>
            )}
          </div>

          {getPersonalityTraitsText(caster.personalityTraits) && (
            <p className="text-xs text-muted-foreground line-clamp-1">
              {getPersonalityTraitsText(caster.personalityTraits)}
            </p>
          )}

          {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {caster.expertiseAreas.slice(0, 2).map((area, idx) => (
                <span
                  key={idx}
                  className="text-[10px] px-1.5 py-0.5 rounded-full bg-primary/10 text-primary font-medium"
                >
                  {area}
                </span>
              ))}
              {caster.expertiseAreas.length > 2 && (
                <span className="text-[10px] px-1.5 py-0.5 text-muted-foreground">
                  +{caster.expertiseAreas.length - 2}
                </span>
              )}
            </div>
          )}
        </div>

        {/* Voice indicator */}
        <div className="flex-shrink-0 self-center">
          {caster.hasVoiceSample ? (
            <Volume2 className="w-4 h-4 text-muted-foreground" />
          ) : (
            <VolumeX className="w-4 h-4 text-muted-foreground/40" />
          )}
        </div>
      </div>

      {/* Audio element */}
      {voiceSampleUrl && (
        <audio
          ref={audioRef}
          src={voiceSampleUrl}
          onEnded={() => setIsPlaying(false)}
          onError={() => setAudioError(true)}
          preload="none"
        />
      )}
    </motion.button>
  );
}

export function CasterSelectorDialog({
  open,
  onOpenChange,
  mode,
  selectedId,
  selectedIds = [],
  excludeIds = [],
  maxSelections = 10,
  onSelect,
  onToggle,
  onConfirm,
}: CasterSelectorDialogProps) {
  const [searchQuery, setSearchQuery] = useState('');

  // Fetch caster references
  const { data: castersResponse, isLoading, error } = useQuery({
    queryKey: ['caster-references'],
    queryFn: () => castersApi.listReferences(),
    enabled: open,
    staleTime: 5 * 60 * 1000,
  });

  const casters = castersResponse?.casters || [];

  // Filter casters
  const filteredCasters = useMemo(() => {
    let filtered = casters.filter(c => !excludeIds.includes(c.casterRefId));

    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(caster => {
        const name = caster.casterName.toLowerCase();
        const bio = (caster.casterBio || '').toLowerCase();
        const traits = (caster.personalityTraits || '').toLowerCase();
        const expertise = (caster.expertiseAreas || []).join(' ').toLowerCase();
        return name.includes(query) || bio.includes(query) || traits.includes(query) || expertise.includes(query);
      });
    }

    return filtered;
  }, [casters, excludeIds, searchQuery]);

  const handleSelect = (casterId: number) => {
    if (mode === 'host') {
      onSelect(casterId);
      onOpenChange(false);
    } else {
      onToggle?.(casterId);
    }
  };

  const isMaxReached = mode === 'guest' && selectedIds.length >= maxSelections;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] p-0 gap-0 bg-gradient-to-b from-card to-background border-border/50 overflow-hidden">
        {/* Header */}
        <div className="relative px-6 py-5 border-b border-border/30 bg-gradient-to-r from-primary/5 via-transparent to-primary/5">
          <div className="absolute top-0 left-0 w-24 h-24 bg-primary/10 rounded-full blur-2xl -translate-x-1/2 -translate-y-1/2" />

          <DialogHeader className="relative">
            <div className="flex items-center gap-3">
              <div className={cn(
                'flex items-center justify-center w-10 h-10 rounded-xl border shadow-lg',
                mode === 'host'
                  ? 'bg-primary/10 border-primary/20 shadow-primary/10'
                  : 'bg-secondary/50 border-border/30'
              )}>
                {mode === 'host' ? (
                  <Mic className="w-5 h-5 text-primary" />
                ) : (
                  <Users className="w-5 h-5 text-muted-foreground" />
                )}
              </div>
              <div>
                <DialogTitle className="text-lg font-bold" style={{ fontFamily: 'var(--font-clash)' }}>
                  {mode === 'host' ? 'Select Host' : 'Select Guests'}
                </DialogTitle>
                <DialogDescription className="text-sm text-muted-foreground">
                  {mode === 'host'
                    ? 'Choose the main voice for your podcast'
                    : `Select up to ${maxSelections} guest casters`}
                </DialogDescription>
              </div>
            </div>
          </DialogHeader>

          {/* Search Bar */}
          <div className="relative mt-4">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <Input
              type="text"
              placeholder="Search by name, expertise, or personality..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 bg-secondary/30 border-border/50 focus:border-primary/50"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 p-1 rounded hover:bg-secondary/50"
              >
                <X className="w-3 h-3 text-muted-foreground" />
              </button>
            )}
          </div>

          {/* Guest Counter */}
          {mode === 'guest' && (
            <div className="flex items-center justify-between mt-3">
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Volume2 className="w-4 h-4 text-primary" />
                <span>Click avatar to preview voice</span>
              </div>
              <Badge
                variant={isMaxReached ? 'default' : 'secondary'}
                className={cn(
                  isMaxReached && 'bg-amber-500/20 text-amber-600 border-amber-500/30'
                )}
              >
                {selectedIds.length}/{maxSelections} selected
              </Badge>
            </div>
          )}
        </div>

        {/* Content */}
        <ScrollArea className="flex-1 p-6" style={{ maxHeight: 'calc(85vh - 220px)' }}>
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-16">
              <Loader2 className="w-10 h-10 animate-spin text-primary mb-4" />
              <p className="text-muted-foreground">Loading casters...</p>
            </div>
          ) : error ? (
            <div className="text-center py-16">
              <div className="w-16 h-16 rounded-full bg-destructive/10 flex items-center justify-center mx-auto mb-4">
                <VolumeX className="w-8 h-8 text-destructive" />
              </div>
              <p className="text-destructive font-medium">Failed to load casters</p>
              <p className="text-muted-foreground text-sm mt-1">Please try again later</p>
            </div>
          ) : filteredCasters.length === 0 ? (
            <div className="text-center py-16 bg-secondary/20 rounded-xl border border-dashed border-border">
              <Search className="w-8 h-8 text-muted-foreground/50 mx-auto mb-2" />
              <p className="text-muted-foreground">No casters match "{searchQuery}"</p>
              <button
                onClick={() => setSearchQuery('')}
                className="text-primary text-sm hover:underline mt-1"
              >
                Clear search
              </button>
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              <AnimatePresence mode="popLayout">
                {filteredCasters.map((caster, index) => {
                  const isSelected = mode === 'host'
                    ? selectedId === caster.casterRefId
                    : selectedIds.includes(caster.casterRefId);
                  const isDisabled = mode === 'guest' && !isSelected && isMaxReached;

                  return (
                    <motion.div
                      key={caster.casterRefId}
                      layout
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ delay: index * 0.03 }}
                    >
                      <CasterSelectCard
                        caster={caster}
                        mode={mode}
                        isSelected={isSelected}
                        isDisabled={isDisabled}
                        onSelect={() => handleSelect(caster.casterRefId)}
                      />
                    </motion.div>
                  );
                })}
              </AnimatePresence>
            </div>
          )}
        </ScrollArea>

        {/* Footer for guest mode */}
        {mode === 'guest' && (
          <div className="px-6 py-4 border-t border-border/30 bg-background/95 backdrop-blur-sm">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                {selectedIds.length === 0
                  ? 'No guests selected'
                  : `${selectedIds.length} guest${selectedIds.length > 1 ? 's' : ''} selected`}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  onClick={() => onOpenChange(false)}
                  className="text-muted-foreground"
                >
                  Cancel
                </Button>
                <Button
                  onClick={() => {
                    onConfirm?.();
                    onOpenChange(false);
                  }}
                  className="bg-primary hover:bg-primary/90 text-primary-foreground"
                >
                  <Check className="w-4 h-4 mr-2" />
                  Confirm Selection
                </Button>
              </div>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

export default CasterSelectorDialog;
