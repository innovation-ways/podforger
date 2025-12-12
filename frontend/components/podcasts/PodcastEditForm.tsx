/**
 * PodcastEditForm Component (F058 - Redesigned)
 *
 * Modern Spotify-inspired slide-over drawer for podcast editing.
 * Features card-based sections, green accent colors, smooth animations,
 * and proper scrolling for all viewport sizes.
 */

'use client';

import { useState, useEffect, useRef } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { ScheduleSelector } from './ScheduleSelector';
import { ContentAreaChipSelector } from './ContentAreaChipSelector';
import { CoverImageUpload } from './CoverImageUpload';
import { useContentAreas } from '@/lib/hooks/useContentAreas';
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
} from 'lucide-react';
import type { Podcast } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';

// Form validation schema
const podcastEditSchema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters').max(200),
  description: z.string().max(2000).optional(),
  schedule: z.object({
    frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
    day_of_week: z.number().min(0).max(6).nullable().optional(),
    time_of_day: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/).nullable().optional(),
  }),
  content_area_ids: z.array(z.number()).max(5).optional(),
});

type PodcastEditFormData = z.infer<typeof podcastEditSchema>;

interface PodcastEditFormProps {
  podcast: Podcast;
  onSave: (data: PodcastEditFormData) => Promise<void>;
  onCancel: () => void;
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

export function PodcastEditForm({ podcast, onSave, onCancel }: PodcastEditFormProps) {
  const { data: contentAreas, isLoading: isLoadingAreas } = useContentAreas();
  const [saveStatus, setSaveStatus] = useState<'idle' | 'saving' | 'success' | 'error'>('idle');
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Build the cover image URL using the Next.js proxy route for authentication
  // The proxy route forwards the session cookie to the backend
  const existingCoverUrl = podcast.coverImageUrl
    ? `/api/podcasts/${podcast.podcastId}/cover`
    : null;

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
    },
  });

  const { handleSubmit, formState: { errors, isSubmitting }, register, setValue, watch } = form;

  // Reset save status after success
  useEffect(() => {
    if (saveStatus === 'success') {
      const timer = setTimeout(() => setSaveStatus('idle'), 2000);
      return () => clearTimeout(timer);
    }
  }, [saveStatus]);

  const handleFormSubmit = async (data: PodcastEditFormData) => {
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
        <form onSubmit={handleSubmit(handleFormSubmit)} className="flex flex-col flex-1 min-h-0">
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
                    className="ml-4 border-yellow-500/30 text-yellow-600 hover:bg-yellow-500/10 hover:text-yellow-500"
                  >
                    <Archive className="w-4 h-4 mr-2" />
                    Archive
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
                    className="ml-4 border-destructive/30 text-destructive hover:bg-destructive/10"
                  >
                    <Trash2 className="w-4 h-4 mr-2" />
                    Delete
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
