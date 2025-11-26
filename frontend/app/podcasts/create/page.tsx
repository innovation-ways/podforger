/**
 * Podcast Creation Page
 *
 * Integrated wizard using hooks for state and API management
 */

'use client';

import React, { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { PodcastCreationWizard } from '@/components/wizard/PodcastCreationWizard';
import { useWizard } from '@/lib/hooks/useWizard';
import { usePodcastWizardData } from '@/lib/hooks/usePodcastWizardData';
import { usePodcastCreation } from '@/lib/hooks/usePodcastCreation';
import { toast } from 'sonner';

export default function CreatePodcastPage() {
  const router = useRouter();

  // Wizard state management
  const wizard = useWizard({
    enableAutoSave: true,
  });

  // Fetch content areas and casters
  const wizardData = usePodcastWizardData({
    autoFetch: true,
    languageCode: wizard.formData.language,
    // Don't pass contentAreaSlugs here - will fetch after content areas load
  });

  // Fetch casters when content areas are selected
  useEffect(() => {
    if (wizard.formData.contentAreaIds.length > 0 && wizardData.contentAreas.length > 0) {
      const slugs = wizard.formData.contentAreaIds
        .map((id) => wizardData.contentAreas.find((ca) => ca.contentAreaId === id)?.slug)
        .filter((slug): slug is string => Boolean(slug));

      if (slugs.length > 0) {
        wizardData.refetchCasters({ contentAreaSlugs: slugs });
      }
    }
  }, [wizard.formData.contentAreaIds, wizardData.contentAreas, wizardData]);

  // Podcast creation
  const creation = usePodcastCreation();

  // Handle wizard submission
  const handleSubmit = async () => {
    try {
      // Validate
      const validation = creation.validateBeforeCreate({
        title: wizard.formData.title,
        description: wizard.formData.description,
        language: wizard.formData.language,
        category: wizard.formData.category,
        topicKeywords: wizard.formData.topicKeywords,
        coverImageData: wizard.formData.coverImageData,
        segmentMix: wizard.formData.segmentMix,
        episodeFrequency: wizard.formData.episodeFrequency,
        publicationSchedule: wizard.formData.publicationSchedule,
        hostId: wizard.formData.hostId!,
        guestIds: wizard.formData.guestIds,
        contentAreaIds: wizard.formData.contentAreaIds,
      });

      if (!validation.valid) {
        toast.error('Please fix validation errors');
        validation.errors.forEach(err => toast.error(err));
        return;
      }

      // Create podcast
      const podcast = await creation.createPodcast({
        title: wizard.formData.title,
        description: wizard.formData.description,
        language: wizard.formData.language,
        category: wizard.formData.category,
        topicKeywords: wizard.formData.topicKeywords,
        coverImageData: wizard.formData.coverImageData,
        segmentMix: wizard.formData.segmentMix,
        episodeFrequency: wizard.formData.episodeFrequency,
        publicationSchedule: wizard.formData.publicationSchedule,
        hostId: wizard.formData.hostId!,
        guestIds: wizard.formData.guestIds,
        contentAreaIds: wizard.formData.contentAreaIds,
      });

      toast.success('Podcast created successfully!');
      wizard.clearDraft();

      // Navigate to podcast detail page
      router.push(`/podcasts/${podcast.id}`);
    } catch (error) {
      console.error('Failed to create podcast:', error);
      toast.error(error instanceof Error ? error.message : 'Failed to create podcast');
    }
  };

  const handleCancel = () => {
    if (wizard.hasDraft) {
      if (confirm('You have unsaved changes. Are you sure you want to cancel?')) {
        wizard.clearDraft();
        router.push('/dashboard/podcasts');
      }
    } else {
      router.push('/dashboard/podcasts');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <PodcastCreationWizard
        initialData={wizard.formData}
        onSubmit={handleSubmit}
        onCancel={handleCancel}
        contentAreas={wizardData.contentAreas}
        casters={wizardData.casters}
        isLoading={wizardData.isLoading || creation.isCreating}
      />
    </div>
  );
}
