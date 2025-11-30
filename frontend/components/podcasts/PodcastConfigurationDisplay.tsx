/**
 * PodcastConfigurationDisplay Component
 *
 * Displays episode configuration with Spotify-inspired design.
 * Includes duration, frequency, schedule, and segment mix.
 */

'use client';

import { Podcast } from '@/lib/types/wizard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Clock, Calendar, Radio, Settings, Layers } from 'lucide-react';
import { DAY_OF_WEEK_OPTIONS } from '@/lib/types/wizard';

interface PodcastConfigurationDisplayProps {
  podcast: Podcast;
}

export function PodcastConfigurationDisplay({
  podcast,
}: PodcastConfigurationDisplayProps) {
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

        {/* Schedule Info */}
        <div className="p-4 rounded-xl bg-primary/5 border border-primary/20">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-primary/10">
              <Radio className="w-4 h-4 text-primary" />
            </div>
            <div>
              <p className="text-body-sm text-muted-foreground">Publication Schedule</p>
              <p className="text-body-md text-foreground font-medium">{getScheduleDisplay()}</p>
            </div>
          </div>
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
