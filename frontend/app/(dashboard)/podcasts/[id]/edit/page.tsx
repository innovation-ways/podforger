/**
 * Podcast Edit Page (DD-F004 Phase 7)
 * Edits existing podcast using wizard components
 *
 * Reuses wizard step components from the create flow.
 * Pre-populates with existing podcast data and updates on submit.
 */

'use client';

import { useState, useCallback, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { usePodcast, useUpdatePodcast, useUploadPodcastCover } from '@/lib/hooks/usePodcasts';
import { WizardFormData, WizardStepNumber } from '@/lib/types/wizard';
import { validateWizardStep } from '@/lib/validation/podcast-schemas';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { ArrowLeft, AlertCircle, Loader2 } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';
import { BasicInfoStep } from '@/components/podcasts/wizard/BasicInfoStep';
import { EpisodeConfigStep } from '@/components/podcasts/wizard/EpisodeConfigStep';
import { CastersStep } from '@/components/podcasts/wizard/CastersStep';
import { ContentAreasStep } from '@/components/podcasts/wizard/ContentAreasStep';
import { ReviewStep } from '@/components/podcasts/wizard/ReviewStep';
import { toast } from 'sonner';

const STEP_TITLES: Record<WizardStepNumber, string> = {
  1: 'Basic Info',
  2: 'Episode Configuration',
  3: 'Content Areas',
  4: 'Casters',
  5: 'Review & Save',
};

/**
 * Convert relative API URL to absolute URL for displaying images
 * Backend returns URLs like "/api/v1/podcasts/9/cover"
 * Need to prepend the API base URL to get "http://localhost:8000/api/v1/podcasts/9/cover"
 */
const getAbsoluteCoverUrl = (relativeUrl: string | null | undefined): string | undefined => {
  if (!relativeUrl) return undefined;
  // If it's already absolute (starts with http), return as-is
  if (relativeUrl.startsWith('http')) return relativeUrl;
  // NEXT_PUBLIC_API_URL is "http://localhost:8000/api/v1"
  // relativeUrl is "/api/v1/podcasts/9/cover"
  // We need "http://localhost:8000" + "/api/v1/podcasts/9/cover"
  const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';
  const baseUrl = API_BASE.replace(/\/api\/v1$/, '');
  return `${baseUrl}${relativeUrl}`;
};

export default function PodcastEditPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : undefined;

  const { data: podcast, isLoading: isPodcastLoading, error } = usePodcast(podcastId);
  const updatePodcast = useUpdatePodcast(podcastId!);
  const uploadCoverImage = useUploadPodcastCover(podcastId!);

  // Track cover image file separately (for upload)
  const [coverImageFile, setCoverImageFile] = useState<File | undefined>(undefined);

  const [currentStep, setCurrentStep] = useState<WizardStepNumber>(1);
  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [isInitialized, setIsInitialized] = useState(false);
  const [formData, setFormData] = useState<WizardFormData>({
    title: '',
    description: '',
    descriptionLlm: '',
    language: 'en',
    targetDurationMinutes: 20,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: 'manual',
    hostCasterId: undefined,
    guestCasterIds: [],
    contentAreaIds: [],
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  // Initialize form data when podcast loads
  useEffect(() => {
    if (podcast && !isInitialized) {
      // Parse segmentMix - handle both legacy and database formats
      let parsedSegmentMix = {
        includeIntro: true,
        includeNews: true,
        includeTopics: true,
        includeOutro: true,
      };

      if (podcast.segmentMix) {
        const mix = podcast.segmentMix as Record<string, unknown>;
        // Legacy format check
        if ('includeIntro' in mix) {
          parsedSegmentMix = {
            includeIntro: !!mix.includeIntro,
            includeNews: !!mix.includeNews,
            includeTopics: !!mix.includeTopics,
            includeOutro: !!mix.includeOutro,
          };
        }
        // Database format check
        else if ('segments' in mix) {
          const segments = mix.segments as Record<string, { included?: boolean }>;
          parsedSegmentMix = {
            includeIntro: !!segments?.intro?.included,
            includeNews: !!segments?.news?.included,
            includeTopics: !!segments?.topics?.included,
            includeOutro: !!segments?.outro?.included,
          };
        }
      }

      setFormData({
        title: podcast.title,
        description: podcast.description,
        descriptionLlm: podcast.descriptionLlm,
        language: podcast.language,
        coverImageUrl: getAbsoluteCoverUrl(podcast.coverImageUrl),
        targetDurationMinutes: podcast.targetDurationMinutes,
        segmentMix: parsedSegmentMix,
        episodeFrequency: podcast.episodeFrequency,
        publicationSchedule: podcast.publicationSchedule ?? undefined,
        hostCasterId: podcast.hostCasterId ?? undefined,
        guestCasterIds: podcast.guestCasterIds,
        contentAreaIds: podcast.contentAreaIds,
      });
      setIsInitialized(true);
    }
  }, [podcast, isInitialized]);

  const handleFieldChange = useCallback((field: string, value: unknown) => {
    // Track cover image file separately for upload
    if (field === 'coverImageFile') {
      setCoverImageFile(value as File | undefined);
      return;
    }

    // Map coverImagePreview to coverImageUrl (BasicInfoStep uses coverImagePreview, formData uses coverImageUrl)
    const mappedField = field === 'coverImagePreview' ? 'coverImageUrl' : field;

    setFormData((prev) => {
      // Handle nested fields (e.g., "segmentMix.includeIntro", "publicationSchedule.timeOfDay")
      if (mappedField.includes('.')) {
        const [parent, child] = mappedField.split('.');
        return {
          ...prev,
          [parent]: {
            ...(prev[parent as keyof WizardFormData] as Record<string, unknown>),
            [child]: value,
          },
        };
      }

      return { ...prev, [mappedField]: value };
    });

    // Clear error for this field if it exists
    setErrors((prev) => {
      if (prev[field]) {
        const newErrors = { ...prev };
        delete newErrors[field];
        return newErrors;
      }
      return prev;
    });
  }, []);

  // Helper to get legacy segmentMix format for validation and step components
  const getLegacySegmentMix = () => {
    if ('includeIntro' in formData.segmentMix) {
      return formData.segmentMix as {
        includeIntro: boolean;
        includeNews: boolean;
        includeTopics: boolean;
        includeOutro: boolean;
      };
    }
    // Convert from SegmentMixConfiguration to legacy format
    const config = formData.segmentMix as { segments?: { introSegment?: { enabled?: boolean }; newsSegment?: { enabled?: boolean }; topicSegments?: { enabled?: boolean }[]; outroSegment?: { enabled?: boolean } } };
    return {
      includeIntro: config.segments?.introSegment?.enabled ?? true,
      includeNews: config.segments?.newsSegment?.enabled ?? true,
      includeTopics: config.segments?.topicSegments?.[0]?.enabled ?? true,
      includeOutro: config.segments?.outroSegment?.enabled ?? true,
    };
  };

  // Helper to normalize episodeFrequency
  const getNormalizedFrequency = (): 'daily' | 'weekly' | 'manual' => {
    const freq = formData.episodeFrequency;
    if (freq === 'daily' || freq === 'weekly' || freq === 'manual') {
      return freq;
    }
    // Map weekly_custom to weekly
    return 'weekly';
  };

  const validateCurrentStep = (): boolean => {
    // Build validation data with legacy format
    const validationData = {
      ...formData,
      segmentMix: getLegacySegmentMix(),
      episodeFrequency: getNormalizedFrequency(),
    };
    const result = validateWizardStep(currentStep, validationData);
    if (!result.success && result.errors) {
      setErrors(result.errors);
      return false;
    }
    setErrors({});
    return true;
  };

  const handleNext = () => {
    if (!validateCurrentStep()) {
      toast.error('Please fix validation errors before continuing');
      return;
    }

    if (currentStep < 5) {
      setCurrentStep((currentStep + 1) as WizardStepNumber);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleBack = () => {
    if (currentStep > 1) {
      setCurrentStep((currentStep - 1) as WizardStepNumber);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleCancel = () => {
    setShowCancelDialog(true);
  };

  const confirmCancel = () => {
    router.push(`/podcasts/${podcastId}`);
  };

  const handleEditStep = (step: WizardStepNumber) => {
    setCurrentStep(step);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // Transform legacy segmentMix format to backend format
  const transformSegmentMix = (legacyMix: typeof formData.segmentMix, totalDuration: number) => {
    // If already in new format (has totalTargetDuration and segments), return as-is
    if ('totalTargetDuration' in legacyMix && 'segments' in legacyMix) {
      return legacyMix;
    }

    // Convert legacy format {includeIntro, includeNews, ...} to backend format
    const legacy = legacyMix as {
      includeIntro: boolean;
      includeNews: boolean;
      includeTopics: boolean;
      includeOutro: boolean;
    };

    // Calculate time distribution
    const overhead = 4; // intro (2) + outro (2)
    const transitions = 3;
    const contentTime = totalDuration - overhead - transitions;
    const segmentsEnabled = [legacy.includeNews, legacy.includeTopics].filter(Boolean).length;
    const timePerSegment = segmentsEnabled > 0 ? Math.floor(contentTime / segmentsEnabled) : 0;

    return {
      totalTargetDuration: totalDuration,
      segments: {
        introSegment: { enabled: true, targetMinutes: 2 },
        outroSegment: { enabled: true, targetMinutes: 2 },
        newsSegment: { enabled: legacy.includeNews, targetMinutes: legacy.includeNews ? timePerSegment : 0 },
        topicSegments: [{ enabled: legacy.includeTopics, targetMinutes: legacy.includeTopics ? timePerSegment : 0 }],
      },
    };
  };

  const handleSubmit = async () => {
    if (!validateCurrentStep()) {
      toast.error('Please fix validation errors before saving');
      return;
    }

    try {
      // Upload cover image first if a new file was selected
      if (coverImageFile) {
        await uploadCoverImage.mutateAsync(coverImageFile);
      }

      // Build update payload - only include fields that can be updated
      // Transform segmentMix from legacy format to backend format
      // Note: coverImageUrl is not included - cover image is uploaded separately
      const updatePayload = {
        title: formData.title,
        description: formData.description,
        language: formData.language,
        targetDurationMinutes: formData.targetDurationMinutes,
        segmentMix: transformSegmentMix(formData.segmentMix, formData.targetDurationMinutes),
        episodeFrequency: formData.episodeFrequency,
        publicationSchedule: formData.publicationSchedule,
        hostCasterId: formData.hostCasterId,
        guestCasterIds: formData.guestCasterIds,
        contentAreaIds: formData.contentAreaIds,
      };

      updatePodcast.mutate(updatePayload as any, {
        onSuccess: () => {
          toast.success('Podcast updated successfully!');
          router.push(`/podcasts/${podcastId}`);
        },
        onError: (err) => {
          toast.error(`Failed to update podcast: ${err.message}`);
        },
      });
    } catch (err) {
      // Cover image upload failed - error toast already shown by hook
      console.error('Failed to upload cover image:', err);
    }
  };

  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return (
          <BasicInfoStep
            data={{
              title: formData.title,
              description: formData.description,
              language: formData.language,
              coverImageFile: coverImageFile,
              coverImagePreview: formData.coverImageUrl,
            }}
            onChange={handleFieldChange}
            errors={errors}
          />
        );
      case 2:
        return (
          <EpisodeConfigStep
            data={{
              targetDurationMinutes: formData.targetDurationMinutes,
              segmentMix: getLegacySegmentMix(),
              episodeFrequency: getNormalizedFrequency(),
              publicationSchedule: formData.publicationSchedule,
            }}
            onChange={handleFieldChange}
            errors={errors}
          />
        );
      case 3:
        return (
          <ContentAreasStep
            data={{
              contentAreaIds: formData.contentAreaIds,
            }}
            onChange={handleFieldChange}
            errors={errors}
          />
        );
      case 4:
        return (
          <CastersStep
            data={{
              hostCasterId: formData.hostCasterId,
              guestCasterIds: formData.guestCasterIds || [],
              contentAreaIds: formData.contentAreaIds || [],
            }}
            onChange={handleFieldChange}
            errors={errors}
          />
        );
      case 5:
        return <ReviewStep data={formData} onEditStep={handleEditStep} />;
      default:
        return null;
    }
  };

  const progress = (currentStep / 5) * 100;
  const isFirstStep = currentStep === 1;
  const isLastStep = currentStep === 5;

  // Loading state
  if (isPodcastLoading || !isInitialized) {
    return (
      <div data-testid="wizard-skeleton" className="container max-w-4xl mx-auto py-8">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-2 w-full mb-8" />
        <Skeleton className="h-96 w-full rounded-lg" />
      </div>
    );
  }

  // Error state
  if (error || !podcast) {
    return (
      <div className="container max-w-4xl mx-auto py-8">
        <div
          data-testid="error-message"
          className="flex flex-col items-center justify-center py-12 px-4 bg-destructive/10 rounded-lg border border-destructive/20"
        >
          <AlertCircle className="w-16 h-16 text-destructive mb-4" />
          <h2 className="text-2xl font-bold mb-2">
            Podcast not found
          </h2>
          <p className="text-muted-foreground mb-6 text-center">
            The podcast you're trying to edit doesn't exist or you don't have permission to edit it.
          </p>
          <Button
            data-testid="back-to-list-button"
            onClick={() => router.push('/dashboard/podcasts')}
            variant="default"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Podcasts
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="podcast-wizard" className="container max-w-4xl mx-auto py-8">
      {/* Progress Indicator */}
      <div className="mb-8" data-testid="wizard-progress">
        <div className="flex justify-between items-center mb-2">
          <h1 className="text-2xl font-bold">Edit Podcast</h1>
          <span className="text-sm text-muted-foreground">
            Step {currentStep} of 5: {STEP_TITLES[currentStep]}
          </span>
        </div>
        <Progress value={progress} className="h-2" />
      </div>

      {/* Step Content */}
      <div
        className="bg-card rounded-lg border p-6 mb-6 min-h-[400px]"
        data-testid={`wizard-step-${currentStep}`}
      >
        {renderStep()}
      </div>

      {/* Navigation Buttons */}
      <div className="flex justify-between">
        <Button
          variant="outline"
          onClick={handleCancel}
          data-testid="cancel-button"
        >
          Cancel
        </Button>

        <div className="flex gap-3">
          {!isFirstStep && (
            <Button
              variant="outline"
              onClick={handleBack}
              data-testid="back-button"
            >
              Back
            </Button>
          )}

          {isLastStep ? (
            <Button
              onClick={handleSubmit}
              disabled={updatePodcast.isPending || uploadCoverImage.isPending}
              data-testid="submit-button"
              className="bg-primary hover:bg-primary/90"
            >
              {uploadCoverImage.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Uploading cover...
                </>
              ) : updatePodcast.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Saving...
                </>
              ) : (
                'Save Changes'
              )}
            </Button>
          ) : (
            <Button onClick={handleNext} data-testid="next-button">
              Next
            </Button>
          )}
        </div>
      </div>

      {/* Cancel Confirmation Dialog */}
      <Dialog open={showCancelDialog} onOpenChange={setShowCancelDialog}>
        <DialogContent data-testid="cancel-dialog">
          <DialogHeader>
            <DialogTitle>Discard Changes?</DialogTitle>
            <DialogDescription>
              Are you sure you want to cancel? Any unsaved changes will be lost.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowCancelDialog(false)}
            >
              No, Continue Editing
            </Button>
            <Button
              variant="destructive"
              onClick={confirmCancel}
            >
              Yes, Discard Changes
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
