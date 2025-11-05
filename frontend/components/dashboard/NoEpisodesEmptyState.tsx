import { Button } from "@/components/ui/button";
import { Mic } from "lucide-react";
import Link from "next/link";

export function NoEpisodesEmptyState() {
  return (
    <div className="text-center py-12" data-testid="no-episodes-empty-state">
      <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mx-auto mb-4" />
      <h3 className="text-lg font-semibold mb-2">
        You haven&apos;t created any episodes yet
      </h3>
      <p className="text-gray-600 dark:text-gray-400 mb-6">
        Create your first podcast to get started
      </p>
      <Button asChild>
        <Link href="/podcasts/new">Create Your First Podcast</Link>
      </Button>
    </div>
  );
}
