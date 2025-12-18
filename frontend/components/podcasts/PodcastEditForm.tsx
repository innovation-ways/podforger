/**
 * PodcastEditForm Component (F058 - Redesigned)
 *
 * Modern Spotify-inspired slide-over drawer for podcast editing.
 * Features card-based sections, green accent colors, smooth animations,
 * and proper scrolling for all viewport sizes.
 *
 * Now includes: Casters selection, Target Duration, and Segment configuration
 */

'use client';

import { useState, useEffect, useRef, useMemo } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Slider } from '@/components/ui/slider';
import { Badge } from '@/components/ui/badge';
import { ScheduleSelector } from './ScheduleSelector';
import { ContentAreaChipSelector } from './ContentAreaChipSelector';
import { CoverImageUpload } from './CoverImageUpload';
import { useContentAreas } from '@/lib/hooks/useContentAreas';
import { useCasters } from '@/lib/hooks/useCasters';
import {
  Save,
  X,
  Mic2,
  Image as ImageIcon,
  Calendar,
  Grid3X3,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Archive,
  Trash2,
  Users,
  Clock,
  Layers,
  Mic,
  Check,
} from 'lucide-react';
import type { Podcast, SegmentMixConfiguration } from '@/lib/types/wizard';
import { getDefaultSegmentMix } from '@/lib/types/wizard';
import type { CasterResponse } from '@/lib/types/caster';
import { cn } from '@/lib/utils';

// Segment config schema
// Allow 0 duration for disabled segments, but when enabled minimum is 0.5
const segmentConfigSchema = z.object({
  enabled: z.boolean(),
  targetDuration: z.number().min(0).max(30),
});

// Form validation schema - extended with casters, duration, and segments
const podcastEditSchema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters').max(200),
  description: z.string().max(2000).optional(),
  schedule: z.object({
    frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
    day_of_week: z.number().min(0).max(6).nullable().optional(),
    time_of_day: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/).nullable().optional(),
  }),
  content_area_ids: z.array(z.number()).max(5).optional(),
  // New fields
  host_caster_id: z.number().nullable().optional(),
  guest_caster_ids: z.array(z.number()).max(10).optional(),
  target_duration_minutes: z.number().min(10).max(60).optional(),
  segment_mix: z.object({
    totalTargetDuration: z.number(),
    segments: z.object({
      introSegment: segmentConfigSchema.optional(),
      newsSegment: segmentConfigSchema.optional(),
      topicSegments: z.array(segmentConfigSchema),
      outroSegment: segmentConfigSchema.optional(),
    }),
  }).optional(),
});

type PodcastEditFormData = z.infer<typeof podcastEditSchema>;

interface PodcastEditFormProps {
  podcast: Podcast;
  onSave: (data: PodcastEditFormData) => Promise<void>;
  onCancel: () => void;
  onArchive?: () => void;
  onDelete?: () => void;
  isArchiving?: boolean;
  isDeleting?: boolean;
}

// Section card wrapper component
function SectionCard({
  icon: Icon,
  title,
  description,
  children,
  delay = 0,
}: {
  icon: React.ElementType;
  title: string;
  description?: string;
  children: React.ReactNode;
  delay?: number;
}) {
  return (
    <div
      className="group relative rounded-2xl border border-border/50 bg-secondary/30 backdrop-blur-sm overflow-hidden transition-all duration-300 hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5"
      style={{
        animation: `slideInCard 0.5s ease-out ${delay}ms forwards`,
        opacity: 0,
      }}
    >
      {/* Gradient accent line */}
      <div className="absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r from-primary/50 via-primary to-primary/50 opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

      {/* Header */}
      <div className="flex items-center gap-3 px-5 py-4 border-b border-border/30">
        <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-primary/10 text-primary transition-all duration-300 group-hover:bg-primary/20 group-hover:shadow-lg group-hover:shadow-primary/20">
          <Icon className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-foreground" style={{ fontFamily: 'var(--font-clash)' }}>
            {title}
          </h3>
          {description && (
            <p className="text-sm text-muted-foreground truncate">{description}</p>
          )}
        </div>
      </div>

      {/* Content */}
      <div className="p-5">
        {children}
      </div>
    </div>
  );
}

