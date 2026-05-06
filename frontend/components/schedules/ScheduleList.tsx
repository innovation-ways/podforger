'use client';

import { useState } from 'react';
import { Plus, Calendar, Play, Pause, Trash2, Edit, Loader2, Clock, AlertTriangle, Zap } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { ScheduleStatusBadge } from './ScheduleStatusBadge';
import { ScheduleForm } from './ScheduleForm';
import { RunHistoryTable } from './RunHistoryTable';
import { cronToHuman } from './CronPresetSelect';
import {
  useSchedules,
  useCreateSchedule,
  useUpdateSchedule,
  useDeleteSchedule,
  useActivateSchedule,
  useDeactivateSchedule,
  useTriggerSchedule,
} from '@/lib/hooks/useSchedules';
import type { PodcastScheduleEnhanced, PodcastScheduleCreateRequest, PodcastScheduleUpdateRequest } from '@/lib/api/schedules';
import { formatDistanceToNow, format } from 'date-fns';

interface ScheduleListProps {
  podcastId: number;
  podcastTitle?: string;
}

/**
 * List of schedules for a podcast with CRUD operations
 */
export function ScheduleList({ podcastId, podcastTitle }: ScheduleListProps) {
  const [formOpen, setFormOpen] = useState(false);
  const [editingSchedule, setEditingSchedule] = useState<PodcastScheduleEnhanced | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<number | null>(null);

  const { data: schedules, isLoading, error } = useSchedules(podcastId);
  const createMutation = useCreateSchedule(podcastId);
  const updateMutation = useUpdateSchedule(podcastId);
  const deleteMutation = useDeleteSchedule(podcastId);
  const activateMutation = useActivateSchedule(podcastId);
  const deactivateMutation = useDeactivateSchedule(podcastId);
  const triggerMutation = useTriggerSchedule(podcastId);

  const handleCreate = async (data: PodcastScheduleCreateRequest) => {
    await createMutation.mutateAsync(data);
  };

  const handleUpdate = async (data: PodcastScheduleUpdateRequest) => {
    if (!editingSchedule) return;
    await updateMutation.mutateAsync({
      scheduleId: editingSchedule.scheduleId,
      data,
    });
  };

  const handleDelete = async () => {
    if (!deleteConfirmId) return;
    await deleteMutation.mutateAsync(deleteConfirmId);
    setDeleteConfirmId(null);
  };

  const handleActivate = async (scheduleId: number) => {
    await activateMutation.mutateAsync(scheduleId);
  };

  const handleDeactivate = async (scheduleId: number) => {
    await deactivateMutation.mutateAsync(scheduleId);
  };

  const handleTrigger = async (scheduleId: number) => {
    await triggerMutation.mutateAsync(scheduleId);
  };

  const openEditForm = (schedule: PodcastScheduleEnhanced) => {
    setEditingSchedule(schedule);
    setFormOpen(true);
  };

  const closeForm = () => {
    setFormOpen(false);
    setEditingSchedule(null);
  };

  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </CardContent>
      </Card>
    );
  }

  if (error) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <AlertTriangle className="w-8 h-8 mx-auto mb-4 text-red-500" />
          <p className="text-red-600 dark:text-red-400">Failed to load schedules</p>
          <p className="text-sm text-gray-500 mt-1">{error.message}</p>
        </CardContent>
      </Card>
    );
  }

  const scheduleList = schedules || [];

  return (
    <>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="w-5 h-5" />
              Episode Schedules
            </CardTitle>
            <CardDescription>
              Automatically generate episodes on a schedule
            </CardDescription>
          </div>
          <Button onClick={() => setFormOpen(true)}>
            <Plus className="w-4 h-4 mr-2" />
            Add Schedule
          </Button>
        </CardHeader>
        <CardContent>
          {scheduleList.length === 0 ? (
            <div className="text-center py-12">
              <Calendar className="w-12 h-12 mx-auto mb-4 text-gray-400" />
              <h3 className="font-medium text-lg mb-2">No schedules yet</h3>
              <p className="text-gray-500 dark:text-gray-400 mb-4">
                Set up automatic episode generation for this podcast
              </p>
              <Button onClick={() => setFormOpen(true)}>
                <Plus className="w-4 h-4 mr-2" />
                Create First Schedule
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              {scheduleList.map((schedule) => (
                <div
                  key={schedule.scheduleId}
                  className="border rounded-lg overflow-hidden"
                >
                  {/* Schedule Header */}
                  <div className="p-4 bg-gray-50 dark:bg-gray-800/50">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <ScheduleStatusBadge schedule={schedule} />
                          {schedule.consecutiveFailures > 0 && (
                            <span className="text-xs text-red-600 dark:text-red-400">
                              {schedule.consecutiveFailures} consecutive failure{schedule.consecutiveFailures > 1 ? 's' : ''}
                            </span>
                          )}
                        </div>
                        <p className="font-medium">
                          {schedule.description || cronToHuman(schedule.cronExpression)}
                        </p>
                        <p className="text-sm text-gray-500 dark:text-gray-400 flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {cronToHuman(schedule.cronExpression)}
                        </p>
                      </div>

                      <div className="flex items-center gap-2">
                        <Button
                          variant="default"
                          size="sm"
                          onClick={() => handleTrigger(schedule.scheduleId)}
                          disabled={triggerMutation.isPending}
                          title="Generate an episode immediately"
                        >
                          {triggerMutation.isPending ? (
                            <Loader2 className="w-4 h-4 mr-1 animate-spin" />
                          ) : (
                            <Zap className="w-4 h-4 mr-1" />
                          )}
                          Generate Now
                        </Button>
                        {schedule.isActive ? (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleDeactivate(schedule.scheduleId)}
                            disabled={deactivateMutation.isPending}
                          >
                            <Pause className="w-4 h-4 mr-1" />
                            Pause
                          </Button>
                        ) : (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleActivate(schedule.scheduleId)}
                            disabled={activateMutation.isPending}
                          >
                            <Play className="w-4 h-4 mr-1" />
                            Resume
                          </Button>
                        )}
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => openEditForm(schedule)}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() => setDeleteConfirmId(schedule.scheduleId)}
                        >
                          <Trash2 className="w-4 h-4 text-red-500" />
                        </Button>
                      </div>
                    </div>

                    {/* Schedule Meta */}
                    <div className="flex flex-wrap gap-4 mt-3 text-sm text-gray-500 dark:text-gray-400">
                      {schedule.nextRun && (
                        <span>
                          Next run: {formatDistanceToNow(new Date(schedule.nextRun), { addSuffix: true })}
                        </span>
                      )}
                      {schedule.lastRun && (
                        <span>
                          Last run: {formatDistanceToNow(new Date(schedule.lastRun), { addSuffix: true })}
                        </span>
                      )}
                      <span>{schedule.runCount} total runs</span>
                    </div>

                    {/* Error Message */}
                    {schedule.lastErrorMessage && (
                      <div className="mt-3 p-2 bg-red-50 dark:bg-red-900/20 rounded text-sm text-red-600 dark:text-red-400">
                        <strong>Last error:</strong> {schedule.lastErrorMessage}
                      </div>
                    )}
                  </div>

                  {/* Run History */}
                  <RunHistoryTable
                    scheduleId={schedule.scheduleId}
                    podcastId={podcastId}
                  />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Create/Edit Form */}
      <ScheduleForm
        open={formOpen}
        onOpenChange={closeForm}
        schedule={editingSchedule}
        onCreate={handleCreate}
        onUpdate={handleUpdate}
        onActivate={handleActivate}
        onDeactivate={handleDeactivate}
        isLoading={createMutation.isPending || updateMutation.isPending || activateMutation.isPending || deactivateMutation.isPending}
      />

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteConfirmId} onOpenChange={() => setDeleteConfirmId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Schedule</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this schedule? This action cannot be undone.
              The schedule&apos;s run history will also be deleted.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              className="bg-red-600 hover:bg-red-700"
            >
              {deleteMutation.isPending ? (
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              ) : (
                <Trash2 className="w-4 h-4 mr-2" />
              )}
              Delete Schedule
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
