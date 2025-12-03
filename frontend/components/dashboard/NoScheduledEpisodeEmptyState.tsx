"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Calendar, Plus } from "lucide-react";
import { CreateScheduleDialog } from "@/components/schedules/CreateScheduleDialog";
import { useQueryClient } from "@tanstack/react-query";

/**
 * Empty state when no upcoming podcasts are scheduled
 * Encourages user to create their first schedule with the CreateScheduleDialog
 */
export function NoScheduledEpisodeEmptyState() {
  const queryClient = useQueryClient();

  const handleScheduleCreated = () => {
    // Invalidate schedules query to refresh the data
    queryClient.invalidateQueries({ queryKey: ["all-user-schedules"] });
  };

  return (
    <Card
      className="h-full"
      data-testid="no-scheduled-episode-empty-state"
    >
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <Calendar className="w-5 h-5 text-primary" />
          Next Scheduled Podcast
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col items-center justify-center text-center py-8">
        <div className="w-16 h-16 rounded-full bg-muted/50 flex items-center justify-center mb-4">
          <Calendar className="w-8 h-8 text-muted-foreground" />
        </div>
        <h3 className="text-lg font-semibold mb-2">No podcasts scheduled</h3>
        <p className="text-muted-foreground mb-6 max-w-[280px]">
          Set up automatic episode generation for your podcasts
        </p>
        <CreateScheduleDialog
          trigger={
            <Button className="gap-2">
              <Plus className="w-4 h-4" />
              Create Schedule
            </Button>
          }
          onSuccess={handleScheduleCreated}
        />
      </CardContent>
    </Card>
  );
}
