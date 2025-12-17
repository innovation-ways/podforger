/**
 * Step 4: Episode Configuration Component
 *
 * Redesigned with per-segment duration control:
 * - Each segment has its own duration slider
 * - Target duration is auto-calculated (read-only)
 * - Rich descriptions explain each segment type
 * - Spotify-inspired Sonic Noir aesthetic
 */

'use client';

import React, { useMemo } from 'react';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import { Slider } from '@/components/ui/slider';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import {
  Clock,
  Calendar,
  Mic2,
  Newspaper,
  MessageSquare,
  Radio,
  Timer
} from 'lucide-react';
import type { WizardFormData, EpisodeFrequency, SegmentConfig } from '@/lib/types/wizard';
import { COMMON_TIMEZONES, getDefaultSegmentMix } from '@/lib/types/wizard';
import { getDayName } from '@/lib/utils/date-utils';

export interface Step4EpisodeConfigProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  errors?: Record<string, string[]>;
}

/**
 * Segment type descriptions for user guidance
 */
interface SegmentInfoConfig {
  title: string;
  icon: typeof Mic2;
  description: string;
  minDuration: number;
  maxDuration: number;
  step: number;
  defaultDuration: number;
  color: string;
  accentColor: string;
  borderColor: string;
  required?: boolean;
}

const SEGMENT_INFO: Record<'intro' | 'news' | 'topics' | 'outro', SegmentInfoConfig> = {
  intro: {
    title: 'Intro',
    icon: Mic2,
    description: 'Welcome listeners and set the stage for today\'s episode. Your hosts introduce themselves, establish the tone, and give a preview of the exciting content ahead.',
    minDuration: 0.5,
    maxDuration: 5,
    step: 0.5,
    defaultDuration: 2,
    color: 'from-emerald-500/20 to-emerald-600/10',
    accentColor: 'text-emerald-400',
    borderColor: 'border-emerald-500/30',
  },
  news: {
    title: 'News Updates',
    icon: Newspaper,
    description: 'Present and discuss the latest headlines and breaking stories from your selected content areas. Your casters deliver timely information with engaging commentary and analysis.',
    minDuration: 3,
    maxDuration: 20,
    step: 1,
    defaultDuration: 10,
    color: 'from-blue-500/20 to-blue-600/10',
    accentColor: 'text-blue-400',
    borderColor: 'border-blue-500/30',
  },
  topics: {
    title: 'Main Topics',
    icon: MessageSquare,
    description: 'Deep dive into featured subjects with expert analysis and engaging discussion. This is the heart of your episode where ideas are explored in depth and insights are shared.',
    minDuration: 3,
    maxDuration: 30,
    step: 1,
    defaultDuration: 15,
    color: 'from-purple-500/20 to-purple-600/10',
    accentColor: 'text-purple-400',
    borderColor: 'border-purple-500/30',
    required: true,
  },
  outro: {
    title: 'Outro',
    icon: Radio,
    description: 'Wrap up the episode with key takeaways, calls to action, and a warm goodbye. Leave your listeners looking forward to the next episode.',
    minDuration: 0.5,
    maxDuration: 3,
    step: 0.5,
    defaultDuration: 1,
    color: 'from-amber-500/20 to-amber-600/10',
    accentColor: 'text-amber-400',
    borderColor: 'border-amber-500/30',
  },
};

interface SegmentCardProps {
  segmentKey: 'intro' | 'news' | 'topics' | 'outro';
  enabled: boolean;
  duration: number;
  onToggle: (enabled: boolean) => void;
  onDurationChange: (duration: number) => void;
}

