/**
 * PodcastConfigurationDisplay Component
 *
 * Displays episode configuration with Spotify-inspired design.
 * Includes duration, frequency, schedule, and segment mix.
 * Fetches and displays actual schedules from the API.
 */

'use client';

import { Podcast } from '@/lib/types/wizard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Clock, Calendar, Radio, Settings, Layers, CalendarClock, Loader2, CheckCircle2, PauseCircle } from 'lucide-react';
import { DAY_OF_WEEK_OPTIONS } from '@/lib/types/wizard';
import { useSchedules } from '@/lib/hooks/useSchedules';
import { formatDistanceToNow } from 'date-fns';

interface PodcastConfigurationDisplayProps {
  podcast: Podcast;
}

/**
 * Parse cron expression to human-readable format
 */
function parseCronExpression(cron: string): string {
  const parts = cron.split(' ');
  if (parts.length < 5) return cron;

  const [minute, hour, dayOfMonth, month, dayOfWeek] = parts;

  // Common patterns
  if (dayOfMonth === '*' && month === '*') {
    if (dayOfWeek === '*') {
      // Daily
      return `Daily at ${formatTime(hour, minute)}`;
    } else {
      // Weekly
      const dayName = getDayNameFromCron(dayOfWeek);
      return `${dayName} at ${formatTime(hour, minute)}`;
    }
  }

  // Monthly
  if (dayOfMonth !== '*' && month === '*' && dayOfWeek === '*') {
    return `Monthly on day ${dayOfMonth} at ${formatTime(hour, minute)}`;
  }

  return cron;
}

function formatTime(hour: string, minute: string): string {
  const h = parseInt(hour, 10);
  const m = parseInt(minute, 10);
  const ampm = h >= 12 ? 'PM' : 'AM';
  const h12 = h % 12 || 12;
  return `${h12}:${m.toString().padStart(2, '0')} ${ampm}`;
}

function getDayNameFromCron(dayOfWeek: string): string {
  const days: Record<string, string> = {
    '0': 'Sundays',
    '1': 'Mondays',
    '2': 'Tuesdays',
    '3': 'Wednesdays',
    '4': 'Thursdays',
    '5': 'Fridays',
    '6': 'Saturdays',
  };
  return days[dayOfWeek] || `Day ${dayOfWeek}`;
}

