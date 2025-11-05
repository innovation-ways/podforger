/**
 * EpisodeListFilters Component
 * Filter and sort controls for episode list
 */

'use client';

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import type { EpisodeStatus } from '@/lib/types/episode';

interface EpisodeListFiltersProps {
  selectedStatus: EpisodeStatus | 'all';
  onStatusChange: (status: EpisodeStatus | 'all') => void;
  selectedSort: 'date_desc' | 'date_asc';
  onSortChange: (sort: 'date_desc' | 'date_asc') => void;
}

export function EpisodeListFilters({
  selectedStatus,
  onStatusChange,
  selectedSort,
  onSortChange,
}: EpisodeListFiltersProps) {
  return (
    <div className="flex flex-col sm:flex-row gap-4 mb-6">
      {/* Status Filter */}
      <div className="flex-1">
        <Select value={selectedStatus} onValueChange={(value) => onStatusChange(value as EpisodeStatus | 'all')}>
          <SelectTrigger data-testid="status-filter" className="w-full sm:w-[200px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Episodes</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="generating_content">Generating Content</SelectItem>
            <SelectItem value="generating_topics">Generating Topics</SelectItem>
            <SelectItem value="writing_script">Writing Script</SelectItem>
            <SelectItem value="generating_audio">Generating Audio</SelectItem>
            <SelectItem value="processing_audio">Processing Audio</SelectItem>
            <SelectItem value="concatenating_audio">Finalizing</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Sort Selector */}
      <div className="flex-1">
        <Select value={selectedSort} onValueChange={(value) => onSortChange(value as 'date_desc' | 'date_asc')}>
          <SelectTrigger data-testid="sort-selector" className="w-full sm:w-[200px]">
            <SelectValue placeholder="Sort by" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="date_desc">Newest First</SelectItem>
            <SelectItem value="date_asc">Oldest First</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
