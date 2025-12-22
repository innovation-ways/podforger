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
    (searchParams?.get('filter') as FilterType) || 'active'
  );

  // Handle filter change - update URL
  const handleFilterChange = (newFilter: FilterType) => {
    setFilter(newFilter);
    router.push(`/dashboard/podcasts?filter=${newFilter}`);
  };

  return (
    <div className="h-screen flex bg-background" data-testid="enhanced-podcasts-page">
      {/* Left Sidebar - Podcast List */}
      <PodcastListSidebar
        filter={filter}
        onFilterChange={handleFilterChange}
        selectedPodcastId={null}
      />

      {/* Main Content Area - Empty State for now */}
      <div className="flex-1 flex items-center justify-center p-8 bg-background">
        <div className="text-center max-w-md">
          <Mic className="w-16 h-16 mx-auto mb-4 text-muted-foreground" />
          <h3 className="text-xl font-semibold mb-2 text-foreground">
            Select a podcast
          </h3>
          <p className="text-muted-foreground">
            Choose a podcast from the list to view its details and manage episodes
          </p>
        </div>
      </div>
    </div>
  );
}
