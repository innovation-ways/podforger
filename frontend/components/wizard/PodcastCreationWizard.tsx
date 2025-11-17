/**
 * Podcast Creation Wizard - Main Container Component
 *
 * 5-step wizard for creating a new podcast:
 * 1. Basic Info - Title, description, language, cover image
 * 2. Content Areas - Select 1-3 content areas
 * 3. Casters - Select host and guests
 * 4. Episode Config - Segments, schedule, frequency
 * 5. Review - Final review and submit
 */

'use client';

import React, { useState, useCallback } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { ChevronLeft, ChevronRight, Check } from 'lucide-react';
import type { WizardStep, WizardFormData, ContentAreaResponse, CasterReference } from '@/lib/types/wizard';
import { getDefaultFormData } from '@/lib/types/wizard';
import { Step1BasicInfo } from './Step1BasicInfo';
import { Step2ContentAreas } from './Step2ContentAreas';
import { Step3Casters } from './Step3Casters';
import { Step4EpisodeConfig } from './Step4EpisodeConfig';
import { Step5Review } from './Step5Review';

interface WizardStepConfig {
  id: WizardStep;
  title: string;
  description: string;
}

const WIZARD_STEPS: WizardStepConfig[] = [
  {
    id: 'basic-info',
    title: 'Basic Information',
    description: 'Tell us about your podcast',
  },
  {
    id: 'content-areas',
    title: 'Content Areas',
    description: 'Choose your podcast topics',
  },
  {
    id: 'casters',
    title: 'Hosts & Guests',
    description: 'Select your podcast voices',
  },
  {
    id: 'episode-config',
    title: 'Episode Configuration',
    description: 'Configure episodes and schedule',
  },
  {
    id: 'review',
    title: 'Review & Submit',
    description: 'Review and create your podcast',
  },
];

export interface PodcastWizardProps {
  /** Initial form data (for editing existing podcast) */
  initialData?: Partial<WizardFormData>;
  /** Callback when wizard is submitted */
  onSubmit: (data: WizardFormData) => Promise<void>;
  /** Callback when wizard is cancelled */
  onCancel?: () => void;
  /** Content areas data */
  contentAreas?: ContentAreaResponse[];
  /** Casters data */
  casters?: CasterReference[];
  /** Loading state */
  isLoading?: boolean;
}

