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
import { CasterCardList } from './CasterCardList';
import { useContentAreas } from '@/lib/hooks/useContentAreas';
import { Save, X } from 'lucide-react';
import type { Podcast } from '@/lib/types/wizard';

// Form validation schema
const podcastEditSchema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters').max(200),
  description: z.string().max(2000).optional(),
  schedule: z.object({
    frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
    day_of_week: z.number().min(0).max(6).nullable().optional(),
    time_of_day: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/).nullable().optional(),
  }),
  caster_ids: z.array(z.number()).min(1, 'Select at least one caster'),
  content_area_ids: z.array(z.number()).min(1, 'Select at least one content area').max(5),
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
        frequency: podcast.episodeFrequency || 'weekly',
        day_of_week: podcast.publicationSchedule?.day_of_week ?? 0,
        time_of_day: podcast.publicationSchedule?.time_of_day ?? '09:00',
      },
      caster_ids: podcast.casters?.map((c) => c.casterId) || [],
      content_area_ids: podcast.contentAreas?.map((ca) => ca.contentAreaId) || [],
    },
  });

  const { handleSubmit, formState: { errors, isSubmitting }, register, setValue, watch } = form;

  const handleFormSubmit = async (data: PodcastEditFormData) => {
    try {
      // Include uploaded cover image URL if available
      const dataWithCover = {
        ...data,
        coverImageUrl: uploadedCoverUrl || undefined,
      };
      await onSave(dataWithCover);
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
            frequency: watch('schedule.frequency'),
            day_of_week: watch('schedule.day_of_week') ?? null,
            time_of_day: watch('schedule.time_of_day') ?? null,
          }}
          onChange={(newSchedule) => {
            setValue('schedule', newSchedule);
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
            selectedIds={watch('content_area_ids')}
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

      {/* Caster Selection */}
      <div className="space-y-2">
        <Label>Podcast Hosts (Casters)</Label>
        <CasterCardList
          selectedIds={watch('caster_ids')}
          onChange={(ids) => setValue('caster_ids', ids)}
        />
        {errors.caster_ids && (
          <p className="text-sm text-red-600 dark:text-red-400">{errors.caster_ids.message}</p>
        )}
      </div>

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
