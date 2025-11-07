# DD-F004-Frontend-Phase2-Wizard-Components.md

**Design Document: Podcast Creation Wizard - Frontend Phase 2: Wizard Components**

**Status**: Draft
**Created**: 2025-11-06
**Last Updated**: 2025-11-06
**Author**: Claude (AI Assistant)
**Related Documents**:
- DD-F004-Frontend-Phase1-Types-API.md (Types & API Client)
- DD-F004-Backend-Podcast-Creation-Wizard.md (Database & Models)
- DD-F004-Backend-Phase2-Schemas-Services.md (Schemas & Services)
- DD-F004-Backend-Phase3-API-Endpoints.md (API Endpoints)

---

## Table of Contents

1. [Overview](#overview)
2. [Goals](#goals)
3. [Component Architecture](#component-architecture)
4. [Wizard Container](#wizard-container)
5. [Step 1: Basic Information](#step-1-basic-information)
6. [Step 2: Content Areas](#step-2-content-areas)
7. [Step 3: Casters Selection](#step-3-casters-selection)
8. [Step 4: Episode Configuration](#step-4-episode-configuration)
9. [Step 5: Review & Submit](#step-5-review--submit)
10. [Shared Components](#shared-components)
11. [Testing Strategy](#testing-strategy)
12. [Implementation Checklist](#implementation-checklist)

---

## 1. Overview

### Purpose

This document specifies the React component implementation for the 5-step podcast creation wizard. It covers component structure, props interfaces, state management, validation, accessibility, and user experience patterns.

### Scope

**In Scope**:
- Wizard container with step navigation
- All 5 wizard step components with forms
- Cover image upload and preview component
- Caster selection with avatar/voice preview
- Segment mix configuration UI
- Publication schedule builder
- Review summary component
- Form validation with real-time feedback
- Accessibility (WCAG 2.1 AA compliance)
- Responsive design (mobile, tablet, desktop)

**Out of Scope**:
- React hooks for API calls (Phase 3)
- State management (Phase 3)
- Integration tests (Phase 4)
- Backend implementation

### Key Requirements

1. **Progressive Disclosure**: Show only relevant fields based on user selections
2. **Real-time Validation**: Validate fields as user types/selects
3. **Accessibility**: Keyboard navigation, ARIA labels, screen reader support
4. **Responsive Design**: Works on mobile (320px+), tablet, desktop
5. **User Feedback**: Clear error messages, loading states, success indicators
6. **Data Persistence**: Maintain form state during navigation between steps

---

## 2. Goals

### Success Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Component Test Coverage | 90%+ | Vitest + React Testing Library |
| Accessibility Score | 100% | Lighthouse audit |
| Mobile Usability | 95%+ | Google Mobile-Friendly Test |
| Form Validation Coverage | 100% | All validation rules tested |
| Error Handling Coverage | 100% | All error states handled |

### User Experience Goals

- **Completion Rate**: 80%+ of users who start wizard complete it
- **Time to Complete**: Average 5-8 minutes for new podcast creation
- **Error Rate**: <5% of submissions fail validation
- **Clarity**: Users understand what to do at each step without help

---

## 3. Component Architecture

### 3.1 Component Hierarchy

```
PodcastCreationWizard (container)
├── WizardProgress (step indicator)
├── WizardStep (current step wrapper)
│   ├── Step1BasicInfo
│   │   ├── CoverImageUpload
│   │   ├── TextInput (title)
│   │   ├── TextArea (description)
│   │   └── LanguageSelect
│   ├── Step2ContentAreas
│   │   └── ContentAreaGrid
│   │       └── ContentAreaCard (multiple)
│   ├── Step3Casters
│   │   ├── HostCasterSelect
│   │   │   └── CasterCard (single selection)
│   │   └── GuestCastersSelect
│   │       └── CasterCard (multiple selection)
│   ├── Step4EpisodeConfig
│   │   ├── DurationSlider
│   │   ├── SegmentMixBuilder
│   │   │   └── SegmentConfigRow (multiple)
│   │   ├── FrequencySelector
│   │   └── PublicationScheduleBuilder
│   │       ├── TimeInput
│   │       ├── DayOfWeekSelector
│   │       └── DayOfMonthInput
│   └── Step5Review
│       ├── ReviewSection (multiple)
│       └── SubmitButton
└── WizardNavigation (prev/next/submit buttons)
```

### 3.2 Shared Component Library

All components use **shadcn/ui** as the base component library with customizations for wizard-specific needs.

**Key shadcn/ui Components Used**:
- `Button` - Primary/secondary actions
- `Input` - Text fields
- `Textarea` - Multi-line text
- `Select` - Dropdowns
- `Slider` - Range inputs
- `Card` - Content containers
- `Badge` - Status indicators
- `Progress` - Step progress bar
- `Alert` - Error/success messages
- `Dialog` - Modals for confirmations
- `Skeleton` - Loading states

---

## 4. Wizard Container

### 4.1 Main Wizard Component

**File**: `frontend/components/wizard/PodcastCreationWizard.tsx`

```typescript
'use client';

import React, { useState, useCallback } from 'react';
import { WizardProgress } from './WizardProgress';
import { WizardNavigation } from './WizardNavigation';
import { Step1BasicInfo } from './steps/Step1BasicInfo';
import { Step2ContentAreas } from './steps/Step2ContentAreas';
import { Step3Casters } from './steps/Step3Casters';
import { Step4EpisodeConfig } from './steps/Step4EpisodeConfig';
import { Step5Review } from './steps/Step5Review';
import type { WizardFormData, WizardStep } from '@/lib/types/wizard';
import { useWizardValidation } from '@/lib/hooks/useWizardValidation';

/**
 * Wizard step configuration
 */
const WIZARD_STEPS: WizardStep[] = [
  'basic-info',
  'content-areas',
  'casters',
  'episode-config',
  'review',
];

/**
 * Initial form data with default values
 */
const getInitialFormData = (): WizardFormData => ({
  // Step 1
  title: '',
  description: '',
  language: 'en',
  coverImageData: undefined,
  coverImagePreview: undefined,

  // Step 2
  contentAreaIds: [],

  // Step 3
  hostCasterId: null,
  guestCasterIds: [],

  // Step 4
  targetDurationMinutes: 30,
  segmentMix: {
    totalDurationMinutes: 30,
    segments: {
      intro: { enabled: true, durationMinutes: 2 },
      outro: { enabled: true, durationMinutes: 2 },
    },
  },
  episodeFrequency: 'manual',
  publicationSchedule: undefined,
});

/**
 * Props for PodcastCreationWizard
 */
export interface PodcastCreationWizardProps {
  /** Callback when wizard is completed successfully */
  onComplete?: (podcastId: number) => void;
  /** Callback when wizard is cancelled */
  onCancel?: () => void;
  /** Initial data for editing existing podcast */
  initialData?: Partial<WizardFormData>;
  /** Whether wizard is in edit mode */
  isEditMode?: boolean;
}

/**
 * Main podcast creation wizard component
 */
export function PodcastCreationWizard({
  onComplete,
  onCancel,
  initialData,
  isEditMode = false,
}: PodcastCreationWizardProps) {
  // Current step state
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const currentStep = WIZARD_STEPS[currentStepIndex];

  // Form data state
  const [formData, setFormData] = useState<WizardFormData>(() => ({
    ...getInitialFormData(),
    ...initialData,
  }));

  // Validation state
  const { validationState, validateStep, validateAllSteps } =
    useWizardValidation(formData);

  // Submission state
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  /**
   * Update form data for specific field
   */
  const updateFormData = useCallback(
    (updates: Partial<WizardFormData>) => {
      setFormData(prev => ({ ...prev, ...updates }));
    },
    []
  );

  /**
   * Navigate to specific step
   */
  const goToStep = useCallback(
    (stepIndex: number) => {
      if (stepIndex >= 0 && stepIndex < WIZARD_STEPS.length) {
        setCurrentStepIndex(stepIndex);
      }
    },
    []
  );

  /**
   * Go to next step (with validation)
   */
  const goToNextStep = useCallback(async () => {
    // Validate current step
    const stepValidation = await validateStep(currentStep);
    if (!stepValidation.isValid) {
      return; // Stay on current step if invalid
    }

    // Move to next step
    if (currentStepIndex < WIZARD_STEPS.length - 1) {
      setCurrentStepIndex(prev => prev + 1);
    }
  }, [currentStep, currentStepIndex, validateStep]);

  /**
   * Go to previous step
   */
  const goToPreviousStep = useCallback(() => {
    if (currentStepIndex > 0) {
      setCurrentStepIndex(prev => prev - 1);
    }
  }, [currentStepIndex]);

  /**
   * Handle form submission
   */
  const handleSubmit = useCallback(async () => {
    try {
      setIsSubmitting(true);
      setSubmitError(null);

      // Final validation
      const allValid = await validateAllSteps();
      if (!allValid) {
        setSubmitError('Please fix validation errors before submitting');
        return;
      }

      // Submit will be handled by hook in Phase 3
      // For now, just show structure
      console.log('Submitting form data:', formData);

      // Call completion callback
      if (onComplete) {
        onComplete(123); // Placeholder podcast ID
      }
    } catch (error) {
      setSubmitError(
        error instanceof Error ? error.message : 'Failed to create podcast'
      );
    } finally {
      setIsSubmitting(false);
    }
  }, [formData, validateAllSteps, onComplete]);

  /**
   * Handle cancel action
   */
  const handleCancel = useCallback(() => {
    if (onCancel) {
      onCancel();
    }
  }, [onCancel]);

  /**
   * Render current step component
   */
  const renderCurrentStep = () => {
    const stepProps = {
      formData,
      updateFormData,
      validationErrors: validationState.steps[currentStep],
    };

    switch (currentStep) {
      case 'basic-info':
        return <Step1BasicInfo {...stepProps} />;
      case 'content-areas':
        return <Step2ContentAreas {...stepProps} />;
      case 'casters':
        return <Step3Casters {...stepProps} />;
      case 'episode-config':
        return <Step4EpisodeConfig {...stepProps} />;
      case 'review':
        return (
          <Step5Review
            {...stepProps}
            onSubmit={handleSubmit}
            isSubmitting={isSubmitting}
            submitError={submitError}
          />
        );
      default:
        return null;
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          {isEditMode ? 'Edit Podcast' : 'Create New Podcast'}
        </h1>
        <p className="text-gray-600">
          {isEditMode
            ? 'Update your podcast settings'
            : 'Set up your AI-generated podcast in 5 easy steps'}
        </p>
      </div>

      {/* Progress Indicator */}
      <WizardProgress
        steps={WIZARD_STEPS}
        currentStep={currentStep}
        validationState={validationState}
        onStepClick={goToStep}
      />

      {/* Current Step Content */}
      <div className="mt-8 bg-white rounded-lg shadow-md p-6 mb-6">
        {renderCurrentStep()}
      </div>

      {/* Navigation Buttons */}
      <WizardNavigation
        currentStepIndex={currentStepIndex}
        totalSteps={WIZARD_STEPS.length}
        canProceed={validationState.currentStepValid}
        isSubmitting={isSubmitting}
        onPrevious={goToPreviousStep}
        onNext={goToNextStep}
        onCancel={handleCancel}
      />
    </div>
  );
}
```

### 4.2 Wizard Progress Component

**File**: `frontend/components/wizard/WizardProgress.tsx`

```typescript
'use client';

import React from 'react';
import { CheckCircle, Circle, AlertCircle } from 'lucide-react';
import type { WizardStep, WizardValidationState } from '@/lib/types/wizard';
import { cn } from '@/lib/utils';

/**
 * Step metadata for display
 */
const STEP_INFO: Record<WizardStep, { title: string; description: string }> = {
  'basic-info': {
    title: 'Basic Info',
    description: 'Podcast details',
  },
  'content-areas': {
    title: 'Content Areas',
    description: 'Topics to cover',
  },
  casters: {
    title: 'Casters',
    description: 'Hosts & guests',
  },
  'episode-config': {
    title: 'Configuration',
    description: 'Episodes & schedule',
  },
  review: {
    title: 'Review',
    description: 'Confirm & submit',
  },
};

interface WizardProgressProps {
  steps: WizardStep[];
  currentStep: WizardStep;
  validationState: WizardValidationState;
  onStepClick?: (stepIndex: number) => void;
}

export function WizardProgress({
  steps,
  currentStep,
  validationState,
  onStepClick,
}: WizardProgressProps) {
  const currentStepIndex = steps.indexOf(currentStep);

  return (
    <nav aria-label="Wizard progress" className="mb-8">
      <ol className="flex items-center justify-between">
        {steps.map((step, index) => {
          const stepInfo = STEP_INFO[step];
          const stepValidation = validationState.steps[step];
          const isCompleted = index < currentStepIndex;
          const isCurrent = index === currentStepIndex;
          const hasErrors = !stepValidation.isValid && stepValidation.fieldValidations;
          const isClickable = onStepClick && (isCompleted || index === currentStepIndex);

          return (
            <li key={step} className="flex-1 relative">
              {/* Connector Line */}
              {index > 0 && (
                <div
                  className={cn(
                    'absolute top-5 -left-1/2 w-full h-0.5',
                    isCompleted ? 'bg-blue-600' : 'bg-gray-300'
                  )}
                  aria-hidden="true"
                />
              )}

              {/* Step Button */}
              <button
                type="button"
                onClick={() => isClickable && onStepClick(index)}
                disabled={!isClickable}
                className={cn(
                  'relative flex flex-col items-center group',
                  isClickable && 'cursor-pointer hover:opacity-80',
                  !isClickable && 'cursor-default'
                )}
                aria-current={isCurrent ? 'step' : undefined}
              >
                {/* Step Icon */}
                <div
                  className={cn(
                    'w-10 h-10 flex items-center justify-center rounded-full border-2 transition-colors',
                    isCompleted && 'bg-blue-600 border-blue-600',
                    isCurrent && !hasErrors && 'border-blue-600 bg-white',
                    isCurrent && hasErrors && 'border-red-600 bg-white',
                    !isCurrent && !isCompleted && 'border-gray-300 bg-white'
                  )}
                >
                  {isCompleted ? (
                    <CheckCircle className="w-6 h-6 text-white" />
                  ) : hasErrors ? (
                    <AlertCircle className="w-6 h-6 text-red-600" />
                  ) : (
                    <Circle
                      className={cn(
                        'w-6 h-6',
                        isCurrent ? 'text-blue-600' : 'text-gray-400'
                      )}
                    />
                  )}
                </div>

                {/* Step Label */}
                <div className="mt-2 text-center">
                  <span
                    className={cn(
                      'block text-sm font-medium',
                      isCurrent ? 'text-blue-600' : 'text-gray-600'
                    )}
                  >
                    {stepInfo.title}
                  </span>
                  <span className="block text-xs text-gray-500 mt-0.5">
                    {stepInfo.description}
                  </span>
                </div>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
```

### 4.3 Wizard Navigation Component

**File**: `frontend/components/wizard/WizardNavigation.tsx`

```typescript
'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { ArrowLeft, ArrowRight, X } from 'lucide-react';

interface WizardNavigationProps {
  currentStepIndex: number;
  totalSteps: number;
  canProceed: boolean;
  isSubmitting: boolean;
  onPrevious: () => void;
  onNext: () => void;
  onCancel: () => void;
}

export function WizardNavigation({
  currentStepIndex,
  totalSteps,
  canProceed,
  isSubmitting,
  onPrevious,
  onNext,
  onCancel,
}: WizardNavigationProps) {
  const isFirstStep = currentStepIndex === 0;
  const isLastStep = currentStepIndex === totalSteps - 1;

  return (
    <div className="flex items-center justify-between pt-6 border-t border-gray-200">
      {/* Cancel Button */}
      <Button
        type="button"
        variant="ghost"
        onClick={onCancel}
        disabled={isSubmitting}
        className="text-gray-600"
      >
        <X className="w-4 h-4 mr-2" />
        Cancel
      </Button>

      {/* Navigation Buttons */}
      <div className="flex gap-3">
        {/* Previous Button */}
        {!isFirstStep && (
          <Button
            type="button"
            variant="outline"
            onClick={onPrevious}
            disabled={isSubmitting}
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Previous
          </Button>
        )}

        {/* Next Button (not on last step) */}
        {!isLastStep && (
          <Button
            type="button"
            onClick={onNext}
            disabled={!canProceed || isSubmitting}
          >
            Next
            <ArrowRight className="w-4 h-4 ml-2" />
          </Button>
        )}

        {/* Submit handled in Step5Review */}
      </div>
    </div>
  );
}
```

---

## 5. Step 1: Basic Information

### 5.1 Basic Info Step Component

**File**: `frontend/components/wizard/steps/Step1BasicInfo.tsx`

```typescript
'use client';

import React from 'react';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { CoverImageUpload } from '../components/CoverImageUpload';
import { FormField } from '../components/FormField';
import type { WizardFormData, FormValidation } from '@/lib/types/wizard';

interface Step1BasicInfoProps {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  validationErrors: FormValidation;
}

/**
 * Supported languages
 */
const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Spanish' },
  { code: 'fr', name: 'French' },
  { code: 'de', name: 'German' },
  { code: 'it', name: 'Italian' },
  { code: 'pt', name: 'Portuguese' },
  { code: 'ru', name: 'Russian' },
  { code: 'ja', name: 'Japanese' },
  { code: 'zh', name: 'Chinese' },
  { code: 'ko', name: 'Korean' },
];

export function Step1BasicInfo({
  formData,
  updateFormData,
  validationErrors,
}: Step1BasicInfoProps) {
  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Basic Information
        </h2>
        <p className="text-gray-600">
          Provide the core details about your podcast
        </p>
      </div>

      {/* Cover Image Upload */}
      <FormField
        label="Cover Image"
        description="Upload a square image (recommended 3000x3000px, max 4MB)"
        error={validationErrors.fieldValidations.coverImageData?.errors[0]}
        optional
      >
        <CoverImageUpload
          imageData={formData.coverImageData}
          imagePreview={formData.coverImagePreview}
          onImageChange={(imageData, imagePreview) => {
            updateFormData({ coverImageData: imageData, coverImagePreview: imagePreview });
          }}
          onImageRemove={() => {
            updateFormData({ coverImageData: undefined, coverImagePreview: undefined });
          }}
        />
      </FormField>

      {/* Title Field */}
      <FormField
        label="Podcast Title"
        description="A clear, descriptive name for your podcast (1-200 characters)"
        error={validationErrors.fieldValidations.title?.errors[0]}
        required
      >
        <Input
          id="title"
          type="text"
          value={formData.title}
          onChange={e => updateFormData({ title: e.target.value })}
          placeholder="e.g., Tech News Daily"
          maxLength={200}
          aria-invalid={!!validationErrors.fieldValidations.title}
          aria-describedby="title-error title-description"
        />
        <div className="mt-1 text-xs text-gray-500 text-right">
          {formData.title.length}/200
        </div>
      </FormField>

      {/* Description Field */}
      <FormField
        label="Description"
        description="What is your podcast about? (1-1500 characters)"
        error={validationErrors.fieldValidations.description?.errors[0]}
        required
      >
        <Textarea
          id="description"
          value={formData.description}
          onChange={e => updateFormData({ description: e.target.value })}
          placeholder="Describe your podcast's theme, topics, and target audience..."
          rows={5}
          maxLength={1500}
          aria-invalid={!!validationErrors.fieldValidations.description}
          aria-describedby="description-error description-description"
        />
        <div className="mt-1 text-xs text-gray-500 text-right">
          {formData.description.length}/1500
        </div>
      </FormField>

      {/* Language Select */}
      <FormField
        label="Language"
        description="Primary language for podcast content and casters"
        error={validationErrors.fieldValidations.language?.errors[0]}
        required
      >
        <Select
          value={formData.language}
          onValueChange={value => updateFormData({ language: value })}
        >
          <SelectTrigger id="language" aria-invalid={!!validationErrors.fieldValidations.language}>
            <SelectValue placeholder="Select language" />
          </SelectTrigger>
          <SelectContent>
            {LANGUAGES.map(lang => (
              <SelectItem key={lang.code} value={lang.code}>
                {lang.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </FormField>
    </div>
  );
}
```

### 5.2 Cover Image Upload Component

**File**: `frontend/components/wizard/components/CoverImageUpload.tsx`

```typescript
'use client';

import React, { useRef, useState } from 'react';
import { Upload, X, Image as ImageIcon } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { validateImageFile, fileToBase64 } from '@/lib/api/utils';
import { cn } from '@/lib/utils';

interface CoverImageUploadProps {
  imageData?: string;
  imagePreview?: string;
  onImageChange: (imageData: string, imagePreview: string) => void;
  onImageRemove: () => void;
}

export function CoverImageUpload({
  imageData,
  imagePreview,
  onImageChange,
  onImageRemove,
}: CoverImageUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  /**
   * Handle file selection
   */
  const handleFileSelect = async (file: File) => {
    setUploadError(null);

    // Validate file
    const validation = validateImageFile(file);
    if (!validation.valid) {
      setUploadError(validation.error || 'Invalid image file');
      return;
    }

    try {
      // Convert to base64
      const base64 = await fileToBase64(file);

      // Create preview URL
      const previewUrl = URL.createObjectURL(file);

      // Update parent
      onImageChange(base64, previewUrl);
    } catch (error) {
      setUploadError('Failed to process image. Please try again.');
    }
  };

  /**
   * Handle file input change
   */
  const handleInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      handleFileSelect(file);
    }
  };

  /**
   * Handle drag events
   */
  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const file = e.dataTransfer.files[0];
    if (file) {
      handleFileSelect(file);
    }
  };

  /**
   * Handle remove image
   */
  const handleRemove = () => {
    // Revoke preview URL to free memory
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }

    onImageRemove();
    setUploadError(null);

    // Reset file input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  /**
   * Trigger file input click
   */
  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="space-y-4">
      {/* Upload Area */}
      {!imagePreview ? (
        <div
          className={cn(
            'border-2 border-dashed rounded-lg p-8 text-center transition-colors',
            isDragging
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-300 hover:border-gray-400'
          )}
          onDragEnter={handleDragEnter}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <div className="flex flex-col items-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-gray-100 flex items-center justify-center">
              <ImageIcon className="w-8 h-8 text-gray-400" />
            </div>

            <div>
              <Button
                type="button"
                variant="outline"
                onClick={handleUploadClick}
                className="mb-2"
              >
                <Upload className="w-4 h-4 mr-2" />
                Choose Image
              </Button>
              <p className="text-sm text-gray-600">or drag and drop</p>
            </div>

            <div className="text-xs text-gray-500">
              <p>PNG, JPEG, or WebP</p>
              <p>Max 4MB, recommended 3000x3000px</p>
            </div>
          </div>

          {/* Hidden File Input */}
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={handleInputChange}
            className="hidden"
            aria-label="Upload cover image"
          />
        </div>
      ) : (
        /* Image Preview */
        <div className="relative">
          <div className="relative aspect-square max-w-xs mx-auto rounded-lg overflow-hidden border-2 border-gray-200">
            <img
              src={imagePreview}
              alt="Cover image preview"
              className="w-full h-full object-cover"
            />

            {/* Remove Button */}
            <button
              type="button"
              onClick={handleRemove}
              className="absolute top-2 right-2 p-2 bg-red-600 hover:bg-red-700 text-white rounded-full transition-colors"
              aria-label="Remove image"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Change Image Button */}
          <div className="mt-4 text-center">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleUploadClick}
            >
              <Upload className="w-4 h-4 mr-2" />
              Change Image
            </Button>
          </div>
        </div>
      )}

      {/* Error Alert */}
      {uploadError && (
        <Alert variant="destructive">
          <AlertDescription>{uploadError}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
```

---

## 6. Step 2: Content Areas

### 6.1 Content Areas Step Component

**File**: `frontend/components/wizard/steps/Step2ContentAreas.tsx`

```typescript
'use client';

import React, { useEffect, useState } from 'react';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Skeleton } from '@/components/ui/skeleton';
import { ContentAreaCard } from '../components/ContentAreaCard';
import { contentAreasApi } from '@/lib/api/content-areas';
import type { ContentAreaResponse } from '@/lib/types/podcast';
import type { WizardFormData, FormValidation } from '@/lib/types/wizard';

interface Step2ContentAreasProps {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  validationErrors: FormValidation;
}

export function Step2ContentAreas({
  formData,
  updateFormData,
  validationErrors,
}: Step2ContentAreasProps) {
  const [contentAreas, setContentAreas] = useState<ContentAreaResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  /**
   * Load content areas on mount
   */
  useEffect(() => {
    const loadContentAreas = async () => {
      try {
        setIsLoading(true);
        setLoadError(null);

        const response = await contentAreasApi.list();
        setContentAreas(response.contentAreas);
      } catch (error) {
        setLoadError('Failed to load content areas. Please try again.');
        console.error('Failed to load content areas:', error);
      } finally {
        setIsLoading(false);
      }
    };

    loadContentAreas();
  }, []);

  /**
   * Handle content area selection
   */
  const handleToggleContentArea = (id: number) => {
    const currentIds = formData.contentAreaIds;

    // Toggle selection
    const newIds = currentIds.includes(id)
      ? currentIds.filter(cid => cid !== id)
      : [...currentIds, id];

    // Enforce max 3 selections
    if (newIds.length <= 3) {
      updateFormData({ contentAreaIds: newIds });
    }
  };

  /**
   * Check if content area is selected
   */
  const isSelected = (id: number) => formData.contentAreaIds.includes(id);

  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Content Areas
        </h2>
        <p className="text-gray-600">
          Select 1-3 content areas for your podcast. These determine available casters in the next step.
        </p>
      </div>

      {/* Selection Counter */}
      <div className="flex items-center justify-between p-4 bg-blue-50 rounded-lg">
        <span className="text-sm font-medium text-blue-900">
          {formData.contentAreaIds.length} of 3 selected
        </span>
        {formData.contentAreaIds.length === 3 && (
          <span className="text-sm text-blue-700">
            Maximum reached - deselect to choose different areas
          </span>
        )}
      </div>

      {/* Validation Error */}
      {validationErrors.fieldValidations.contentAreaIds && (
        <Alert variant="destructive">
          <AlertDescription>
            {validationErrors.fieldValidations.contentAreaIds.errors[0]}
          </AlertDescription>
        </Alert>
      )}

      {/* Loading State */}
      {isLoading && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <Skeleton key={i} className="h-40 rounded-lg" />
          ))}
        </div>
      )}

      {/* Error State */}
      {loadError && (
        <Alert variant="destructive">
          <AlertDescription>{loadError}</AlertDescription>
        </Alert>
      )}

      {/* Content Areas Grid */}
      {!isLoading && !loadError && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {contentAreas.map(area => (
            <ContentAreaCard
              key={area.id}
              contentArea={area}
              isSelected={isSelected(area.id)}
              onToggle={() => handleToggleContentArea(area.id)}
              disabled={
                formData.contentAreaIds.length === 3 && !isSelected(area.id)
              }
            />
          ))}
        </div>
      )}

      {/* Empty State */}
      {!isLoading && !loadError && contentAreas.length === 0 && (
        <div className="text-center py-12">
          <p className="text-gray-600">
            No content areas available. Please contact support.
          </p>
        </div>
      )}
    </div>
  );
}
```

### 6.2 Content Area Card Component

**File**: `frontend/components/wizard/components/ContentAreaCard.tsx`

```typescript
'use client';

import React from 'react';
import { Check } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import type { ContentAreaResponse } from '@/lib/types/podcast';
import { cn } from '@/lib/utils';

interface ContentAreaCardProps {
  contentArea: ContentAreaResponse;
  isSelected: boolean;
  onToggle: () => void;
  disabled?: boolean;
}

export function ContentAreaCard({
  contentArea,
  isSelected,
  onToggle,
  disabled = false,
}: ContentAreaCardProps) {
  return (
    <Card
      className={cn(
        'relative cursor-pointer transition-all duration-200',
        isSelected && 'ring-2 ring-blue-600 border-blue-600',
        !isSelected && !disabled && 'hover:border-gray-400',
        disabled && 'opacity-50 cursor-not-allowed'
      )}
      onClick={() => !disabled && onToggle()}
      role="checkbox"
      aria-checked={isSelected}
      aria-label={`${contentArea.name} content area`}
      tabIndex={0}
      onKeyDown={e => {
        if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
          e.preventDefault();
          onToggle();
        }
      }}
    >
      <CardContent className="p-4">
        {/* Selection Indicator */}
        {isSelected && (
          <div className="absolute top-2 right-2 w-6 h-6 bg-blue-600 rounded-full flex items-center justify-center">
            <Check className="w-4 h-4 text-white" />
          </div>
        )}

        {/* Content Area Name */}
        <h3 className="text-lg font-semibold text-gray-900 mb-2 pr-8">
          {contentArea.name}
        </h3>

        {/* Content Area Description */}
        <p className="text-sm text-gray-600 line-clamp-3">
          {contentArea.description}
        </p>

        {/* Slug Badge */}
        <div className="mt-3">
          <span className="inline-block px-2 py-1 text-xs font-mono bg-gray-100 text-gray-700 rounded">
            {contentArea.slug}
          </span>
        </div>
      </CardContent>
    </Card>
  );
}
```

---

## 7. Step 3: Casters Selection

### 7.1 Casters Step Component

**File**: `frontend/components/wizard/steps/Step3Casters.tsx`

```typescript
'use client';

import React, { useEffect, useState, useMemo } from 'react';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { CasterCard } from '../components/CasterCard';
import { castersApi } from '@/lib/api/casters';
import { contentAreasApi } from '@/lib/api/content-areas';
import type { CasterReference, ContentAreaResponse } from '@/lib/types/podcast';
import type { WizardFormData, FormValidation } from '@/lib/types/wizard';

interface Step3CastersProps {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  validationErrors: FormValidation;
}

export function Step3Casters({
  formData,
  updateFormData,
  validationErrors,
}: Step3CastersProps) {
  const [casters, setCasters] = useState<CasterReference[]>([]);
  const [contentAreas, setContentAreas] = useState<ContentAreaResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  /**
   * Load content areas and casters on mount
   */
  useEffect(() => {
    const loadData = async () => {
      try {
        setIsLoading(true);
        setLoadError(null);

        // Load content areas to get slugs
        const areasResponse = await contentAreasApi.list();
        setContentAreas(areasResponse.contentAreas);

        // Get slugs for selected content areas
        const selectedAreas = areasResponse.contentAreas.filter(area =>
          formData.contentAreaIds.includes(area.id)
        );
        const slugs = selectedAreas.map(area => area.slug);

        // Load casters filtered by content areas
        const castersResponse = await castersApi.listReferences({
          contentAreaSlugs: slugs,
          languageCode: formData.language,
        });

        setCasters(castersResponse.casters);
      } catch (error) {
        setLoadError('Failed to load casters. Please try again.');
        console.error('Failed to load casters:', error);
      } finally {
        setIsLoading(false);
      }
    };

    // Only load if content areas selected
    if (formData.contentAreaIds.length > 0) {
      loadData();
    } else {
      setIsLoading(false);
    }
  }, [formData.contentAreaIds, formData.language]);

  /**
   * Group casters by content area
   */
  const castersByArea = useMemo(() => {
    const groups: Record<string, CasterReference[]> = {};

    casters.forEach(caster => {
      if (!groups[caster.contentAreaSlug]) {
        groups[caster.contentAreaSlug] = [];
      }
      groups[caster.contentAreaSlug].push(caster);
    });

    return groups;
  }, [casters]);

  /**
   * Handle host caster selection
   */
  const handleSelectHost = (casterId: number) => {
    updateFormData({ hostCasterId: casterId });
  };

  /**
   * Handle guest caster toggle
   */
  const handleToggleGuest = (casterId: number) => {
    const currentGuests = formData.guestCasterIds;

    const newGuests = currentGuests.includes(casterId)
      ? currentGuests.filter(id => id !== casterId)
      : [...currentGuests, casterId];

    updateFormData({ guestCasterIds: newGuests });
  };

  /**
   * Check if caster is selected as guest
   */
  const isGuestSelected = (casterId: number) =>
    formData.guestCasterIds.includes(casterId);

  // No content areas selected
  if (formData.contentAreaIds.length === 0) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            Select Casters
          </h2>
          <p className="text-gray-600">Choose hosts and guests for your podcast</p>
        </div>

        <Alert>
          <AlertDescription>
            Please select content areas in the previous step before choosing casters.
          </AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Select Casters
        </h2>
        <p className="text-gray-600">
          Choose one host (required) and optional guests for your podcast
        </p>
      </div>

      {/* Selection Summary */}
      <div className="grid grid-cols-2 gap-4">
        <div className="p-4 bg-blue-50 rounded-lg">
          <div className="text-sm font-medium text-blue-900 mb-1">Host</div>
          <div className="text-2xl font-bold text-blue-600">
            {formData.hostCasterId ? '1' : '0'} selected
          </div>
        </div>
        <div className="p-4 bg-purple-50 rounded-lg">
          <div className="text-sm font-medium text-purple-900 mb-1">Guests</div>
          <div className="text-2xl font-bold text-purple-600">
            {formData.guestCasterIds.length} selected
          </div>
        </div>
      </div>

      {/* Validation Errors */}
      {validationErrors.fieldValidations.hostCasterId && (
        <Alert variant="destructive">
          <AlertDescription>
            {validationErrors.fieldValidations.hostCasterId.errors[0]}
          </AlertDescription>
        </Alert>
      )}

      {/* Loading State */}
      {isLoading && (
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[1, 2, 3, 4].map(i => (
              <Skeleton key={i} className="h-48 rounded-lg" />
            ))}
          </div>
        </div>
      )}

      {/* Error State */}
      {loadError && (
        <Alert variant="destructive">
          <AlertDescription>{loadError}</AlertDescription>
        </Alert>
      )}

      {/* Casters Tabs by Content Area */}
      {!isLoading && !loadError && (
        <Tabs defaultValue={Object.keys(castersByArea)[0]} className="w-full">
          <TabsList className="grid w-full" style={{ gridTemplateColumns: `repeat(${Object.keys(castersByArea).length}, 1fr)` }}>
            {Object.keys(castersByArea).map(slug => {
              const area = contentAreas.find(a => a.slug === slug);
              return (
                <TabsTrigger key={slug} value={slug}>
                  {area?.name || slug}
                </TabsTrigger>
              );
            })}
          </TabsList>

          {Object.entries(castersByArea).map(([slug, areaCasters]) => (
            <TabsContent key={slug} value={slug} className="space-y-4 mt-6">
              {/* Host Selection */}
              <div>
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Select Host
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {areaCasters.map(caster => (
                    <CasterCard
                      key={caster.casterRefId}
                      caster={caster}
                      selectionMode="host"
                      isSelected={formData.hostCasterId === caster.casterRefId}
                      onSelect={() => handleSelectHost(caster.casterRefId)}
                    />
                  ))}
                </div>
              </div>

              {/* Guest Selection */}
              <div className="pt-6 border-t border-gray-200">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Select Guests (Optional)
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {areaCasters
                    .filter(c => c.casterRefId !== formData.hostCasterId)
                    .map(caster => (
                      <CasterCard
                        key={caster.casterRefId}
                        caster={caster}
                        selectionMode="guest"
                        isSelected={isGuestSelected(caster.casterRefId)}
                        onToggle={() => handleToggleGuest(caster.casterRefId)}
                      />
                    ))}
                </div>
              </div>
            </TabsContent>
          ))}
        </Tabs>
      )}

      {/* Empty State */}
      {!isLoading && !loadError && casters.length === 0 && (
        <div className="text-center py-12">
          <p className="text-gray-600">
            No casters available for selected content areas and language.
          </p>
        </div>
      )}
    </div>
  );
}
```

### 7.2 Caster Card Component

**File**: `frontend/components/wizard/components/CasterCard.tsx`

```typescript
'use client';

import React, { useState } from 'react';
import { Check, Play, Pause, User } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import type { CasterReference } from '@/lib/types/podcast';
import { castersApi } from '@/lib/api/casters';
import { cn } from '@/lib/utils';

interface CasterCardProps {
  caster: CasterReference;
  selectionMode: 'host' | 'guest';
  isSelected: boolean;
  onSelect?: () => void;
  onToggle?: () => void;
}

export function CasterCard({
  caster,
  selectionMode,
  isSelected,
  onSelect,
  onToggle,
}: CasterCardProps) {
  const [isPlayingVoice, setIsPlayingVoice] = useState(false);
  const [audioElement, setAudioElement] = useState<HTMLAudioElement | null>(null);

  /**
   * Handle voice sample playback
   */
  const handlePlayVoiceSample = async () => {
    try {
      if (isPlayingVoice && audioElement) {
        // Pause current playback
        audioElement.pause();
        setIsPlayingVoice(false);
        return;
      }

      // Create audio element
      const audio = new Audio(caster.voiceSampleUrl);
      setAudioElement(audio);

      audio.onended = () => {
        setIsPlayingVoice(false);
      };

      audio.onerror = () => {
        setIsPlayingVoice(false);
        console.error('Failed to play voice sample');
      };

      await audio.play();
      setIsPlayingVoice(true);
    } catch (error) {
      console.error('Failed to play voice sample:', error);
      setIsPlayingVoice(false);
    }
  };

  /**
   * Handle card click
   */
  const handleCardClick = () => {
    if (selectionMode === 'host' && onSelect) {
      onSelect();
    } else if (selectionMode === 'guest' && onToggle) {
      onToggle();
    }
  };

  return (
    <Card
      className={cn(
        'relative cursor-pointer transition-all duration-200',
        isSelected && 'ring-2 border-2',
        selectionMode === 'host' && isSelected && 'ring-blue-600 border-blue-600',
        selectionMode === 'guest' && isSelected && 'ring-purple-600 border-purple-600',
        !isSelected && 'hover:border-gray-400'
      )}
      onClick={handleCardClick}
      role={selectionMode === 'host' ? 'radio' : 'checkbox'}
      aria-checked={isSelected}
      aria-label={`${caster.casterName} - ${selectionMode}`}
      tabIndex={0}
      onKeyDown={e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          handleCardClick();
        }
      }}
    >
      <CardContent className="p-4">
        {/* Selection Indicator */}
        {isSelected && (
          <div
            className={cn(
              'absolute top-2 right-2 w-6 h-6 rounded-full flex items-center justify-center',
              selectionMode === 'host' && 'bg-blue-600',
              selectionMode === 'guest' && 'bg-purple-600'
            )}
          >
            <Check className="w-4 h-4 text-white" />
          </div>
        )}

        {/* Avatar */}
        <div className="flex items-start space-x-4">
          <div className="flex-shrink-0">
            {caster.avatarUrl ? (
              <img
                src={caster.avatarUrl}
                alt={`${caster.casterName} avatar`}
                className="w-16 h-16 rounded-full object-cover border-2 border-gray-200"
              />
            ) : (
              <div className="w-16 h-16 rounded-full bg-gray-200 flex items-center justify-center">
                <User className="w-8 h-8 text-gray-400" />
              </div>
            )}
          </div>

          {/* Caster Info */}
          <div className="flex-1 min-w-0 pr-6">
            <h4 className="text-lg font-semibold text-gray-900 truncate">
              {caster.casterName}
            </h4>
            <p className="text-sm text-gray-600 line-clamp-2 mt-1">
              {caster.casterBio}
            </p>
          </div>
        </div>

        {/* Personality Traits */}
        {caster.personalityTraits && (
          <div className="mt-3">
            <p className="text-xs text-gray-500 line-clamp-2">
              <span className="font-medium">Personality:</span> {caster.personalityTraits}
            </p>
          </div>
        )}

        {/* Expertise Areas */}
        {caster.expertiseAreas && caster.expertiseAreas.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {caster.expertiseAreas.slice(0, 3).map(area => (
              <Badge key={area} variant="secondary" className="text-xs">
                {area}
              </Badge>
            ))}
            {caster.expertiseAreas.length > 3 && (
              <Badge variant="secondary" className="text-xs">
                +{caster.expertiseAreas.length - 3}
              </Badge>
            )}
          </div>
        )}

        {/* Voice Sample Button */}
        {caster.voiceSampleUrl && (
          <div className="mt-4">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={e => {
                e.stopPropagation();
                handlePlayVoiceSample();
              }}
              className="w-full"
            >
              {isPlayingVoice ? (
                <>
                  <Pause className="w-4 h-4 mr-2" />
                  Stop Voice Sample
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 mr-2" />
                  Play Voice Sample
                </>
              )}
            </Button>
          </div>
        )}

        {/* Language Badge */}
        <div className="mt-3 flex items-center justify-between">
          <Badge variant="outline" className="text-xs">
            {caster.languageCode.toUpperCase()}
          </Badge>
          <Badge
            variant="outline"
            className={cn(
              'text-xs',
              selectionMode === 'host' && isSelected && 'bg-blue-100 text-blue-700 border-blue-300',
              selectionMode === 'guest' && isSelected && 'bg-purple-100 text-purple-700 border-purple-300'
            )}
          >
            {selectionMode === 'host' ? 'Host' : 'Guest'}
          </Badge>
        </div>
      </CardContent>
    </Card>
  );
}
```

---

## 8. Step 4: Episode Configuration

### 8.1 Episode Config Step Component

**File**: `frontend/components/wizard/steps/Step4EpisodeConfig.tsx`

```typescript
'use client';

import React from 'react';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { SegmentMixBuilder } from '../components/SegmentMixBuilder';
import { FrequencySelector } from '../components/FrequencySelector';
import { PublicationScheduleBuilder } from '../components/PublicationScheduleBuilder';
import { FormField } from '../components/FormField';
import type { WizardFormData, FormValidation } from '@/lib/types/wizard';

interface Step4EpisodeConfigProps {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  validationErrors: FormValidation;
}

export function Step4EpisodeConfig({
  formData,
  updateFormData,
  validationErrors,
}: Step4EpisodeConfigProps) {
  return (
    <div className="space-y-8">
      {/* Section Header */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Episode Configuration
        </h2>
        <p className="text-gray-600">
          Configure episode duration, content segments, and publication schedule
        </p>
      </div>

      {/* Target Duration */}
      <FormField
        label="Target Episode Duration"
        description={`Episodes will be approximately ${formData.targetDurationMinutes} minutes long`}
        error={validationErrors.fieldValidations.targetDurationMinutes?.errors[0]}
        required
      >
        <div className="space-y-4">
          <Slider
            value={[formData.targetDurationMinutes]}
            onValueChange={([value]) =>
              updateFormData({
                targetDurationMinutes: value,
                segmentMix: {
                  ...formData.segmentMix,
                  totalDurationMinutes: value,
                },
              })
            }
            min={10}
            max={60}
            step={5}
            className="w-full"
            aria-label="Target episode duration in minutes"
          />
          <div className="flex justify-between text-sm text-gray-600">
            <span>10 min</span>
            <span className="font-semibold text-blue-600">
              {formData.targetDurationMinutes} min
            </span>
            <span>60 min</span>
          </div>
        </div>
      </FormField>

      {/* Segment Mix */}
      <FormField
        label="Segment Mix"
        description="Configure which segments to include and their durations"
        error={validationErrors.fieldValidations.segmentMix?.errors[0]}
        required
      >
        <SegmentMixBuilder
          segmentMix={formData.segmentMix}
          onChange={segmentMix => updateFormData({ segmentMix })}
          validationErrors={validationErrors.fieldValidations.segmentMix}
        />
      </FormField>

      {/* Episode Frequency */}
      <FormField
        label="Episode Frequency"
        description="How often new episodes should be generated"
        error={validationErrors.fieldValidations.episodeFrequency?.errors[0]}
        required
      >
        <FrequencySelector
          frequency={formData.episodeFrequency}
          onChange={freq => updateFormData({ episodeFrequency: freq })}
        />
      </FormField>

      {/* Publication Schedule (if not manual) */}
      {formData.episodeFrequency !== 'manual' && (
        <FormField
          label="Publication Schedule"
          description="When episodes should be published"
          error={validationErrors.fieldValidations.publicationSchedule?.errors[0]}
          required
        >
          <PublicationScheduleBuilder
            frequency={formData.episodeFrequency}
            schedule={formData.publicationSchedule}
            onChange={schedule => updateFormData({ publicationSchedule: schedule })}
            validationErrors={validationErrors.fieldValidations.publicationSchedule}
          />
        </FormField>
      )}

      {/* Manual Frequency Info */}
      {formData.episodeFrequency === 'manual' && (
        <Alert>
          <AlertDescription>
            Episodes will be generated manually. You can trigger generation from the podcast dashboard.
          </AlertDescription>
        </Alert>
      )}
    </div>
  );
}
```

### 8.2 Segment Mix Builder Component

**File**: `frontend/components/wizard/components/SegmentMixBuilder.tsx`

```typescript
'use client';

import React, { useMemo } from 'react';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Alert, AlertDescription } from '@/components/ui/alert';
import type { SegmentMix, SegmentConfig } from '@/lib/types/podcast';
import type { FieldValidation } from '@/lib/types/validation';
import { validateSegmentMix } from '@/lib/validation/schema-validator';

interface SegmentMixBuilderProps {
  segmentMix: SegmentMix;
  onChange: (segmentMix: SegmentMix) => void;
  validationErrors?: FieldValidation;
}

/**
 * Segment metadata
 */
const SEGMENT_INFO = {
  intro: {
    label: 'Intro',
    description: 'Episode opening and topic overview',
    mandatory: true,
  },
  news: {
    label: 'News',
    description: 'Latest news updates and headlines',
    mandatory: false,
  },
  mainTransition: {
    label: 'Main Transition',
    description: 'Transition from news to main topics',
    mandatory: false,
  },
  topics: {
    label: 'Topics',
    description: 'In-depth discussion of main topics',
    mandatory: false,
  },
  intermission: {
    label: 'Intermission',
    description: 'Break between topics (requires both news and topics)',
    mandatory: false,
  },
  quickTransition: {
    label: 'Quick Transition',
    description: 'Short transition to outro',
    mandatory: false,
  },
  outro: {
    label: 'Outro',
    description: 'Episode wrap-up and closing',
    mandatory: true,
  },
};

export function SegmentMixBuilder({
  segmentMix,
  onChange,
  validationErrors,
}: SegmentMixBuilderProps) {
  /**
   * Calculate total content duration
   */
  const totalContentDuration = useMemo(() => {
    return Object.values(segmentMix.segments).reduce((total, segment) => {
      return total + (segment?.enabled ? segment.durationMinutes : 0);
    }, 0);
  }, [segmentMix.segments]);

  /**
   * Calculate remaining time (including 2min overhead)
   */
  const remainingTime = useMemo(() => {
    const overhead = 2; // minutes
    return segmentMix.totalDurationMinutes - totalContentDuration - overhead;
  }, [segmentMix.totalDurationMinutes, totalContentDuration]);

  /**
   * Update segment config
   */
  const updateSegment = (
    segmentType: keyof typeof segmentMix.segments,
    updates: Partial<SegmentConfig>
  ) => {
    const currentSegment = segmentMix.segments[segmentType];

    onChange({
      ...segmentMix,
      segments: {
        ...segmentMix.segments,
        [segmentType]: currentSegment
          ? { ...currentSegment, ...updates }
          : { enabled: false, durationMinutes: 1, ...updates },
      },
    });
  };

  /**
   * Get real-time validation errors
   */
  const realtimeErrors = useMemo(() => {
    return validateSegmentMix(segmentMix);
  }, [segmentMix]);

  return (
    <div className="space-y-6">
      {/* Duration Summary */}
      <div className="p-4 bg-gray-50 rounded-lg">
        <div className="flex justify-between items-center mb-2">
          <span className="text-sm font-medium text-gray-700">
            Content Duration
          </span>
          <span className="text-2xl font-bold text-gray-900">
            {totalContentDuration} min
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-sm font-medium text-gray-700">
            Remaining (with overhead)
          </span>
          <span
            className={`text-lg font-semibold ${
              remainingTime >= 0 ? 'text-green-600' : 'text-red-600'
            }`}
          >
            {remainingTime} min
          </span>
        </div>
      </div>

      {/* Validation Errors */}
      {realtimeErrors.length > 0 && (
        <Alert variant="destructive">
          <AlertDescription>
            <ul className="list-disc list-inside space-y-1">
              {realtimeErrors.map((error, index) => (
                <li key={index}>{error}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      {/* Segment Rows */}
      <div className="space-y-4">
        {(Object.keys(SEGMENT_INFO) as Array<keyof typeof SEGMENT_INFO>).map(
          segmentType => {
            const info = SEGMENT_INFO[segmentType];
            const segment = segmentMix.segments[segmentType];
            const isEnabled = segment?.enabled ?? false;
            const duration = segment?.durationMinutes ?? 1;

            return (
              <div
                key={segmentType}
                className="p-4 border border-gray-200 rounded-lg"
              >
                {/* Segment Header */}
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <Label htmlFor={`segment-${segmentType}`} className="text-base font-semibold">
                        {info.label}
                      </Label>
                      {info.mandatory && (
                        <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded">
                          Required
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-gray-600 mt-1">
                      {info.description}
                    </p>
                  </div>

                  {/* Enable/Disable Switch */}
                  <Switch
                    id={`segment-${segmentType}`}
                    checked={isEnabled}
                    onCheckedChange={enabled =>
                      updateSegment(segmentType, { enabled })
                    }
                    disabled={info.mandatory}
                    aria-label={`Toggle ${info.label} segment`}
                  />
                </div>

                {/* Duration Input (if enabled) */}
                {isEnabled && (
                  <div className="mt-3">
                    <Label htmlFor={`duration-${segmentType}`} className="text-sm">
                      Duration (minutes)
                    </Label>
                    <Input
                      id={`duration-${segmentType}`}
                      type="number"
                      min={1}
                      max={30}
                      value={duration}
                      onChange={e =>
                        updateSegment(segmentType, {
                          durationMinutes: parseInt(e.target.value) || 1,
                        })
                      }
                      className="mt-1 w-32"
                      aria-label={`${info.label} duration in minutes`}
                    />
                  </div>
                )}
              </div>
            );
          }
        )}
      </div>

      {/* Guidance Notes */}
      <Alert>
        <AlertDescription>
          <strong>Configuration Rules:</strong>
          <ul className="list-disc list-inside mt-2 space-y-1 text-sm">
            <li>Intro and Outro are mandatory</li>
            <li>At least one of News OR Topics must be enabled</li>
            <li>Intermission requires both News and Topics</li>
            <li>Total content + 2min overhead must fit target duration</li>
          </ul>
        </AlertDescription>
      </Alert>
    </div>
  );
}
```

### 8.3 Frequency Selector Component

**File**: `frontend/components/wizard/components/FrequencySelector.tsx`

```typescript
'use client';

import React from 'react';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Label } from '@/components/ui/label';
import { Calendar, Clock, User } from 'lucide-react';
import type { EpisodeFrequency } from '@/lib/types/podcast';

interface FrequencySelectorProps {
  frequency: EpisodeFrequency;
  onChange: (frequency: EpisodeFrequency) => void;
}

/**
 * Frequency options metadata
 */
const FREQUENCY_OPTIONS: Array<{
  value: EpisodeFrequency;
  label: string;
  description: string;
  icon: React.ReactNode;
}> = [
  {
    value: 'daily',
    label: 'Daily',
    description: 'New episode every day',
    icon: <Calendar className="w-5 h-5" />,
  },
  {
    value: 'weekly',
    label: 'Weekly',
    description: 'New episode once per week',
    icon: <Calendar className="w-5 h-5" />,
  },
  {
    value: 'weekly_custom',
    label: 'Weekly (Custom Days)',
    description: 'New episode on specific days of the week',
    icon: <Clock className="w-5 h-5" />,
  },
  {
    value: 'monthly',
    label: 'Monthly',
    description: 'New episode once per month',
    icon: <Calendar className="w-5 h-5" />,
  },
  {
    value: 'manual',
    label: 'Manual',
    description: 'Generate episodes manually when needed',
    icon: <User className="w-5 h-5" />,
  },
];

export function FrequencySelector({ frequency, onChange }: FrequencySelectorProps) {
  return (
    <RadioGroup value={frequency} onValueChange={onChange as (value: string) => void}>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {FREQUENCY_OPTIONS.map(option => (
          <div key={option.value} className="relative">
            <RadioGroupItem
              value={option.value}
              id={`freq-${option.value}`}
              className="peer sr-only"
            />
            <Label
              htmlFor={`freq-${option.value}`}
              className="flex items-start p-4 border-2 border-gray-200 rounded-lg cursor-pointer hover:border-gray-300 peer-data-[state=checked]:border-blue-600 peer-data-[state=checked]:ring-2 peer-data-[state=checked]:ring-blue-600 transition-all"
            >
              <div className="flex-shrink-0 mt-0.5 mr-3 text-gray-600 peer-data-[state=checked]:text-blue-600">
                {option.icon}
              </div>
              <div className="flex-1">
                <div className="font-semibold text-gray-900">{option.label}</div>
                <div className="text-sm text-gray-600 mt-1">{option.description}</div>
              </div>
            </Label>
          </div>
        ))}
      </div>
    </RadioGroup>
  );
}
```

### 8.4 Publication Schedule Builder Component

**File**: `frontend/components/wizard/components/PublicationScheduleBuilder.tsx`

```typescript
'use client';

import React from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import type {
  EpisodeFrequency,
  PublicationSchedule,
  DayOfWeek,
} from '@/lib/types/podcast';
import type { FieldValidation } from '@/lib/types/validation';

interface PublicationScheduleBuilderProps {
  frequency: EpisodeFrequency;
  schedule?: PublicationSchedule;
  onChange: (schedule: PublicationSchedule) => void;
  validationErrors?: FieldValidation;
}

/**
 * Days of week for selection
 */
const DAYS_OF_WEEK: Array<{ value: DayOfWeek; label: string }> = [
  { value: 0, label: 'Monday' },
  { value: 1, label: 'Tuesday' },
  { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' },
  { value: 4, label: 'Friday' },
  { value: 5, label: 'Saturday' },
  { value: 6, label: 'Sunday' },
];

export function PublicationScheduleBuilder({
  frequency,
  schedule,
  onChange,
  validationErrors,
}: PublicationScheduleBuilderProps) {
  /**
   * Update schedule field
   */
  const updateSchedule = (updates: Partial<PublicationSchedule>) => {
    onChange({
      timeOfDay: schedule?.timeOfDay || '09:00',
      ...schedule,
      ...updates,
    });
  };

  /**
   * Toggle day in weekly_custom
   */
  const toggleDay = (day: DayOfWeek) => {
    const currentDays = schedule?.daysOfWeek || [];
    const newDays = currentDays.includes(day)
      ? currentDays.filter(d => d !== day)
      : [...currentDays, day].sort();

    updateSchedule({ daysOfWeek: newDays });
  };

  return (
    <div className="space-y-6">
      {/* Time of Day (all frequencies) */}
      <div>
        <Label htmlFor="time-of-day">Time of Day (24-hour format)</Label>
        <Input
          id="time-of-day"
          type="time"
          value={schedule?.timeOfDay || '09:00'}
          onChange={e => updateSchedule({ timeOfDay: e.target.value })}
          className="mt-1 w-48"
          aria-invalid={!!validationErrors?.errors.length}
        />
        <p className="text-sm text-gray-600 mt-1">
          Episodes will be ready by this time
        </p>
      </div>

      {/* Weekly: Day of Week */}
      {frequency === 'weekly' && (
        <div>
          <Label htmlFor="day-of-week">Day of Week</Label>
          <select
            id="day-of-week"
            value={schedule?.dayOfWeek ?? 0}
            onChange={e =>
              updateSchedule({ dayOfWeek: parseInt(e.target.value) as DayOfWeek })
            }
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          >
            {DAYS_OF_WEEK.map(day => (
              <option key={day.value} value={day.value}>
                {day.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Weekly Custom: Multiple Days */}
      {frequency === 'weekly_custom' && (
        <div>
          <Label>Days of Week (select 1-7 days)</Label>
          <div className="mt-2 space-y-2">
            {DAYS_OF_WEEK.map(day => (
              <div key={day.value} className="flex items-center space-x-2">
                <Checkbox
                  id={`day-${day.value}`}
                  checked={(schedule?.daysOfWeek || []).includes(day.value)}
                  onCheckedChange={() => toggleDay(day.value)}
                />
                <Label htmlFor={`day-${day.value}`} className="font-normal cursor-pointer">
                  {day.label}
                </Label>
              </div>
            ))}
          </div>
          {schedule?.daysOfWeek && (
            <p className="text-sm text-gray-600 mt-2">
              {schedule.daysOfWeek.length} day{schedule.daysOfWeek.length !== 1 ? 's' : ''}{' '}
              selected
            </p>
          )}
        </div>
      )}

      {/* Monthly: Day of Month */}
      {frequency === 'monthly' && (
        <div>
          <Label htmlFor="day-of-month">Day of Month (1-31)</Label>
          <Input
            id="day-of-month"
            type="number"
            min={1}
            max={31}
            value={schedule?.dayOfMonth ?? 1}
            onChange={e =>
              updateSchedule({ dayOfMonth: parseInt(e.target.value) || 1 })
            }
            className="mt-1 w-32"
          />
          <p className="text-sm text-gray-600 mt-1">
            Note: If day doesn't exist in a month (e.g., Feb 31), episode will be generated on the last day of that month
          </p>
        </div>
      )}
    </div>
  );
}
```

---

## 9. Step 5: Review & Submit

### 9.1 Review Step Component

**File**: `frontend/components/wizard/steps/Step5Review.tsx`

```typescript
'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2 } from 'lucide-react';
import { ReviewSection } from '../components/ReviewSection';
import type { WizardFormData, FormValidation } from '@/lib/types/wizard';

interface Step5ReviewProps {
  formData: WizardFormData;
  updateFormData: (updates: Partial<WizardFormData>) => void;
  validationErrors: FormValidation;
  onSubmit: () => Promise<void>;
  isSubmitting: boolean;
  submitError: string | null;
}

export function Step5Review({
  formData,
  onSubmit,
  isSubmitting,
  submitError,
}: Step5ReviewProps) {
  return (
    <div className="space-y-6">
      {/* Section Header */}
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          Review & Submit
        </h2>
        <p className="text-gray-600">
          Review your podcast configuration before creating
        </p>
      </div>

      {/* Basic Information */}
      <ReviewSection title="Basic Information">
        <div className="space-y-3">
          {formData.coverImagePreview && (
            <div className="flex items-center space-x-4">
              <span className="text-sm font-medium text-gray-700 w-32">Cover Image:</span>
              <img
                src={formData.coverImagePreview}
                alt="Cover preview"
                className="w-16 h-16 rounded object-cover border border-gray-200"
              />
            </div>
          )}
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Title:</span>
            <span className="text-sm text-gray-900">{formData.title}</span>
          </div>
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Description:</span>
            <span className="text-sm text-gray-900">{formData.description}</span>
          </div>
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Language:</span>
            <span className="text-sm text-gray-900">{formData.language.toUpperCase()}</span>
          </div>
        </div>
      </ReviewSection>

      {/* Content Areas */}
      <ReviewSection title="Content Areas">
        <div className="text-sm text-gray-900">
          {formData.contentAreaIds.length} area{formData.contentAreaIds.length !== 1 ? 's' : ''} selected
        </div>
      </ReviewSection>

      {/* Casters */}
      <ReviewSection title="Casters">
        <div className="space-y-2">
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Host:</span>
            <span className="text-sm text-gray-900">
              {formData.hostCasterId ? '1 host selected' : 'Not selected'}
            </span>
          </div>
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Guests:</span>
            <span className="text-sm text-gray-900">
              {formData.guestCasterIds.length} guest{formData.guestCasterIds.length !== 1 ? 's' : ''} selected
            </span>
          </div>
        </div>
      </ReviewSection>

      {/* Episode Configuration */}
      <ReviewSection title="Episode Configuration">
        <div className="space-y-3">
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Duration:</span>
            <span className="text-sm text-gray-900">{formData.targetDurationMinutes} minutes</span>
          </div>
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Segments:</span>
            <div className="text-sm text-gray-900">
              {Object.entries(formData.segmentMix.segments)
                .filter(([_, segment]) => segment?.enabled)
                .map(([type, segment]) => (
                  <div key={type}>
                    {type}: {segment!.durationMinutes} min
                  </div>
                ))}
            </div>
          </div>
          <div className="flex items-start space-x-4">
            <span className="text-sm font-medium text-gray-700 w-32">Frequency:</span>
            <span className="text-sm text-gray-900 capitalize">
              {formData.episodeFrequency.replace('_', ' ')}
            </span>
          </div>
          {formData.publicationSchedule && (
            <div className="flex items-start space-x-4">
              <span className="text-sm font-medium text-gray-700 w-32">Schedule:</span>
              <span className="text-sm text-gray-900">
                {formData.publicationSchedule.timeOfDay}
                {formData.publicationSchedule.dayOfWeek !== undefined &&
                  ` - Day ${formData.publicationSchedule.dayOfWeek}`}
                {formData.publicationSchedule.dayOfMonth !== undefined &&
                  ` - Day ${formData.publicationSchedule.dayOfMonth} of month`}
              </span>
            </div>
          )}
        </div>
      </ReviewSection>

      {/* Submit Error */}
      {submitError && (
        <Alert variant="destructive">
          <AlertDescription>{submitError}</AlertDescription>
        </Alert>
      )}

      {/* Submit Button */}
      <div className="flex justify-end pt-6 border-t border-gray-200">
        <Button
          type="button"
          onClick={onSubmit}
          disabled={isSubmitting}
          size="lg"
          className="min-w-[200px]"
        >
          {isSubmitting ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Creating Podcast...
            </>
          ) : (
            'Create Podcast'
          )}
        </Button>
      </div>
    </div>
  );
}
```

### 9.2 Review Section Component

**File**: `frontend/components/wizard/components/ReviewSection.tsx`

```typescript
'use client';

import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface ReviewSectionProps {
  title: string;
  children: React.ReactNode;
}

export function ReviewSection({ title, children }: ReviewSectionProps) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg">{title}</CardTitle>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}
```

---

## 10. Shared Components

### 10.1 Form Field Wrapper

**File**: `frontend/components/wizard/components/FormField.tsx`

```typescript
'use client';

import React from 'react';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';

interface FormFieldProps {
  label: string;
  description?: string;
  error?: string;
  required?: boolean;
  optional?: boolean;
  children: React.ReactNode;
}

export function FormField({
  label,
  description,
  error,
  required = false,
  optional = false,
  children,
}: FormFieldProps) {
  const fieldId = label.toLowerCase().replace(/\s+/g, '-');

  return (
    <div className="space-y-2">
      {/* Label */}
      <div className="flex items-center justify-between">
        <Label htmlFor={fieldId} className="text-base font-medium">
          {label}
          {required && <span className="text-red-600 ml-1">*</span>}
        </Label>
        {optional && (
          <span className="text-sm text-gray-500">Optional</span>
        )}
      </div>

      {/* Description */}
      {description && (
        <p id={`${fieldId}-description`} className="text-sm text-gray-600">
          {description}
        </p>
      )}

      {/* Field Content */}
      <div>{children}</div>

      {/* Error Message */}
      {error && (
        <Alert variant="destructive" id={`${fieldId}-error`}>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
```

---

## 11. Testing Strategy

### 11.1 Component Testing Approach

All components will be tested using **Vitest** and **React Testing Library** following these principles:

1. **Test user interactions**, not implementation details
2. **Accessibility first**: Test with screen readers, keyboard navigation
3. **Real-world scenarios**: Test complete user workflows
4. **Visual regression**: Snapshot testing for UI consistency

### 11.2 Test Coverage Requirements

| Component Type | Target Coverage | Focus Areas |
|----------------|----------------|-------------|
| Step Components | 90%+ | Form interactions, validation, data flow |
| Input Components | 95%+ | User input, validation, accessibility |
| Display Components | 85%+ | Rendering, conditional display |
| Container Components | 90%+ | State management, navigation |

### 11.3 Example Test Suite

**File**: `frontend/__tests__/components/wizard/Step1BasicInfo.test.tsx`

```typescript
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Step1BasicInfo } from '@/components/wizard/steps/Step1BasicInfo';
import type { WizardFormData } from '@/lib/types/wizard';

describe('Step1BasicInfo', () => {
  const mockFormData: WizardFormData = {
    title: '',
    description: '',
    language: 'en',
    coverImageData: undefined,
    coverImagePreview: undefined,
    contentAreaIds: [],
    hostCasterId: null,
    guestCasterIds: [],
    targetDurationMinutes: 30,
    segmentMix: {
      totalDurationMinutes: 30,
      segments: {
        intro: { enabled: true, durationMinutes: 2 },
        outro: { enabled: true, durationMinutes: 2 },
      },
    },
    episodeFrequency: 'manual',
  };

  const mockUpdateFormData = vi.fn();
  const mockValidationErrors = {
    isValid: true,
    fieldValidations: {},
  };

  it('renders all form fields', () => {
    render(
      <Step1BasicInfo
        formData={mockFormData}
        updateFormData={mockUpdateFormData}
        validationErrors={mockValidationErrors}
      />
    );

    expect(screen.getByLabelText(/podcast title/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/description/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/language/i)).toBeInTheDocument();
  });

  it('updates title on input change', async () => {
    const user = userEvent.setup();

    render(
      <Step1BasicInfo
        formData={mockFormData}
        updateFormData={mockUpdateFormData}
        validationErrors={mockValidationErrors}
      />
    );

    const titleInput = screen.getByLabelText(/podcast title/i);
    await user.type(titleInput, 'My Podcast');

    expect(mockUpdateFormData).toHaveBeenCalledWith({ title: 'My Podcast' });
  });

  it('shows character count for title', () => {
    render(
      <Step1BasicInfo
        formData={{ ...mockFormData, title: 'Test' }}
        updateFormData={mockUpdateFormData}
        validationErrors={mockValidationErrors}
      />
    );

    expect(screen.getByText('4/200')).toBeInTheDocument();
  });

  it('shows validation errors', () => {
    const errorsWithValidation = {
      isValid: false,
      fieldValidations: {
        title: {
          field: 'title',
          isValid: false,
          errors: ['Title is required'],
        },
      },
    };

    render(
      <Step1BasicInfo
        formData={mockFormData}
        updateFormData={mockUpdateFormData}
        validationErrors={errorsWithValidation}
      />
    );

    expect(screen.getByText('Title is required')).toBeInTheDocument();
  });

  it('is keyboard navigable', async () => {
    const user = userEvent.setup();

    render(
      <Step1BasicInfo
        formData={mockFormData}
        updateFormData={mockUpdateFormData}
        validationErrors={mockValidationErrors}
      />
    );

    // Tab through fields
    await user.tab();
    expect(screen.getByLabelText(/podcast title/i)).toHaveFocus();

    await user.tab();
    expect(screen.getByLabelText(/description/i)).toHaveFocus();
  });
});
```

---

## 12. Implementation Checklist

### Phase 2A: Wizard Container (TDD)

- [ ] **Test**: Write tests for wizard navigation
- [ ] **Implement**: Create PodcastCreationWizard container component
- [ ] **Test**: Write tests for step progression with validation
- [ ] **Implement**: Add validation gates between steps
- [ ] **Test**: Write tests for cancel/back navigation
- [ ] **Implement**: Add WizardProgress component
- [ ] **Test**: Write tests for WizardNavigation component
- [ ] **Implement**: Complete WizardNavigation with all buttons
- [ ] **Refactor**: Extract common wizard logic
- [ ] **Verify**: 90%+ coverage for wizard container

### Phase 2B: Step 1 - Basic Info (TDD)

- [ ] **Test**: Write tests for Step1BasicInfo rendering
- [ ] **Implement**: Create Step1BasicInfo component
- [ ] **Test**: Write tests for form field interactions
- [ ] **Implement**: Add title, description, language fields
- [ ] **Test**: Write tests for cover image upload
- [ ] **Implement**: Create CoverImageUpload component
- [ ] **Test**: Write tests for drag-and-drop functionality
- [ ] **Implement**: Add drag-and-drop handlers
- [ ] **Test**: Write tests for image validation
- [ ] **Implement**: Add file size/type validation
- [ ] **Test**: Write tests for character counters
- [ ] **Implement**: Add real-time character counting
- [ ] **Refactor**: Extract reusable form components
- [ ] **Verify**: 95%+ coverage for Step 1

### Phase 2C: Step 2 - Content Areas (TDD)

- [ ] **Test**: Write tests for Step2ContentAreas rendering
- [ ] **Implement**: Create Step2ContentAreas component
- [ ] **Test**: Write tests for API data loading
- [ ] **Implement**: Add contentAreasApi integration
- [ ] **Test**: Write tests for selection/deselection
- [ ] **Implement**: Create ContentAreaCard component
- [ ] **Test**: Write tests for 3-item limit enforcement
- [ ] **Implement**: Add max selection validation
- [ ] **Test**: Write tests for loading/error states
- [ ] **Implement**: Add Skeleton and error alerts
- [ ] **Test**: Write tests for keyboard navigation
- [ ] **Implement**: Add keyboard handlers (Enter/Space)
- [ ] **Refactor**: Optimize re-renders
- [ ] **Verify**: 90%+ coverage for Step 2

### Phase 2D: Step 3 - Casters (TDD)

- [ ] **Test**: Write tests for Step3Casters rendering
- [ ] **Implement**: Create Step3Casters component
- [ ] **Test**: Write tests for caster loading with filters
- [ ] **Implement**: Add castersApi integration with content area filtering
- [ ] **Test**: Write tests for host selection (radio behavior)
- [ ] **Implement**: Create CasterCard component with selection modes
- [ ] **Test**: Write tests for guest selection (checkbox behavior)
- [ ] **Implement**: Add multi-select for guests
- [ ] **Test**: Write tests for voice sample playback
- [ ] **Implement**: Add audio element controls
- [ ] **Test**: Write tests for tabs by content area
- [ ] **Implement**: Add Tabs component with dynamic content
- [ ] **Test**: Write tests for avatar display
- [ ] **Implement**: Add avatar rendering with fallback
- [ ] **Refactor**: Extract audio playback logic
- [ ] **Verify**: 90%+ coverage for Step 3

### Phase 2E: Step 4 - Episode Config (TDD)

- [ ] **Test**: Write tests for Step4EpisodeConfig rendering
- [ ] **Implement**: Create Step4EpisodeConfig component
- [ ] **Test**: Write tests for duration slider
- [ ] **Implement**: Add Slider component with live updates
- [ ] **Test**: Write tests for SegmentMixBuilder
- [ ] **Implement**: Create SegmentMixBuilder component
- [ ] **Test**: Write tests for segment enable/disable
- [ ] **Implement**: Add Switch controls for segments
- [ ] **Test**: Write tests for segment duration inputs
- [ ] **Implement**: Add number inputs with validation
- [ ] **Test**: Write tests for real-time validation
- [ ] **Implement**: Add validateSegmentMix integration
- [ ] **Test**: Write tests for FrequencySelector
- [ ] **Implement**: Create FrequencySelector component
- [ ] **Test**: Write tests for PublicationScheduleBuilder
- [ ] **Implement**: Create PublicationScheduleBuilder component
- [ ] **Test**: Write tests for conditional schedule fields
- [ ] **Implement**: Add frequency-specific schedule inputs
- [ ] **Refactor**: Optimize segment mix calculations
- [ ] **Verify**: 90%+ coverage for Step 4

### Phase 2F: Step 5 - Review (TDD)

- [ ] **Test**: Write tests for Step5Review rendering
- [ ] **Implement**: Create Step5Review component
- [ ] **Test**: Write tests for ReviewSection component
- [ ] **Implement**: Create ReviewSection card component
- [ ] **Test**: Write tests for data display
- [ ] **Implement**: Add all review sections with form data
- [ ] **Test**: Write tests for submit button states
- [ ] **Implement**: Add submit button with loading state
- [ ] **Test**: Write tests for error display
- [ ] **Implement**: Add error alert component
- [ ] **Refactor**: Extract review data formatting
- [ ] **Verify**: 85%+ coverage for Step 5

### Phase 2G: Shared Components (TDD)

- [ ] **Test**: Write tests for FormField wrapper
- [ ] **Implement**: Create FormField component
- [ ] **Test**: Write tests for error display
- [ ] **Implement**: Add error alert integration
- [ ] **Test**: Write tests for accessibility attributes
- [ ] **Implement**: Add ARIA labels and descriptions
- [ ] **Refactor**: Ensure consistent styling
- [ ] **Verify**: 95%+ coverage for shared components

### Phase 2H: Integration & Accessibility (TDD)

- [ ] **Test**: Write integration tests for complete wizard flow
- [ ] **Implement**: Fix any integration issues
- [ ] **Test**: Write accessibility tests (keyboard, screen reader)
- [ ] **Implement**: Fix accessibility issues
- [ ] **Test**: Write responsive design tests
- [ ] **Implement**: Fix mobile/tablet layout issues
- [ ] **Test**: Run Lighthouse audit
- [ ] **Implement**: Fix performance/accessibility issues
- [ ] **Refactor**: Optimize bundle size
- [ ] **Verify**: 100 accessibility score, 90%+ overall coverage

### Phase 2I: Documentation & Review

- [ ] **Document**: Add Storybook stories for all components
- [ ] **Document**: Write component usage examples
- [ ] **Document**: Create accessibility guide
- [ ] **Review**: Code review for consistency
- [ ] **Review**: Design review for UX
- [ ] **Review**: Performance review
- [ ] **Verify**: All checks pass, ready for Phase 3

---

## Summary

This document provides complete specifications for Frontend Phase 2, covering:

1. **Complete wizard container** with step navigation and progress tracking
2. **All 5 wizard step components** with form inputs and validation
3. **Specialized sub-components** for cover upload, casters, segments, and scheduling
4. **Shared component library** with reusable form fields
5. **Comprehensive testing strategy** with 90%+ coverage targets
6. **TDD implementation checklist** with detailed task breakdown

**Next Phase**: DD-F004-Frontend-Phase3-Hooks-State.md will cover React hooks for API integration and state management.