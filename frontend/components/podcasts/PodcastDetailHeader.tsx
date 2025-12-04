/**
 * PodcastDetailHeader Component
 * Displays podcast cover image, title, description, status, and action buttons
 */

'use client';

import Image from 'next/image';
import { useRouter } from 'next/navigation';
import { Podcast } from '@/lib/types/wizard';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Pencil, Archive, Trash2, RotateCcw, Settings, Calendar } from 'lucide-react';
import { getCoverImageUrl } from '@/lib/utils/cover-image';

interface PodcastDetailHeaderProps {
  podcast: Podcast;
  onArchive: () => void;
  onActivate: () => void;
  onDelete: () => void;
}

export function PodcastDetailHeader({
  podcast,
  onArchive,
  onActivate,
  onDelete,
}: PodcastDetailHeaderProps) {
  const router = useRouter();

  return (
    <div
      data-testid="podcast-detail-header"
      className="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 mb-6"
    >
      <div className="flex flex-col md:flex-row gap-6">
        {/* Cover Image */}
        <div className="flex-shrink-0">
          {getCoverImageUrl(podcast.coverImageUrl) ? (
            <img
              src={getCoverImageUrl(podcast.coverImageUrl)!}
              alt={podcast.title}
              width={200}
              height={200}
              className="rounded-lg object-cover w-[200px] h-[200px]"
              data-testid="podcast-cover-image"
            />
          ) : (
            <div
              className="w-[200px] h-[200px] bg-gradient-to-br from-purple-500 to-pink-500 rounded-lg flex items-center justify-center"
              data-testid="podcast-cover-placeholder"
            >
              <span className="text-white text-4xl font-bold">
                {podcast.title.charAt(0).toUpperCase()}
              </span>
            </div>
          )}
        </div>

        {/* Podcast Info */}
        <div className="flex-1">
          <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <h1
                  data-testid="podcast-title"
                  className="text-3xl font-bold text-gray-900 dark:text-white"
                >
                  {podcast.title}
                </h1>
                <Badge
                  data-testid="status-badge"
                  variant={podcast.status === 'active' ? 'default' : 'secondary'}
                  className={
                    podcast.status === 'active'
                      ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
                      : 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                  }
                >
                  {podcast.status === 'active' ? 'Active' : 'Archived'}
                </Badge>
              </div>

              <p
                data-testid="podcast-description"
                className="text-gray-600 dark:text-gray-300 mb-4"
              >
                {podcast.description}
              </p>

              <div className="flex flex-wrap gap-2 text-sm text-gray-500 dark:text-gray-400">
                <span>Language: {podcast.language.toUpperCase()}</span>
                <span>•</span>
                <span>
                  Created: {new Date(podcast.createdDate).toLocaleDateString()}
                </span>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-col gap-2 md:ml-4">
              <Button
                data-testid="edit-podcast-button"
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/edit`)}
                variant="default"
                size="sm"
                className="w-full md:w-auto"
              >
                <Pencil className="w-4 h-4 mr-2" />
                Edit Podcast
              </Button>

              <Button
                data-testid="schedules-button"
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/settings?tab=schedules`)}
                variant="outline"
                size="sm"
                className="w-full md:w-auto"
              >
                <Calendar className="w-4 h-4 mr-2" />
                Schedules
              </Button>

              {podcast.status === 'active' ? (
                <Button
                  data-testid="archive-podcast-button"
                  onClick={onArchive}
                  variant="outline"
                  size="sm"
                  className="w-full md:w-auto"
                >
                  <Archive className="w-4 h-4 mr-2" />
                  Archive
                </Button>
              ) : (
                <Button
                  data-testid="activate-podcast-button"
                  onClick={onActivate}
                  variant="outline"
                  size="sm"
                  className="w-full md:w-auto"
                >
                  <RotateCcw className="w-4 h-4 mr-2" />
                  Activate
                </Button>
              )}

              <Button
                data-testid="delete-podcast-button"
                onClick={onDelete}
                variant="destructive"
                size="sm"
                className="w-full md:w-auto"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                Delete
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
