'use client';

import { useState, useEffect } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { ScheduleFrequencySelect } from './ScheduleFrequencySelect';
import { useUserProfile } from '@/lib/hooks/useUserProfile';
import type { PodcastScheduleEnhanced, PodcastScheduleCreateRequest, PodcastScheduleUpdateRequest } from '@/lib/api/schedules';

interface ScheduleFormProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  schedule?: PodcastScheduleEnhanced | null;
  onCreate?: (data: PodcastScheduleCreateRequest) => Promise<void>;
  onUpdate?: (data: PodcastScheduleUpdateRequest) => Promise<void>;
  onActivate?: (scheduleId: number) => Promise<void>;
  onDeactivate?: (scheduleId: number) => Promise<void>;
  isLoading?: boolean;
}

/**
 * Get browser's default timezone as fallback
 */
function getBrowserTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch {
    return 'UTC';
  }
}

/**
 * Form dialog for creating/editing a schedule
 */
export function ScheduleForm({
  open,
  onOpenChange,
  schedule,
  onCreate,
  onUpdate,
  onActivate,
  onDeactivate,
  isLoading = false,
}: ScheduleFormProps) {
  const [cronExpression, setCronExpression] = useState('0 9 * * *');
  const [description, setDescription] = useState('');
  const [isActive, setIsActive] = useState(true);

  const { data: userProfile } = useUserProfile();
  const isEdit = !!schedule;

  // Get timezone from user profile or fall back to browser timezone
  const userTimezone = userProfile?.timezone || schedule?.userTimezone || getBrowserTimezone();

  // Reset form when opening/closing or when schedule changes
  useEffect(() => {
    if (open) {
      if (schedule) {
        setCronExpression(schedule.cronExpression);
        setDescription(schedule.description || '');
        setIsActive(schedule.isActive);
      } else {
        setCronExpression('0 9 * * *');
        setDescription('');
        setIsActive(true);
      }
    }
  }, [open, schedule]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (isEdit && onUpdate && schedule) {
      // Update cron expression and description
      await onUpdate({
        cronExpression: cronExpression.trim() || undefined,
        description: description.trim() || undefined,
      });

      // Handle isActive change via separate endpoints
      const originalIsActive = schedule.isActive;
      if (isActive !== originalIsActive) {
        if (isActive && onActivate) {
          await onActivate(schedule.scheduleId);
        } else if (!isActive && onDeactivate) {
          await onDeactivate(schedule.scheduleId);
        }
      }
    } else if (onCreate) {
      await onCreate({
        cronExpression: cronExpression.trim(),
        description: description.trim() || undefined,
        isActive: isActive,
      });
    }

    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <form onSubmit={handleSubmit}>
          <DialogHeader>
            <DialogTitle>{isEdit ? 'Edit Schedule' : 'Create Schedule'}</DialogTitle>
            <DialogDescription>
              {isEdit
                ? 'Update the schedule settings for automatic episode generation.'
                : 'Set up automatic episode generation for this podcast.'}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-6 py-6">
            <ScheduleFrequencySelect
              value={cronExpression}
              onChange={setCronExpression}
              timezone={userTimezone}
            />

            <div className="space-y-2">
              <Label htmlFor="description">Description (optional)</Label>
              <Input
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="e.g., Daily morning episode"
                maxLength={200}
              />
              <p className="text-xs text-muted-foreground">
                A note to help you remember what this schedule is for
              </p>
            </div>

            <div className="flex items-center justify-between p-3 rounded-lg bg-muted/50">
              <div className="space-y-0.5">
                <Label htmlFor="is-active" className="cursor-pointer">Active</Label>
                <p className="text-xs text-muted-foreground">
                  Enable or disable automatic episode generation
                </p>
              </div>
              <Switch
                id="is-active"
                checked={isActive}
                onCheckedChange={setIsActive}
              />
            </div>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              {isEdit ? 'Update Schedule' : 'Create Schedule'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
