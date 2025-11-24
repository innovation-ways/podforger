/**
 * EpisodeStatistics Component
 * Displays episode statistics and navigation to episodes page
 */

'use client';

import { useRouter } from 'next/navigation';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { BarChart3, CheckCircle, FileText, Loader2, Eye } from 'lucide-react';
import { Podcast } from '@/lib/types/wizard';

interface EpisodeStatisticsProps {
  podcast: Podcast;
}

export function EpisodeStatistics({ podcast }: EpisodeStatisticsProps) {
  const router = useRouter();
  const stats = podcast.episodeStats;

  if (!stats) {
    return null;
  }

  const statisticsItems = [
    {
      label: 'Total Episodes',
      value: stats.total,
      icon: BarChart3,
      color: 'text-blue-600 dark:text-blue-400',
      bgColor: 'bg-blue-100 dark:bg-blue-900',
    },
    {
      label: 'Published',
      value: stats.published,
      icon: CheckCircle,
      color: 'text-green-600 dark:text-green-400',
      bgColor: 'bg-green-100 dark:bg-green-900',
    },
    {
      label: 'Draft',
      value: stats.draft,
      icon: FileText,
      color: 'text-yellow-600 dark:text-yellow-400',
      bgColor: 'bg-yellow-100 dark:bg-yellow-900',
    },
    {
      label: 'Generating',
      value: stats.generating,
      icon: Loader2,
      color: 'text-purple-600 dark:text-purple-400',
      bgColor: 'bg-purple-100 dark:bg-purple-900',
    },
  ];

  return (
    <Card data-testid="episode-statistics">
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-5 h-5" />
            Episodes
          </div>
          <Button
            data-testid="view-episodes-button"
            onClick={() => router.push(`/podcasts/${podcast.podcastId}/episodes`)}
            variant="outline"
            size="sm"
          >
            <Eye className="w-4 h-4 mr-2" />
            View All Episodes
          </Button>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {statisticsItems.map(item => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className="flex flex-col items-center p-4 bg-gray-50 dark:bg-gray-700 rounded-lg"
              >
                <div className={`${item.bgColor} p-3 rounded-full mb-2`}>
                  <Icon className={`w-6 h-6 ${item.color}`} />
                </div>
                <p className="text-2xl font-bold text-gray-900 dark:text-white">
                  {item.value}
                </p>
                <p className="text-xs text-gray-600 dark:text-gray-300 text-center">
                  {item.label}
                </p>
              </div>
            );
          })}
        </div>

        {/* Summary message */}
        <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
          <p className="text-sm text-gray-700 dark:text-gray-300">
            {stats.total === 0 ? (
              <>No episodes generated yet. Create your first episode to get started!</>
            ) : (
              <>
                You have {stats.total} {stats.total === 1 ? 'episode' : 'episodes'} total.
                {stats.generating > 0 && (
                  <> {stats.generating} currently generating...</>
                )}
              </>
            )}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
