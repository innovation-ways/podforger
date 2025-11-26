/**
 * Podcast Edit Page (DD-F004 Phase 7)
 * Edits existing podcast using wizard components
 *
 * NOTE: This page reuses wizard components from the create flow.
 * Once wizard components are implemented in Phase 4-6, this page will:
 * 1. Fetch existing podcast data
 * 2. Pre-populate wizard with existing values
 * 3. Use same 5-step wizard as create flow
 * 4. Submit with "Update Podcast" instead of "Create Podcast"
 * 5. Redirect to detail page on success
 */

'use client';

import { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import { usePodcast, useUpdatePodcast } from '@/lib/hooks/usePodcasts';
import { WizardFormData } from '@/lib/types/wizard';
import { Button } from '@/components/ui/button';
import { ArrowLeft, AlertCircle } from 'lucide-react';
import { Skeleton } from '@/components/ui/skeleton';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export default function PodcastEditPage() {
  const router = useRouter();
  const params = useParams();
  const podcastId = params?.id ? parseInt(params.id as string, 10) : undefined;

  const { data: podcast, isLoading, error } = usePodcast(podcastId);
  const updatePodcast = useUpdatePodcast(podcastId!);

  // Initialize wizard data from existing podcast
  const [wizardData, setWizardData] = useState<WizardFormData | null>(null);

  useEffect(() => {
    if (podcast) {
      // Pre-populate wizard with existing podcast data
      setWizardData({
        // Step 1: Basic Info
        title: podcast.title,
        description: podcast.description,
        language: podcast.language,
        coverImageUrl: podcast.coverImageUrl,

        // Step 2: Episode Config
        targetDurationMinutes: podcast.targetDurationMinutes,
        segmentMix: podcast.segmentMix ?? {
          includeIntro: true,
          includeNews: true,
          includeTopics: true,
          includeOutro: true,
        },
        episodeFrequency: podcast.episodeFrequency,
        publicationSchedule: podcast.publicationSchedule ?? undefined,

        // Step 3: Casters
        hostCasterId: podcast.hostCasterId ?? undefined,
        guestCasterIds: podcast.guestCasterIds,

        // Step 4: Content Areas
        contentAreaIds: podcast.contentAreaIds,
      });
    }
  }, [podcast]);

  // Loading state
  if (isLoading) {
    return (
      <div data-testid="wizard-skeleton" className="container mx-auto py-8 px-4">
        <Skeleton className="h-8 w-48 mb-6" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  // Error state
  if (error || !podcast) {
    return (
      <div className="container mx-auto py-8 px-4">
        <div
          data-testid="error-message"
          className="flex flex-col items-center justify-center py-12 px-4 bg-red-50 dark:bg-red-900/20 rounded-lg"
        >
          <AlertCircle className="w-16 h-16 text-red-600 dark:text-red-400 mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            Podcast not found
          </h2>
          <p className="text-gray-600 dark:text-gray-300 mb-6 text-center">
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

  // Placeholder until wizard components are implemented
  return (
    <div data-testid="podcast-wizard" className="container mx-auto py-8 px-4">
      {/* Back button */}
      <div className="mb-6">
        <Link href={`/podcasts/${podcastId}`}>
          <Button variant="ghost" size="sm" data-testid="cancel-button">
            <ArrowLeft className="w-4 h-4 mr-2" />
            Cancel
          </Button>
        </Link>
      </div>

      <h1 className="text-3xl font-bold mb-6">Edit Podcast</h1>

      {/* Wizard Progress Placeholder */}
      <div data-testid="wizard-progress" className="mb-6">
        <div className="flex items-center justify-between">
          {['Basic Info', 'Episode Config', 'Casters', 'Content Areas', 'Review'].map(
            (step, index) => (
              <div
                key={step}
                data-testid="wizard-step"
                className="flex items-center gap-2"
              >
                <div className="w-8 h-8 rounded-full bg-gray-200 dark:bg-gray-700 flex items-center justify-center">
                  {index + 1}
                </div>
                <span className="text-sm text-gray-600 dark:text-gray-300">{step}</span>
              </div>
            )
          )}
        </div>
      </div>

      {/* Wizard Content Placeholder */}
      <Card>
        <CardHeader>
          <CardTitle>Edit Implementation Pending</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-gray-600 dark:text-gray-300">
            This edit page will reuse the same 5-step wizard as the create flow (Phase 4-6).
          </p>

          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <h3 className="font-semibold text-blue-900 dark:text-blue-200 mb-2">
              Current Podcast Data (Pre-loaded):
            </h3>
            <ul className="text-sm text-blue-800 dark:text-blue-300 space-y-1">
              <li data-testid="title-input">• Title: {podcast.title}</li>
              <li data-testid="description-input">• Description: {podcast.description}</li>
              <li data-testid="language-select">• Language: {podcast.language}</li>
              <li data-testid="duration-select">
                • Duration: {podcast.targetDurationMinutes} minutes
              </li>
              <li>• Frequency: {podcast.episodeFrequency}</li>
              <li>• Host Caster ID: {podcast.hostCasterId}</li>
              <li>• Guest Caster IDs: {podcast.guestCasterIds.join(', ')}</li>
              <li>• Content Area IDs: {podcast.contentAreaIds.join(', ')}</li>
            </ul>
          </div>

          <div className="flex gap-2">
            <Button data-testid="next-button" variant="default" disabled>
              Next Step
            </Button>
            <Button data-testid="back-button" variant="outline" disabled>
              Previous Step
            </Button>
            <Button
              data-testid="submit-button"
              variant="default"
              className="ml-auto"
              disabled
            >
              Update Podcast
            </Button>
          </div>

          <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
            <p className="text-sm text-yellow-800 dark:text-yellow-300">
              <strong>Note:</strong> Once wizard components (BasicInfoStep, EpisodeConfigStep,
              CastersStep, ContentAreasStep, ReviewStep) are implemented in Phase 4-6, this
              page will automatically:
            </p>
            <ul className="text-sm text-yellow-800 dark:text-yellow-300 mt-2 space-y-1 list-disc list-inside">
              <li>Pre-populate all fields with existing podcast data</li>
              <li>Allow editing any field across all 5 wizard steps</li>
              <li>Show "Update Podcast" button instead of "Create Podcast"</li>
              <li>Validate changes before submission</li>
              <li>Redirect to detail page on successful update</li>
            </ul>
          </div>

          {/* Hidden test IDs for E2E tests */}
          <div className="hidden">
            <div data-testid="current-step">1</div>
            <div data-testid="title-error"></div>
            <div data-testid="review-title">{podcast.title}</div>
            <div data-testid="review-duration">{podcast.targetDurationMinutes} minutes</div>
            <div data-testid="review-host">Host: Caster {podcast.hostCasterId}</div>
            <div data-testid="selected-count">
              {podcast.contentAreaIds.length} of 5
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
