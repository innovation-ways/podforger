/**
 * ScheduleSidePanel Component for F099: Schedule Calendar View
 *
 * Slide-out panel showing schedule details with actions for
 * toggling status, generating episodes, and navigating to podcast page.
 * Updated: CRON format now uses human-readable formatting.
 */
'use client';

import { useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
  X,
  Clock,
  Calendar,
  Check,
  Globe,
  AlertCircle,
  Zap,
  Settings,
  ExternalLink,
  Loader2,
  Radio,
} from 'lucide-react';
import { getCoverImageUrl } from '@/lib/utils/cover-image';
import { formatRelativeTime, formatCronExpression } from './calendar-utils';
import { GenerateConfirmDialog } from './GenerateConfirmDialog';
import type { CalendarEvent } from './useCalendarEvents';

export interface ScheduleSidePanelProps {
  event: CalendarEvent | null;
  onClose: () => void;
  onToggleActive: (scheduleId: number, isActive: boolean) => void;
  onGenerateEpisode: (scheduleId: number) => void;
  isGenerating: boolean;
  isTogglingStatus?: boolean;
}

interface DetailRowProps {
  icon: React.ReactNode;
  label: string;
  value: string;
  highlight?: boolean;
  status?: 'success' | 'failed' | null;
}

function DetailRow({ icon, label, value, highlight, status }: DetailRowProps) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-border/50 last:border-b-0">
      <div className="flex items-center gap-3 text-muted-foreground">
        {icon}
        <span className="text-sm">{label}</span>
      </div>
      <span
        className={`
          text-sm font-medium
          ${highlight ? 'text-primary' : ''}
          ${status === 'success' ? 'text-emerald-500' : ''}
          ${status === 'failed' ? 'text-red-400' : ''}
          ${!highlight && !status ? 'text-foreground' : ''}
        `}
      >
        {value}
      </span>
    </div>
  );
}