export function PodcastCreationWizard({
  initialData,
  onSubmit,
  onCancel,
  contentAreas = [],
  casters = [],
  isLoading = false,
}: PodcastWizardProps) {
  const [currentStep, setCurrentStep] = useState<WizardStep>('basic-info');
  const [formData, setFormData] = useState<WizardFormData>(() => ({
    ...getDefaultFormData(),
    ...initialData,
  }));
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Get current step index
  const currentStepIndex = WIZARD_STEPS.findIndex((s) => s.id === currentStep);
  const progress = ((currentStepIndex + 1) / WIZARD_STEPS.length) * 100;

  // Navigation handlers
  const handleNext = useCallback(() => {
    if (currentStepIndex < WIZARD_STEPS.length - 1) {
      setCurrentStep(WIZARD_STEPS[currentStepIndex + 1].id);
    }
  }, [currentStepIndex]);

  const handlePrevious = useCallback(() => {
    if (currentStepIndex > 0) {
      setCurrentStep(WIZARD_STEPS[currentStepIndex - 1].id);
    }
  }, [currentStepIndex]);

  const handleStepClick = useCallback((stepId: WizardStep) => {
    setCurrentStep(stepId);
  }, []);

  // Form data update handler
  const updateFormData = useCallback((updates: Partial<WizardFormData>) => {
    setFormData((prev) => ({ ...prev, ...updates }));
  }, []);

  // Submit handler
  const handleSubmit = useCallback(async () => {
    setIsSubmitting(true);
    try {
      await onSubmit(formData);
    } finally {
      setIsSubmitting(false);
    }
  }, [formData, onSubmit]);

  const currentStepConfig = WIZARD_STEPS[currentStepIndex];
  const isFirstStep = currentStepIndex === 0;
  const isLastStep = currentStepIndex === WIZARD_STEPS.length - 1;

  return (
    <div className="w-full max-w-5xl mx-auto p-4 space-y-6">
      {/* Progress Indicator */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              Create New Podcast
            </h1>
            <p className="text-sm text-gray-600 mt-1">
              Step {currentStepIndex + 1} of {WIZARD_STEPS.length}
            </p>
          </div>
          {onCancel && (
            <Button variant="outline" onClick={onCancel} disabled={isSubmitting}>
              Cancel
            </Button>
          )}
        </div>

        <Progress value={progress} className="h-2" />

        {/* Step Indicators */}
        <div className="flex items-center justify-between">
          {WIZARD_STEPS.map((step, index) => (
            <button
              key={step.id}
              onClick={() => handleStepClick(step.id)}
              disabled={isSubmitting}
              className={`flex flex-col items-center space-y-2 ${
                index === currentStepIndex
                  ? 'text-blue-600'
                  : index < currentStepIndex
                  ? 'text-green-600'
                  : 'text-gray-400'
              }`}
              aria-label={`Go to ${step.title}`}
              aria-current={index === currentStepIndex ? 'step' : undefined}
            >
              <div
                className={`w-10 h-10 rounded-full flex items-center justify-center border-2 ${
                  index === currentStepIndex
                    ? 'border-blue-600 bg-blue-50'
                    : index < currentStepIndex
                    ? 'border-green-600 bg-green-50'
                    : 'border-gray-300 bg-white'
                }`}
              >
                {index < currentStepIndex ? (
                  <Check className="w-5 h-5" />
                ) : (
                  <span className="text-sm font-semibold">{index + 1}</span>
                )}
              </div>
              <span className="text-xs font-medium hidden sm:block">
                {step.title}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Current Step Card */}
      <Card>
        <CardContent className="p-6">
          <div className="mb-6">
            <h2 className="text-xl font-semibold text-gray-900">
              {currentStepConfig.title}
            </h2>
            <p className="text-sm text-gray-600 mt-1">
              {currentStepConfig.description}
            </p>
          </div>

          {/* Step Content */}
          <div className="min-h-[400px]">
            {currentStep === 'basic-info' && (
              <Step1BasicInfo
                formData={formData}
                onChange={updateFormData}
              />
            )}
            {currentStep === 'content-areas' && (
              <Step2ContentAreas
                formData={formData}
                onChange={updateFormData}
                contentAreas={contentAreas}
                isLoading={isLoading}
              />
            )}
            {currentStep === 'casters' && (
              <Step3Casters
                formData={formData}
                onChange={updateFormData}
                casters={casters}
                isLoading={isLoading}
              />
            )}
            {currentStep === 'episode-config' && (
              <Step4EpisodeConfig
                formData={formData}
                onChange={updateFormData}
              />
            )}
            {currentStep === 'review' && (
              <Step5Review
                formData={formData}
                contentAreas={contentAreas}
                casters={casters}
              />
            )}
          </div>

          {/* Navigation Buttons */}
          <div className="flex items-center justify-between mt-6 pt-6 border-t">
            <Button
              variant="outline"
              onClick={handlePrevious}
              disabled={isFirstStep || isSubmitting}
            >
              <ChevronLeft className="w-4 h-4 mr-2" />
              Previous
            </Button>

            {isLastStep ? (
              <Button
                onClick={handleSubmit}
                disabled={isSubmitting}
                className="bg-green-600 hover:bg-green-700"
              >
                {isSubmitting ? 'Creating...' : 'Create Podcast'}
              </Button>
            ) : (
              <Button onClick={handleNext} disabled={isSubmitting}>
                Next
                <ChevronRight className="w-4 h-4 ml-2" />
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
