'use client';

import { useState, useMemo } from 'react';
import Link from 'next/link';
import Image from 'next/image';
import { formatDistanceToNow } from 'date-fns';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import {
  Calendar,
  Clock,
  Play,
  Pause,
  AlertTriangle,
  Loader2,
  Settings,
  Filter,
  LayoutGrid,
  List,
  Mic,
  Zap,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { ScheduleStatusBadge, CreateScheduleDialog } from '@/components/schedules';
import { cronToHuman } from '@/components/schedules/CronPresetSelect';
import {
  useAllUserSchedules,
  type UserScheduleWithPodcast,
} from '@/lib/hooks/useSchedules';
import { podcastSchedules } from '@/lib/api/schedules';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';

type StatusFilter = 'all' | 'active' | 'paused';
type ViewMode = 'grid' | 'list';

// ============================================================================
// Podcast Cover Image Component with Error Handling
// ============================================================================

interface PodcastCoverImageProps {
  coverUrl: string | null;
  title: string;
  size: number;
}

function PodcastCoverImage({ coverUrl, title, size }: PodcastCoverImageProps) {
  const [imageError, setImageError] = useState(false);
  const processedUrl = getCoverImageUrl(coverUrl);

  // Show fallback if no URL or image failed to load
  if (!processedUrl || imageError) {
    return (
      <div
        className="bg-gradient-to-br from-primary to-primary/70 rounded-lg flex items-center justify-center flex-shrink-0"
        style={{ width: size, height: size }}
      >
        <Mic className="text-white" style={{ width: size / 2, height: size / 2 }} />
      </div>
    );
  }

  return (
    <Image
      src={processedUrl}
      alt={title}
      width={size}
      height={size}
      className="rounded-lg object-cover"
      onError={() => setImageError(true)}
      unoptimized
    />
  );
}

export default function SchedulesDashboardPage() {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const queryClient = useQueryClient();

  const { data: schedules, isLoading, error } = useAllUserSchedules();

  // Filter schedules based on status
  const filteredSchedules = useMemo(() => {
    if (!schedules) return [];

    return schedules.filter((schedule) => {
      switch (statusFilter) {
        case 'active':
          return schedule.isActive && !schedule.pauseReason;
        case 'paused':
          return !schedule.isActive || !!schedule.pauseReason;
        default:
          return true;
      }
    });
  }, [schedules, statusFilter]);

  // Group schedules by podcast for grid view
  const groupedByPodcast = useMemo(() => {
    const groups: Record<number, UserScheduleWithPodcast[]> = {};
    filteredSchedules.forEach((schedule) => {
      if (!groups[schedule.podcastId]) {
        groups[schedule.podcastId] = [];
      }
      groups[schedule.podcastId].push(schedule);
    });
    return groups;
  }, [filteredSchedules]);

  // Stats
  const stats = useMemo(() => {
    if (!schedules) return { total: 0, active: 0, paused: 0 };

    return {
      total: schedules.length,
      active: schedules.filter((s) => s.isActive && !s.pauseReason).length,
      paused: schedules.filter((s) => !s.isActive || !!s.pauseReason).length,
    };
  }, [schedules]);

  const handlePause = async (schedule: UserScheduleWithPodcast) => {
    try {
      await podcastSchedules.deactivate(schedule.podcastId, schedule.scheduleId);
      queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      toast.success('Schedule paused');
    } catch {
      toast.error('Failed to pause schedule');
    }
  };

  const handleResume = async (schedule: UserScheduleWithPodcast) => {
    try {
      // DD-F060: Use resume() to clear pause_reason, last_error_message, and consecutive_failures
      await podcastSchedules.resume(schedule.podcastId, schedule.scheduleId);
      queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      toast.success('Schedule resumed');
    } catch {
      toast.error('Failed to resume schedule');
    }
  };

  const handleTrigger = async (schedule: UserScheduleWithPodcast) => {
    try {
      await podcastSchedules.trigger(schedule.podcastId, schedule.scheduleId);
      queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] });
      queryClient.invalidateQueries({ queryKey: ['schedule-history', schedule.scheduleId] });
      toast.success('Episode generation started! Check the episode list for progress.');
    } catch (error: unknown) {
      const errMsg = error instanceof Error ? error.message : 'Unknown error';
      if (errMsg.includes('429') || errMsg.includes('wait')) {
        toast.error('Please wait at least 1 minute between manual triggers');
      } else {
        toast.error(`Failed to trigger schedule: ${errMsg}`);
      }
    }
  };

  // Loading state
  if (isLoading) {
    return (
      <div className="container mx-auto py-8 px-4">
        <Skeleton className="h-10 w-64 mb-6" />
        <div className="grid grid-cols-3 gap-4 mb-8">
          {[...Array(3)].map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
            <Skeleton key={i} className="h-48" />
          ))}
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="container mx-auto py-8 px-4">
        <div className="flex flex-col items-center justify-center py-12 px-4 bg-red-50 dark:bg-red-900/20 rounded-lg">
          <AlertTriangle className="w-16 h-16 text-red-600 dark:text-red-400 mb-4" />
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
            Failed to load schedules
          </h2>
          <p className="text-gray-600 dark:text-gray-300 mb-6 text-center">
            {error.message}
          </p>
          <Button onClick={() => queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] })}>
            Try Again
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto py-8 px-4">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Calendar className="w-8 h-8" />
            All Schedules
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Manage episode generation schedules across all your podcasts
          </p>
        </div>
        <CreateScheduleDialog
          onSuccess={() => queryClient.invalidateQueries({ queryKey: ['all-user-schedules'] })}
        />
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <Card
          variant="interactive"
          className={`${statusFilter === 'all' ? 'ring-2 ring-primary border-primary/50 bg-primary/5' : ''}`}
          onClick={() => setStatusFilter('all')}
        >
          <CardContent className="pt-6">
            <div className="text-3xl font-bold">{stats.total}</div>
            <div className="text-sm text-gray-500">Total Schedules</div>
          </CardContent>
        </Card>
        <Card
          variant="interactive"
          className={`${statusFilter === 'active' ? 'ring-2 ring-primary border-primary/50 bg-primary/5' : ''}`}
          onClick={() => setStatusFilter('active')}
        >
          <CardContent className="pt-6">
            <div className="text-3xl font-bold text-primary">
              {stats.active}
            </div>
            <div className="text-sm text-gray-500">Active</div>
          </CardContent>
        </Card>
        <Card
          variant="interactive"
          className={`${statusFilter === 'paused' ? 'ring-2 ring-yellow-500 border-yellow-500/50 bg-yellow-500/5' : ''}`}
          onClick={() => setStatusFilter('paused')}
        >
          <CardContent className="pt-6">
            <div className="text-3xl font-bold text-yellow-600 dark:text-yellow-400">
              {stats.paused}
            </div>
            <div className="text-sm text-gray-500">Paused</div>
          </CardContent>
        </Card>
      </div>

      {/* Toolbar */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-gray-500" />
          <Select value={statusFilter} onValueChange={(v) => setStatusFilter(v as StatusFilter)}>
            <SelectTrigger className="w-40">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Schedules</SelectItem>
              <SelectItem value="active">Active Only</SelectItem>
              <SelectItem value="paused">Paused Only</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center gap-1 border rounded-lg p-1">
          <Button
            variant={viewMode === 'grid' ? 'secondary' : 'ghost'}
            size="icon"
            onClick={() => setViewMode('grid')}
          >
            <LayoutGrid className="w-4 h-4" />
          </Button>
          <Button
            variant={viewMode === 'list' ? 'secondary' : 'ghost'}
            size="icon"
            onClick={() => setViewMode('list')}
          >
            <List className="w-4 h-4" />
          </Button>
        </div>
      </div>

      {/* Empty State */}
      {filteredSchedules.length === 0 && (
        <div className="text-center py-16">
          <Calendar className="w-16 h-16 mx-auto mb-4 text-gray-400" />
          <h3 className="text-xl font-medium mb-2">No schedules found</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            {statusFilter === 'all'
              ? "You haven't created any schedules yet. Use the button above to create your first schedule."
              : `No ${statusFilter} schedules found. Try a different filter.`}
          </p>
          {statusFilter !== 'all' && (
            <Button variant="outline" onClick={() => setStatusFilter('all')}>
              Show All Schedules
            </Button>
          )}
        </div>
      )}

      {/* Grid View */}
      {viewMode === 'grid' && filteredSchedules.length > 0 && (
        <div className="space-y-8">
          {Object.entries(groupedByPodcast).map(([podcastId, podcastSchedules]) => {
            const firstSchedule = podcastSchedules[0];
            return (
              <Card key={podcastId}>
                <CardHeader className="pb-4">
                  <div className="flex items-center gap-4">
                    <PodcastCoverImage
                      coverUrl={firstSchedule.podcastCoverUrl}
                      title={firstSchedule.podcastTitle}
                      size={48}
                    />
                    <div className="flex-1">
                      <CardTitle className="text-lg">
                        <Link
                          href={`/podcasts/${podcastId}`}
                          className="hover:text-primary transition-colors"
                        >
                          {firstSchedule.podcastTitle}
                        </Link>
                      </CardTitle>
                      <CardDescription>
                        {podcastSchedules.length} schedule{podcastSchedules.length > 1 ? 's' : ''}
                      </CardDescription>
                    </div>
                    <Link href={`/podcasts/${podcastId}/settings?tab=schedules&from=/dashboard/schedules`}>
                      <Button variant="ghost" size="sm">
                        <Settings className="w-4 h-4 mr-1" />
                        Manage
                      </Button>
                    </Link>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {podcastSchedules.map((schedule) => (
                      <ScheduleCard
                        key={schedule.scheduleId}
                        schedule={schedule}
                        onPause={handlePause}
                        onResume={handleResume}
                        onTrigger={handleTrigger}
                        compact
                      />
                    ))}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* List View */}
      {viewMode === 'list' && filteredSchedules.length > 0 && (
        <div className="space-y-4">
          {filteredSchedules.map((schedule) => (
            <ScheduleCard
              key={schedule.scheduleId}
              schedule={schedule}
              onPause={handlePause}
              onResume={handleResume}
              onTrigger={handleTrigger}
              showPodcast
            />
          ))}
        </div>
      )}
    </div>
  );
}

// ============================================================================
// Schedule Card Component
// ============================================================================

interface ScheduleCardProps {
  schedule: UserScheduleWithPodcast;
  onPause: (schedule: UserScheduleWithPodcast) => void;
  onResume: (schedule: UserScheduleWithPodcast) => void;
  onTrigger: (schedule: UserScheduleWithPodcast) => void;
  showPodcast?: boolean;
  compact?: boolean;
}

function ScheduleCard({
  schedule,
  onPause,
  onResume,
  onTrigger,
  showPodcast = false,
  compact = false,
}: ScheduleCardProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [isTriggering, setIsTriggering] = useState(false);

  const handleToggle = async () => {
    setIsLoading(true);
    try {
      if (schedule.isActive) {
        await onPause(schedule);
      } else {
        await onResume(schedule);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleTriggerClick = async () => {
    setIsTriggering(true);
    try {
      await onTrigger(schedule);
    } finally {
      setIsTriggering(false);
    }
  };

  if (compact) {
    // Determine background styling based on schedule status
    const isInactive = !schedule.isActive;
    const bgClass = isInactive
      ? 'bg-gray-100/60 dark:bg-gray-900/40 border border-gray-200/50 dark:border-gray-700/50'
      : 'bg-gray-50 dark:bg-gray-800/50';

    return (
      <div className={`flex items-center justify-between p-3 rounded-lg ${bgClass}`}>
        <div className="flex items-center gap-3">
          <ScheduleStatusBadge schedule={schedule} />
          <div>
            <p className={`font-medium text-sm ${isInactive ? 'text-gray-500 dark:text-gray-400' : ''}`}>
              {schedule.description || cronToHuman(schedule.cronExpression)}
            </p>
            {/* Only show "Next" date for active schedules */}
            {schedule.isActive && schedule.nextRun && (
              <p className="text-xs text-gray-500 dark:text-gray-400 flex items-center gap-1">
                <Clock className="w-3 h-3" />
                Next: {formatDistanceToNow(new Date(schedule.nextRun), { addSuffix: true })}
              </p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="default"
            size="sm"
            onClick={handleTriggerClick}
            disabled={isTriggering}
            title="Generate an episode immediately"
          >
            {isTriggering ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <>
                <Zap className="w-4 h-4 mr-1" />
                Generate Now
              </>
            )}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleToggle}
            disabled={isLoading}
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : schedule.isActive ? (
              <>
                <Pause className="w-4 h-4 mr-1" />
                Pause
              </>
            ) : (
              <>
                <Play className="w-4 h-4 mr-1" />
                Resume
              </>
            )}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <Card>
      <CardContent className="pt-6">
        <div className="flex items-start gap-4">
          {showPodcast && (
            <PodcastCoverImage
              coverUrl={schedule.podcastCoverUrl}
              title={schedule.podcastTitle}
              size={48}
            />
          )}

          <div className="flex-1 min-w-0">
            {showPodcast && (
              <Link
                href={`/podcasts/${schedule.podcastId}`}
                className="text-sm font-medium text-primary hover:underline"
              >
                {schedule.podcastTitle}
              </Link>
            )}

            <div className="flex items-center gap-2 mt-1">
              <ScheduleStatusBadge schedule={schedule} />
              {schedule.consecutiveFailures > 0 && (
                <Badge variant="destructive" className="text-xs">
                  {schedule.consecutiveFailures} failures
                </Badge>
              )}
            </div>

            <p className="font-medium mt-2">
              {schedule.description || cronToHuman(schedule.cronExpression)}
            </p>

            <div className="flex flex-wrap gap-4 mt-2 text-sm text-gray-500 dark:text-gray-400">
              {/* Only show "Next" date for active schedules */}
              {schedule.isActive && schedule.nextRun && (
                <span className="flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  Next: {formatDistanceToNow(new Date(schedule.nextRun), { addSuffix: true })}
                </span>
              )}
              {schedule.lastRun && (
                <span>
                  Last: {formatDistanceToNow(new Date(schedule.lastRun), { addSuffix: true })}
                </span>
              )}
              <span>{schedule.runCount} total runs</span>
            </div>

            {schedule.lastErrorMessage && (
              <div className="mt-2 p-2 bg-red-50 dark:bg-red-900/20 rounded text-sm text-red-600 dark:text-red-400">
                <strong>Last error:</strong> {schedule.lastErrorMessage}
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="default"
              size="sm"
              onClick={handleTriggerClick}
              disabled={isTriggering}
              title="Generate an episode immediately"
            >
              {isTriggering ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <Zap className="w-4 h-4 mr-1" />
                  Generate Now
                </>
              )}
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={handleToggle}
              disabled={isLoading}
            >
              {isLoading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : schedule.isActive ? (
                <>
                  <Pause className="w-4 h-4 mr-1" />
                  Pause
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 mr-1" />
                  Resume
                </>
              )}
            </Button>
            <Link href={`/podcasts/${schedule.podcastId}/settings?tab=schedules&from=/dashboard/schedules`}>
              <Button variant="ghost" size="icon">
                <Settings className="w-4 h-4" />
              </Button>
            </Link>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
