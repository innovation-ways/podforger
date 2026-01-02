/**
 * Step 2: Episode Configuration - Segment Durations, Frequency, Schedule
 *
 * Each segment (Intro, News, Topics, Outro) can be enabled/disabled
 * and has an individual duration slider. Target Episode Duration is
 * auto-calculated from the sum of enabled segment durations.
 */

'use client';

import { useMemo, useCallback } from 'react';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
// Select component replaced with native HTML select for E2E test compatibility
import { Input } from '@/components/ui/input';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Mic2, Newspaper, MessageSquare, Radio, Clock } from 'lucide-react';
import { FREQUENCY_OPTIONS, DAY_OF_WEEK_OPTIONS } from '@/lib/types/wizard';
import { toast } from 'sonner';

// Segment configuration with descriptions
interface SegmentConfig {
  key: 'intro' | 'news' | 'topics' | 'outro';
  title: string;
  icon: typeof Mic2;
  description: string;
  minDuration: number;
  maxDuration: number;
  step: number;
  defaultDuration: number;
  legacyKey: 'includeIntro' | 'includeNews' | 'includeTopics' | 'includeOutro';
  /** Content segments (News/Topics) - at least one must be enabled */
  isContentSegment?: boolean;
}

const SEGMENT_CONFIGS: SegmentConfig[] = [
  {
    key: 'intro',
    title: 'Intro',
    icon: Mic2,
    description: 'Welcome listeners and set the stage for today\'s episode. Introduces the hosts and previews the topics to be covered.',
    minDuration: 1,
    maxDuration: 5,
    step: 1,
    defaultDuration: 2,
    legacyKey: 'includeIntro',
  },
  {
    key: 'news',
    title: 'News',
    icon: Newspaper,
    description: 'Cover the latest headlines and breaking news from your selected content areas. Quick summaries of important stories.',
    minDuration: 3,
    maxDuration: 15,
    step: 1,
    defaultDuration: 8,
    legacyKey: 'includeNews',
    isContentSegment: true,
  },
  {
    key: 'topics',
    title: 'Topics',
    icon: MessageSquare,
    description: 'Deep dive into the main topics of the episode. In-depth analysis and discussion of selected articles and themes.',
    minDuration: 5,
    maxDuration: 30,
    step: 1,
    defaultDuration: 12,
    legacyKey: 'includeTopics',
    isContentSegment: true,
  },
  {
    key: 'outro',
    title: 'Outro',
    icon: Radio,
    description: 'Wrap up the episode with a summary, thank listeners, and preview upcoming episodes. Call-to-action for subscriptions.',
    minDuration: 1,
    maxDuration: 3,
    step: 1,
    defaultDuration: 1,
    legacyKey: 'includeOutro',
  },
];

interface SegmentMixData {
  includeIntro: boolean;
  includeNews: boolean;
  includeTopics: boolean;
  includeOutro: boolean;
  segments?: {
    introSegment?: { enabled: boolean; targetDuration: number };
    newsSegment?: { enabled: boolean; targetDuration: number };
    topicSegments?: Array<{ enabled: boolean; targetDuration: number }>;
    outroSegment?: { enabled: boolean; targetDuration: number };
  };
}

