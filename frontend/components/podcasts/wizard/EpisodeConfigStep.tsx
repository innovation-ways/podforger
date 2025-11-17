/**
 * Step 2: Episode Configuration - Duration, Segments, Frequency, Schedule
 */

'use client';

import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Checkbox } from '@/components/ui/checkbox';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { FREQUENCY_OPTIONS, DAY_OF_WEEK_OPTIONS } from '@/lib/types/wizard';

interface EpisodeConfigStepProps {
  data: {
    targetDurationMinutes: number;
    segmentMix: {
      includeIntro: boolean;
      includeNews: boolean;
      includeTopics: boolean;
      includeOutro: boolean;
    };
    episodeFrequency: 'daily' | 'weekly' | 'manual';
    publicationSchedule?: {
      dayOfWeek?: number;
      timeOfDay: string;
    };
  };
  onChange: (field: string, value: any) => void;
  errors: Record<string, string>;
}

export function EpisodeConfigStep({ data, onChange, errors }: EpisodeConfigStepProps) {
  const handleSegmentChange = (segment: keyof typeof data.segmentMix, checked: boolean) => {
    onChange('segmentMix', {
      ...data.segmentMix,
      [segment]: checked,
    });
  };

  const handleFrequencyChange = (frequency: 'daily' | 'weekly' | 'manual') => {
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
        dayOfWeek: data.publicationSchedule?.dayOfWeek ?? 1, // Default to Monday
        timeOfDay: data.publicationSchedule?.timeOfDay || '09:00',
      });
    }
  };

  const handleScheduleChange = (field: 'dayOfWeek' | 'timeOfDay', value: any) => {
    onChange('publicationSchedule', {
      ...data.publicationSchedule,
      [field]: value,
    });
  };

  const anySegmentSelected = Object.values(data.segmentMix).some(v => v);

  return (
    <div className="space-y-8" data-testid="wizard-step-2">
      {/* Target Duration */}
      <div>
        <div className="flex justify-between items-center mb-3">
          <Label>
            Target Episode Duration <span className="text-red-500">*</span>
          </Label>
          <span className="text-sm font-medium" data-testid="duration-value">
            {data.targetDurationMinutes} minutes
          </span>
        </div>
        <Slider
          value={[data.targetDurationMinutes]}
          onValueChange={([value]) => onChange('targetDurationMinutes', value)}
          min={10}
          max={60}
          step={5}
          className="w-full"
          data-testid="duration-slider"
        />
        <div className="flex justify-between text-xs text-muted-foreground mt-2">
          <span>10 min</span>
          <span>60 min</span>
        </div>
        {errors.targetDurationMinutes && (
          <p className="text-sm text-red-500 mt-2" data-testid="duration-error">
            {errors.targetDurationMinutes}
          </p>
        )}
      </div>

      {/* Segment Mix */}
      <div>
        <Label className="mb-3 block">
          Episode Segments <span className="text-red-500">*</span>
        </Label>
        <p className="text-sm text-muted-foreground mb-4">
          Select which segments to include in your episodes
        </p>
        <div className="space-y-3" data-testid="segment-mix">
          <div className="flex items-center space-x-2">
            <Checkbox
              id="include-intro"
              checked={data.segmentMix.includeIntro}
              onCheckedChange={(checked) => handleSegmentChange('includeIntro', checked as boolean)}
              data-testid="segment-intro"
            />
            <Label htmlFor="include-intro" className="cursor-pointer">
              Intro Segment
            </Label>
          </div>

          <div className="flex items-center space-x-2">
            <Checkbox
              id="include-news"
              checked={data.segmentMix.includeNews}
              onCheckedChange={(checked) => handleSegmentChange('includeNews', checked as boolean)}
              data-testid="segment-news"
            />
            <Label htmlFor="include-news" className="cursor-pointer">
              News Segment
            </Label>
          </div>

          <div className="flex items-center space-x-2">
            <Checkbox
              id="include-topics"
              checked={data.segmentMix.includeTopics}
              onCheckedChange={(checked) => handleSegmentChange('includeTopics', checked as boolean)}
              data-testid="segment-topics"
            />
            <Label htmlFor="include-topics" className="cursor-pointer">
              Topics Segment
            </Label>
          </div>

          <div className="flex items-center space-x-2">
            <Checkbox
              id="include-outro"
              checked={data.segmentMix.includeOutro}
              onCheckedChange={(checked) => handleSegmentChange('includeOutro', checked as boolean)}
              data-testid="segment-outro"
            />
            <Label htmlFor="include-outro" className="cursor-pointer">
              Outro Segment
            </Label>
          </div>
        </div>
        {!anySegmentSelected && errors['segmentMix'] && (
          <p className="text-sm text-red-500 mt-2" data-testid="segment-mix-error">
            {errors['segmentMix']}
          </p>
        )}
      </div>

      {/* Episode Frequency */}
      <div>
        <Label className="mb-3 block">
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
          <Label className="block">
            Publication Schedule <span className="text-red-500">*</span>
          </Label>

          {/* Day of Week (weekly only) */}
          {data.episodeFrequency === 'weekly' && (
            <div>
              <Label htmlFor="day-of-week" className="text-sm">
                Day of Week
              </Label>
              <Select
                value={data.publicationSchedule?.dayOfWeek?.toString()}
                onValueChange={(value) => handleScheduleChange('dayOfWeek', parseInt(value))}
              >
                <SelectTrigger id="day-of-week" data-testid="day-of-week-select">
                  <SelectValue placeholder="Select day" />
                </SelectTrigger>
                <SelectContent>
                  {DAY_OF_WEEK_OPTIONS.map((day) => (
                    <SelectItem key={day.value} value={day.value.toString()}>
                      {day.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors['publicationSchedule.dayOfWeek'] && (
                <p className="text-sm text-red-500 mt-1" data-testid="day-of-week-error">
                  {errors['publicationSchedule.dayOfWeek']}
                </p>
              )}
            </div>
          )}

          {/* Time of Day (daily and weekly) */}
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
