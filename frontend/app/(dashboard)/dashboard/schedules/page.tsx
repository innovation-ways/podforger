'use client';

/**
 * Schedules Dashboard Page (F099: Schedule Calendar View)
 *
 * Calendar-based view for managing podcast schedules.
 * Displays schedules in week/month/day views with stats and side panel.
 */

import { useState, useCallback } from 'react';
import { AlertTriangle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { ScheduleCalendar, CreateScheduleDialog } from '@/components/schedules';
import { useAllUserSchedules } from '@/lib/hooks/useSchedules';
import { podcastSchedules } from '@/lib/api/schedules';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';

export default function SchedulesDashboardPage() {
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isTogglingStatus, setIsTogglingStatus] = useState(false);
  const queryClient = useQueryClient();

  const { data: schedules, isLoading, error } = useAllUserSchedules();

  // Handle create schedule dialog
  const handleCreateSchedule = useCallback(() => {
    setCreateDialogOpen(true);
  }, []);

  // Handle toggle active/inactive
  const handleToggleActive = useCallback(
    async (podcastId: number, scheduleId: number, isActive: boolean) => {
      setIsTogglingStatus(true);
      try {
        if (isActive) {
          // Activate/Resume the schedule
          await podcastSchedules.resume(podcastId, scheduleId);
          toast.success('Schedule resumed');
        } else {
          // Deactivate/Pause the schedule
          await podcastSchedules.deactivate(podcastId, scheduleId);
          toast.success('Schedule paused');
        }
        queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      } catch {
        toast.error(`Failed to ${isActive ? 'resume' : 'pause'} schedule`);
      } finally {
        setIsTogglingStatus(false);
      }
    },
    [queryClient]
  );

  // Handle generate episode
  const handleGenerateEpisode = useCallback(
    async (podcastId: number, scheduleId: number) => {
      setIsGenerating(true);
      try {
        await podcastSchedules.trigger(podcastId, scheduleId);
        queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
        queryClient.invalidateQueries({
          queryKey: ['schedule-history', scheduleId],
        });
        toast.success(
          'Episode generation started! Check the episode list for progress.'
        );
      } catch (error: unknown) {
        const errMsg = error instanceof Error ? error.message : 'Unknown error';
        if (errMsg.includes('429') || errMsg.includes('wait')) {
          toast.error('Please wait at least 1 minute between manual triggers');
        } else {
          toast.error(`Failed to trigger schedule: ${errMsg}`);
        }
      } finally {
        setIsGenerating(false);
      }
    },
    [queryClient]
  );

  // Handle dialog success
  const handleDialogSuccess = useCallback(() => {
    setCreateDialogOpen(false);
    queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
  }, [queryClient]);

  // Loading state
  if (isLoading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Loading schedules...</p>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="h-full flex items-center justify-center p-8">
        <div className="flex flex-col items-center justify-center py-12 px-8 bg-destructive/10 rounded-lg max-w-md">
          <AlertTriangle className="w-16 h-16 text-destructive mb-4" />
          <h2 className="text-2xl font-bold text-foreground mb-2">
            Failed to load schedules
          </h2>
          <p className="text-muted-foreground mb-6 text-center">
            {error.message}
          </p>
          <Button
            onClick={() =>
              queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] })
            }
          >
            Try Again
          </Button>
        </div>
      </div>
    );
  }

  return (
    <>
      <ScheduleCalendar
        schedules={schedules ?? []}
        isLoading={isLoading}
        onCreateSchedule={handleCreateSchedule}
        onToggleActive={handleToggleActive}
        onGenerateEpisode={handleGenerateEpisode}
        isGenerating={isGenerating}
        isTogglingStatus={isTogglingStatus}
      />

      {/* Create Schedule Dialog */}
      <CreateScheduleDialog
        open={createDialogOpen}
        onOpenChange={setCreateDialogOpen}
        onSuccess={handleDialogSuccess}
      />
    </>
  );
}
