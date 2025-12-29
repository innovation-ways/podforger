'use client';

import { useState, useEffect } from 'react';
import Image from 'next/image';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  Calendar,
  ChevronRight,
  Loader2,
  Mic,
  Plus,
  Sparkles,
  Check,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { ScheduleFrequencySelect } from './ScheduleFrequencySelect';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { useUserProfile } from '@/lib/hooks/useUserProfile';
import { podcastSchedules } from '@/lib/api/schedules';
import type { Podcast } from '@/lib/types/wizard';
import defaultPodcastLogo from '@/assets/default_podcast_logo.png';
import { getCoverImageUrl } from '@/lib/utils/cover-image';

interface CreateScheduleDialogProps {
  /** Optional custom trigger element (not used when controlled) */
  trigger?: React.ReactNode;
  /** Callback when schedule is successfully created */
  onSuccess?: () => void;
  /** Controlled mode: dialog open state */
  open?: boolean;
  /** Controlled mode: callback when open state changes */
  onOpenChange?: (open: boolean) => void;
}

/**
 * Get browser's default timezone as fallback
 */
function getBrowserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch {
    return 'UTC';
  }
}

/**
 * Truncate text to a maximum length with ellipsis
 */
function truncateText(text: string, maxLength: number): string {
  if (!text || text.length <= maxLength) return text;
  return text.slice(0, maxLength).trim() + '...';
}

/**
 * Podcast list item with image error handling
 */
function PodcastListItem({
  podcast,
  onSelect,
}: {
  podcast: Podcast;
  onSelect: (podcast: Podcast) => void;
}) {
  const [imageError, setImageError] = useState(false);
  const coverUrl = getCoverImageUrl(podcast.coverImageUrl);
  const shouldUseDefaultLogo = !coverUrl || imageError;

  // Truncate description to prevent overflow
  const truncatedDescription = truncateText(podcast.description || 'No description', 60);

  return (
    <button
      onClick={() => onSelect(podcast)}
      className="w-full flex items-center gap-3 p-3 rounded-lg border border-transparent hover:border-primary/30 hover:bg-primary/5 transition-all duration-200 text-left group overflow-hidden"
    >
      <div className="w-12 h-12 relative rounded-lg overflow-hidden flex-shrink-0 ring-2 ring-transparent group-hover:ring-primary/20 transition-all">
        {shouldUseDefaultLogo ? (
          <Image
            src={defaultPodcastLogo}
            alt={podcast.title}
            fill
            className="object-cover"
          />
        ) : (
          /* eslint-disable-next-line @next/next/no-img-element */
          <img
            src={coverUrl!}
            alt={podcast.title}
            className="absolute inset-0 w-full h-full object-cover"
            onError={() => setImageError(true)}
          />
        )}
      </div>
      <div className="w-0 flex-grow overflow-hidden">
        <p className="font-medium truncate group-hover:text-primary transition-colors">
          {podcast.title}
        </p>
        <p className="text-xs text-muted-foreground truncate">
          {truncatedDescription}
        </p>
      </div>
      <ChevronRight className="w-4 h-4 text-muted-foreground group-hover:text-primary group-hover:translate-x-0.5 transition-all" />
    </button>
  );
}

/**
 * Two-step dialog for creating a new schedule:
 * 1. Select a podcast
 * 2. Configure schedule settings
 */
