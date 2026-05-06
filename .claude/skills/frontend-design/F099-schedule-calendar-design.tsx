/**
 * F099 Schedule Calendar Design
 * "Studio Control Room" Aesthetic
 *
 * A premium calendar interface for podcast schedule management
 * Inspired by Outlook functionality + Spotify dark aesthetics + broadcast studio controls
 */

'use client';

import React, { useState, useMemo } from 'react';
import {
  Calendar,
  ChevronLeft,
  ChevronRight,
  Play,
  Pause,
  Clock,
  Radio,
  Settings,
  Zap,
  Filter,
  LayoutGrid,
  List,
  X,
  Check,
  AlertCircle,
  ExternalLink,
  Loader2
} from 'lucide-react';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

type ViewMode = 'month' | 'week' | 'day';
type StatusFilter = 'all' | 'active' | 'paused';
type ScheduleStatus = 'active' | 'paused';
type RunStatus = 'upcoming' | 'completed' | 'running';

interface Schedule {
  id: string;
  podcastId: string;
  podcastTitle: string;
  podcastCoverUrl: string | null;
  description: string;
  cronExpression: string;
  cronHuman: string;
  isActive: boolean;
  pauseReason: 'manual' | 'failure' | 'quota_exhausted' | null;
  nextRun: Date | null;
  lastRun: Date | null;
  lastRunStatus: 'success' | 'failed' | null;
  timezone: string;
}

interface CalendarEvent {
  id: string;
  scheduleId: string;
  schedule: Schedule;
  date: Date;
  status: RunStatus;
}

// ============================================================================
// DESIGN TOKENS (CSS Variables for Tailwind integration)
// ============================================================================

const designTokens = {
  // These would be added to tailwind.config.js and globals.css
  colors: {
    // Backgrounds
    'schedule-void': '#0a0a0f',
    'schedule-surface': '#121218',
    'schedule-surface-2': '#1a1a24',
    'schedule-surface-3': '#252532',
    'schedule-border': '#2a2a36',
    'schedule-border-subtle': '#1f1f2a',

    // Status Colors
    'schedule-active': '#10b981',
    'schedule-active-glow': '#34d399',
    'schedule-paused': '#f59e0b',
    'schedule-completed': '#64748b',
    'schedule-upcoming': '#3b82f6',
    'schedule-running': '#8b5cf6',

    // Text
    'schedule-text': '#f8fafc',
    'schedule-text-secondary': '#94a3b8',
    'schedule-text-muted': '#64748b',
  },

  // Animation durations
  transitions: {
    fast: '150ms',
    normal: '200ms',
    slow: '300ms',
    panel: '400ms',
  },

  // Shadows
  shadows: {
    card: '0 4px 24px -4px rgba(0, 0, 0, 0.5)',
    panel: '-8px 0 32px -8px rgba(0, 0, 0, 0.6)',
    glow: {
      active: '0 0 20px -4px rgba(16, 185, 129, 0.4)',
      upcoming: '0 0 20px -4px rgba(59, 130, 246, 0.4)',
    }
  }
};

// ============================================================================
// COMPONENT: Stats Bar
// ============================================================================

interface StatsBarProps {
  total: number;
  active: number;
  paused: number;
  runningToday: number;
}

function StatsBar({ total, active, paused, runningToday }: StatsBarProps) {
  return (
    <div className="flex items-center gap-6 px-6 py-4 bg-schedule-surface border-b border-schedule-border">
      {/* Stats Pills */}
      <div className="flex items-center gap-4">
        <StatPill
          label="Total"
          value={total}
          variant="default"
        />
        <StatPill
          label="Active"
          value={active}
          variant="active"
          icon={<Radio className="w-3 h-3" />}
        />
        <StatPill
          label="Paused"
          value={paused}
          variant="paused"
          icon={<Pause className="w-3 h-3" />}
        />
      </div>

      {/* Divider */}
      <div className="h-8 w-px bg-schedule-border" />

      {/* Today's Schedule */}
      <div className="flex items-center gap-3">
        <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-schedule-upcoming/10 border border-schedule-upcoming/20">
          <Zap className="w-5 h-5 text-schedule-upcoming" />
        </div>
        <div>
          <p className="text-xs text-schedule-text-muted uppercase tracking-wider font-medium">
            Running Today
          </p>
          <p className="text-xl font-semibold text-schedule-text tabular-nums">
            {runningToday}
          </p>
        </div>
      </div>
    </div>
  );
}

