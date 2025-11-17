/**
 * PodcastEditForm Component (F058)
 *
 * Comprehensive edit form for podcast configuration
 * Integrates: Cover upload, Schedule, Content Areas, Casters
 */

'use client';

import { useState } from 'react';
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
import { Save, X } from 'lucide-react';
import type { Podcast } from '@/lib/types/wizard';

// Form validation schema (F058 update endpoint only accepts: title, description, episode_frequency, publication_schedule, content_area_ids)
const podcastEditSchema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters').max(200),
  description: z.string().max(2000).optional(),
  schedule: z.object({
    frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
    day_of_week: z.number().min(0).max(6).nullable().optional(),
    time_of_day: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/).nullable().optional(),
  }),
  content_area_ids: z.array(z.number()).max(5).optional(),
  // Note: caster_ids not included - F058 endpoint doesn't accept them
});

type PodcastEditFormData = z.infer<typeof podcastEditSchema>;

interface PodcastEditFormProps {
  podcast: Podcast;
  onSave: (data: PodcastEditFormData) => Promise<void>;
  onCancel: () => void;
}

export function PodcastEditForm({ podcast, onSave, onCancel }: PodcastEditFormProps) {
  const { data: contentAreas, isLoading: isLoadingAreas } = useContentAreas();
  const [uploadedCoverUrl, setUploadedCoverUrl] = useState<string | null>(null);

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

  const handleFormSubmit = async (data: PodcastEditFormData) => {
    try {
      console.log('Form submit handler called with data:', data);
      console.log('Form errors:', errors);
      // Include uploaded cover image URL if available
      const dataWithCover = {
        ...data,
        coverImageUrl: uploadedCoverUrl || undefined,
      };
      console.log('Calling onSave with:', dataWithCover);
      await onSave(dataWithCover);
      console.log('onSave completed successfully');
    } catch (error) {
      console.error('Failed to save podcast:', error);
    }
  };

  return (
    <form
      onSubmit={handleSubmit(handleFormSubmit)}
      className="p-6 space-y-6 bg-slate-50 dark:bg-slate-900/50 border-b border-slate-200 dark:border-slate-800"
    >
      {/* Title */}
      <div className="space-y-2">
        <Label htmlFor="title">Podcast Title</Label>
        <Input
          id="title"
          {...register('title')}
          placeholder="Enter podcast title"
          className="max-w-2xl"
        />
        {errors.title && (
          <p className="text-sm text-red-600 dark:text-red-400">{errors.title.message}</p>
        )}
      </div>

      {/* Description */}
      <div className="space-y-2">
        <Label htmlFor="description">Description</Label>
        <Textarea
          id="description"
          {...register('description')}
          placeholder="Enter podcast description"
          rows={3}
          className="max-w-2xl"
        />
        {errors.description && (
          <p className="text-sm text-red-600 dark:text-red-400">{errors.description.message}</p>
        )}
      </div>

      {/* Cover Image Upload */}
      <div className="space-y-2">
        <Label>Cover Image</Label>
        <CoverImageUpload
          currentImageUrl={uploadedCoverUrl || podcast.coverImageUrl}
          onUploadComplete={(url) => setUploadedCoverUrl(url)}
        />
      </div>

      {/* Schedule Selector */}
      <div className="space-y-2">
        <Label>Episode Schedule</Label>
        <ScheduleSelector
          value={{
            frequency: watch('schedule.frequency') as any,
            dayOfWeek: (watch('schedule.day_of_week') ?? null) as any,
            timeOfDay: (watch('schedule.time_of_day') ?? null) as any,
          }}
          onChange={(newSchedule) => {
            setValue('schedule', newSchedule as any);
          }}
        />
      </div>

      {/* Content Area Chip Selector */}
      <div className="space-y-2">
        <Label>Content Areas (max 5)</Label>
        {isLoadingAreas ? (
          <p className="text-sm text-slate-500 dark:text-slate-400">Loading content areas...</p>
        ) : (
          <ContentAreaChipSelector
            allContentAreas={contentAreas || []}
            selectedIds={watch('content_area_ids') || []}
            onChange={(ids) => setValue('content_area_ids', ids)}
            maxAreas={5}
          />
        )}
        {errors.content_area_ids && (
          <p className="text-sm text-red-600 dark:text-red-400">
            {errors.content_area_ids.message}
          </p>
        )}
      </div>

      {/* Note: Caster selection not included - F058 endpoint doesn't accept caster_ids in updates */}

      {/* Action Buttons */}
      <div className="flex gap-3 pt-4 border-t border-slate-200 dark:border-slate-800">
        <Button
          type="submit"
          disabled={isSubmitting}
          className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
        >
          <Save className="w-4 h-4 mr-2" />
          {isSubmitting ? 'Saving...' : 'Save Changes'}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={isSubmitting}
        >
          <X className="w-4 h-4 mr-2" />
          Cancel
        </Button>
      </div>
    </form>
  );
}
