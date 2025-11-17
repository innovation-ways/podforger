/**
 * F058: Enhanced Podcast View - Main Page
 * Spotify-inspired master-detail interface with URL-based state management
 */

'use client';

import { useState } from 'react';
import { useRouter, useParams, useSearchParams } from 'next/navigation';
import { PodcastListSidebar } from '@/components/podcasts/PodcastListSidebar';
import { Mic } from 'lucide-react';

type FilterType = 'all' | 'active' | 'archived';

export default function EnhancedPodcastsPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [filter, setFilter] = useState<FilterType>(
    (searchParams?.get('filter') as FilterType) || 'all'
  );

  // Handle filter change - update URL
  const handleFilterChange = (newFilter: FilterType) => {
    setFilter(newFilter);
    router.push(`/dashboard/podcasts?filter=${newFilter}`);
  };

  return (
    <div className="h-[calc(100vh-4rem)] flex" data-testid="enhanced-podcasts-page">
      {/* Left Sidebar - Podcast List */}
      <PodcastListSidebar
        filter={filter}
        onFilterChange={handleFilterChange}
        selectedPodcastId={null}
      />

      {/* Main Content Area - Empty State for now */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center max-w-md">
          <Mic className="w-16 h-16 mx-auto mb-4 text-slate-300 dark:text-slate-700" />
          <h3 className="text-xl font-semibold mb-2 text-slate-700 dark:text-slate-300">
            Select a podcast
          </h3>
          <p className="text-slate-500 dark:text-slate-400">
            Choose a podcast from the list to view its details and manage episodes
          </p>
        </div>
      </div>
    </div>
  );
}
