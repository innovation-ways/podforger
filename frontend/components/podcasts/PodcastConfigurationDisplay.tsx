/**
 * PodcastConfigurationDisplay Component
 * Displays episode configuration including duration, frequency, schedule, and segment mix
 */

'use client';

import { Podcast } from '@/lib/types/wizard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Clock, Calendar, Radio } from 'lucide-react';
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
      return 'No schedule (Manual generation)';
    }

    const { dayOfWeek, timeOfDay } = podcast.publicationSchedule;

    if (podcast.episodeFrequency === 'daily') {
      return `Every day at ${timeOfDay}`;
    }

    if (podcast.episodeFrequency === 'weekly' && dayOfWeek !== undefined) {
      return `Every ${getDayName(dayOfWeek)} at ${timeOfDay}`;
    }

    return timeOfDay;
  };

  const segmentTypes = [
    { key: 'includeIntro', label: 'Intro', enabled: podcast.segmentMix?.includeIntro ?? false },
    { key: 'includeNews', label: 'News', enabled: podcast.segmentMix?.includeNews ?? false },
    { key: 'includeTopics', label: 'Topics', enabled: podcast.segmentMix?.includeTopics ?? false },
    { key: 'includeOutro', label: 'Outro', enabled: podcast.segmentMix?.includeOutro ?? false },
  ];

  return (
    <Card data-testid="configuration-display">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Radio className="w-5 h-5" />
          Episode Configuration
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Target Duration */}
        <div className="flex items-start gap-3">
          <Clock className="w-5 h-5 text-gray-500 dark:text-gray-400 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-gray-900 dark:text-white">
              Target Duration
            </p>
            <p className="text-sm text-gray-600 dark:text-gray-300">
              {podcast.targetDurationMinutes} minutes
            </p>
          </div>
        </div>

        {/* Frequency */}
        <div className="flex items-start gap-3">
          <Calendar className="w-5 h-5 text-gray-500 dark:text-gray-400 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-gray-900 dark:text-white">
              Publication Frequency
            </p>
            <p className="text-sm text-gray-600 dark:text-gray-300">
              {getFrequencyDisplay()}
            </p>
          </div>
        </div>

        {/* Schedule */}
        {podcast.publicationSchedule && (
          <div className="flex items-start gap-3">
            <Clock className="w-5 h-5 text-gray-500 dark:text-gray-400 mt-0.5" />
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white">
                Publication Schedule
              </p>
              <p className="text-sm text-gray-600 dark:text-gray-300">
                {getScheduleDisplay()}
              </p>
            </div>
          </div>
        )}

        {/* Segment Mix */}
        <div>
          <p className="text-sm font-medium text-gray-900 dark:text-white mb-2">
            Segment Mix
          </p>
          <div className="flex flex-wrap gap-2">
            {segmentTypes
              .filter(segment => segment.enabled)
              .map(segment => (
                <Badge
                  key={segment.key}
                  variant="secondary"
                  className="bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200"
                >
                  {segment.label}
                </Badge>
              ))}
            {segmentTypes.every(s => !s.enabled) && (
              <p className="text-sm text-gray-500 dark:text-gray-400">
                No segments configured
              </p>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