interface StatPillProps {
  label: string;
  value: number;
  variant: 'default' | 'active' | 'paused';
  icon?: React.ReactNode;
}

function StatPill({ label, value, variant, icon }: StatPillProps) {
  const variantStyles = {
    default: 'bg-schedule-surface-2 border-schedule-border text-schedule-text',
    active: 'bg-schedule-active/10 border-schedule-active/20 text-schedule-active',
    paused: 'bg-schedule-paused/10 border-schedule-paused/20 text-schedule-paused',
  };

  return (
    <div className={`
      flex items-center gap-2 px-4 py-2 rounded-full border
      ${variantStyles[variant]}
      transition-all duration-200 hover:scale-105
    `}>
      {icon && <span className="opacity-80">{icon}</span>}
      <span className="text-2xl font-bold tabular-nums">{value}</span>
      <span className="text-xs uppercase tracking-wider opacity-70">{label}</span>
    </div>
  );
}

// ============================================================================
// COMPONENT: Toolbar
// ============================================================================

interface ToolbarProps {
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  statusFilter: StatusFilter;
  onStatusFilterChange: (filter: StatusFilter) => void;
  currentDate: Date;
  onNavigate: (direction: 'prev' | 'next' | 'today') => void;
  onCreateSchedule: () => void;
}

