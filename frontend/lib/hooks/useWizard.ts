/**
 * useWizard Hook
 *
 * Manages wizard state, navigation, and form data persistence
 */

'use client';

import { useState, useCallback, useEffect } from 'react';
import type { WizardStep, WizardFormData } from '@/lib/types/wizard';
import { getDefaultFormData } from '@/lib/types/wizard';

const WIZARD_STEPS: WizardStep[] = [
  'basic-info',
  'content-areas',
  'casters',
  'episode-config',
  'review',
];

const DRAFT_STORAGE_KEY = 'podcast-wizard-draft';
const AUTO_SAVE_DELAY = 30000; // 30 seconds

export interface UseWizardOptions {
  /** Initial form data */
  initialData?: Partial<WizardFormData>;
  /** Enable draft auto-save to localStorage */
  enableAutoSave?: boolean;
  /** Callback when wizard is completed */
  onComplete?: (data: WizardFormData) => Promise<void>;
}

export interface UseWizardReturn {
  // Current state
  currentStep: WizardStep;
  currentStepIndex: number;
  totalSteps: number;
  progress: number;
  formData: WizardFormData;

  // Navigation
  goToStep: (step: WizardStep) => void;
  goToNext: () => void;
  goToPrevious: () => void;
  canGoNext: boolean;
  canGoPrevious: boolean;
  isFirstStep: boolean;
  isLastStep: boolean;

  // Form data management
  updateFormData: (updates: Partial<WizardFormData>) => void;
  resetFormData: () => void;

  // Draft management
  saveDraft: () => void;
  loadDraft: () => WizardFormData | null;
  clearDraft: () => void;
  hasDraft: boolean;

  // Completion
  complete: () => Promise<void>;
  isCompleting: boolean;
}

export function useWizard(options: UseWizardOptions = {}): UseWizardReturn {
  const {
    initialData,
    enableAutoSave = true,
    onComplete,
  } = options;

  // Initialize form data
  const [formData, setFormData] = useState<WizardFormData>(() => {
    // Try to load draft if no initial data provided
    if (!initialData && enableAutoSave) {
      const draft = loadDraftFromStorage();
      if (draft) {
        return draft;
      }
    }
    return {
      ...getDefaultFormData(),
      ...initialData,
    };
  });

  const [currentStep, setCurrentStep] = useState<WizardStep>('basic-info');
  const [isCompleting, setIsCompleting] = useState(false);
  const [hasDraft, setHasDraft] = useState(() => {
    if (typeof window === 'undefined') return false;
    return localStorage.getItem(DRAFT_STORAGE_KEY) !== null;
  });

  // Calculate current state
  const currentStepIndex = WIZARD_STEPS.indexOf(currentStep);
  const totalSteps = WIZARD_STEPS.length;
  const progress = ((currentStepIndex + 1) / totalSteps) * 100;
  const isFirstStep = currentStepIndex === 0;
  const isLastStep = currentStepIndex === totalSteps - 1;
  const canGoPrevious = !isFirstStep && !isCompleting;
  const canGoNext = !isLastStep && !isCompleting;

  // Navigation functions
  const goToStep = useCallback((step: WizardStep) => {
    if (WIZARD_STEPS.includes(step) && !isCompleting) {
      setCurrentStep(step);
    }
  }, [isCompleting]);

  const goToNext = useCallback(() => {
    if (canGoNext) {
      setCurrentStep(WIZARD_STEPS[currentStepIndex + 1]);
    }
  }, [canGoNext, currentStepIndex]);

  const goToPrevious = useCallback(() => {
    if (canGoPrevious) {
      setCurrentStep(WIZARD_STEPS[currentStepIndex - 1]);
    }
  }, [canGoPrevious, currentStepIndex]);

  // Form data management
  const updateFormData = useCallback((updates: Partial<WizardFormData>) => {
    setFormData((prev) => ({ ...prev, ...updates }));
  }, []);

  const resetFormData = useCallback(() => {
    setFormData(getDefaultFormData());
    setCurrentStep('basic-info');
  }, []);

  // Draft management
  const saveDraft = useCallback(() => {
    if (typeof window === 'undefined') return;
    try {
      localStorage.setItem(DRAFT_STORAGE_KEY, JSON.stringify(formData));
      setHasDraft(true);
    } catch (error) {
      console.error('Failed to save draft:', error);
    }
  }, [formData]);

  const loadDraft = useCallback(() => {
    return loadDraftFromStorage();
  }, []);

  const clearDraft = useCallback(() => {
    if (typeof window === 'undefined') return;
    localStorage.removeItem(DRAFT_STORAGE_KEY);
    setHasDraft(false);
  }, []);

  // Completion
  const complete = useCallback(async () => {
    if (!onComplete) return;

    setIsCompleting(true);
    try {
      await onComplete(formData);
      // Clear draft on successful completion
      clearDraft();
    } finally {
      setIsCompleting(false);
    }
  }, [formData, onComplete, clearDraft]);

  // Auto-save effect
  useEffect(() => {
    if (!enableAutoSave) return;

    const timeoutId = setTimeout(() => {
      saveDraft();
    }, AUTO_SAVE_DELAY);

    return () => clearTimeout(timeoutId);
  }, [formData, enableAutoSave, saveDraft]);

  return {
    // Current state
    currentStep,
    currentStepIndex,
    totalSteps,
    progress,
    formData,

    // Navigation
    goToStep,
    goToNext,
    goToPrevious,
    canGoNext,
    canGoPrevious,
    isFirstStep,
    isLastStep,

    // Form data management
    updateFormData,
    resetFormData,

    // Draft management
    saveDraft,
    loadDraft,
    clearDraft,
    hasDraft,

    // Completion
    complete,
    isCompleting,
  };
}

// Helper function to load draft from storage
function loadDraftFromStorage(): WizardFormData | null {
  if (typeof window === 'undefined') return null;

  try {
    const stored = localStorage.getItem(DRAFT_STORAGE_KEY);
    if (!stored) return null;

    const parsed = JSON.parse(stored);
    // Validate that it has the required structure
    if (parsed && typeof parsed === 'object') {
      return parsed as WizardFormData;
    }
  } catch (error) {
    console.error('Failed to load draft:', error);
  }

  return null;
}