function SegmentCard({
  segmentKey,
  enabled,
  duration,
  onToggle,
  onDurationChange
}: SegmentCardProps) {
  const info = SEGMENT_INFO[segmentKey];
  const Icon = info.icon;

  return (
    <div
      className={`
        relative overflow-hidden rounded-xl border transition-all duration-300
        ${enabled
          ? `bg-gradient-to-br ${info.color} ${info.borderColor} shadow-lg`
          : 'bg-card/30 border-border/50 opacity-60'
        }
      `}
    >
      {/* Header */}
      <div className="p-5 pb-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className={`
              p-2.5 rounded-lg transition-colors duration-300
              ${enabled
                ? `bg-background/20 ${info.accentColor}`
                : 'bg-muted/50 text-muted-foreground'
              }
            `}>
              <Icon className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className={`font-semibold text-base ${enabled ? 'text-foreground' : 'text-muted-foreground'}`}>
                  {info.title}
                </h3>
                {info.required && (
                  <Badge variant="outline" className="text-xs px-1.5 py-0 border-primary/50 text-primary">
                    Required
                  </Badge>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {enabled && (
              <Badge
                variant="secondary"
                className={`
                  font-mono text-sm px-3 py-1
                  bg-background/30 border ${info.borderColor}
                  ${info.accentColor}
                `}
              >
                {duration} min
              </Badge>
            )}
            <Switch
              checked={enabled}
              onCheckedChange={onToggle}
              disabled={info.required && enabled}
              className="data-[state=checked]:bg-primary"
            />
          </div>
        </div>

        {/* Description */}
        <p className={`
          mt-3 text-sm leading-relaxed transition-colors duration-300
          ${enabled ? 'text-muted-foreground' : 'text-muted-foreground/60'}
        `}>
          {info.description}
        </p>
      </div>

      {/* Duration Slider - Always visible when enabled */}
      {enabled && (
        <div className="px-5 pb-5 pt-2">
          <div className="flex items-center gap-4">
            <span className="text-xs text-muted-foreground w-12">{info.minDuration}m</span>
            <div className="flex-1 relative">
              <Slider
                value={[duration]}
                onValueChange={(values) => onDurationChange(values[0])}
                min={info.minDuration}
                max={info.maxDuration}
                step={info.step}
                className="cursor-pointer"
              />
              {/* Progress indicator */}
              <div
                className="absolute -bottom-1 left-0 h-0.5 bg-gradient-to-r from-primary/50 to-primary rounded-full transition-all duration-300"
                style={{
                  width: `${((duration - info.minDuration) / (info.maxDuration - info.minDuration)) * 100}%`
                }}
              />
            </div>
            <span className="text-xs text-muted-foreground w-12 text-right">{info.maxDuration}m</span>
          </div>
        </div>
      )}
    </div>
  );
}

export function Step4EpisodeConfig({
  formData,
  onChange,
  errors = {},
}: Step4EpisodeConfigProps) {
  // Check if segmentMix is in new format or legacy format
  const rawSegmentMix = formData.segmentMix || getDefaultSegmentMix();
  const segmentMix = 'segments' in rawSegmentMix ? rawSegmentMix : getDefaultSegmentMix();

  // Calculate total duration from enabled segments
  const totalDuration = useMemo(() => {
    let total = 0;
    const segments = segmentMix.segments;
    if (segments.introSegment?.enabled) total += segments.introSegment.targetDuration;
    if (segments.newsSegment?.enabled) total += segments.newsSegment.targetDuration;
    segments.topicSegments?.forEach(seg => {
      if (seg.enabled) total += seg.targetDuration;
    });
    if (segments.outroSegment?.enabled) total += segments.outroSegment.targetDuration;
    return total;
  }, [segmentMix.segments]);

  // Update segment config helper
  const updateSegment = (
    segmentKey: 'introSegment' | 'newsSegment' | 'outroSegment',
    updates: Partial<SegmentConfig>
  ) => {
    const currentSegment = segmentMix.segments[segmentKey];
    const defaultDuration = segmentKey === 'introSegment' ? 2
      : segmentKey === 'newsSegment' ? 10
      : 1;

    onChange({
      segmentMix: {
        ...segmentMix,
        totalTargetDuration: totalDuration,
        segments: {
          ...segmentMix.segments,
          [segmentKey]: {
            ...(currentSegment || { enabled: false, targetDuration: defaultDuration }),
            ...updates,
          },
        },
      },
      targetDurationMinutes: totalDuration,
    });
  };

  // Update topic segment
  const updateTopicSegment = (updates: Partial<SegmentConfig>) => {
    const currentTopics = segmentMix.segments.topicSegments || [];
    const currentTopic = currentTopics[0] || { enabled: true, targetDuration: 15 };

    onChange({
      segmentMix: {
        ...segmentMix,
        totalTargetDuration: totalDuration,
        segments: {
          ...segmentMix.segments,
          topicSegments: [
            {
              ...currentTopic,
              ...updates,
            },
          ],
        },
      },
      targetDurationMinutes: totalDuration,
    });
  };

  // Sync totalTargetDuration whenever segments change
  React.useEffect(() => {
    if (segmentMix.totalTargetDuration !== totalDuration) {
      onChange({
        segmentMix: {
          ...segmentMix,
          totalTargetDuration: totalDuration,
        },
        targetDurationMinutes: totalDuration,
      });
    }
  }, [totalDuration, segmentMix, onChange]);

  return (
    <div className="space-y-8">
      {/* Total Duration Display - READ ONLY */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary/10 via-background to-primary/5 border border-primary/20 p-6">
        <div className="absolute top-0 right-0 w-32 h-32 bg-primary/10 rounded-full blur-3xl -mr-16 -mt-16" />
        <div className="relative flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="p-3 rounded-xl bg-primary/20 text-primary">
              <Timer className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-foreground">
                Total Episode Duration
              </h2>
              <p className="text-sm text-muted-foreground mt-0.5">
                Calculated from your segment configuration below
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-4xl font-bold font-display tracking-tight text-primary">
                {totalDuration}
              </div>
              <div className="text-sm text-muted-foreground">minutes</div>
            </div>
          </div>
        </div>

        {/* Duration breakdown */}
        <div className="mt-4 pt-4 border-t border-border/50">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Clock className="w-4 h-4" />
            <span>
              {segmentMix.segments.introSegment?.enabled && `Intro: ${segmentMix.segments.introSegment.targetDuration}m`}
              {segmentMix.segments.introSegment?.enabled && segmentMix.segments.newsSegment?.enabled && ' • '}
              {segmentMix.segments.newsSegment?.enabled && `News: ${segmentMix.segments.newsSegment.targetDuration}m`}
              {(segmentMix.segments.introSegment?.enabled || segmentMix.segments.newsSegment?.enabled) && segmentMix.segments.topicSegments?.[0]?.enabled && ' • '}
              {segmentMix.segments.topicSegments?.[0]?.enabled && `Topics: ${segmentMix.segments.topicSegments[0].targetDuration}m`}
              {(segmentMix.segments.introSegment?.enabled || segmentMix.segments.newsSegment?.enabled || segmentMix.segments.topicSegments?.[0]?.enabled) && segmentMix.segments.outroSegment?.enabled && ' • '}
              {segmentMix.segments.outroSegment?.enabled && `Outro: ${segmentMix.segments.outroSegment.targetDuration}m`}
            </span>
          </div>
        </div>
      </div>

      {/* Segment Configuration */}
      <div className="space-y-4">
        <div>
          <h3 className="text-base font-semibold text-foreground">
            Configure Your Segments
          </h3>
          <p className="text-sm text-muted-foreground mt-1">
            Enable segments and set their duration. At least the Main Topics segment is required.
          </p>
        </div>

        <div className="grid gap-4">
          {/* Intro Segment */}
          <SegmentCard
            segmentKey="intro"
            enabled={segmentMix.segments.introSegment?.enabled || false}
            duration={segmentMix.segments.introSegment?.targetDuration || 2}
            onToggle={(enabled) => updateSegment('introSegment', { enabled })}
            onDurationChange={(targetDuration) => updateSegment('introSegment', { targetDuration })}
          />

          {/* News Segment */}
          <SegmentCard
            segmentKey="news"
            enabled={segmentMix.segments.newsSegment?.enabled || false}
            duration={segmentMix.segments.newsSegment?.targetDuration || 10}
            onToggle={(enabled) => updateSegment('newsSegment', { enabled })}
            onDurationChange={(targetDuration) => updateSegment('newsSegment', { targetDuration })}
          />

          {/* Main Topics Segment */}
          <SegmentCard
            segmentKey="topics"
            enabled={segmentMix.segments.topicSegments?.[0]?.enabled ?? true}
            duration={segmentMix.segments.topicSegments?.[0]?.targetDuration || 15}
            onToggle={(enabled) => updateTopicSegment({ enabled })}
            onDurationChange={(targetDuration) => updateTopicSegment({ targetDuration })}
          />

          {/* Outro Segment */}
          <SegmentCard
            segmentKey="outro"
            enabled={segmentMix.segments.outroSegment?.enabled || false}
            duration={segmentMix.segments.outroSegment?.targetDuration || 1}
            onToggle={(enabled) => updateSegment('outroSegment', { enabled })}
            onDurationChange={(targetDuration) => updateSegment('outroSegment', { targetDuration })}
          />
        </div>

        {errors.segmentMix && (
          <div className="p-4 bg-destructive/10 border border-destructive/20 rounded-lg">
            <p className="text-sm text-destructive">{errors.segmentMix[0]}</p>
          </div>
        )}
      </div>

      {/* Episode Frequency */}
      <div className="space-y-4">
        <div>
          <Label className="text-base font-semibold">
            Episode Frequency <span className="text-destructive">*</span>
          </Label>
          <p className="text-sm text-muted-foreground mt-1">
            How often should episodes be generated?
          </p>
        </div>

        <Select
          value={formData.episodeFrequency}
          onValueChange={(value: EpisodeFrequency) =>
            onChange({ episodeFrequency: value })
          }
        >
          <SelectTrigger className="bg-background/50">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="manual">Manual (on-demand)</SelectItem>
            <SelectItem value="daily">Daily</SelectItem>
            <SelectItem value="weekly">Weekly</SelectItem>
            <SelectItem value="weekly_custom">
              Weekly (custom days)
            </SelectItem>
            <SelectItem value="monthly">Monthly</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Publication Schedule */}
      {formData.episodeFrequency !== 'manual' && (
        <div className="space-y-4">
          <div>
            <Label className="text-base font-semibold">
              Publication Schedule <span className="text-destructive">*</span>
            </Label>
            <p className="text-sm text-muted-foreground mt-1">
              When should episodes be published?
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Time of Day */}
            <div className="space-y-2">
              <Label htmlFor="timeOfDay" className="text-sm">Time</Label>
              <Input
                id="timeOfDay"
                type="time"
                value={formData.publicationSchedule?.timeOfDay || '09:00'}
                onChange={(e) =>
                  onChange({
                    publicationSchedule: {
                      ...formData.publicationSchedule,
                      timeOfDay: e.target.value,
                      timezone:
                        formData.publicationSchedule?.timezone ||
                        'America/New_York',
                    },
                  })
                }
                className="bg-background/50"
              />
            </div>

            {/* Timezone */}
            <div className="space-y-2">
              <Label htmlFor="timezone" className="text-sm">Timezone</Label>
              <Select
                value={formData.publicationSchedule?.timezone || 'America/New_York'}
                onValueChange={(value) =>
                  onChange({
                    publicationSchedule: {
                      ...formData.publicationSchedule,
                      timezone: value,
                      timeOfDay:
                        formData.publicationSchedule?.timeOfDay || '09:00',
                    },
                  })
                }
              >
                <SelectTrigger id="timezone" className="bg-background/50">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {COMMON_TIMEZONES.map((tz) => (
                    <SelectItem key={tz.value} value={tz.value}>
                      {tz.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Day of Week (weekly) */}
          {formData.episodeFrequency === 'weekly' && (
            <div className="space-y-2">
              <Label htmlFor="dayOfWeek" className="text-sm">Day of Week</Label>
              <Select
                value={formData.publicationSchedule?.dayOfWeek?.toString() || ''}
                onValueChange={(value) =>
                  onChange({
                    publicationSchedule: {
                      ...formData.publicationSchedule!,
                      dayOfWeek: parseInt(value) as any,
                    },
                  })
                }
              >
                <SelectTrigger id="dayOfWeek" className="bg-background/50">
                  <SelectValue placeholder="Select day" />
                </SelectTrigger>
                <SelectContent>
                  {[1, 2, 3, 4, 5, 6, 7].map((day) => (
                    <SelectItem key={day} value={day.toString()}>
                      {getDayName(day as any)}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}

          {/* Day of Month (monthly) */}
          {formData.episodeFrequency === 'monthly' && (
            <div className="space-y-2">
              <Label htmlFor="dayOfMonth" className="text-sm">Day of Month</Label>
              <Input
                id="dayOfMonth"
                type="number"
                min={1}
                max={31}
                value={formData.publicationSchedule?.dayOfMonth || 1}
                onChange={(e) =>
                  onChange({
                    publicationSchedule: {
                      ...formData.publicationSchedule!,
                      dayOfMonth: parseInt(e.target.value),
                    },
                  })
                }
                className="bg-background/50"
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