export function ScheduleSidePanel({
  event,
  onClose,
  onToggleActive,
  onGenerateEpisode,
  isGenerating,
  isTogglingStatus = false,
}: ScheduleSidePanelProps) {
  const [showConfirmation, setShowConfirmation] = useState(false);

  if (!event) return null;

  const { schedule } = event;
  const processedCoverUrl = getCoverImageUrl(schedule.podcastCoverUrl);

  const handleGenerateClick = () => {
    setShowConfirmation(true);
  };

  const handleConfirmGenerate = () => {
    onGenerateEpisode(schedule.scheduleId);
    setShowConfirmation(false);
  };

  // Parse next run and last run dates
  const nextRunDate = schedule.nextRun ? new Date(schedule.nextRun) : null;
  const lastRunDate = schedule.lastRun ? new Date(schedule.lastRun) : null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 z-40 transition-opacity"
        onClick={onClose}
        data-testid="side-panel-backdrop"
      />

      {/* Panel */}
      <div
        className="
          fixed top-0 right-0 bottom-0 w-[420px] z-50
          bg-background border-l border-border
          shadow-2xl
          animate-slide-in-right
        "
        role="dialog"
        aria-modal="true"
        aria-labelledby="side-panel-title"
        data-testid="schedule-side-panel"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-border">
          <h3
            id="side-panel-title"
            className="text-lg font-semibold text-foreground"
          >
            Schedule Details
          </h3>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-secondary transition-colors"
            aria-label="Close panel"
          >
            <X className="w-5 h-5 text-muted-foreground" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6 overflow-auto h-[calc(100%-180px)]">
          {/* Podcast Info */}
          <div className="flex items-start gap-4">
            {processedCoverUrl ? (
              <Image
                src={processedCoverUrl}
                alt=""
                width={80}
                height={80}
                className="w-20 h-20 rounded-xl object-cover shadow-lg"
                unoptimized
              />
            ) : (
              <div
                className="w-20 h-20 rounded-xl bg-secondary flex items-center justify-center"
                data-testid="fallback-cover"
              >
                <Radio className="w-8 h-8 text-muted-foreground" />
              </div>
            )}
            <div className="flex-1 min-w-0">
              <h4 className="text-xl font-bold text-foreground truncate">
                {schedule.podcastTitle}
              </h4>
              <p className="text-sm text-muted-foreground mt-1 line-clamp-2">
                {schedule.description || 'No description'}
              </p>
            </div>
          </div>

          {/* Status Toggle */}
          <div className="flex items-center justify-between p-4 rounded-xl bg-secondary/50 border border-border">
            <div className="flex items-center gap-3">
              <div
                className={`
                  w-3 h-3 rounded-full
                  ${
                    schedule.isActive
                      ? 'bg-emerald-500 animate-pulse'
                      : 'bg-amber-500'
                  }
                `}
              />
              <span className="font-medium text-foreground">
                {schedule.isActive ? 'Active' : 'Paused'}
              </span>
            </div>
            <button
              onClick={() =>
                onToggleActive(schedule.scheduleId, !schedule.isActive)
              }
              disabled={isTogglingStatus}
              className={`
                relative w-14 h-7 rounded-full transition-colors duration-200
                ${schedule.isActive ? 'bg-emerald-500' : 'bg-secondary'}
                ${isTogglingStatus ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
              `}
              aria-label={schedule.isActive ? 'Pause schedule' : 'Activate schedule'}
              data-testid="status-toggle"
            >
              <span
                className={`
                  absolute top-1 w-5 h-5 rounded-full bg-white shadow-sm
                  transition-transform duration-200
                  ${schedule.isActive ? 'left-8' : 'left-1'}
                `}
              />
            </button>
          </div>

          {/* Schedule Details */}
          <div className="space-y-1">
            <DetailRow
              icon={<Clock className="w-4 h-4" />}
              label="Schedule"
              value={formatCronExpression(schedule.cronExpression)}
            />
            <DetailRow
              icon={<Calendar className="w-4 h-4" />}
              label="Next Run"
              value={nextRunDate ? formatRelativeTime(nextRunDate) : 'Not scheduled'}
              highlight
            />
            <DetailRow
              icon={<Check className="w-4 h-4" />}
              label="Last Run"
              value={
                lastRunDate
                  ? `${formatRelativeTime(lastRunDate)} \u2022 ${schedule.lastErrorMessage ? 'Failed' : 'Success'}`
                  : 'Never'
              }
              status={
                lastRunDate
                  ? schedule.lastErrorMessage
                    ? 'failed'
                    : 'success'
                  : null
              }
            />
            <DetailRow
              icon={<Globe className="w-4 h-4" />}
              label="Timezone"
              value={schedule.userTimezone || 'UTC'}
            />
          </div>

          {/* Pause Reason (if paused) */}
          {!schedule.isActive && schedule.pauseReason && (
            <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/20">
              <div className="flex items-center gap-2 text-amber-500">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span className="text-sm font-medium">
                  Paused: {schedule.pauseReason.replace(/_/g, ' ')}
                </span>
              </div>
            </div>
          )}

          {/* Run count info */}
          {schedule.runCount > 0 && (
            <div className="text-sm text-muted-foreground text-center">
              Total runs: {schedule.runCount}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="absolute bottom-0 left-0 right-0 p-6 bg-background border-t border-border space-y-3">
          <button
            onClick={handleGenerateClick}
            disabled={isGenerating}
            className="
              w-full flex items-center justify-center gap-2 px-6 py-3
              bg-gradient-to-r from-emerald-500 to-emerald-400
              text-white font-semibold rounded-xl
              shadow-lg shadow-emerald-500/20
              hover:shadow-xl hover:shadow-emerald-500/30
              disabled:opacity-50 disabled:cursor-not-allowed
              transition-all duration-200
            "
            data-testid="generate-episode-btn"
          >
            {isGenerating ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Zap className="w-5 h-5" />
                Generate Episode Now
              </>
            )}
          </button>

          <Link
            href={`/podcasts/${schedule.podcastId}`}
            className="
              w-full flex items-center justify-center gap-2 px-6 py-3
              bg-secondary border border-border
              text-foreground font-medium rounded-xl
              hover:bg-secondary/80 hover:border-muted-foreground/50
              transition-all duration-200
            "
            data-testid="settings-link"
          >
            <Settings className="w-4 h-4" />
            Podcast Settings
            <ExternalLink className="w-3 h-3 ml-1 opacity-50" />
          </Link>
        </div>
      </div>

      {/* Confirmation Dialog */}
      {showConfirmation && (
        <GenerateConfirmDialog
          podcastTitle={schedule.podcastTitle}
          onConfirm={handleConfirmGenerate}
          onCancel={() => setShowConfirmation(false)}
        />
      )}
    </>
  );
}

export default ScheduleSidePanel;