export function PodcastConfigurationDisplay({
  podcast,
}: PodcastConfigurationDisplayProps) {
  // Fetch actual schedules from API
  const { data: schedules, isLoading: schedulesLoading } = useSchedules(podcast.podcastId);

  const activeSchedules = schedules?.filter(s => s.isActive) || [];
  const pausedSchedules = schedules?.filter(s => !s.isActive) || [];

  const getDayName = (dayOfWeek: number) => {
    const day = DAY_OF_WEEK_OPTIONS.find(d => d.value === dayOfWeek);
    return day?.label || 'Unknown';
  };

  const getFrequencyDisplay = () => {
    switch (podcast.episodeFrequency) {
      case 'daily':
        return 'Daily';
      case 'weekly':
        return 'Weekly';
      case 'manual':
        return 'Manual';
      default:
        return podcast.episodeFrequency;
    }
  };

  const getScheduleDisplay = () => {
    if (!podcast.publicationSchedule) {
      return 'On demand';
    }

    const { dayOfWeek, timeOfDay } = podcast.publicationSchedule;

    if (podcast.episodeFrequency === 'daily') {
      return `Every day at ${timeOfDay}`;
    }

    if (podcast.episodeFrequency === 'weekly' && dayOfWeek !== undefined) {
      return `${getDayName(dayOfWeek)}s at ${timeOfDay}`;
    }

    return timeOfDay;
  };

  // Handle both legacy format (includeIntro) and database format (segments.intro.included)
  const getSegmentEnabled = (segmentKey: string): boolean => {
    const segmentMix = podcast.segmentMix as Record<string, unknown> | null;
    if (!segmentMix) return false;

    // Legacy format: includeIntro, includeNews, etc.
    const legacyKey = `include${segmentKey.charAt(0).toUpperCase()}${segmentKey.slice(1)}`;
    if (legacyKey in segmentMix) {
      return !!segmentMix[legacyKey];
    }

    // Database format: segments.intro.included, segments.news.included, etc.
    const segments = segmentMix.segments as Record<string, { included?: boolean }> | undefined;
    if (segments && segments[segmentKey]) {
      return !!segments[segmentKey].included;
    }

    return false;
  };

  const segmentTypes = [
    { key: 'intro', label: 'Intro', enabled: getSegmentEnabled('intro') },
    { key: 'news', label: 'News', enabled: getSegmentEnabled('news') },
    { key: 'topics', label: 'Topics', enabled: getSegmentEnabled('topics') },
    { key: 'outro', label: 'Outro', enabled: getSegmentEnabled('outro') },
  ];

  const enabledSegments = segmentTypes.filter(s => s.enabled);

  return (
    <Card data-testid="configuration-display" className="sonic-card border-border">
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10">
            <Settings className="w-5 h-5 text-primary" />
          </div>
          <span className="text-display-sm">Configuration</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Configuration Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Target Duration */}
          <div className="p-4 rounded-xl bg-secondary/30 border border-border">
            <div className="flex items-center gap-3 mb-2">
              <Clock className="w-4 h-4 text-primary" />
              <span className="text-body-sm text-muted-foreground">Target Duration</span>
            </div>
            <p className="text-display-sm text-foreground">
              {podcast.targetDurationMinutes} <span className="text-body-sm text-muted-foreground">minutes</span>
            </p>
          </div>

          {/* Frequency */}
          <div className="p-4 rounded-xl bg-secondary/30 border border-border">
            <div className="flex items-center gap-3 mb-2">
              <Calendar className="w-4 h-4 text-primary" />
              <span className="text-body-sm text-muted-foreground">Frequency</span>
            </div>
            <p className="text-display-sm text-foreground">{getFrequencyDisplay()}</p>
          </div>
        </div>

        {/* Schedule Info - Show actual schedules from API */}
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <CalendarClock className="w-4 h-4 text-primary" />
            <span className="text-body-sm font-medium text-foreground">Schedules</span>
            {schedules && schedules.length > 0 && (
              <Badge variant="secondary" className="ml-auto">
                {activeSchedules.length} active
              </Badge>
            )}
          </div>

          {schedulesLoading ? (
            <div className="p-4 rounded-xl bg-secondary/30 border border-border flex items-center justify-center">
              <Loader2 className="w-5 h-5 animate-spin text-primary" />
            </div>
          ) : schedules && schedules.length > 0 ? (
            <div className="space-y-2">
              {/* Active Schedules */}
              {activeSchedules.map(schedule => (
                <div
                  key={schedule.scheduleId}
                  className="p-4 rounded-xl bg-primary/5 border border-primary/20"
                >
                  <div className="flex items-start gap-3">
                    <div className="p-2 rounded-lg bg-primary/10 flex-shrink-0">
                      <CheckCircle2 className="w-4 h-4 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-body-md text-foreground font-medium">
                        {parseCronExpression(schedule.cronExpression)}
                      </p>
                      {schedule.description && (
                        <p className="text-body-sm text-muted-foreground mt-0.5">
                          {schedule.description}
                        </p>
                      )}
                      {schedule.nextRun && (
                        <p className="text-body-sm text-muted-foreground mt-1">
                          Next: {formatDistanceToNow(new Date(schedule.nextRun), { addSuffix: true })}
                        </p>
                      )}
                    </div>
                    <Badge variant="default" className="bg-primary/20 text-primary border-0 flex-shrink-0">
                      Active
                    </Badge>
                  </div>
                </div>
              ))}

              {/* Paused Schedules */}
              {pausedSchedules.map(schedule => (
                <div
                  key={schedule.scheduleId}
                  className="p-4 rounded-xl bg-secondary/30 border border-border"
                >
                  <div className="flex items-start gap-3">
                    <div className="p-2 rounded-lg bg-secondary flex-shrink-0">
                      <PauseCircle className="w-4 h-4 text-muted-foreground" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-body-md text-foreground font-medium">
                        {parseCronExpression(schedule.cronExpression)}
                      </p>
                      {schedule.description && (
                        <p className="text-body-sm text-muted-foreground mt-0.5">
                          {schedule.description}
                        </p>
                      )}
                      {schedule.pauseReason && (
                        <p className="text-body-sm text-amber-500 mt-1">
                          Paused: {schedule.pauseReason}
                        </p>
                      )}
                    </div>
                    <Badge variant="secondary" className="flex-shrink-0">
                      Paused
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            /* Fallback to legacy publication schedule display */
            <div className="p-4 rounded-xl bg-secondary/30 border border-border">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-secondary">
                  <Radio className="w-4 h-4 text-muted-foreground" />
                </div>
                <div>
                  <p className="text-body-sm text-muted-foreground">Publication Schedule</p>
                  <p className="text-body-md text-foreground font-medium">{getScheduleDisplay()}</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Segment Mix */}
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Layers className="w-4 h-4 text-primary" />
            <span className="text-body-sm font-medium text-foreground">Segment Mix</span>
          </div>
          <div className="flex flex-wrap gap-2">
            {enabledSegments.length > 0 ? (
              enabledSegments.map(segment => (
                <Badge
                  key={segment.key}
                  variant="secondary"
                  className="px-3 py-1.5 bg-secondary text-secondary-foreground"
                >
                  {segment.label}
                </Badge>
              ))
            ) : (
              <p className="text-body-sm text-muted-foreground">
                No segments configured
              </p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
