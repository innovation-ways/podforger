/**
 * NoPodcastsEmptyState Component (DD-F004)
 * Empty state displayed when user has no podcasts
 */

'use client';

import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Mic, Plus } from 'lucide-react';

export function NoPodcastsEmptyState() {
  const router = useRouter();

  return (
    <div
      className="text-center py-16 px-4"
      data-testid="no-podcasts-empty-state"
    >
      {/* Icon */}
      <div className="flex justify-center mb-6">
        <div className="w-24 h-24 rounded-full bg-gradient-to-br from-purple-100 to-pink-100 dark:from-purple-900/30 dark:to-pink-900/30 flex items-center justify-center">
          <Mic className="w-12 h-12 text-purple-600 dark:text-purple-400" />
        </div>
      </div>

      {/* Text Content */}
      <h3 className="text-2xl font-semibold mb-2 text-gray-900 dark:text-gray-100">
        No podcasts yet
      </h3>
      <p className="text-gray-600 dark:text-gray-400 mb-8 max-w-md mx-auto">
        Create your first podcast to get started generating AI-powered news episodes
      </p>

      {/* Call to Action */}
      <Button
        size="lg"
        onClick={() => router.push('/podcasts/new')}
        className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
      >
        <Plus className="w-5 h-5 mr-2" />
        Create Your First Podcast
      </Button>
    </div>
  );
}