export function PodcastEditForm({
  podcast,
  onSave,
  onCancel,
  onArchive,
  onDelete,
  isArchiving = false,
  isDeleting = false,
}: PodcastEditFormProps) {
  const { data: contentAreas, isLoading: isLoadingAreas } = useContentAreas();
  const { data: castersData, isLoading: isLoadingCasters } = useCasters({ isActive: true });
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'success' | 'error'>('idle');
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Build the cover image URL using the Next.js proxy route for authentication
  // The proxy route forwards the session cookie to the backend
  const existingCoverUrl = podcast.coverImageUrl
    ? `/api/podcasts/${podcast.podcastId}/cover`
    : null;

  // Get default segment mix or use podcast's existing segment mix
  // Supports both database format (segments.intro.included) and legacy format (includeIntro)
  const getInitialSegmentMix = (): SegmentMixConfiguration => {
    if (podcast.segmentMix) {
      const mix = podcast.segmentMix as any;

      // Check for database format: segments.intro.included, segments.news.included, etc.
      if (mix.segments) {
        const dbSegments = mix.segments;
        return {
          totalTargetDuration: mix.totalDurationMinutes || podcast.targetDurationMinutes || 30,
          segments: {
            introSegment: {
              enabled: dbSegments.intro?.included ?? true,
              targetDuration: dbSegments.intro?.targetMinutes ?? dbSegments.intro?.estimatedMinutes ?? 2,
            },
            newsSegment: {
              enabled: dbSegments.news?.included ?? true,
              targetDuration: dbSegments.news?.targetMinutes ?? dbSegments.news?.estimatedMinutes ?? 10,
            },
            topicSegments: [{
              enabled: dbSegments.topics?.included ?? true,
              targetDuration: dbSegments.topics?.targetMinutes ?? dbSegments.topics?.estimatedMinutes ?? 15,
            }],
            outroSegment: {
              enabled: dbSegments.outro?.included ?? true,
              targetDuration: dbSegments.outro?.targetMinutes ?? dbSegments.outro?.estimatedMinutes ?? 1,
            },
          },
        };
      }

      // Fallback to legacy format: includeIntro, includeNews, etc.
      return {
        totalTargetDuration: podcast.targetDurationMinutes || 30,
        segments: {
          introSegment: { enabled: mix.includeIntro ?? true, targetDuration: 2 },
          newsSegment: { enabled: mix.includeNews ?? true, targetDuration: 10 },
          topicSegments: [{ enabled: mix.includeTopics ?? true, targetDuration: 15 }],
          outroSegment: { enabled: mix.includeOutro ?? true, targetDuration: 1 },
        },
      };
    }
    return getDefaultSegmentMix();
  };

  const form = useForm<PodcastEditFormData>({
    resolver: zodResolver(podcastEditSchema),
    defaultValues: {
      title: podcast.title,
      description: podcast.description || '',
      schedule: {
        frequency: (podcast.episodeFrequency === 'weekly_custom' ? 'weekly' : podcast.episodeFrequency) || 'weekly',
        day_of_week: podcast.publicationSchedule?.dayOfWeek ?? 0,
        time_of_day: podcast.publicationSchedule?.timeOfDay ?? '09:00',
      },
      content_area_ids: podcast.contentAreaIds || [],
      // New fields
      host_caster_id: podcast.hostCasterId || null,
      guest_caster_ids: podcast.guestCasterIds || [],
      target_duration_minutes: podcast.targetDurationMinutes || 30,
      segment_mix: getInitialSegmentMix(),
    },
  });

  const { handleSubmit, formState: { errors, isSubmitting }, register, setValue, watch } = form;

  // Watch values for controlled components
  const watchedHostCasterId = watch('host_caster_id');
  const watchedGuestCasterIds = watch('guest_caster_ids') || [];
  const watchedDuration = watch('target_duration_minutes') || 30;
  const watchedSegmentMix = watch('segment_mix') || getInitialSegmentMix();

  // Get casters list
  const casters: CasterResponse[] = castersData?.items || [];

  // Filter casters for selection (exclude current host from guest selection)
  const availableGuestCasters = useMemo(() => {
    return casters.filter((c: CasterResponse) => c.casterId !== watchedHostCasterId);
  }, [casters, watchedHostCasterId]);

  // Calculate total content duration from segments
  const totalContentDuration = useMemo(() => {
    const segments = watchedSegmentMix?.segments;
    if (!segments) return 0;
    let total = 0;
    if (segments.introSegment?.enabled) total += segments.introSegment.targetDuration;
    if (segments.newsSegment?.enabled) total += segments.newsSegment.targetDuration;
    segments.topicSegments?.forEach(seg => {
      if (seg.enabled) total += seg.targetDuration;
    });
    if (segments.outroSegment?.enabled) total += segments.outroSegment.targetDuration;
    return total;
  }, [watchedSegmentMix]);

  // Update segment helper
  const updateSegment = (segmentKey: 'introSegment' | 'newsSegment' | 'outroSegment', updates: { enabled?: boolean; targetDuration?: number }) => {
    const currentMix = watchedSegmentMix || getInitialSegmentMix();
    const currentSegment = currentMix.segments[segmentKey] || { enabled: false, targetDuration: 2 };
    setValue('segment_mix', {
      ...currentMix,
      segments: {
        ...currentMix.segments,
        [segmentKey]: { ...currentSegment, ...updates },
      },
    }, { shouldDirty: true });
  };

  // Update topic segment helper
  const updateTopicSegment = (updates: { enabled?: boolean; targetDuration?: number }) => {
    const currentMix = watchedSegmentMix || getInitialSegmentMix();
    const currentTopic = currentMix.segments.topicSegments?.[0] || { enabled: true, targetDuration: 15 };
    setValue('segment_mix', {
      ...currentMix,
      segments: {
        ...currentMix.segments,
        topicSegments: [{ ...currentTopic, ...updates }],
      },
    }, { shouldDirty: true });
  };

  // Reset save status after success
  useEffect(() => {
    if (saveStatus === 'success') {
      const timer = setTimeout(() => setSaveStatus('idle'), 2000);
      return () => clearTimeout(timer);
    }
  }, [saveStatus]);

  const handleFormSubmit = async (data: PodcastEditFormData) => {
    console.log('[PodcastEditForm] handleFormSubmit called with data:', JSON.stringify(data, null, 2));
    try {
      setSaveStatus('saving');
      // Cover image is handled separately via direct upload to database
      // No need to include coverImageUrl in the form data
      await onSave(data);
      setSaveStatus('success');
    } catch (error) {
      console.error('Failed to save podcast:', error);
      setSaveStatus('error');
    }
  };

  // Debug: Log form validation errors
  const onFormError = (errors: any) => {
    console.error('[PodcastEditForm] Form validation errors:', JSON.stringify(errors, null, 2));
  };

  return (
    <>
      {/* Keyframe animation for slide-in cards */}
      <style jsx global>{`
        @keyframes slideInCard {
          from {
            opacity: 0;
            transform: translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes panelSlideIn {
          from {
            opacity: 0;
            transform: translateX(20px);
          }
          to {
            opacity: 1;
            transform: translateX(0);
          }
        }

        @keyframes pulseSuccess {
          0%, 100% {
            box-shadow: 0 0 0 0 rgba(29, 185, 84, 0.4);
          }
          50% {
            box-shadow: 0 0 0 8px rgba(29, 185, 84, 0);
          }
        }

        /* Custom scrollbar for edit panel */
        .edit-panel-scroll::-webkit-scrollbar {
          width: 6px;
        }
        .edit-panel-scroll::-webkit-scrollbar-track {
          background: transparent;
        }
        .edit-panel-scroll::-webkit-scrollbar-thumb {
          background: hsl(var(--border));
          border-radius: 3px;
        }
        .edit-panel-scroll::-webkit-scrollbar-thumb:hover {
          background: hsl(var(--primary) / 0.5);
        }
      `}</style>

      {/* Edit Panel Container - Fixed height with scrollable content */}
      <div
        className="relative flex flex-col rounded-2xl bg-gradient-to-b from-secondary/50 to-background border border-border/50 shadow-2xl shadow-black/10 max-h-[calc(100vh-12rem)]"
        style={{ animation: 'panelSlideIn 0.4s ease-out forwards' }}
      >
        {/* Header with gradient */}
        <div className="relative px-6 py-5 border-b border-border/30 bg-gradient-to-r from-primary/5 via-transparent to-primary/5">
          {/* Decorative elements */}
          <div className="absolute top-0 left-0 w-32 h-32 bg-primary/10 rounded-full blur-3xl -translate-x-1/2 -translate-y-1/2" />
          <div className="absolute top-0 right-0 w-24 h-24 bg-primary/5 rounded-full blur-2xl translate-x-1/2 -translate-y-1/2" />

          <div className="relative flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center justify-center w-12 h-12 rounded-2xl bg-primary/10 border border-primary/20 shadow-lg shadow-primary/10">
                <Sparkles className="w-6 h-6 text-primary" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-foreground" style={{ fontFamily: 'var(--font-clash)' }}>
                  Edit Podcast
                </h2>
                <p className="text-sm text-muted-foreground">
                  Customize your podcast settings
                </p>
              </div>
            </div>

            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={onCancel}
              className="rounded-xl hover:bg-destructive/10 hover:text-destructive transition-colors"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </div>

        {/* Form Content - Scrollable */}
        <form onSubmit={handleSubmit(handleFormSubmit, onFormError)} className="flex flex-col flex-1 min-h-0">
          <div
            ref={scrollContainerRef}
            className="flex-1 overflow-y-auto edit-panel-scroll p-6"
          >
          <div className="space-y-5">
            {/* Basic Info Section */}
            <SectionCard
              icon={Mic2}
              title="Basic Information"
              description="Name and describe your podcast"
              delay={100}
            >
              <div className="space-y-4">
                {/* Title */}
                <div className="space-y-2">
                  <Label htmlFor="title" className="text-sm font-medium text-foreground">
                    Podcast Title
                  </Label>
                  <Input
                    id="title"
                    {...register('title')}
                    placeholder="Enter a memorable title..."
                    className="h-11 rounded-xl bg-background/50 border-border/50 focus:border-primary focus:ring-2 focus:ring-primary/20 transition-all"
                  />
                  {errors.title && (
                    <p className="flex items-center gap-1.5 text-sm text-destructive">
                      <AlertCircle className="w-3.5 h-3.5" />
                      {errors.title.message}
                    </p>
                  )}
                </div>

                {/* Description */}
                <div className="space-y-2">
                  <Label htmlFor="description" className="text-sm font-medium text-foreground">
                    Description
                  </Label>
                  <Textarea
                    id="description"
                    {...register('description')}
                    placeholder="Tell listeners what your podcast is about..."
                    rows={4}
                    className="rounded-xl bg-background/50 border-border/50 focus:border-primary focus:ring-2 focus:ring-primary/20 transition-all resize-none"
                  />
                  {errors.description && (
                    <p className="flex items-center gap-1.5 text-sm text-destructive">
                      <AlertCircle className="w-3.5 h-3.5" />
                      {errors.description.message}
                    </p>
                  )}
                </div>
              </div>
            </SectionCard>

            {/* Cover Image Section */}
            <SectionCard
              icon={ImageIcon}
              title="Cover Art"
              description="Upload your podcast artwork"
              delay={200}
            >
              <CoverImageUpload
                podcastId={podcast.podcastId}
                currentImageUrl={existingCoverUrl}
              />
            </SectionCard>

            {/* Schedule Section */}
            <SectionCard
              icon={Calendar}
              title="Episode Schedule"
              description="When to generate new episodes"
              delay={300}
            >
              <ScheduleSelector
                value={{
                  frequency: watch('schedule.frequency') as any,
                  dayOfWeek: (watch('schedule.day_of_week') ?? null) as any,
                  timeOfDay: (watch('schedule.time_of_day') ?? null) as any,
                }}
                onChange={(newSchedule) => {
                  // Map camelCase from ScheduleSelector to snake_case for form schema
                  // Use shouldDirty and shouldValidate to trigger re-render for watched fields
                  setValue('schedule.frequency', newSchedule.frequency, { shouldDirty: true });
                  setValue('schedule.day_of_week', newSchedule.dayOfWeek, { shouldDirty: true });
                  setValue('schedule.time_of_day', newSchedule.timeOfDay, { shouldDirty: true });
                }}
              />
            </SectionCard>

            {/* Content Areas Section */}
            <SectionCard
              icon={Grid3X3}
              title="Content Areas"
              description="Choose up to 5 topics for your podcast"
              delay={400}
            >
              {isLoadingAreas ? (
                <div className="flex items-center justify-center py-8">
                  <div className="flex items-center gap-3 text-muted-foreground">
                    <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
                    <span className="text-sm">Loading content areas...</span>
                  </div>
                </div>
              ) : (
                <ContentAreaChipSelector
                  allContentAreas={contentAreas || []}
                  selectedIds={watch('content_area_ids') || []}
                  onChange={(ids) => setValue('content_area_ids', ids)}
                  maxAreas={5}
                />
              )}
              {errors.content_area_ids && (
                <p className="flex items-center gap-1.5 mt-2 text-sm text-destructive">
                  <AlertCircle className="w-3.5 h-3.5" />
                  {errors.content_area_ids.message}
                </p>
              )}
            </SectionCard>

            {/* Host & Guests Section */}
            <SectionCard
              icon={Users}
              title="Podcast Hosts & Guests"
              description="Select the voices for your podcast"
              delay={450}
            >
              {isLoadingCasters ? (
                <div className="flex items-center justify-center py-8">
                  <div className="flex items-center gap-3 text-muted-foreground">
                    <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
                    <span className="text-sm">Loading casters...</span>
                  </div>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Host Selection */}
                  <div className="space-y-3">
                    <div className="flex items-center gap-2">
                      <Mic className="w-4 h-4 text-primary" />
                      <Label className="text-sm font-medium">Host Caster</Label>
                    </div>
                    <div className="grid grid-cols-2 gap-2 max-h-[200px] overflow-y-auto p-1">
                      {casters.map((caster: CasterResponse) => {
                        const isSelected = watchedHostCasterId === caster.casterId;
                        return (
                          <button
                            key={caster.casterId}
                            type="button"
                            onClick={() => {
                              setValue('host_caster_id', caster.casterId, { shouldDirty: true });
                              // Remove from guests if selected as host
                              if (watchedGuestCasterIds.includes(caster.casterId)) {
                                setValue('guest_caster_ids', watchedGuestCasterIds.filter(id => id !== caster.casterId), { shouldDirty: true });
                              }
                            }}
                            className={cn(
                              "flex items-center gap-2 p-2.5 rounded-lg border transition-all text-left",
                              isSelected
                                ? "border-primary bg-primary/10 text-primary"
                                : "border-border/50 hover:border-primary/30 hover:bg-secondary/50"
                            )}
                          >
                            <div className={cn(
                              "w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold flex-shrink-0",
                              isSelected ? "bg-primary text-primary-foreground" : "bg-secondary text-foreground"
                            )}>
                              {caster.casterName?.charAt(0) || 'C'}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium truncate">{caster.casterName}</p>
                              <p className="text-xs text-muted-foreground truncate">{caster.languageCode?.toUpperCase()}</p>
                            </div>
                            {isSelected && <Check className="w-4 h-4 text-primary flex-shrink-0" />}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Guest Selection */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Users className="w-4 h-4 text-muted-foreground" />
                        <Label className="text-sm font-medium">Guest Casters</Label>
                      </div>
                      <Badge variant="secondary" className="text-xs">
                        {watchedGuestCasterIds.length}/10 selected
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Select up to 10 guests who may appear in your episodes
                    </p>
                    <div className="grid grid-cols-2 gap-2 max-h-[200px] overflow-y-auto p-1">
                      {availableGuestCasters.map((caster: CasterResponse) => {
                        const isSelected = watchedGuestCasterIds.includes(caster.casterId);
                        const isDisabled = !isSelected && watchedGuestCasterIds.length >= 10;
                        return (
                          <button
                            key={caster.casterId}
                            type="button"
                            disabled={isDisabled}
                            onClick={() => {
                              if (isSelected) {
                                setValue('guest_caster_ids', watchedGuestCasterIds.filter(id => id !== caster.casterId), { shouldDirty: true });
                              } else if (watchedGuestCasterIds.length < 10) {
                                setValue('guest_caster_ids', [...watchedGuestCasterIds, caster.casterId], { shouldDirty: true });
                              }
                            }}
                            className={cn(
                              "flex items-center gap-2 p-2.5 rounded-lg border transition-all text-left",
                              isSelected
                                ? "border-primary bg-primary/10 text-primary"
                                : "border-border/50 hover:border-primary/30 hover:bg-secondary/50",
                              isDisabled && "opacity-50 cursor-not-allowed"
                            )}
                          >
                            <div className={cn(
                              "w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold flex-shrink-0",
                              isSelected ? "bg-primary text-primary-foreground" : "bg-secondary text-foreground"
                            )}>
                              {caster.casterName?.charAt(0) || 'C'}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium truncate">{caster.casterName}</p>
                              <p className="text-xs text-muted-foreground truncate">{caster.languageCode?.toUpperCase()}</p>
                            </div>
                            {isSelected && <Check className="w-4 h-4 text-primary flex-shrink-0" />}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}
            </SectionCard>

            {/* Target Duration Section */}
            <SectionCard
              icon={Clock}
              title="Target Duration"
              description="Set the target length for your episodes"
              delay={500}
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <Label className="text-sm font-medium">Episode Duration</Label>
                  <Badge variant="outline" className="text-lg px-4 py-1 font-semibold">
                    {watchedDuration} min
                  </Badge>
                </div>
                <Slider
                  value={[watchedDuration]}
                  onValueChange={(values) => setValue('target_duration_minutes', values[0], { shouldDirty: true })}
                  min={10}
                  max={60}
                  step={5}
                  className="w-full"
                />
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>10 min</span>
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    Content: {totalContentDuration} min • Overhead: ~{watchedDuration - totalContentDuration} min
                  </span>
                  <span>60 min</span>
                </div>
              </div>
            </SectionCard>

            {/* Segment Configuration Section */}
            <SectionCard
              icon={Layers}
              title="Episode Segments"
              description="Configure which segments to include"
              delay={550}
            >
              <div className="space-y-3">
                {/* Intro Segment */}
                <div className="flex items-center justify-between p-3 rounded-lg bg-background/50 border border-border/30">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="intro-segment"
                      checked={watchedSegmentMix?.segments?.introSegment?.enabled || false}
                      onCheckedChange={(enabled) => updateSegment('introSegment', { enabled })}
                    />
                    <Label htmlFor="intro-segment" className="text-sm font-medium cursor-pointer">
                      Intro
                    </Label>
                  </div>
                  {watchedSegmentMix?.segments?.introSegment?.enabled && (
                    <div className="flex items-center gap-2">
                      <Slider
                        value={[watchedSegmentMix.segments.introSegment.targetDuration]}
                        onValueChange={(values) => updateSegment('introSegment', { targetDuration: values[0] })}
                        min={0.5}
                        max={5}
                        step={0.5}
                        className="w-24"
                      />
                      <span className="text-xs text-muted-foreground w-12">
                        {watchedSegmentMix.segments.introSegment.targetDuration} min
                      </span>
                    </div>
                  )}
                </div>

                {/* News Segment */}
                <div className="flex items-center justify-between p-3 rounded-lg bg-background/50 border border-border/30">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="news-segment"
                      checked={watchedSegmentMix?.segments?.newsSegment?.enabled || false}
                      onCheckedChange={(enabled) => updateSegment('newsSegment', { enabled })}
                    />
                    <Label htmlFor="news-segment" className="text-sm font-medium cursor-pointer">
                      News Updates
                    </Label>
                  </div>
                  {watchedSegmentMix?.segments?.newsSegment?.enabled && (
                    <div className="flex items-center gap-2">
                      <Slider
                        value={[watchedSegmentMix.segments.newsSegment.targetDuration]}
                        onValueChange={(values) => updateSegment('newsSegment', { targetDuration: values[0] })}
                        min={3}
                        max={20}
                        step={1}
                        className="w-24"
                      />
                      <span className="text-xs text-muted-foreground w-12">
                        {watchedSegmentMix.segments.newsSegment.targetDuration} min
                      </span>
                    </div>
                  )}
                </div>

                {/* Main Topics Segment */}
                <div className="flex items-center justify-between p-3 rounded-lg bg-background/50 border border-border/30">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="topic-segment"
                      checked={watchedSegmentMix?.segments?.topicSegments?.[0]?.enabled || false}
                      onCheckedChange={(enabled) => updateTopicSegment({ enabled })}
                    />
                    <Label htmlFor="topic-segment" className="text-sm font-medium cursor-pointer">
                      Main Topics <span className="text-destructive">*</span>
                    </Label>
                  </div>
                  {watchedSegmentMix?.segments?.topicSegments?.[0]?.enabled && (
                    <div className="flex items-center gap-2">
                      <Slider
                        value={[watchedSegmentMix.segments.topicSegments[0].targetDuration]}
                        onValueChange={(values) => updateTopicSegment({ targetDuration: values[0] })}
                        min={3}
                        max={30}
                        step={1}
                        className="w-24"
                      />
                      <span className="text-xs text-muted-foreground w-12">
                        {watchedSegmentMix.segments.topicSegments[0].targetDuration} min
                      </span>
                    </div>
                  )}
                </div>

                {/* Outro Segment */}
                <div className="flex items-center justify-between p-3 rounded-lg bg-background/50 border border-border/30">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="outro-segment"
                      checked={watchedSegmentMix?.segments?.outroSegment?.enabled || false}
                      onCheckedChange={(enabled) => updateSegment('outroSegment', { enabled })}
                    />
                    <Label htmlFor="outro-segment" className="text-sm font-medium cursor-pointer">
                      Outro
                    </Label>
                  </div>
                  {watchedSegmentMix?.segments?.outroSegment?.enabled && (
                    <div className="flex items-center gap-2">
                      <Slider
                        value={[watchedSegmentMix.segments.outroSegment.targetDuration]}
                        onValueChange={(values) => updateSegment('outroSegment', { targetDuration: values[0] })}
                        min={0.5}
                        max={3}
                        step={0.5}
                        className="w-24"
                      />
                      <span className="text-xs text-muted-foreground w-12">
                        {watchedSegmentMix.segments.outroSegment.targetDuration} min
                      </span>
                    </div>
                  )}
                </div>

                <p className="text-xs text-muted-foreground mt-2">
                  <strong>Note:</strong> Total content is {totalContentDuration} minutes. The remaining time is used for transitions and buffer.
                </p>
              </div>
            </SectionCard>

            {/* Podcast Actions Section */}
            <SectionCard
              icon={Archive}
              title="Podcast Actions"
              description="Archive or manage your podcast"
              delay={500}
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between p-4 rounded-xl bg-yellow-500/5 border border-yellow-500/20">
                  <div className="flex-1">
                    <p className="font-medium text-foreground">Archive Podcast</p>
                    <p className="text-sm text-muted-foreground">
                      Hide this podcast from your active list. You can restore it later.
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={onArchive}
                    disabled={!onArchive || isArchiving}
                    className="ml-4 border-yellow-500/30 text-yellow-600 hover:bg-yellow-500/10 hover:text-yellow-500 disabled:opacity-50"
                  >
                    {isArchiving ? (
                      <>
                        <div className="w-4 h-4 mr-2 border-2 border-yellow-500/30 border-t-yellow-500 rounded-full animate-spin" />
                        Archiving...
                      </>
                    ) : (
                      <>
                        <Archive className="w-4 h-4 mr-2" />
                        Archive
                      </>
                    )}
                  </Button>
                </div>
                <div className="flex items-center justify-between p-4 rounded-xl bg-destructive/5 border border-destructive/20">
                  <div className="flex-1">
                    <p className="font-medium text-foreground">Delete Podcast</p>
                    <p className="text-sm text-muted-foreground">
                      Permanently delete this podcast and all its episodes. This cannot be undone.
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={onDelete}
                    disabled={!onDelete || isDeleting}
                    className="ml-4 border-destructive/30 text-destructive hover:bg-destructive/10 disabled:opacity-50"
                  >
                    {isDeleting ? (
                      <>
                        <div className="w-4 h-4 mr-2 border-2 border-destructive/30 border-t-destructive rounded-full animate-spin" />
                        Deleting...
                      </>
                    ) : (
                      <>
                        <Trash2 className="w-4 h-4 mr-2" />
                        Delete
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </SectionCard>
          </div>
          </div>

          {/* Fixed Footer Actions - Outside scrollable area */}
          <div className="flex-shrink-0 px-6 py-4 bg-background/95 backdrop-blur-sm border-t border-border/30">
            <div className="flex items-center justify-between gap-4">
              <Button
                type="button"
                variant="ghost"
                onClick={onCancel}
                disabled={isSubmitting}
                className="gap-2 text-muted-foreground hover:text-foreground"
              >
                <X className="w-4 h-4" />
                Cancel
              </Button>

              <Button
                type="submit"
                disabled={isSubmitting}
                className={cn(
                  "gap-2 min-w-[140px] rounded-xl font-semibold transition-all duration-300",
                  "bg-primary hover:bg-primary/90 text-primary-foreground",
                  "hover:shadow-lg hover:shadow-primary/25",
                  saveStatus === 'success' && "bg-green-500 hover:bg-green-500",
                  saveStatus === 'error' && "bg-destructive hover:bg-destructive"
                )}
                style={saveStatus === 'success' ? { animation: 'pulseSuccess 0.6s ease-out' } : undefined}
              >
                {saveStatus === 'saving' && (
                  <>
                    <div className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                    Saving...
                  </>
                )}
                {saveStatus === 'success' && (
                  <>
                    <CheckCircle2 className="w-4 h-4" />
                    Saved!
                  </>
                )}
                {saveStatus === 'error' && (
                  <>
                    <AlertCircle className="w-4 h-4" />
                    Error
                  </>
                )}
                {saveStatus === 'idle' && (
                  <>
                    <Save className="w-4 h-4" />
                    Save Changes
                  </>
                )}
              </Button>
            </div>
          </div>
        </form>
      </div>
    </>
  );
}