interface EpisodeConfigStepProps {
  data: {
    targetDurationMinutes: number;
    segmentMix: SegmentMixData;
    episodeFrequency: 'daily' | 'weekly' | 'weekly-custom' | 'monthly' | 'manual';
    publicationSchedule?: {
      dayOfWeek?: number;
      daysOfWeek?: number[];
      dayOfMonth?: number;
      timeOfDay: string;
    };
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
}

export function EpisodeConfigStep({ data, onChange, errors }: EpisodeConfigStepProps) {
  // Helper to get segment enabled state
  const getSegmentEnabled = (config: SegmentConfig): boolean => {
    const segments = data.segmentMix.segments;
    if (segments) {
      switch (config.key) {
        case 'intro':
          return segments.introSegment?.enabled ?? data.segmentMix.includeIntro;
        case 'news':
          return segments.newsSegment?.enabled ?? data.segmentMix.includeNews;
        case 'topics':
          return segments.topicSegments?.[0]?.enabled ?? data.segmentMix.includeTopics;
        case 'outro':
          return segments.outroSegment?.enabled ?? data.segmentMix.includeOutro;
      }
    }
    return data.segmentMix[config.legacyKey];
  };

  // Helper to get segment duration
  const getSegmentDuration = (config: SegmentConfig): number => {
    const segments = data.segmentMix.segments;
    if (segments) {
      switch (config.key) {
        case 'intro':
          return segments.introSegment?.targetDuration ?? config.defaultDuration;
        case 'news':
          return segments.newsSegment?.targetDuration ?? config.defaultDuration;
        case 'topics':
          return segments.topicSegments?.[0]?.targetDuration ?? config.defaultDuration;
        case 'outro':
          return segments.outroSegment?.targetDuration ?? config.defaultDuration;
      }
    }
    return config.defaultDuration;
  };

  // Calculate total duration from enabled segments
  const totalDuration = useMemo(() => {
    return SEGMENT_CONFIGS.reduce((total, config) => {
      if (getSegmentEnabled(config)) {
        return total + getSegmentDuration(config);
      }
      return total;
    }, 0);
  }, [data.segmentMix]);

  // Check how many content segments are currently enabled
  const getEnabledContentSegmentCount = useCallback(() => {
    return SEGMENT_CONFIGS.filter(
      (cfg) => cfg.isContentSegment && getSegmentEnabled(cfg)
    ).length;
  }, [data.segmentMix]);

  // Handle segment toggle
  const handleSegmentToggle = (config: SegmentConfig, enabled: boolean) => {
    // Allow toggling - validation errors will show if needed
    const currentSegments = data.segmentMix.segments || {
      introSegment: { enabled: data.segmentMix.includeIntro, targetDuration: SEGMENT_CONFIGS[0].defaultDuration },
      newsSegment: { enabled: data.segmentMix.includeNews, targetDuration: SEGMENT_CONFIGS[1].defaultDuration },
      topicSegments: [{ enabled: data.segmentMix.includeTopics, targetDuration: SEGMENT_CONFIGS[2].defaultDuration }],
      outroSegment: { enabled: data.segmentMix.includeOutro, targetDuration: SEGMENT_CONFIGS[3].defaultDuration },
    };

    const newSegments = { ...currentSegments };

    switch (config.key) {
      case 'intro':
        newSegments.introSegment = { ...newSegments.introSegment!, enabled };
        break;
      case 'news':
        newSegments.newsSegment = { ...newSegments.newsSegment!, enabled };
        break;
      case 'topics':
        newSegments.topicSegments = [{ ...newSegments.topicSegments![0], enabled }];
        break;
      case 'outro':
        newSegments.outroSegment = { ...newSegments.outroSegment!, enabled };
        break;
    }

    onChange('segmentMix', {
      ...data.segmentMix,
      [config.legacyKey]: enabled,
      segments: newSegments,
    });
  };

  // Handle segment duration change
  const handleSegmentDurationChange = (config: SegmentConfig, duration: number) => {
    const currentSegments = data.segmentMix.segments || {
      introSegment: { enabled: data.segmentMix.includeIntro, targetDuration: SEGMENT_CONFIGS[0].defaultDuration },
      newsSegment: { enabled: data.segmentMix.includeNews, targetDuration: SEGMENT_CONFIGS[1].defaultDuration },
      topicSegments: [{ enabled: data.segmentMix.includeTopics, targetDuration: SEGMENT_CONFIGS[2].defaultDuration }],
      outroSegment: { enabled: data.segmentMix.includeOutro, targetDuration: SEGMENT_CONFIGS[3].defaultDuration },
    };

    const newSegments = { ...currentSegments };

    switch (config.key) {
      case 'intro':
        newSegments.introSegment = { ...newSegments.introSegment!, targetDuration: duration };
        break;
      case 'news':
        newSegments.newsSegment = { ...newSegments.newsSegment!, targetDuration: duration };
        break;
      case 'topics':
        newSegments.topicSegments = [{ ...newSegments.topicSegments![0], targetDuration: duration }];
        break;
      case 'outro':
        newSegments.outroSegment = { ...newSegments.outroSegment!, targetDuration: duration };
        break;
    }

    onChange('segmentMix', {
      ...data.segmentMix,
      segments: newSegments,
    });
  };

  const handleFrequencyChange = (frequency: string) => {
    onChange('episodeFrequency', frequency);

    // Initialize schedule based on frequency
    if (frequency === 'manual') {
      onChange('publicationSchedule', undefined);
    } else if (frequency === 'daily') {
      onChange('publicationSchedule', {
        timeOfDay: data.publicationSchedule?.timeOfDay || '09:00',
      });
    } else if (frequency === 'weekly') {
      onChange('publicationSchedule', {
        dayOfWeek: data.publicationSchedule?.dayOfWeek ?? 1,
        timeOfDay: data.publicationSchedule?.timeOfDay || '09:00',
      });
    } else if (frequency === 'weekly-custom') {
      onChange('publicationSchedule', {
        daysOfWeek: data.publicationSchedule?.daysOfWeek || [1, 4],
        timeOfDay: data.publicationSchedule?.timeOfDay || '09:00',
      });
    } else if (frequency === 'monthly') {
      onChange('publicationSchedule', {
        dayOfMonth: data.publicationSchedule?.dayOfMonth ?? 1,
        timeOfDay: data.publicationSchedule?.timeOfDay || '09:00',
      });
    }
  };

  const handleScheduleChange = (field: string, value: any) => {
    onChange('publicationSchedule', {
      ...data.publicationSchedule,
      [field]: value,
    });
  };

  const anySegmentSelected = SEGMENT_CONFIGS.some(config => getSegmentEnabled(config));

  return (
    <div className="space-y-8" >
      {/* Target Episode Duration - User Input */}
      <div className="space-y-3">
        <div>
          <Label htmlFor="target-duration" className="text-lg font-semibold">
            Target Duration <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-muted-foreground">
            Set your desired episode length (10-60 minutes)
          </p>
        </div>
        <Input
          id="target-duration"
          name="target-duration"
          type="number"
          min={10}
          max={60}
          value={data.targetDurationMinutes}
          onChange={(e) => onChange('targetDurationMinutes', parseInt(e.target.value) || 10)}
          className="w-32"
          data-testid="target-duration-input"
          aria-label="Target Duration"
        />
        {errors.targetDurationMinutes && (
          <p className="text-sm text-red-500" data-testid="target-duration-error">
            {errors.targetDurationMinutes}
          </p>
        )}
      </div>

      {/* Segment Configuration */}
      <div>
        <div className="mb-4">
          <Label className="text-lg font-semibold">
            Episode Segments <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-muted-foreground mt-1">
            Configure each segment's duration. Toggle segments on/off and adjust their length.
          </p>
        </div>

        <div className="space-y-4">
          {SEGMENT_CONFIGS.map((config) => {
            const Icon = config.icon;
            const enabled = getSegmentEnabled(config);
            const duration = getSegmentDuration(config);

            return (
              <Card
                key={config.key}
                className={`transition-all duration-200 ${
                  enabled
                    ? 'border-primary/50 bg-card shadow-sm'
                    : 'border-primary/40 bg-card/80'
                }`}
                data-testid={`segment-card-${config.key}`}
              >
                <CardContent className="pt-4 pb-4">
                  <div className="flex items-start gap-4">
                    {/* Icon */}
                    <div className={`p-2.5 rounded-lg shrink-0 ${
                      enabled ? 'bg-primary/10' : 'bg-muted'
                    }`}>
                      <Icon className={`h-5 w-5 ${enabled ? 'text-primary' : 'text-muted-foreground'}`} />
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold">{config.title}</span>
                          {config.isContentSegment && (
                            <Badge variant="outline" className="text-xs text-muted-foreground">Content</Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-3">
                          {enabled && (
                            <Badge variant="secondary" className="font-medium">
                              {duration} min
                            </Badge>
                          )}
                          <label className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={enabled}
                              onChange={(e) => handleSegmentToggle(config, e.target.checked)}
                              data-testid={`segment-toggle-${config.key}`}
                              className="w-4 h-4 rounded border-gray-300 text-primary focus:ring-primary"
                            />
                            <span className="text-sm">Include {config.title}</span>
                          </label>
                        </div>
                      </div>

                      <p className="text-sm text-muted-foreground mb-3">
                        {config.description}
                      </p>

                      {/* Duration Slider - only show when enabled */}
                      {enabled && (
                        <div className="mt-3 pt-3 border-t border-border/50">
                          <div className="flex items-center gap-4">
                            <span className="text-xs text-muted-foreground w-12">{config.minDuration}m</span>
                            <Slider
                              value={[duration]}
                              onValueChange={([value]) => handleSegmentDurationChange(config, value)}
                              min={config.minDuration}
                              max={config.maxDuration}
                              step={config.step}
                              className="flex-1"
                              data-testid={`segment-duration-${config.key}`}
                            />
                            <span className="text-xs text-muted-foreground w-12 text-right">{config.maxDuration}m</span>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {!anySegmentSelected && errors['segmentMix'] && (
          <p className="text-sm text-red-500 mt-2" data-testid="segment-mix-error">
            {errors['segmentMix']}
          </p>
        )}
      </div>

      {/* Episode Frequency */}
      <div>
        <Label className="text-lg font-semibold mb-3 block">
          Episode Frequency <span className="text-red-500">*</span>
        </Label>
        <RadioGroup
          value={data.episodeFrequency}
          onValueChange={handleFrequencyChange}
          className="space-y-3"
          data-testid="episode-frequency"
        >
          {FREQUENCY_OPTIONS.map((option) => (
            <div key={option.value} className="flex items-start space-x-3">
              <RadioGroupItem
                value={option.value}
                id={`frequency-${option.value}`}
                data-testid={`frequency-${option.value}`}
              />
              <div className="flex-1">
                <Label
                  htmlFor={`frequency-${option.value}`}
                  className="cursor-pointer font-medium"
                >
                  {option.label}
                </Label>
                <p className="text-sm text-muted-foreground">{option.description}</p>
              </div>
            </div>
          ))}
        </RadioGroup>
        {errors.episodeFrequency && (
          <p className="text-sm text-red-500 mt-2" data-testid="frequency-error">
            {errors.episodeFrequency}
          </p>
        )}
      </div>

      {/* Publication Schedule (conditional) */}
      {data.episodeFrequency !== 'manual' && (
        <div className="space-y-4">
          <Label className="text-lg font-semibold block">
            Publication Schedule <span className="text-red-500">*</span>
          </Label>

          {/* Day of Week (weekly only) */}
          {data.episodeFrequency === 'weekly' && (
            <div>
              <Label htmlFor="day-of-week" className="text-sm">
                Day of Week
              </Label>
              <select
                id="day-of-week"
                data-testid="day-of-week-select"
                aria-label="Day of Week"
                value={data.publicationSchedule?.dayOfWeek?.toString() || ''}
                onChange={(e) => handleScheduleChange('dayOfWeek', e.target.value ? parseInt(e.target.value) : undefined)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                <option value="">Select day</option>
                {DAY_OF_WEEK_OPTIONS.map((day) => (
                  <option key={day.value} value={day.value.toString()}>
                    {day.label}
                  </option>
                ))}
              </select>
              {errors['publicationSchedule.dayOfWeek'] && (
                <p className="text-sm text-red-500 mt-1" data-testid="day-of-week-error">
                  {errors['publicationSchedule.dayOfWeek']}
                </p>
              )}
            </div>
          )}

          {/* Time of Day */}
          <div>
            <Label htmlFor="time-of-day" className="text-sm">
              Time of Day (24-hour format)
            </Label>
            <Input
              id="time-of-day"
              type="time"
              value={data.publicationSchedule?.timeOfDay || '09:00'}
              onChange={(e) => handleScheduleChange('timeOfDay', e.target.value)}
              data-testid="time-of-day-input"
            />
            {errors['publicationSchedule.timeOfDay'] && (
              <p className="text-sm text-red-500 mt-1" data-testid="time-of-day-error">
                {errors['publicationSchedule.timeOfDay']}
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
