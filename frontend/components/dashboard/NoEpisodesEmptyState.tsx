import { Button } from "@/components/ui/button";
import { Mic, Plus } from "lucide-react";
import Link from "next/link";

interface NoEpisodesEmptyStateProps {
  hasPodcasts: boolean;
}

export function NoEpisodesEmptyState({ hasPodcasts }: NoEpisodesEmptyStateProps) {
  if (hasPodcasts) {
    // User has podcasts but no episodes - show "Generate Episode" button
    return (
      <div className="text-center py-12" data-testid="no-episodes-empty-state">
        <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
        <h3 className="text-lg font-semibold mb-2">
          No episodes generated yet
        </h3>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          Generate your first episode to get started
        </p>
        <Button asChild>
          <Link href="/dashboard/podcasts">
            <Plus className="w-4 h-4 mr-2" />
            Generate Episode
          </Link>
        </Button>
      </div>
    );
  }

  // User has no podcasts - show "Create First Podcast" button
  return (
    <div className="text-center py-12" data-testid="no-episodes-empty-state-no-podcasts">
      <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-2">
        You haven&apos;t created any podcasts yet
      </h3>
      <p className="text-gray-600 dark:text-gray-400 mb-6">
        Create your first podcast to start generating episodes
      </p>
      <Button asChild>
        <Link href="/dashboard/podcasts/new">
          <Plus className="w-4 h-4 mr-2" />
          Create Your First Podcast
        </Link>
      </Button>
    </div>
  );
}
