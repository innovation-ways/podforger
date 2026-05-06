'use client';

import { useState } from 'react';
import { Loader2, ExternalLink, ChevronDown, ChevronUp, AlertCircle } from 'lucide-react';
import Link from 'next/link';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { useScheduleHistory, useScheduleStats } from '@/lib/hooks/useSchedules';
import type { RunStatus, ScheduleRunHistoryRead } from '@/lib/api/notifications';
import { formatDistanceToNow, format } from 'date-fns';

interface RunHistoryTableProps {
  scheduleId: number;
  podcastId: number;
  defaultOpen?: boolean;
}

const STATUS_STYLES: Record<RunStatus, { label: string; variant: 'default' | 'secondary' | 'destructive' | 'outline'; className?: string }> = {
  success: { label: 'Success', variant: 'default', className: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400' },
  failed: { label: 'Failed', variant: 'destructive' },
  skipped_quota: { label: 'Skipped (Quota)', variant: 'secondary', className: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-400' },
  skipped_paused: { label: 'Skipped (Paused)', variant: 'outline' },
  running: { label: 'Running', variant: 'secondary', className: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400' },
};

function formatDuration(ms: number | null): string {
  if (!ms) return '-';
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
  return `${(ms / 60000).toFixed(1)}m`;
}

/**
 * Expandable run history table with stats summary
 */
export function RunHistoryTable({
  scheduleId,
  podcastId,
  defaultOpen = false,
}: RunHistoryTableProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const [statusFilter, setStatusFilter] = useState<RunStatus | 'all'>('all');

  const { data: historyData, isLoading: historyLoading } = useScheduleHistory(
    isOpen ? scheduleId : undefined,
    { status: statusFilter === 'all' ? undefined : statusFilter, limit: 10 }
  );

  const { data: statsData, isLoading: statsLoading } = useScheduleStats(
    isOpen ? scheduleId : undefined
  );

  const runs = historyData?.runs || [];
  const stats = statsData;

  return (
    <Collapsible open={isOpen} onOpenChange={setIsOpen}>
      <CollapsibleTrigger asChild>
        <Button variant="ghost" className="w-full justify-between p-4 h-auto">
          <span className="font-medium">Run History</span>
          <div className="flex items-center gap-2">
            {stats && (
              <span className="text-sm text-gray-500">
                {stats.total_runs} runs, {stats.success_rate}% success
              </span>
            )}
            {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </div>
        </Button>
      </CollapsibleTrigger>

      <CollapsibleContent>
        <div className="px-4 pb-4 space-y-4">
          {/* Stats Summary */}
          {statsLoading ? (
            <div className="flex justify-center py-4">
              <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
            </div>
          ) : stats ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-3">
                <div className="text-2xl font-bold">{stats.total_runs}</div>
                <div className="text-xs text-gray-500">Total Runs</div>
              </div>
              <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-3">
                <div className="text-2xl font-bold text-green-600 dark:text-green-400">
                  {stats.successful_runs}
                </div>
                <div className="text-xs text-gray-500">Successful</div>
              </div>
              <div className="bg-red-50 dark:bg-red-900/20 rounded-lg p-3">
                <div className="text-2xl font-bold text-red-600 dark:text-red-400">
                  {stats.failed_runs}
                </div>
                <div className="text-xs text-gray-500">Failed</div>
              </div>
              <div className="bg-purple-50 dark:bg-purple-900/20 rounded-lg p-3">
                <div className="text-2xl font-bold text-purple-600 dark:text-purple-400">
                  {stats.success_rate}%
                </div>
                <div className="text-xs text-gray-500">Success Rate</div>
              </div>
            </div>
          ) : null}

          {/* Filter */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-500">Filter:</span>
            <Select
              value={statusFilter}
              onValueChange={(value) => setStatusFilter(value as RunStatus | 'all')}
            >
              <SelectTrigger className="w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                <SelectItem value="success">Success</SelectItem>
                <SelectItem value="failed">Failed</SelectItem>
                <SelectItem value="skipped_quota">Skipped (Quota)</SelectItem>
                <SelectItem value="skipped_paused">Skipped (Paused)</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* History Table */}
          {historyLoading ? (
            <div className="flex justify-center py-8">
              <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
            </div>
          ) : runs.length === 0 ? (
            <div className="text-center py-8 text-gray-500 dark:text-gray-400">
              <p>No run history yet</p>
            </div>
          ) : (
            <div className="border rounded-lg overflow-hidden">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Time</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Duration</TableHead>
                    <TableHead>Episode</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {runs.map((run) => {
                    const statusStyle = STATUS_STYLES[run.run_status as RunStatus] || STATUS_STYLES.failed;
                    return (
                      <TableRow key={run.run_id}>
                        <TableCell>
                          <div>
                            <div className="font-medium">
                              {run.started_at ? formatDistanceToNow(new Date(run.started_at), { addSuffix: true }) : '-'}
                            </div>
                            <div className="text-xs text-gray-500">
                              {run.started_at ? format(new Date(run.started_at), 'MMM d, yyyy h:mm a') : '-'}
                            </div>
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="space-y-1">
                            <Badge
                              variant={statusStyle.variant}
                              className={statusStyle.className}
                            >
                              {statusStyle.label}
                            </Badge>
                            {run.error_message && (
                              <div className="flex items-start gap-1 text-xs text-red-600 dark:text-red-400">
                                <AlertCircle className="w-3 h-3 mt-0.5 flex-shrink-0" />
                                <span className="line-clamp-2">{run.error_message}</span>
                              </div>
                            )}
                          </div>
                        </TableCell>
                        <TableCell>{formatDuration(run.duration_ms)}</TableCell>
                        <TableCell>
                          {run.episode_id ? (
                            <Link
                              href={`/podcasts/${podcastId}/episodes/${run.episode_id}`}
                              className="inline-flex items-center gap-1 text-purple-600 dark:text-purple-400 hover:underline"
                            >
                              View
                              <ExternalLink className="w-3 h-3" />
                            </Link>
                          ) : (
                            <span className="text-gray-400">-</span>
                          )}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          )}

          {historyData && historyData.total > runs.length && (
            <p className="text-center text-sm text-gray-500">
              Showing {runs.length} of {historyData.total} runs
            </p>
          )}
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
}
