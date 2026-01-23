/**
 * Step 5: Review & Submit - Review all data and submit
 * F113: Added support for default cover submission
 */

'use client';

import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { useCreatePodcast, useUploadCoverImage } from '@/lib/hooks/usePodcasts';
import { castersApi, contentAreasApi } from '@/lib/api/wizard-api';
import { WizardFormData, PodcastCreateRequest, LANGUAGE_OPTIONS, DAY_OF_WEEK_OPTIONS } from '@/lib/types/wizard';
import { fetchDefaultCoverWithFallback, getDefaultCoverUrl } from '@/lib/utils/cover-image';
import { Loader2, Edit, CheckCircle } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';

interface ReviewStepProps {
  data: WizardFormData;
  onEditStep: (step: 1 | 2 | 3 | 4 | 5) => void;
}

export function ReviewStep({ data, onEditStep }: ReviewStepProps) {
  const router = useRouter();
  const createMutation = useCreatePodcast();
  const uploadMutation = useUploadCoverImage();

  // Fetch casters using wizard API
  const { data: castersResponse } = useQuery({
    queryKey: ['wizard-casters-review'],
    queryFn: () => castersApi.listReferences(),
  });

  // Fetch content areas using wizard API
  const { data: contentAreasResponse } = useQuery({
    queryKey: ['wizard-content-areas-review'],
    queryFn: () => contentAreasApi.list(),
  });

  // Extract arrays from responses
  const casterItems = castersResponse?.casters || [];
  const contentAreaItems = contentAreasResponse?.contentAreas || [];

  const isSubmitting = createMutation.isPending || uploadMutation.isPending;

  const languageLabel = LANGUAGE_OPTIONS.find(opt => opt.value === data.language)?.label || data.language;

  // Transform legacy segmentMix format to backend format
  const transformSegmentMix = (legacyMix: any, totalDuration: number) => {
    // If already in new format, return as-is
    if (legacyMix.totalDurationMinutes && legacyMix.segments) {
      return legacyMix;
    }

    // Calculate time distribution
    const overhead = 4; // intro (2) + outro (2)
    const transitions = 3; // default overhead
    const contentTime = totalDuration - overhead - transitions;
    const segmentsEnabled = [legacyMix.includeNews, legacyMix.includeTopics].filter(Boolean).length;
    const timePerSegment = segmentsEnabled > 0 ? Math.floor(contentTime / segmentsEnabled) : 0;

    return {
      totalDurationMinutes: totalDuration,
      segments: {
        intro: { included: true, estimatedMinutes: 2 },
        outro: { included: true, estimatedMinutes: 2 },
        news: { included: legacyMix.includeNews, targetMinutes: legacyMix.includeNews ? timePerSegment : 0 },
        topics: { included: legacyMix.includeTopics, targetMinutes: legacyMix.includeTopics ? timePerSegment : 0 }
      }
    };
  };

  const handleCreatePodcast = async () => {
    try {
      let coverImageData: string | undefined = undefined;

      // Upload cover image first if exists and get base64 data URL
      if (data.coverImageFile && data.isCustomCover) {
        const uploadResult = await uploadMutation.mutateAsync(data.coverImageFile);
        // The upload endpoint returns a base64 data URL in the 'url' field
        coverImageData = uploadResult.url;
      } else if (!data.isCustomCover && data.contentAreaIds.length > 0) {
        // F113: User is using default cover - fetch and convert to base64
        const firstContentAreaId = data.contentAreaIds[0];
        const selectedArea = contentAreaItems.find((ca: any) => ca.contentAreaId === firstContentAreaId);

        if (selectedArea?.defaultCoverFilename) {
          const defaultCoverUrl = getDefaultCoverUrl(selectedArea.defaultCoverFilename);
          coverImageData = await fetchDefaultCoverWithFallback(defaultCoverUrl) || undefined;
        }
      }

      // Prepare podcast data
      const podcastData: PodcastCreateRequest = {
        title: data.title,
        description: data.description,
        descriptionLlm: data.descriptionLlm || undefined, // F095: Include AI generation instructions
        language: data.language,
        coverImageData, // Use coverImageData (base64) instead of coverImageUrl
        targetDurationMinutes: data.targetDurationMinutes,
        segmentMix: transformSegmentMix(data.segmentMix, data.targetDurationMinutes),
        episodeFrequency: data.episodeFrequency,
        publicationSchedule: data.publicationSchedule,
        hostCasterId: data.hostCasterId!,
        guestCasterIds: data.guestCasterIds,
        contentAreaIds: data.contentAreaIds,
        status: 'active',
      };

      await createMutation.mutateAsync(podcastData);

      // Success - redirect to podcasts list
      router.push('/dashboard/podcasts');
    } catch (error) {
      // Error handling done in mutation callbacks
      console.error('Failed to create podcast:', error);
    }
  };

  // Get selected casters
  const hostCaster = casterItems.find((c: any) => c.casterRefId === data.hostCasterId);
  const guestCasters = casterItems.filter((c: any) => data.guestCasterIds?.includes(c.casterRefId)) || [];

  // Get selected content areas
  const selectedContentAreas = contentAreaItems.filter((ca: any) => data.contentAreaIds?.includes(ca.contentAreaId)) || [];

  // Get day of week label
  const dayOfWeekLabel = data.publicationSchedule?.dayOfWeek !== undefined
    ? DAY_OF_WEEK_OPTIONS.find(d => d.value === data.publicationSchedule?.dayOfWeek)?.label
    : null;

  return (
    <div className="space-y-6" >
      <div>
        <h3 className="text-lg font-semibold mb-2">Review Your Podcast</h3>
        <p className="text-sm text-muted-foreground">
          Review all information before creating your podcast. You can edit any section by clicking the Edit button.
        </p>
      </div>

      {/* Section 1: Basic Info (Step 2 in new wizard order) */}
      <Card className="p-6" data-testid="review-section-basic-info">
        <div className="flex items-start justify-between mb-4">
          <h4 className="font-semibold">Basic Information</h4>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onEditStep(2)}
            data-testid="edit-basic-info"
          >
            <Edit className="w-4 h-4 mr-1" />
            Edit
          </Button>
        </div>
        <div className="space-y-3">
          <div>
            <span className="text-sm text-muted-foreground">Title:</span>
            <p className="font-medium" data-testid="review-title">{data.title}</p>
          </div>
          <div>
            <span className="text-sm text-muted-foreground">Description:</span>
            <p className="text-sm" data-testid="review-description">{data.description}</p>
          </div>
          {data.descriptionLlm && (
            <div>
              <span className="text-sm text-muted-foreground">AI Generation Instructions:</span>
              <p className="text-sm text-muted-foreground italic" data-testid="review-description-llm">
                {data.descriptionLlm}
              </p>
            </div>
          )}
          <div>
            <span className="text-sm text-muted-foreground">Language:</span>
            <p className="text-sm" data-testid="review-language">{languageLabel}</p>
          </div>
          {data.coverImagePreview && (
            <div>
              <span className="text-sm text-muted-foreground">Cover Image:</span>
              <img
                src={data.coverImagePreview}
                alt="Cover preview"
                className="w-32 h-32 rounded-lg border mt-2"
                data-testid="review-cover-image"
              />
            </div>
          )}
        </div>
      </Card>

      {/* Section 2: Episode Configuration (Step 3 in new wizard order) */}
      <Card className="p-6" data-testid="review-section-episode-config">
        <div className="flex items-start justify-between mb-4">
          <h4 className="font-semibold">Episode Configuration</h4>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onEditStep(3)}
            data-testid="edit-episode-config"
          >
            <Edit className="w-4 h-4 mr-1" />
            Edit
          </Button>
        </div>
        <div className="space-y-3">
          <div>
            <span className="text-sm text-muted-foreground">Duration:</span>
            <p className="text-sm" data-testid="review-duration">{data.targetDurationMinutes} minutes</p>
          </div>
          <div>
            <span className="text-sm text-muted-foreground">Segments:</span>
            <div className="flex flex-wrap gap-2 mt-1" data-testid="review-segments">
              {'includeIntro' in data.segmentMix && data.segmentMix.includeIntro && <Badge variant="secondary">Intro</Badge>}
              {'includeNews' in data.segmentMix && data.segmentMix.includeNews && <Badge variant="secondary">News</Badge>}
              {'includeTopics' in data.segmentMix && data.segmentMix.includeTopics && <Badge variant="secondary">Topics</Badge>}
              {'includeOutro' in data.segmentMix && data.segmentMix.includeOutro && <Badge variant="secondary">Outro</Badge>}
            </div>
          </div>
          <div>
            <span className="text-sm text-muted-foreground">Frequency:</span>
            <p className="text-sm capitalize" data-testid="review-frequency">{data.episodeFrequency}</p>
          </div>
          {data.episodeFrequency !== 'manual' && data.publicationSchedule && (
            <div>
              <span className="text-sm text-muted-foreground">Schedule:</span>
              <p className="text-sm" data-testid="review-schedule">
                {dayOfWeekLabel && `${dayOfWeekLabel}s at `}
                {data.publicationSchedule.timeOfDay}
              </p>
            </div>
          )}
        </div>
      </Card>

      {/* Section 3: Content Areas (Step 1 in new wizard order) */}
      <Card className="p-6" data-testid="review-section-content-areas">
        <div className="flex items-start justify-between mb-4">
          <h4 className="font-semibold">Content Areas</h4>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onEditStep(1)}
            data-testid="edit-content-areas"
          >
            <Edit className="w-4 h-4 mr-1" />
            Edit
          </Button>
        </div>
        <div>
          <span className="text-sm text-muted-foreground">Selected Areas:</span>
          <div className="flex flex-wrap gap-2 mt-2" data-testid="review-content-areas">
            {selectedContentAreas.map((area: any) => (
              <Badge key={area.contentAreaId} variant="secondary">
                {area.name}
              </Badge>
            ))}
          </div>
        </div>
      </Card>

      {/* Section 4: Casters (Step 4 in new wizard order) */}
      <Card className="p-6" data-testid="review-section-casters">
        <div className="flex items-start justify-between mb-4">
          <h4 className="font-semibold">Casters</h4>
          <Button
            variant="outline"
            size="sm"
            onClick={() => onEditStep(4)}
            data-testid="edit-casters"
          >
            <Edit className="w-4 h-4 mr-1" />
            Edit
          </Button>
        </div>
        <div className="space-y-3">
          <div>
            <span className="text-sm text-muted-foreground">Host:</span>
            <p className="text-sm" data-testid="review-host">
              {hostCaster?.casterName || 'Not selected'}
            </p>
          </div>
          {guestCasters.length > 0 && (
            <div>
              <span className="text-sm text-muted-foreground">Guests:</span>
              <div className="flex flex-wrap gap-2 mt-1" data-testid="review-guests">
                {guestCasters.map((guest: any) => (
                  <Badge key={guest.casterRefId} variant="outline">
                    {guest.casterName}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </div>
      </Card>

      <Separator />

      {/* Action Buttons */}
      <div className="flex gap-3">
        <Button
          onClick={handleCreatePodcast}
          disabled={isSubmitting}
          className="flex-1"
          data-testid="create-podcast-button"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Creating...
            </>
          ) : (
            <>
              <CheckCircle className="w-4 h-4 mr-2" />
              Create Podcast
            </>
          )}
        </Button>
      </div>
    </div>
  );
}
