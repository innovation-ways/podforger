/**
 * Episode Creation Dialog
 * Modal for creating new episodes with immediate or scheduled generation
 */

'use client';

import { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Loader2, Calendar as CalendarIcon, Clock, Zap, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { format } from 'date-fns';

interface EpisodeCreationDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  podcastId?: number;
  podcastTitle?: string;
  onGenerateNow: () => void;
  onSchedule?: (date: Date, time: string, recurring: boolean, frequency?: string) => void;
  isGenerating?: boolean;
}

type CreationMode = 'now' | 'scheduled';
type RecurringOption = 'once' | 'recurring';
type Frequency = 'daily' | 'weekly' | 'monthly';

export function EpisodeCreationDialog({
  open,
  onOpenChange,
  podcastId,
  podcastTitle,
  onGenerateNow,
  onSchedule,
  isGenerating = false,
}: EpisodeCreationDialogProps) {
  const [mode, setMode] = useState<CreationMode>('now');
  const [recurringOption, setRecurringOption] = useState<RecurringOption>('once');
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(new Date());
  const [selectedTime, setSelectedTime] = useState<string>('09:00');
  const [frequency, setFrequency] = useState<Frequency>('weekly');

  const handleSubmit = () => {
    if (mode === 'now') {
      onGenerateNow();
    } else if (mode === 'scheduled' && onSchedule && selectedDate) {
      const isRecurring = recurringOption === 'recurring';
      onSchedule(
        selectedDate,
        selectedTime,
        isRecurring,
        isRecurring ? frequency : undefined
      );
    }
  };

  const handleClose = () => {
    if (!isGenerating) {
      onOpenChange(false);
      // Reset form
      setTimeout(() => {
        setMode('now');
        setRecurringOption('once');
        setSelectedDate(new Date());
        setSelectedTime('09:00');
        setFrequency('weekly');
      }, 200);
    }
  };

  const isScheduleAvailable = !!onSchedule;
  const canSubmit = mode === 'now' || (mode === 'scheduled' && selectedDate && selectedTime);

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-[500px]" data-testid="episode-creation-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Zap className="w-5 h-5 text-purple-600" />
            Create New Episode
          </DialogTitle>
          <DialogDescription>
            {podcastTitle ? (
              <>Generate a new episode for <span className="font-medium">{podcastTitle}</span></>
            ) : (
              <>Generate a new podcast episode</>
            )}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6 py-4">
          {/* Generation Mode Selection */}
          <div className="space-y-3">
            <Label className="text-base font-medium">When would you like to generate?</Label>
            <RadioGroup value={mode} onValueChange={(v) => setMode(v as CreationMode)}>
              <div className="flex items-start space-x-3 space-y-0 rounded-lg border border-slate-200 dark:border-slate-700 p-4 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                <RadioGroupItem value="now" id="mode-now" className="mt-1" />
                <div className="flex-1 space-y-1 cursor-pointer" onClick={() => setMode('now')}>
                  <Label htmlFor="mode-now" className="font-medium cursor-pointer flex items-center gap-2">
                    <Zap className="w-4 h-4 text-purple-600" />
                    Generate Now
                  </Label>
                  <p className="text-sm text-slate-500 dark:text-slate-400">
                    Start episode generation immediately
                  </p>
                </div>
              </div>

              {isScheduleAvailable ? (
                <div className="flex items-start space-x-3 space-y-0 rounded-lg border border-slate-200 dark:border-slate-700 p-4 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors">
                  <RadioGroupItem value="scheduled" id="mode-scheduled" className="mt-1" />
                  <div className="flex-1 space-y-1 cursor-pointer" onClick={() => setMode('scheduled')}>
                    <Label htmlFor="mode-scheduled" className="font-medium cursor-pointer flex items-center gap-2">
                      <CalendarIcon className="w-4 h-4 text-purple-600" />
                      Schedule Generation
                    </Label>
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                      Schedule for a specific date and time
                    </p>
                  </div>
                </div>
              ) : (
                <div className="flex items-start space-x-3 space-y-0 rounded-lg border border-slate-200 dark:border-slate-700 p-4 opacity-50 bg-slate-50 dark:bg-slate-800/50">
                  <RadioGroupItem value="scheduled" id="mode-scheduled" disabled className="mt-1" />
                  <div className="flex-1 space-y-1">
                    <Label htmlFor="mode-scheduled" className="font-medium flex items-center gap-2">
                      <CalendarIcon className="w-4 h-4" />
                      Schedule Generation
                    </Label>
                    <p className="text-sm text-slate-500 dark:text-slate-400">
                      Scheduling feature coming soon
                    </p>
                  </div>
                </div>
              )}
            </RadioGroup>
          </div>

          {/* Scheduling Options */}
          {mode === 'scheduled' && isScheduleAvailable && (
            <div className="space-y-4 pl-4 border-l-2 border-purple-200 dark:border-purple-800">
              {/* One-time vs Recurring */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">Frequency</Label>
                <RadioGroup value={recurringOption} onValueChange={(v) => setRecurringOption(v as RecurringOption)}>
                  <div className="flex items-center space-x-2">
                    <RadioGroupItem value="once" id="once" />
                    <Label htmlFor="once" className="font-normal cursor-pointer">
                      One-time generation
                    </Label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <RadioGroupItem value="recurring" id="recurring" />
                    <Label htmlFor="recurring" className="font-normal cursor-pointer">
                      Recurring generation
                    </Label>
                  </div>
                </RadioGroup>
              </div>

              {/* Recurring Frequency */}
              {recurringOption === 'recurring' && (
                <div className="space-y-2">
                  <Label htmlFor="frequency" className="text-sm font-medium">
                    Repeat every
                  </Label>
                  <Select value={frequency} onValueChange={(v) => setFrequency(v as Frequency)}>
                    <SelectTrigger id="frequency">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="daily">Day</SelectItem>
                      <SelectItem value="weekly">Week</SelectItem>
                      <SelectItem value="monthly">Month</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              )}

              {/* Date Picker */}
              <div className="space-y-2">
                <Label className="text-sm font-medium">
                  {recurringOption === 'once' ? 'Date' : 'Start Date'}
                </Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button
                      variant="outline"
                      className={cn(
                        'w-full justify-start text-left font-normal',
                        !selectedDate && 'text-muted-foreground'
                      )}
                    >
                      <CalendarIcon className="mr-2 h-4 w-4" />
                      {selectedDate ? format(selectedDate, 'PPP') : <span>Pick a date</span>}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0" align="start">
                    <Calendar
                      mode="single"
                      selected={selectedDate}
                      onSelect={setSelectedDate}
                      disabled={(date) => date < new Date(new Date().setHours(0, 0, 0, 0))}
                      initialFocus
                    />
                  </PopoverContent>
                </Popover>
              </div>

              {/* Time Picker */}
              <div className="space-y-2">
                <Label htmlFor="time" className="text-sm font-medium flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  Time
                </Label>
                <input
                  id="time"
                  type="time"
                  value={selectedTime}
                  onChange={(e) => setSelectedTime(e.target.value)}
                  className="flex h-10 w-full rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 px-3 py-2 text-sm ring-offset-white file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-slate-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-purple-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 dark:ring-offset-slate-950 dark:placeholder:text-slate-400 dark:focus-visible:ring-purple-600"
                />
              </div>

              {/* Info Message */}
              <div className="bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 rounded-lg p-3 text-sm flex items-start gap-2">
                <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                <p>
                  {recurringOption === 'once'
                    ? 'The episode will be generated once at the specified date and time.'
                    : `A new episode will be automatically generated every ${
                        frequency === 'daily' ? 'day' : frequency === 'weekly' ? 'week' : 'month'
                      } starting from the selected date.`}
                </p>
              </div>
            </div>
          )}

          {/* Warning for Immediate Generation */}
          {mode === 'now' && (
            <div className="bg-amber-50 dark:bg-amber-900/20 text-amber-600 dark:text-amber-400 rounded-lg p-3 text-sm flex items-start gap-2">
              <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <p>
                Episode Generation may take several minutes. You can check the episode creation status in your dashboard
              </p>
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={handleClose} disabled={isGenerating}>
            Cancel
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!canSubmit || isGenerating}
            className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            data-testid="submit-episode-creation"
          >
            {isGenerating ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Generating...
              </>
            ) : mode === 'now' ? (
              <>
                <Zap className="w-4 h-4 mr-2" />
                Generate Now
              </>
            ) : (
              <>
                <CalendarIcon className="w-4 h-4 mr-2" />
                {recurringOption === 'once' ? 'Schedule' : 'Set Up Recurring'}
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
