/**
 * Podcasts List Page (DD-F004)
 * Displays all user podcasts in a card grid with filtering by status
 */

'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { PodcastGrid } from '@/components/podcasts/PodcastGrid';
import { NoPodcastsEmptyState } from '@/components/podcasts/NoPodcastsEmptyState';
import { SkeletonPodcastGrid } from '@/components/podcasts/SkeletonPodcastGrid';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Plus } from 'lucide-react';

type StatusFilter = 'all' | 'active' | 'archived';

export default function PodcastsPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');

  // Determine query params based on filter
  const queryFilters = statusFilter === 'all'
    ? undefined
    : { status: statusFilter as 'active' | 'archived' };

  // Fetch podcasts with current filter
  const { data: podcasts, isLoading, error } = usePodcasts(queryFilters);

  return (
    <div className="container mx-auto p-6" data-testid="podcasts-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
        <h1 className="text-3xl font-bold">My Podcasts</h1>

        <Button
          onClick={() => router.push('/podcasts/new')}
          data-testid="create-podcast-button"
          className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
        >
          <Plus className="w-5 h-5 mr-2" />
          Create Podcast
        </Button>
      </div>

      {/* Filter Tabs */}
      <Tabs
        value={statusFilter}
        onValueChange={(value) => setStatusFilter(value as StatusFilter)}
        className="mb-6"
        data-testid="podcasts-filter-tabs"
      >
        <TabsList>
          <TabsTrigger value="all">All</TabsTrigger>
          <TabsTrigger value="active">Active</TabsTrigger>
          <TabsTrigger value="archived">Archived</TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Content Area */}
      {isLoading ? (
        <SkeletonPodcastGrid count={6} />
      ) : error ? (
        <div className="text-center py-16">
          <p className="text-red-600 dark:text-red-400">
            Failed to load podcasts. Please try again.
          </p>
        </div>
      ) : podcasts && podcasts.length > 0 ? (
        <PodcastGrid podcasts={podcasts} />
      ) : (
        <NoPodcastsEmptyState />
      )}
    </div>
  );
}
