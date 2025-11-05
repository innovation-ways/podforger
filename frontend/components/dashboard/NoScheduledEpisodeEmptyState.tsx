import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Mic } from "lucide-react";
import Link from "next/link";

/**
 * Empty state when no upcoming podcasts are scheduled
 * Encourages user to schedule their first episode
 */
export function NoScheduledEpisodeEmptyState() {
  return (
    <Card
      className="h-full flex flex-col items-center justify-center text-center p-8"
      data-testid="no-scheduled-episode-empty-state"
    >
      <Mic className="w-16 h-16 text-gray-400 dark:text-gray-600 mb-4" />
      <h3 className="text-lg font-semibold mb-2">No upcoming podcasts scheduled</h3>
      <p className="text-gray-600 dark:text-gray-400 mb-4">
        Schedule your next episode to see it here
      </p>
      <Button asChild>
        <Link href="/podcasts/new">Schedule Your First Episode</Link>
      </Button>
    </Card>
  );
}
