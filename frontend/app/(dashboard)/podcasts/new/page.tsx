/**
 * Podcast Creation Wizard Page
 * Multi-step form for creating a new podcast
 * F113: Added support for content-area default podcast covers
 */

'use client';

import { useState, useCallback, useMemo, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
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
import { WizardFormData, WizardStepNumber } from '@/lib/types/wizard';
import { validateWizardStep } from '@/lib/validation/podcast-schemas';
import { BasicInfoStep } from '@/components/podcasts/wizard/BasicInfoStep';
import { EpisodeConfigStep } from '@/components/podcasts/wizard/EpisodeConfigStep';
import { CastersStep } from '@/components/podcasts/wizard/CastersStep';
import { ContentAreasStep } from '@/components/podcasts/wizard/ContentAreasStep';
import { ReviewStep } from '@/components/podcasts/wizard/ReviewStep';
import { contentAreasApi } from '@/lib/api/wizard-api';
import { getDefaultCoverUrl } from '@/lib/utils/cover-image';
import { toast } from 'sonner';

// F108: Reordered wizard steps - Content Area first for better UX
const STEP_TITLES: Record<WizardStepNumber, string> = {
  1: 'Content Area',
  2: 'Basic Info',
  3: 'Episode Configuration',
  4: 'Casters',
  5: 'Review & Submit',
};

export default function CreatePodcastPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState<WizardStepNumber>(1);
  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [formData, setFormData] = useState<WizardFormData>({
    // Step 1: Basic Info
    title: '',
    description: '',
    descriptionLlm: '',
    language: 'en',
    isCustomCover: false, // F113: Track custom vs default cover

    // Step 2: Episode Config
    targetDurationMinutes: 20,
    segmentMix: {
      includeIntro: true,
      includeNews: true,
      includeTopics: true,
      includeOutro: true,
    },
    episodeFrequency: 'manual',

    // Step 3: Casters
    hostCasterId: undefined,
    guestCasterIds: [],

    // Step 4: Content Areas
    contentAreaIds: [],
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  // F113: Fetch content areas to access defaultCoverFilename
  const { data: contentAreasResponse } = useQuery({
    queryKey: ['wizard-content-areas-for-covers'],
    queryFn: () => contentAreasApi.list(),
  });
  const contentAreas = contentAreasResponse?.contentAreas || [];

  // F113: Set default cover preview when content area changes and no custom cover
  useEffect(() => {
    // Only set default cover if user hasn't uploaded a custom one
    if (formData.isCustomCover) {
      return;
    }

    // Find the first selected content area with a default cover
    const firstSelectedId = formData.contentAreaIds[0];
    if (firstSelectedId && contentAreas.length > 0) {
      const selectedArea = contentAreas.find(ca => ca.contentAreaId === firstSelectedId);
      if (selectedArea?.defaultCoverFilename) {
        const defaultCoverUrl = getDefaultCoverUrl(selectedArea.defaultCoverFilename);
        if (defaultCoverUrl && defaultCoverUrl !== formData.coverImagePreview) {
          setFormData(prev => ({
            ...prev,
            coverImagePreview: defaultCoverUrl,
          }));
        }
      }
    } else if (formData.contentAreaIds.length === 0 && formData.coverImagePreview && !formData.isCustomCover) {
      // Clear preview if no content area selected and it was a default cover
      setFormData(prev => ({
        ...prev,
        coverImagePreview: undefined,
      }));
    }
  }, [formData.contentAreaIds, formData.isCustomCover, contentAreas]);

  const handleFieldChange = useCallback((field: string, value: any) => {
    setFormData((prev) => {
      // Handle nested fields (e.g., "segmentMix.includeIntro", "publicationSchedule.timeOfDay")
      if (field.includes('.')) {
        const [parent, child] = field.split('.');
        return {
          ...prev,
          [parent]: {
            ...(prev[parent as keyof WizardFormData] as any),
            [child]: value,
          },
        };
      }

      // F113: Track custom cover state
      if (field === 'coverImageFile') {
        if (value) {
          // User uploaded a custom cover
          return { ...prev, [field]: value, isCustomCover: true };
        } else {
          // User cleared the cover - will revert to default via useEffect
          return { ...prev, [field]: value, isCustomCover: false };
        }
      }

      return { ...prev, [field]: value };
    });

    // Clear error for this field if it exists
    setErrors((prev) => {
      if (prev[field]) {
        const newErrors = { ...prev };
        delete newErrors[field];
        return newErrors;
      }
      return prev; // Return same object to prevent unnecessary re-renders
    });

    // For segmentMix changes, re-validate immediately to show/hide validation errors
    if (field === 'segmentMix' || field.startsWith('segmentMix.')) {
      // Use setTimeout to ensure state update completes first
      setTimeout(() => {
        const result = validateWizardStep(currentStep, { ...formData, [field]: value } as any);
        if (!result.success && result.errors) {
          setErrors(result.errors);
        } else {
          setErrors({});
        }
      }, 0);
    }
  }, [currentStep, formData]);

  const handleFieldBlur = useCallback((field: string) => {
    // Trigger validation when field loses focus
    const result = validateWizardStep(currentStep, formData as any);
    if (!result.success && result.errors) {
      setErrors(result.errors);
    } else {
      setErrors({});
    }
  }, [currentStep, formData]);

  const validateCurrentStep = (): boolean => {
    const result = validateWizardStep(currentStep, formData as any);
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
    router.push('/podcasts');
  };

  const handleEditStep = (step: WizardStepNumber) => {
    setCurrentStep(step);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // F108: Render steps in new order - Content Area first
  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return <ContentAreasStep data={formData as any} onChange={handleFieldChange} errors={errors} />;
      case 2:
        return <BasicInfoStep data={formData as any} onChange={handleFieldChange} errors={errors} onBlur={handleFieldBlur} />;
      case 3:
        return <EpisodeConfigStep data={formData as any} onChange={handleFieldChange} errors={errors} />;
      case 4:
        return <CastersStep data={formData as any} onChange={handleFieldChange} errors={errors} />;
      case 5:
        return <ReviewStep data={formData as any} onEditStep={handleEditStep} />;
      default:
        return null;
    }
  };

  const progress = (currentStep / 5) * 100;
  const isFirstStep = currentStep === 1;
  const isLastStep = currentStep === 5;

  // Check if Next button should be disabled
  const isNextDisabled = useMemo(() => {
    const result = validateWizardStep(currentStep, formData as any);
    return !result.success;
  }, [currentStep, formData]);

  return (
    <div className="container max-w-4xl mx-auto py-8">
      {/* Progress Indicator */}
      <div className="mb-8" data-testid="wizard-progress">
        <div className="flex justify-between items-center mb-2">
          <h1 className="text-2xl font-bold">Create New Podcast</h1>
          <span className="text-sm text-muted-foreground">
            Step {currentStep} of 5: {STEP_TITLES[currentStep]}
          </span>
        </div>
        <Progress value={progress} className="h-2" aria-label={`Wizard progress: Step ${currentStep} of 5`} />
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
          data-testid="wizard-cancel-button"
        >
          Cancel
        </Button>

        <div className="flex gap-3">
          <Button
            variant="ghost"
            onClick={() => toast.info('Save Draft functionality coming soon')}
            data-testid="wizard-save-draft-button"
          >
            Save Draft
          </Button>

          {!isFirstStep && (
            <Button
              variant="outline"
              onClick={handleBack}
              data-testid="wizard-back-button"
            >
              Back
            </Button>
          )}

          {!isLastStep && (
            <Button onClick={handleNext} disabled={isNextDisabled} data-testid="wizard-next-button">
              Next
            </Button>
          )}
        </div>
      </div>

      {/* Cancel Confirmation Dialog */}
      <Dialog open={showCancelDialog} onOpenChange={setShowCancelDialog}>
        <DialogContent data-testid="cancel-dialog">
          <DialogHeader>
            <DialogTitle>Cancel Podcast Creation?</DialogTitle>
            <DialogDescription>
              Are you sure you want to cancel? All your progress will be lost.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowCancelDialog(false)}
              data-testid="cancel-confirm-no"
            >
              No, Continue Editing
            </Button>
            <Button
              variant="destructive"
              onClick={confirmCancel}
              data-testid="cancel-confirm-yes"
            >
              Yes, Cancel
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