function Toolbar({
  viewMode,
  onViewModeChange,
  statusFilter,
  onStatusFilterChange,
  currentDate,
  onNavigate,
  onCreateSchedule,
}: ToolbarProps) {
  const dateLabel = useMemo(() => {
    const formatter = new Intl.DateTimeFormat('en-US', {
      month: 'long',
      year: 'numeric',
      ...(viewMode === 'day' && { day: 'numeric' }),
    });
    return formatter.format(currentDate);
  }, [currentDate, viewMode]);

  return (
    <div className="flex items-center justify-between px-6 py-4 bg-schedule-surface-2 border-b border-schedule-border">
      {/* Left: Navigation */}
      <div className="flex items-center gap-4">
        <button
          onClick={onCreateSchedule}
          className="
            flex items-center gap-2 px-5 py-2.5
            bg-gradient-to-r from-schedule-active to-schedule-active-glow
            text-schedule-void font-semibold rounded-xl
            shadow-lg shadow-schedule-active/20
            hover:shadow-xl hover:shadow-schedule-active/30
            hover:scale-[1.02] active:scale-[0.98]
            transition-all duration-200
          "
        >
          <Play className="w-4 h-4" />
          Create Schedule
        </button>

        <div className="h-8 w-px bg-schedule-border" />

        {/* Date Navigation */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => onNavigate('prev')}
            className="p-2 rounded-lg hover:bg-schedule-surface-3 transition-colors"
          >
            <ChevronLeft className="w-5 h-5 text-schedule-text-secondary" />
          </button>

          <button
            onClick={() => onNavigate('today')}
            className="
              px-4 py-2 text-sm font-medium text-schedule-text
              bg-schedule-surface-3 rounded-lg border border-schedule-border
              hover:bg-schedule-border hover:border-schedule-text-muted
              transition-all duration-200
            "
          >
            Today
          </button>

          <button
            onClick={() => onNavigate('next')}
            className="p-2 rounded-lg hover:bg-schedule-surface-3 transition-colors"
          >
            <ChevronRight className="w-5 h-5 text-schedule-text-secondary" />
          </button>
        </div>

        <h2 className="text-xl font-semibold text-schedule-text min-w-[200px]">
          {dateLabel}
        </h2>
      </div>

      {/* Right: Controls */}
      <div className="flex items-center gap-3">
        {/* Status Filter */}
        <div className="flex items-center gap-1 p-1 bg-schedule-surface rounded-xl border border-schedule-border">
          {(['all', 'active', 'paused'] as StatusFilter[]).map((filter) => (
            <button
              key={filter}
              onClick={() => onStatusFilterChange(filter)}
              className={`
                px-4 py-1.5 text-sm font-medium rounded-lg capitalize
                transition-all duration-200
                ${statusFilter === filter
                  ? 'bg-schedule-surface-3 text-schedule-text shadow-sm'
                  : 'text-schedule-text-secondary hover:text-schedule-text'
                }
              `}
            >
              {filter}
            </button>
          ))}
        </div>

        {/* View Mode Selector */}
        <div className="flex items-center gap-1 p-1 bg-schedule-surface rounded-xl border border-schedule-border">
          {(['month', 'week', 'day'] as ViewMode[]).map((mode) => (
            <button
              key={mode}
              onClick={() => onViewModeChange(mode)}
              className={`
                px-4 py-1.5 text-sm font-medium rounded-lg capitalize
                transition-all duration-200
                ${viewMode === mode
                  ? 'bg-schedule-upcoming text-white shadow-sm shadow-schedule-upcoming/30'
                  : 'text-schedule-text-secondary hover:text-schedule-text'
                }
              `}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// COMPONENT: Week View Calendar
// ============================================================================

interface WeekViewProps {
  currentDate: Date;
  events: CalendarEvent[];
  onEventClick: (event: CalendarEvent) => void;
  selectedEventId: string | null;
}

function WeekView({ currentDate, events, onEventClick, selectedEventId }: WeekViewProps) {
  const weekDays = useMemo(() => {
    const start = new Date(currentDate);
    start.setDate(start.getDate() - start.getDay()); // Start from Sunday

    return Array.from({ length: 7 }, (_, i) => {
      const day = new Date(start);
      day.setDate(day.getDate() + i);
      return day;
    });
  }, [currentDate]);

  const hours = Array.from({ length: 24 }, (_, i) => i);
  const isToday = (date: Date) => {
    const today = new Date();
    return date.toDateString() === today.toDateString();
  };

  return (
    <div className="flex-1 overflow-auto">
      {/* Header with day names */}
      <div className="sticky top-0 z-10 grid grid-cols-[80px_repeat(7,1fr)] bg-schedule-surface-2 border-b border-schedule-border">
        <div className="p-4 border-r border-schedule-border" />
        {weekDays.map((day, i) => (
          <div
            key={i}
            className={`
              p-4 text-center border-r border-schedule-border last:border-r-0
              ${isToday(day) ? 'bg-schedule-upcoming/5' : ''}
            `}
          >
            <p className="text-xs text-schedule-text-muted uppercase tracking-wider mb-1">
              {day.toLocaleDateString('en-US', { weekday: 'short' })}
            </p>
            <p className={`
              text-2xl font-semibold tabular-nums
              ${isToday(day)
                ? 'text-schedule-upcoming'
                : 'text-schedule-text'
              }
            `}>
              {day.getDate()}
            </p>
            {isToday(day) && (
              <div className="mt-2 mx-auto w-2 h-2 rounded-full bg-schedule-upcoming animate-pulse" />
            )}
          </div>
        ))}
      </div>

      {/* Time Grid */}
      <div className="grid grid-cols-[80px_repeat(7,1fr)]">
        {/* Time labels column */}
        <div className="border-r border-schedule-border">
          {hours.map((hour) => (
            <div
              key={hour}
              className="h-16 px-3 py-1 text-right border-b border-schedule-border-subtle"
            >
              <span className="text-xs text-schedule-text-muted font-mono">
                {hour.toString().padStart(2, '0')}:00
              </span>
            </div>
          ))}
        </div>

        {/* Day columns */}
        {weekDays.map((day, dayIndex) => (
          <div
            key={dayIndex}
            className={`
              relative border-r border-schedule-border last:border-r-0
              ${isToday(day) ? 'bg-schedule-upcoming/[0.02]' : ''}
            `}
          >
            {hours.map((hour) => (
              <div
                key={hour}
                className="h-16 border-b border-schedule-border-subtle"
              />
            ))}

            {/* Events for this day */}
            {events
              .filter((event) => event.date.toDateString() === day.toDateString())
              .map((event) => (
                <ScheduleEventCard
                  key={event.id}
                  event={event}
                  onClick={() => onEventClick(event)}
                  isSelected={selectedEventId === event.id}
                />
              ))}
          </div>
        ))}
      </div>
    </div>
  );
}

// ============================================================================
// COMPONENT: Schedule Event Card (Calendar Item)
// ============================================================================

interface ScheduleEventCardProps {
  event: CalendarEvent;
  onClick: () => void;
  isSelected: boolean;
}

function ScheduleEventCard({ event, onClick, isSelected }: ScheduleEventCardProps) {
  const { schedule, status, date } = event;
  const hour = date.getHours();
  const minute = date.getMinutes();

  // Position based on time (16px per hour)
  const top = hour * 64 + (minute / 60) * 64;

  const statusStyles = {
    upcoming: {
      bg: 'bg-gradient-to-br from-schedule-upcoming/20 to-schedule-upcoming/10',
      border: 'border-schedule-upcoming/40',
      glow: isSelected ? 'shadow-lg shadow-schedule-upcoming/30' : '',
      indicator: 'bg-schedule-upcoming',
    },
    completed: {
      bg: 'bg-schedule-surface-3',
      border: 'border-schedule-border',
      glow: '',
      indicator: 'bg-schedule-completed',
    },
    running: {
      bg: 'bg-gradient-to-br from-schedule-running/20 to-schedule-running/10',
      border: 'border-schedule-running/40',
      glow: 'shadow-lg shadow-schedule-running/30 animate-pulse',
      indicator: 'bg-schedule-running',
    },
  };

  const pausedOverlay = !schedule.isActive
    ? 'opacity-50 grayscale'
    : '';

  const styles = statusStyles[status];

  return (
    <button
      onClick={onClick}
      className={`
        absolute left-1 right-1 p-2 rounded-lg border
        ${styles.bg} ${styles.border} ${styles.glow}
        ${pausedOverlay}
        hover:scale-[1.02] hover:z-20
        transition-all duration-200 cursor-pointer
        text-left overflow-hidden
        ${isSelected ? 'ring-2 ring-schedule-upcoming ring-offset-2 ring-offset-schedule-void z-30' : ''}
      `}
      style={{
        top: `${top}px`,
        height: '56px',
      }}
    >
      {/* Status Indicator Line */}
      <div className={`absolute left-0 top-0 bottom-0 w-1 rounded-l-lg ${styles.indicator}`} />

      <div className="flex items-center gap-2 pl-2">
        {/* Podcast Cover */}
        {schedule.podcastCoverUrl ? (
          <img
            src={schedule.podcastCoverUrl}
            alt=""
            className="w-8 h-8 rounded-md object-cover flex-shrink-0"
          />
        ) : (
          <div className="w-8 h-8 rounded-md bg-schedule-surface-3 flex items-center justify-center flex-shrink-0">
            <Radio className="w-4 h-4 text-schedule-text-muted" />
          </div>
        )}

        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-schedule-text truncate">
            {schedule.podcastTitle}
          </p>
          <p className="text-xs text-schedule-text-muted font-mono">
            {date.toLocaleTimeString('en-US', {
              hour: '2-digit',
              minute: '2-digit',
              hour12: false
            })}
          </p>
        </div>

        {/* Paused Badge */}
        {!schedule.isActive && (
          <span className="px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider rounded-full bg-schedule-paused/20 text-schedule-paused">
            Paused
          </span>
        )}
      </div>
    </button>
  );
}

// ============================================================================
// COMPONENT: Side Panel (Schedule Details)
// ============================================================================

interface SidePanelProps {
  event: CalendarEvent | null;
  onClose: () => void;
  onToggleActive: (scheduleId: string, isActive: boolean) => void;
  onGenerateEpisode: (scheduleId: string) => void;
  isGenerating: boolean;
}

function SidePanel({
  event,
  onClose,
  onToggleActive,
  onGenerateEpisode,
  isGenerating
}: SidePanelProps) {
  const [showConfirmation, setShowConfirmation] = useState(false);

  if (!event) return null;

  const { schedule } = event;

  const handleGenerateClick = () => {
    setShowConfirmation(true);
  };

  const handleConfirmGenerate = () => {
    onGenerateEpisode(schedule.id);
    setShowConfirmation(false);
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 z-40 transition-opacity"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="
        fixed top-0 right-0 bottom-0 w-[420px] z-50
        bg-schedule-surface border-l border-schedule-border
        shadow-panel
        animate-slide-in-right
      ">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-schedule-border">
          <h3 className="text-lg font-semibold text-schedule-text">
            Schedule Details
          </h3>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-schedule-surface-2 transition-colors"
          >
            <X className="w-5 h-5 text-schedule-text-secondary" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6 overflow-auto h-[calc(100%-180px)]">
          {/* Podcast Info */}
          <div className="flex items-start gap-4">
            {schedule.podcastCoverUrl ? (
              <img
                src={schedule.podcastCoverUrl}
                alt=""
                className="w-20 h-20 rounded-xl object-cover shadow-card"
              />
            ) : (
              <div className="w-20 h-20 rounded-xl bg-schedule-surface-2 flex items-center justify-center">
                <Radio className="w-8 h-8 text-schedule-text-muted" />
              </div>
            )}
            <div className="flex-1">
              <h4 className="text-xl font-bold text-schedule-text">
                {schedule.podcastTitle}
              </h4>
              <p className="text-sm text-schedule-text-secondary mt-1">
                {schedule.description || 'No description'}
              </p>
            </div>
          </div>

          {/* Status Toggle */}
          <div className="flex items-center justify-between p-4 rounded-xl bg-schedule-surface-2 border border-schedule-border">
            <div className="flex items-center gap-3">
              <div className={`
                w-3 h-3 rounded-full
                ${schedule.isActive
                  ? 'bg-schedule-active animate-pulse'
                  : 'bg-schedule-paused'
                }
              `} />
              <span className="font-medium text-schedule-text">
                {schedule.isActive ? 'Active' : 'Paused'}
              </span>
            </div>
            <button
              onClick={() => onToggleActive(schedule.id, !schedule.isActive)}
              className={`
                relative w-14 h-7 rounded-full transition-colors duration-200
                ${schedule.isActive
                  ? 'bg-schedule-active'
                  : 'bg-schedule-surface-3'
                }
              `}
            >
              <span className={`
                absolute top-1 w-5 h-5 rounded-full bg-white shadow-sm
                transition-transform duration-200
                ${schedule.isActive ? 'left-8' : 'left-1'}
              `} />
            </button>
          </div>

          {/* Schedule Details */}
          <div className="space-y-4">
            <DetailRow
              icon={<Clock className="w-4 h-4" />}
              label="Schedule"
              value={schedule.cronHuman}
            />
            <DetailRow
              icon={<Calendar className="w-4 h-4" />}
              label="Next Run"
              value={schedule.nextRun
                ? formatRelativeTime(schedule.nextRun)
                : 'Not scheduled'
              }
              highlight
            />
            <DetailRow
              icon={<Check className="w-4 h-4" />}
              label="Last Run"
              value={schedule.lastRun
                ? `${formatRelativeTime(schedule.lastRun)} • ${schedule.lastRunStatus === 'success' ? 'Success' : 'Failed'}`
                : 'Never'
              }
              status={schedule.lastRunStatus}
            />
            <DetailRow
              icon={<Filter className="w-4 h-4" />}
              label="Timezone"
              value={schedule.timezone}
            />
          </div>

          {/* Pause Reason (if paused) */}
          {!schedule.isActive && schedule.pauseReason && (
            <div className="p-4 rounded-xl bg-schedule-paused/10 border border-schedule-paused/20">
              <div className="flex items-center gap-2 text-schedule-paused">
                <AlertCircle className="w-4 h-4" />
                <span className="text-sm font-medium">
                  Paused: {schedule.pauseReason.replace('_', ' ')}
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="absolute bottom-0 left-0 right-0 p-6 bg-schedule-surface border-t border-schedule-border space-y-3">
          <button
            onClick={handleGenerateClick}
            disabled={isGenerating}
            className="
              w-full flex items-center justify-center gap-2 px-6 py-3
              bg-gradient-to-r from-schedule-active to-schedule-active-glow
              text-schedule-void font-semibold rounded-xl
              shadow-lg shadow-schedule-active/20
              hover:shadow-xl hover:shadow-schedule-active/30
              disabled:opacity-50 disabled:cursor-not-allowed
              transition-all duration-200
            "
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

          <button
            onClick={() => window.location.href = `/dashboard/library/podcasts/${schedule.podcastId}/settings`}
            className="
              w-full flex items-center justify-center gap-2 px-6 py-3
              bg-schedule-surface-2 border border-schedule-border
              text-schedule-text font-medium rounded-xl
              hover:bg-schedule-surface-3 hover:border-schedule-text-muted
              transition-all duration-200
            "
          >
            <Settings className="w-4 h-4" />
            Podcast Settings
            <ExternalLink className="w-3 h-3 ml-1 opacity-50" />
          </button>
        </div>
      </div>

      {/* Confirmation Dialog */}
      {showConfirmation && (
        <ConfirmationDialog
          title="Generate Episode"
          message={`Are you sure you want to generate an episode for "${schedule.podcastTitle}" now?`}
          confirmLabel="Generate"
          onConfirm={handleConfirmGenerate}
          onCancel={() => setShowConfirmation(false)}
        />
      )}
    </>
  );
}

// ============================================================================
// COMPONENT: Detail Row
// ============================================================================

interface DetailRowProps {
  icon: React.ReactNode;
  label: string;
  value: string;
  highlight?: boolean;
  status?: 'success' | 'failed' | null;
}

function DetailRow({ icon, label, value, highlight, status }: DetailRowProps) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-schedule-border-subtle last:border-b-0">
      <div className="flex items-center gap-3 text-schedule-text-secondary">
        {icon}
        <span className="text-sm">{label}</span>
      </div>
      <span className={`
        text-sm font-medium
        ${highlight ? 'text-schedule-upcoming' : ''}
        ${status === 'success' ? 'text-schedule-active' : ''}
        ${status === 'failed' ? 'text-red-400' : ''}
        ${!highlight && !status ? 'text-schedule-text' : ''}
      `}>
        {value}
      </span>
    </div>
  );
}

// ============================================================================
// COMPONENT: Confirmation Dialog
// ============================================================================

interface ConfirmationDialogProps {
  title: string;
  message: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
}

function ConfirmationDialog({
  title,
  message,
  confirmLabel,
  onConfirm,
  onCancel
}: ConfirmationDialogProps) {
  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center">
      <div className="absolute inset-0 bg-black/60" onClick={onCancel} />
      <div className="
        relative z-10 w-[400px] p-6
        bg-schedule-surface rounded-2xl border border-schedule-border
        shadow-2xl animate-scale-in
      ">
        <h4 className="text-lg font-semibold text-schedule-text mb-2">
          {title}
        </h4>
        <p className="text-sm text-schedule-text-secondary mb-6">
          {message}
        </p>
        <div className="flex gap-3">
          <button
            onClick={onCancel}
            className="
              flex-1 px-4 py-2.5
              bg-schedule-surface-2 border border-schedule-border
              text-schedule-text font-medium rounded-xl
              hover:bg-schedule-surface-3
              transition-colors
            "
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="
              flex-1 px-4 py-2.5
              bg-schedule-active text-schedule-void
              font-semibold rounded-xl
              hover:bg-schedule-active-glow
              transition-colors
            "
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// COMPONENT: Mobile View Toggle
// ============================================================================

interface MobileViewToggleProps {
  view: 'calendar' | 'agenda';
  onViewChange: (view: 'calendar' | 'agenda') => void;
}

function MobileViewToggle({ view, onViewChange }: MobileViewToggleProps) {
  return (
    <div className="md:hidden flex items-center justify-center p-4 bg-schedule-surface-2 border-b border-schedule-border">
      <div className="flex items-center gap-1 p-1 bg-schedule-surface rounded-xl border border-schedule-border">
        <button
          onClick={() => onViewChange('calendar')}
          className={`
            flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium
            transition-all duration-200
            ${view === 'calendar'
              ? 'bg-schedule-upcoming text-white'
              : 'text-schedule-text-secondary'
            }
          `}
        >
          <LayoutGrid className="w-4 h-4" />
          Calendar
        </button>
        <button
          onClick={() => onViewChange('agenda')}
          className={`
            flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium
            transition-all duration-200
            ${view === 'agenda'
              ? 'bg-schedule-upcoming text-white'
              : 'text-schedule-text-secondary'
            }
          `}
        >
          <List className="w-4 h-4" />
          Agenda
        </button>
      </div>
    </div>
  );
}

// ============================================================================
// UTILITIES
// ============================================================================

function formatRelativeTime(date: Date): string {
  const now = new Date();
  const diffMs = date.getTime() - now.getTime();
  const diffMins = Math.round(diffMs / 60000);
  const diffHours = Math.round(diffMs / 3600000);
  const diffDays = Math.round(diffMs / 86400000);

  if (diffMs < 0) {
    // Past
    if (diffMins > -60) return `${Math.abs(diffMins)}m ago`;
    if (diffHours > -24) return `${Math.abs(diffHours)}h ago`;
    return `${Math.abs(diffDays)}d ago`;
  } else {
    // Future
    if (diffMins < 60) return `in ${diffMins}m`;
    if (diffHours < 24) return `in ${diffHours}h`;
    return `in ${diffDays}d`;
  }
}

// ============================================================================
// MAIN COMPONENT: ScheduleCalendar
// ============================================================================

interface ScheduleCalendarProps {
  schedules: Schedule[];
  // Add other props as needed
}

export default function ScheduleCalendar({ schedules }: ScheduleCalendarProps) {
  const [viewMode, setViewMode] = useState<ViewMode>('week');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [currentDate, setCurrentDate] = useState(new Date());
  const [selectedEvent, setSelectedEvent] = useState<CalendarEvent | null>(null);
  const [mobileView, setMobileView] = useState<'calendar' | 'agenda'>('calendar');
  const [isGenerating, setIsGenerating] = useState(false);

  // Filter schedules
  const filteredSchedules = useMemo(() => {
    return schedules.filter((s) => {
      if (statusFilter === 'active') return s.isActive;
      if (statusFilter === 'paused') return !s.isActive;
      return true;
    });
  }, [schedules, statusFilter]);

  // Convert schedules to calendar events (simplified - real impl would use cron-parser)
  const events = useMemo<CalendarEvent[]>(() => {
    return filteredSchedules
      .filter((s) => s.nextRun)
      .map((s) => ({
        id: `${s.id}-${s.nextRun?.toISOString()}`,
        scheduleId: s.id,
        schedule: s,
        date: s.nextRun!,
        status: 'upcoming' as RunStatus,
      }));
  }, [filteredSchedules]);

  // Stats
  const stats = useMemo(() => ({
    total: schedules.length,
    active: schedules.filter((s) => s.isActive).length,
    paused: schedules.filter((s) => !s.isActive).length,
    runningToday: events.filter((e) => {
      const today = new Date();
      return e.date.toDateString() === today.toDateString();
    }).length,
  }), [schedules, events]);

  const handleNavigate = (direction: 'prev' | 'next' | 'today') => {
    const newDate = new Date(currentDate);
    const offset = viewMode === 'month' ? 30 : viewMode === 'week' ? 7 : 1;

    if (direction === 'today') {
      setCurrentDate(new Date());
    } else if (direction === 'prev') {
      newDate.setDate(newDate.getDate() - offset);
      setCurrentDate(newDate);
    } else {
      newDate.setDate(newDate.getDate() + offset);
      setCurrentDate(newDate);
    }
  };

  const handleToggleActive = async (scheduleId: string, isActive: boolean) => {
    // API call would go here
    console.log('Toggle schedule', scheduleId, 'to', isActive);
  };

  const handleGenerateEpisode = async (scheduleId: string) => {
    setIsGenerating(true);
    // API call would go here
    await new Promise((resolve) => setTimeout(resolve, 2000));
    setIsGenerating(false);
  };

  return (
    <div className="h-screen flex flex-col bg-schedule-void text-schedule-text">
      {/* Stats Bar */}
      <StatsBar {...stats} />

      {/* Toolbar */}
      <Toolbar
        viewMode={viewMode}
        onViewModeChange={setViewMode}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
        currentDate={currentDate}
        onNavigate={handleNavigate}
        onCreateSchedule={() => console.log('Create schedule')}
      />

      {/* Mobile View Toggle */}
      <MobileViewToggle view={mobileView} onViewChange={setMobileView} />

      {/* Calendar */}
      <div className="flex-1 overflow-hidden">
        <WeekView
          currentDate={currentDate}
          events={events}
          onEventClick={setSelectedEvent}
          selectedEventId={selectedEvent?.id ?? null}
        />
      </div>

      {/* Side Panel */}
      <SidePanel
        event={selectedEvent}
        onClose={() => setSelectedEvent(null)}
        onToggleActive={handleToggleActive}
        onGenerateEpisode={handleGenerateEpisode}
        isGenerating={isGenerating}
      />
    </div>
  );
}

// ============================================================================
// CSS (Add to globals.css or component styles)
// ============================================================================

/*
@keyframes slide-in-right {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

@keyframes scale-in {
  from {
    transform: scale(0.95);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

.animate-slide-in-right {
  animation: slide-in-right 0.3s ease-out;
}

.animate-scale-in {
  animation: scale-in 0.2s ease-out;
}

// Add these custom colors to tailwind.config.js:
colors: {
  'schedule-void': '#0a0a0f',
  'schedule-surface': '#121218',
  'schedule-surface-2': '#1a1a24',
  'schedule-surface-3': '#252532',
  'schedule-border': '#2a2a36',
  'schedule-border-subtle': '#1f1f2a',
  'schedule-active': '#10b981',
  'schedule-active-glow': '#34d399',
  'schedule-paused': '#f59e0b',
  'schedule-completed': '#64748b',
  'schedule-upcoming': '#3b82f6',
  'schedule-running': '#8b5cf6',
  'schedule-text': '#f8fafc',
  'schedule-text-secondary': '#94a3b8',
  'schedule-text-muted': '#64748b',
}
*/
