/**
 * PodcastHeader Component (F058)
 *
 * Displays podcast header with cover image, title, description
 * Toggles between view and edit modes
 */

'use client';

import { Mic, Edit, Save, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import type { Podcast } from '@/lib/types/wizard';

interface PodcastHeaderProps {
  podcast: Podcast;
  isEditMode: boolean;
  onToggleEdit: () => void;
}

export function PodcastHeader({ podcast, isEditMode, onToggleEdit }: PodcastHeaderProps) {
  return (
    <header className="p-6 border-b border-slate-200 dark:border-slate-800 bg-gradient-to-r from-purple-50 to-pink-50 dark:from-purple-950/20 dark:to-pink-950/20">
      <div className="flex items-start gap-6">
        {/* Cover Image */}
        <div className="flex-shrink-0">
          <div className="w-32 h-32 rounded-lg shadow-md overflow-hidden bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center">
            {podcast.coverImageUrl ? (
              <img
                src={podcast.coverImageUrl}
                alt={podcast.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <Mic className="w-16 h-16 text-white" />
            )}
          </div>
        </div>

        {/* Metadata */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <h1 className="text-3xl font-bold text-slate-900 dark:text-white mb-2">
                {podcast.title}
              </h1>
              <p className="text-slate-600 dark:text-slate-400 mb-3">
                {podcast.description || 'No description provided'}
              </p>

              {/* Status and Language Badges */}
              <div className="flex items-center gap-3">
                <Badge
                  variant={podcast.status === 'active' ? 'default' : 'secondary'}
                  className="capitalize"
                >
                  {podcast.status}
                </Badge>
                {podcast.language && (
                  <span className="text-sm text-slate-500 dark:text-slate-400">
                    {podcast.language.toUpperCase()}
                  </span>
                )}
                {podcast.episodeStats && (
                  <span className="text-sm text-slate-500 dark:text-slate-400">
                    {podcast.episodeStats.total} episodes
                  </span>
                )}
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex-shrink-0">
              {isEditMode ? (
                <div className="flex gap-2">
                  <Button
                    onClick={onToggleEdit}
                    variant="outline"
                    size="sm"
                  >
                    <X className="w-4 h-4 mr-2" />
                    Cancel
                  </Button>
                  <Button
                    onClick={() => {
                      // Save logic will be implemented
                      console.log('Save changes');
                      onToggleEdit();
                    }}
                    className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                    size="sm"
                  >
                    <Save className="w-4 h-4 mr-2" />
                    Save Changes
                  </Button>
                </div>
              ) : (
                <Button
                  onClick={onToggleEdit}
                  variant="outline"
                  size="sm"
                >
                  <Edit className="w-4 h-4 mr-2" />
                  Edit
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
