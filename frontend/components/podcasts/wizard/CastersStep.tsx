/**
 * Step 4: Casters - Select Host and Guest Casters
 *
 * Spotify-inspired caster selection with:
 * - Search/filter functionality
 * - Grid layout for easy scanning
 * - Clear host/guest sections
 * - Voice preview on hover
 * - Filtering by selected content areas
 */

'use client';

import { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { CasterCard } from './CasterCard';
import { castersApi, contentAreasApi } from '@/lib/api/wizard-api';
import {
  Loader2,
  Search,
  Mic,
  Users,
  Volume2,
  Info,
  ChevronDown,
  ChevronUp,
  AlertCircle,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { cn } from '@/lib/utils';

interface CastersStepProps {
  data: {
    hostCasterId?: number;
    guestCasterIds: number[];
    contentAreaIds: number[];
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
}

export function CastersStep({ data, onChange, errors }: CastersStepProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [showAllGuests, setShowAllGuests] = useState(false);

  // Fetch content areas to get slugs for filtering
  const { data: contentAreasResponse, isLoading: isLoadingContentAreas } = useQuery({
    queryKey: ['wizard-content-areas'],
    queryFn: () => contentAreasApi.list(),
  });

  // Get the slugs for selected content areas
  const selectedContentAreaSlugs = useMemo(() => {
    if (!contentAreasResponse?.contentAreas || data.contentAreaIds.length === 0) {
      return [];
    }
    return contentAreasResponse.contentAreas
      .filter((area: any) => data.contentAreaIds.includes(area.contentAreaId))
      .map((area: any) => area.slug);
  }, [contentAreasResponse?.contentAreas, data.contentAreaIds]);

  // Fetch caster references filtered by selected content areas
  const { data: castersResponse, isLoading: isLoadingCasters, error } = useQuery({
    queryKey: ['wizard-casters', selectedContentAreaSlugs],
    queryFn: () => castersApi.listReferences({
      contentAreaSlugs: selectedContentAreaSlugs.length > 0 ? selectedContentAreaSlugs : undefined,
    }),
    enabled: !isLoadingContentAreas,
  });

  const isLoading = isLoadingContentAreas || isLoadingCasters;

  // Extract casters array from response
  const casterItems = castersResponse?.casters || [];

  // Filter casters based on search query
  const filteredCasters = useMemo(() => {
    if (!searchQuery.trim()) return casterItems;

    const query = searchQuery.toLowerCase();
    return casterItems.filter((caster: any) => {
      const name = (caster.casterName || caster.name || '').toLowerCase();
      const bio = (caster.casterBio || '').toLowerCase();
      const traits = (caster.personalityTraits || '').toLowerCase();
      const expertise = (caster.expertiseAreas || []).join(' ').toLowerCase();

      return (
        name.includes(query) ||
        bio.includes(query) ||
        traits.includes(query) ||
        expertise.includes(query)
      );
    });
  }, [casterItems, searchQuery]);

  // Get selected host caster
  const selectedHost = useMemo(() => {
    if (!data.hostCasterId) return null;
    return casterItems.find((c: any) => c.casterRefId === data.hostCasterId);
  }, [casterItems, data.hostCasterId]);

  // Get selected guest casters
  const selectedGuests = useMemo(() => {
    return casterItems.filter((c: any) => data.guestCasterIds.includes(c.casterRefId));
  }, [casterItems, data.guestCasterIds]);

  // Available guests (excluding host)
  const availableGuests = useMemo(() => {
    return filteredCasters.filter((c: any) => c.casterRefId !== data.hostCasterId);
  }, [filteredCasters, data.hostCasterId]);

  // Visible guests based on showAllGuests toggle
  const visibleGuests = showAllGuests ? availableGuests : availableGuests.slice(0, 6);
  const hasMoreGuests = availableGuests.length > 6;

  const handleHostSelect = (casterId: number) => {
    onChange('hostCasterId', casterId);

    // Remove from guests if selected as host
    if (data.guestCasterIds.includes(casterId)) {
      onChange('guestCasterIds', data.guestCasterIds.filter(id => id !== casterId));
    }
  };

  const handleGuestToggle = (casterId: number) => {
    const isCurrentlySelected = data.guestCasterIds.includes(casterId);

    if (isCurrentlySelected) {
      // Remove from guests
      onChange('guestCasterIds', data.guestCasterIds.filter(id => id !== casterId));
    } else {
      // Add to guests (if not already at max)
      if (data.guestCasterIds.length < 3) {
        onChange('guestCasterIds', [...data.guestCasterIds, casterId]);
      }
    }
  };

  const guestCount = data.guestCasterIds.length;
  const maxGuestsReached = guestCount >= 3;

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-16" >
        <Loader2 className="w-10 h-10 animate-spin text-primary mb-4" />
        <p className="text-muted-foreground">Loading casters...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-16" >
        <div className="w-16 h-16 rounded-full bg-destructive/10 flex items-center justify-center mx-auto mb-4">
          <Info className="w-8 h-8 text-destructive" />
        </div>
        <p className="text-destructive font-medium">Failed to load casters</p>
        <p className="text-muted-foreground text-sm mt-1">Please try again later</p>
      </div>
    );
  }

  return (
    <div className="space-y-8" >
      {/* Header with Search */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-primary/10">
            <Users className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-foreground">Choose Your Podcast Voices</h2>
            <p className="text-sm text-muted-foreground">
              Select a host and optionally add guest casters from your selected content areas
            </p>
          </div>
        </div>

        {/* Search Bar */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            type="text"
            placeholder="Search by name, expertise, or personality..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10 bg-secondary/30 border-border/50 focus:border-primary/50"
            data-testid="caster-search"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              <span className="text-xs">Clear</span>
            </button>
          )}
        </div>

        {/* Voice Preview Hint */}
        <div className="flex items-center gap-2 text-sm text-muted-foreground bg-secondary/30 rounded-lg px-4 py-2.5">
          <Volume2 className="w-4 h-4 text-primary flex-shrink-0" />
          <span>Hover over a caster's avatar to preview their voice</span>
        </div>
      </div>

      {/* Host Caster Selection */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10">
            <Mic className="w-4 h-4 text-primary" />
          </div>
          <Label className="text-base font-medium">
            Select Host Caster <span className="text-destructive">*</span> <span className="text-sm text-muted-foreground">(required)</span>
          </Label>
          {selectedHost && (
            <Badge variant="secondary" className="ml-auto bg-primary/10 text-primary border-primary/20">
              {selectedHost.casterName} selected
            </Badge>
          )}
        </div>

        {/* Host Cards Grid */}
        <motion.div
          className="grid gap-3 sm:grid-cols-2"
          data-testid="host-caster-selection"
        >
          <AnimatePresence mode="popLayout">
            {filteredCasters.map((caster: any, index: number) => (
              <motion.div
                key={caster.casterRefId}
                layout
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, scale: 0.9 }}
                transition={{ delay: index * 0.05 }}
              >
                <CasterCard
                  caster={{
                    ...caster,
                    casterId: caster.casterRefId,
                  }}
                  mode="host"
                  selected={data.hostCasterId === caster.casterRefId}
                  onSelect={() => handleHostSelect(caster.casterRefId)}
                />
              </motion.div>
            ))}
          </AnimatePresence>
        </motion.div>

        {filteredCasters.length === 0 && searchQuery && (
          <div className="text-center py-8 bg-secondary/20 rounded-xl border border-dashed border-border">
            <Search className="w-8 h-8 text-muted-foreground/50 mx-auto mb-2" />
            <p className="text-muted-foreground">No casters match "{searchQuery}"</p>
            <button
              onClick={() => setSearchQuery('')}
              className="text-primary text-sm hover:underline mt-1"
            >
              Clear search
            </button>
          </div>
        )}

        {errors.hostCasterId && (
          <motion.p
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-sm text-destructive flex items-center gap-2"
            data-testid="host-caster-error"
          >
            <Info className="w-4 h-4" />
            {errors.hostCasterId}
          </motion.p>
        )}
      </div>

      {/* Divider */}
      <div className="relative">
        <div className="absolute inset-0 flex items-center">
          <div className="w-full border-t border-border/50" />
        </div>
        <div className="relative flex justify-center">
          <span className="bg-card px-4 text-sm text-muted-foreground">Optional</span>
        </div>
      </div>

      {/* Guest Casters Selection */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-secondary">
            <Users className="w-4 h-4 text-muted-foreground" />
          </div>
          <Label className="text-base font-medium">Select Guest Casters <span className="text-sm text-muted-foreground">(optional, max 3)</span></Label>
          <Badge
            variant={maxGuestsReached ? 'default' : 'secondary'}
            className={cn(
              'ml-auto',
              maxGuestsReached ? 'bg-amber-500/20 text-amber-600 border-amber-500/30' : ''
            )}
            data-testid="guest-counter"
          >
            {guestCount}/3
          </Badge>
        </div>

        {/* Guest Pool Info Banner */}
        <div className="flex items-start gap-3 p-3 rounded-lg bg-blue-500/10 border border-blue-500/20 text-sm">
          <AlertCircle className="w-4 h-4 text-blue-500 mt-0.5 flex-shrink-0" />
          <p className="text-muted-foreground">
            <span className="font-medium text-foreground">Build your guest pool:</span>{' '}
            Select up to 10 guests who may appear in your episodes. Not all guests will be in every episode —
            they form a pool of experts who can discuss relevant topics.
          </p>
        </div>

        {/* Selected Guests Summary */}
        {selectedGuests.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="flex flex-wrap gap-2 p-3 bg-secondary/30 rounded-lg border border-border/50"
          >
            <span className="text-sm text-muted-foreground mr-1">Selected:</span>
            {selectedGuests.map((guest: any) => (
              <Badge
                key={guest.casterRefId}
                variant="secondary"
                className="bg-primary/10 text-primary border-primary/20 cursor-pointer hover:bg-primary/20"
                onClick={() => handleGuestToggle(guest.casterRefId)}
              >
                {guest.casterName}
                <span className="ml-1 text-primary/60">×</span>
              </Badge>
            ))}
          </motion.div>
        )}

        {/* Guest Cards Grid */}
        <motion.div
          className="grid gap-3 sm:grid-cols-2"
          data-testid="guest-caster-selection"
        >
          <AnimatePresence mode="popLayout">
            {visibleGuests.map((caster: any, index: number) => {
              const isSelected = data.guestCasterIds.includes(caster.casterRefId);
              const isDisabled = !isSelected && maxGuestsReached;

              return (
                <motion.div
                  key={caster.casterRefId}
                  layout
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.9 }}
                  transition={{ delay: index * 0.03 }}
                >
                  <CasterCard
                    caster={{
                      ...caster,
                      casterId: caster.casterRefId,
                    }}
                    mode="guest"
                    selected={isSelected}
                    disabled={isDisabled}
                    onSelect={() => handleGuestToggle(caster.casterRefId)}
                  />
                </motion.div>
              );
            })}
          </AnimatePresence>
        </motion.div>

        {/* Show More/Less Button */}
        {hasMoreGuests && (
          <motion.button
            onClick={() => setShowAllGuests(!showAllGuests)}
            className={cn(
              'w-full py-3 rounded-xl border border-dashed border-border/50',
              'text-sm text-muted-foreground',
              'hover:border-primary/30 hover:text-primary hover:bg-primary/5',
              'transition-all duration-200 flex items-center justify-center gap-2'
            )}
            whileHover={{ scale: 1.01 }}
            whileTap={{ scale: 0.99 }}
          >
            {showAllGuests ? (
              <>
                <ChevronUp className="w-4 h-4" />
                Show fewer casters
              </>
            ) : (
              <>
                <ChevronDown className="w-4 h-4" />
                Show {availableGuests.length - 6} more casters
              </>
            )}
          </motion.button>
        )}

        {errors.guestCasterIds && (
          <motion.p
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-sm text-destructive flex items-center gap-2"
            data-testid="guest-casters-error"
          >
            <Info className="w-4 h-4" />
            {errors.guestCasterIds}
          </motion.p>
        )}
      </div>

      {/* Summary Footer */}
      {(data.hostCasterId || guestCount > 0) && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-8 p-4 rounded-xl bg-gradient-to-br from-primary/5 to-primary/10 border border-primary/20"
        >
          <div className="flex items-center gap-4">
            <div className="flex -space-x-3">
              {selectedHost && (
                <div className="w-10 h-10 rounded-full bg-primary/20 border-2 border-background flex items-center justify-center">
                  <Mic className="w-4 h-4 text-primary" />
                </div>
              )}
              {selectedGuests.slice(0, 3).map((guest: any, idx: number) => (
                <div
                  key={guest.casterRefId}
                  className="w-10 h-10 rounded-full bg-secondary border-2 border-background flex items-center justify-center text-xs font-medium"
                  style={{ zIndex: 3 - idx }}
                >
                  {guest.casterName?.charAt(0) || 'G'}
                </div>
              ))}
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium text-foreground">
                Your Podcast Team
              </p>
              <p className="text-xs text-muted-foreground">
                {selectedHost ? selectedHost.casterName : 'No host'} (Host)
                {guestCount > 0 && ` + ${guestCount} guest${guestCount > 1 ? 's' : ''}`}
              </p>
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
}