export function CreateScheduleDialog({
  trigger,
  onSuccess,
  open: controlledOpen,
  onOpenChange: controlledOnOpenChange,
}: CreateScheduleDialogProps) {
  // Support both controlled and uncontrolled modes
  const [uncontrolledOpen, setUncontrolledOpen] = useState(false);
  const isControlled = controlledOpen !== undefined;
  const open = isControlled ? controlledOpen : uncontrolledOpen;
  const setOpen = isControlled ? controlledOnOpenChange! : setUncontrolledOpen;
  const [step, setStep] = useState<'select-podcast' | 'configure'>('select-podcast');
  const [selectedPodcast, setSelectedPodcast] = useState<Podcast | null>(null);
  const [isCreating, setIsCreating] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  // Form state
  const [cronExpression, setCronExpression] = useState('0 9 * * *');
  const [description, setDescription] = useState('');
  const [isActive, setIsActive] = useState(true);

  const queryClient = useQueryClient();
  const { data: podcasts, isLoading: isLoadingPodcasts } = usePodcasts({ status: 'active' });
  const { data: userProfile } = useUserProfile();

  // Get timezone from user profile or fall back to browser timezone
  const userTimezone = userProfile?.timezone || getBrowserTimezone();

  // Filter podcasts by search query
  const filteredPodcasts = podcasts?.filter((podcast) =>
    podcast.title.toLowerCase().includes(searchQuery.toLowerCase())
  ) || [];

  // Reset form when dialog opens/closes
  useEffect(() => {
    if (open) {
      setStep('select-podcast');
      setSelectedPodcast(null);
      setCronExpression('0 9 * * *');
      setDescription('');
      setIsActive(true);
      setSearchQuery('');
    }
  }, [open]);

  const handlePodcastSelect = (podcast: Podcast) => {
    setSelectedPodcast(podcast);
    setStep('configure');
  };

  const handleBack = () => {
    setStep('select-podcast');
  };

  const handleCreate = async () => {
    if (!selectedPodcast) return;

    setIsCreating(true);
    try {
      // Backend expects snake_case field names (fixed 2025-11-29)
      await podcastSchedules.create(selectedPodcast.podcastId, {
        cron_expression: cronExpression.trim(),
        description: description.trim() || undefined,
        is_active: isActive,
      } as unknown as Parameters<typeof podcastSchedules.create>[1]);

      // Invalidate queries to refresh data
      queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      queryClient.invalidateQueries({ queryKey: ['schedules', selectedPodcast.podcastId] });

      toast.success(`Schedule created for "${selectedPodcast.title}"`);
      setOpen(false);
      onSuccess?.();
    } catch (error) {
      const errMsg = error instanceof Error ? error.message : 'Unknown error';
      toast.error(`Failed to create schedule: ${errMsg}`);
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      {/* Only render trigger in uncontrolled mode */}
      {!isControlled && (
        <DialogTrigger asChild>
          {trigger || (
            <Button className="gap-2 bg-primary hover:bg-primary/90 shadow-lg shadow-primary/25 transition-all duration-200 hover:shadow-xl hover:shadow-primary/30">
              <Plus className="w-4 h-4" />
              <span>Create Schedule</span>
            </Button>
          )}
        </DialogTrigger>
      )}

      <DialogContent className="sm:max-w-lg overflow-hidden w-full">
        {/* Step 1: Select Podcast */}
        {step === 'select-podcast' && (
          <div className="w-full overflow-hidden">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-primary/10">
                  <Calendar className="w-5 h-5 text-primary" />
                </div>
                <span>Create New Schedule</span>
              </DialogTitle>
              <DialogDescription>
                Select a podcast to set up automatic episode generation.
              </DialogDescription>
            </DialogHeader>

            <div className="py-4 space-y-4 w-full overflow-hidden">
              {/* Search input */}
              <div className="relative">
                <Input
                  placeholder="Search podcasts..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-4 pr-4 h-10"
                />
              </div>

              {/* Podcast list */}
              <div className="space-y-2 max-h-[320px] overflow-y-auto overflow-x-hidden pr-1">
                {isLoadingPodcasts ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
                  </div>
                ) : filteredPodcasts.length === 0 ? (
                  <div className="text-center py-12">
                    <Mic className="w-12 h-12 mx-auto mb-3 text-muted-foreground/50" />
                    <p className="text-sm text-muted-foreground">
                      {searchQuery ? 'No podcasts match your search' : 'No podcasts available'}
                    </p>
                    {!searchQuery && (
                      <p className="text-xs text-muted-foreground mt-1">
                        Create a podcast first to set up schedules
                      </p>
                    )}
                  </div>
                ) : (
                  filteredPodcasts.map((podcast) => (
                    <PodcastListItem
                      key={podcast.podcastId}
                      podcast={podcast}
                      onSelect={handlePodcastSelect}
                    />
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {/* Step 2: Configure Schedule */}
        {step === 'configure' && selectedPodcast && (
          <>
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-primary/10">
                  <Sparkles className="w-5 h-5 text-primary" />
                </div>
                <span>Configure Schedule</span>
              </DialogTitle>
              <DialogDescription className="flex items-center gap-2">
                <span>Setting up schedule for</span>
                <span className="font-medium text-foreground">{selectedPodcast.title}</span>
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-5 py-4">
              <ScheduleFrequencySelect
                value={cronExpression}
                onChange={setCronExpression}
                timezone={userTimezone}
              />

              <div className="space-y-2">
                <Label htmlFor="description">Description (optional)</Label>
                <Input
                  id="description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="e.g., Daily morning episode"
                  maxLength={200}
                />
                <p className="text-xs text-muted-foreground">
                  A note to help you remember what this schedule is for
                </p>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-muted/50">
                <div className="space-y-0.5">
                  <Label htmlFor="is-active" className="cursor-pointer">Active</Label>
                  <p className="text-xs text-muted-foreground">
                    Start generating episodes immediately
                  </p>
                </div>
                <Switch
                  id="is-active"
                  checked={isActive}
                  onCheckedChange={setIsActive}
                />
              </div>
            </div>

            <DialogFooter className="gap-2 sm:gap-0">
              <Button
                type="button"
                variant="ghost"
                onClick={handleBack}
                disabled={isCreating}
              >
                Back
              </Button>
              <Button
                onClick={handleCreate}
                disabled={isCreating}
                className="gap-2"
              >
                {isCreating ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  <>
                    <Check className="w-4 h-4" />
                    Create Schedule
                  </>
                )}
              </Button>
            </DialogFooter>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
