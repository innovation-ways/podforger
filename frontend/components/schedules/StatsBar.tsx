/**
 * StatsBar Component for F099: Schedule Calendar View
 *
 * Displays schedule statistics: Total, Active, Paused, and Running Today counts.
 */
'use client';

import { Radio, Pause, Zap } from 'lucide-react';

export interface StatsBarProps {
  total: number;
  active: number;
  paused: number;
  runningToday: number;
}

interface StatPillProps {
  label: string;
  value: number;
  variant: 'default' | 'active' | 'paused';
  icon?: React.ReactNode;
}

function StatPill({ label, value, variant, icon }: StatPillProps) {
  const variantStyles = {
    default: 'bg-secondary border-border text-foreground',
    active: 'bg-emerald-500/10 border-emerald-500/20 text-emerald-500',
    paused: 'bg-amber-500/10 border-amber-500/20 text-amber-500',
  };

  return (
    <div
      className={`
        flex items-center gap-2 px-4 py-2 rounded-full border
        ${variantStyles[variant]}
        transition-all duration-200 hover:scale-105
      `}
    >
      {icon && <span className="opacity-80">{icon}</span>}
      <span className="text-2xl font-bold tabular-nums">{value}</span>
      <span className="text-xs uppercase tracking-wider opacity-70">{label}</span>
    </div>
  );
}

export function StatsBar({ total, active, paused, runningToday }: StatsBarProps) {
  return (
    <div className="flex items-center gap-6 px-6 py-4 bg-card border-b border-border">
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
      <div className="h-8 w-px bg-border" />

      {/* Today's Schedule */}
      <div className="flex items-center gap-3">
        <div className="flex items-center justify-center w-10 h-10 rounded-xl bg-blue-500/10 border border-blue-500/20">
          <Zap className="w-5 h-5 text-blue-500" />
        </div>
        <div>
          <p className="text-xs text-muted-foreground uppercase tracking-wider font-medium">
            Running Today
          </p>
          <p className="text-xl font-semibold text-foreground tabular-nums">
            {runningToday}
          </p>
        </div>
      </div>
    </div>
  );
}

export default StatsBar;
