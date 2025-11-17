/**
 * Step 4: Episode Configuration Component
 *
 * Configures:
 * - Target duration
 * - Segment mix (intro, news, topics, outro)
 * - Episode frequency
 * - Publication schedule
 */

'use client';

import React from 'react';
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
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Clock, Calendar, Zap } from 'lucide-react';
import type { WizardFormData, EpisodeFrequency, SegmentConfig } from '@/lib/types/wizard';
import { COMMON_TIMEZONES, getDefaultSegmentMix } from '@/lib/types/wizard';
import { getDayName } from '@/lib/utils/date-utils';

export interface Step4EpisodeConfigProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  errors?: Record<string, string[]>;
}

export function Step4EpisodeConfig({
  formData,
  onChange,
  errors = {},
}: Step4EpisodeConfigProps) {
  // Check if segmentMix is in new format or legacy format
  const rawSegmentMix = formData.segmentMix || getDefaultSegmentMix();
  const segmentMix = 'segments' in rawSegmentMix ? rawSegmentMix : getDefaultSegmentMix();

  const updateSegment = (
    segmentKey: keyof typeof segmentMix.segments,
    updates: Partial<SegmentConfig>
  ) => {
    const currentSegment = segmentMix.segments[segmentKey];
    if (!currentSegment && !updates.enabled) return;

    onChange({
      segmentMix: {
        ...segmentMix,
        segments: {
          ...segmentMix.segments,
          [segmentKey]: {
            ...(currentSegment || { enabled: false, targetDuration: 5 }),
            ...updates,
          },
        },
      },
    });
  };

  const calculateTotalDuration = () => {
    let total = 0;
    const segments = segmentMix.segments;
    if (segments.introSegment?.enabled) total += segments.introSegment.targetDuration;
    if (segments.newsSegment?.enabled) total += segments.newsSegment.targetDuration;
    segments.topicSegments.forEach(seg => {
      if (seg.enabled) total += seg.targetDuration;
    });
    if (segments.outroSegment?.enabled) total += segments.outroSegment.targetDuration;
    return total;
  };

  const totalContentDuration = calculateTotalDuration();

  return (
    <div className="space-y-8">
      {/* Target Duration */}
      <div className="space-y-4">
        <div>
          <Label className="text-base">
            Target Episode Duration <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-gray-600 mt-1">
            Total duration including segments and overhead
          </p>
        </div>

        <div className="flex items-center gap-4">
          <Slider
            value={[formData.targetDurationMinutes]}
            onValueChange={(values) =>
              onChange({ targetDurationMinutes: values[0] })
            }
            min={15}
            max={60}
            step={5}
            className="flex-1"
          />
          <Badge variant="outline" className="text-lg px-4 py-2">
            {formData.targetDurationMinutes} min
          </Badge>
        </div>

        <div className="flex items-center gap-2 text-sm text-gray-600">
          <Clock className="w-4 h-4" />
          <span>Content: {totalContentDuration} min</span>
          <span className="text-gray-400">•</span>
          <span>
            Overhead: ~{formData.targetDurationMinutes - totalContentDuration}{' '}
            min
          </span>
        </div>
      </div>

      {/* Segment Mix */}
      <div className="space-y-4">
        <div>
          <Label className="text-base">
            Segment Configuration <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-gray-600 mt-1">
            Configure which segments to include and their durations
          </p>
        </div>

        <div className="space-y-3">
          {/* Intro */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <Switch
                  checked={segmentMix.segments.introSegment?.enabled || false}
                  onCheckedChange={(enabled) =>
                    updateSegment('introSegment', { enabled })
                  }
                  id="intro-segment"
                />
                <Label htmlFor="intro-segment" className="text-base">
                  Intro
                </Label>
              </div>
              {segmentMix.segments.introSegment?.enabled && (
                <span className="text-sm text-gray-600">
                  {segmentMix.segments.introSegment.targetDuration} min
                </span>
              )}
            </div>
            {segmentMix.segments.introSegment?.enabled && (
              <Slider
                value={[segmentMix.segments.introSegment.targetDuration]}
                onValueChange={(values) =>
                  updateSegment('introSegment', { targetDuration: values[0] })
                }
                min={1}
                max={5}
                step={0.5}
              />
            )}
          </Card>

          {/* News */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <Switch
                  checked={segmentMix.segments.newsSegment?.enabled || false}
                  onCheckedChange={(enabled) =>
                    updateSegment('newsSegment', { enabled })
                  }
                  id="news-segment"
                />
                <Label htmlFor="news-segment" className="text-base">
                  News Updates
                </Label>
              </div>
              {segmentMix.segments.newsSegment?.enabled && (
                <span className="text-sm text-gray-600">
                  {segmentMix.segments.newsSegment.targetDuration} min
                </span>
              )}
            </div>
            {segmentMix.segments.newsSegment?.enabled && (
              <Slider
                value={[segmentMix.segments.newsSegment.targetDuration]}
                onValueChange={(values) =>
                  updateSegment('newsSegment', { targetDuration: values[0] })
                }
                min={3}
                max={20}
                step={1}
              />
            )}
          </Card>

          {/* Topics */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <Switch
                  checked={
                    segmentMix.segments.topicSegments?.[0]?.enabled || false
                  }
                  onCheckedChange={(enabled) => {
                    const currentTopics = segmentMix.segments.topicSegments || [];
                    onChange({
                      segmentMix: {
                        ...segmentMix,
                        segments: {
                          ...segmentMix.segments,
                          topicSegments: [
                            {
                              enabled,
                              targetDuration:
                                currentTopics[0]?.targetDuration || 15,
                            },
                          ],
                        },
                      },
                    });
                  }}
                  id="topic-segment"
                />
                <Label htmlFor="topic-segment" className="text-base">
                  Main Topics <span className="text-red-500">*</span>
                </Label>
              </div>
              {segmentMix.segments.topicSegments?.[0]?.enabled && (
                <span className="text-sm text-gray-600">
                  {segmentMix.segments.topicSegments[0].targetDuration} min
                </span>
              )}
            </div>
            {segmentMix.segments.topicSegments?.[0]?.enabled && (
              <Slider
                value={[segmentMix.segments.topicSegments[0].targetDuration]}
                onValueChange={(values) => {
                  onChange({
                    segmentMix: {
                      ...segmentMix,
                      segments: {
                        ...segmentMix.segments,
                        topicSegments: [
                          {
                            enabled: true,
                            targetDuration: values[0],
                          },
                        ],
                      },
                    },
                  });
                }}
                min={3}
                max={30}
                step={1}
              />
            )}
          </Card>

          {/* Outro */}
          <Card className="p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-3">
                <Switch
                  checked={segmentMix.segments.outroSegment?.enabled || false}
                  onCheckedChange={(enabled) =>
                    updateSegment('outroSegment', { enabled })
                  }
                  id="outro-segment"
                />
                <Label htmlFor="outro-segment" className="text-base">
                  Outro
                </Label>
              </div>
              {segmentMix.segments.outroSegment?.enabled && (
                <span className="text-sm text-gray-600">
                  {segmentMix.segments.outroSegment.targetDuration} min
                </span>
              )}
            </div>
            {segmentMix.segments.outroSegment?.enabled && (
              <Slider
                value={[segmentMix.segments.outroSegment.targetDuration]}
                onValueChange={(values) =>
                  updateSegment('outroSegment', { targetDuration: values[0] })
                }
                min={0.5}
                max={3}
                step={0.5}
              />
            )}
          </Card>
        </div>

        {errors.segmentMix && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-md">
            <p className="text-sm text-red-800">{errors.segmentMix[0]}</p>
          </div>
        )}
      </div>

      {/* Episode Frequency */}
      <div className="space-y-4">
        <div>
          <Label className="text-base">
            Episode Frequency <span className="text-red-500">*</span>
          </Label>
          <p className="text-sm text-gray-600 mt-1">
            How often should episodes be generated?
          </p>
        </div>

        <Select
          value={formData.episodeFrequency}
          onValueChange={(value: EpisodeFrequency) =>
            onChange({ episodeFrequency: value })
          }
        >
          <SelectTrigger>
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
            <Label className="text-base">
              Publication Schedule <span className="text-red-500">*</span>
            </Label>
            <p className="text-sm text-gray-600 mt-1">
              When should episodes be published?
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Time of Day */}
            <div className="space-y-2">
              <Label htmlFor="timeOfDay">Time</Label>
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
              />
            </div>

            {/* Timezone */}
            <div className="space-y-2">
              <Label htmlFor="timezone">Timezone</Label>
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
                <SelectTrigger id="timezone">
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
              <Label htmlFor="dayOfWeek">Day of Week</Label>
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
                <SelectTrigger id="dayOfWeek">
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
              <Label htmlFor="dayOfMonth">Day of Month</Label>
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
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
