/**
 * EpisodeStatistics Component
 *
 * Displays episode statistics with Spotify-inspired design.
 * Shows Total Episodes and Public Episodes (completed, is_public=true, is_active=true)
 */

'use client';

import { useRouter } from 'next/navigation';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { BarChart3, Globe, Eye, Play, ArrowRight } from 'lucide-react';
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

  // Calculate public episodes count (use publicCount if available, otherwise use published as fallback)
  // Public = completed episodes where is_public=true and podcast.is_active=true
  const publicCount = (stats as { publicCount?: number }).publicCount ?? stats.published;

  const statisticsItems = [
    {
      label: 'Total Episodes',
      value: stats.total,
      icon: BarChart3,
      color: 'text-primary',
      bgColor: 'bg-primary/10',
      borderColor: 'border-primary/20',
      description: 'All generated episodes',
    },
    {
      label: 'Public',
      value: publicCount,
      icon: Globe,
      color: 'text-green-500',
      bgColor: 'bg-green-500/10',
      borderColor: 'border-green-500/20',
      description: 'Visible in public library',
    },
  ];

  return (
    <Card data-testid="episode-statistics" className="sonic-card border-border">
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-primary/10">
              <BarChart3 className="w-5 h-5 text-primary" />
            </div>
            <span className="text-display-sm">Episodes</span>
          </div>
          <Button
            data-testid="view-episodes-button"
            onClick={() => router.push(`/podcasts/${podcast.podcastId}/episodes`)}
            variant="ghost"
            size="sm"
            className="text-primary hover:text-primary hover:bg-primary/10 gap-2"
          >
            <Eye className="w-4 h-4" />
            View All
            <ArrowRight className="w-4 h-4" />
          </Button>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Statistics Grid */}
        <div className="grid grid-cols-2 gap-4">
          {statisticsItems.map(item => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className={`
                  relative overflow-hidden rounded-xl p-6
                  ${item.bgColor} border ${item.borderColor}
                  transition-all duration-300 hover:scale-[1.02]
                  group cursor-pointer
                `}
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/episodes`)}
              >
                {/* Icon */}
                <div className="flex items-center gap-3 mb-4">
                  <Icon className={`w-5 h-5 ${item.color}`} />
                  <span className="text-body-sm text-muted-foreground">
                    {item.label}
                  </span>
                </div>

                {/* Value */}
                <p className={`text-display-md font-bold ${item.color}`}>
                  {item.value}
                </p>

                {/* Description */}
                <p className="text-body-sm text-muted-foreground mt-1">
                  {item.description}
                </p>

                {/* Hover glow effect */}
                <div className={`
                  absolute inset-0 opacity-0 group-hover:opacity-100
                  transition-opacity duration-500
                  bg-gradient-to-br from-transparent to-current
                  ${item.color} pointer-events-none
                `} style={{ opacity: 0.05 }} />
              </div>
            );
          })}
        </div>

        {/* Quick Action */}
        {stats.total === 0 ? (
          <div className="p-4 rounded-xl bg-primary/5 border border-primary/20">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-full bg-primary/10">
                <Play className="w-5 h-5 text-primary" />
              </div>
              <div className="flex-1">
                <p className="text-body-md text-foreground font-medium">
                  No episodes yet
                </p>
                <p className="text-body-sm text-muted-foreground">
                  Generate your first episode to get started!
                </p>
              </div>
              <Button
                onClick={() => router.push(`/podcasts/${podcast.podcastId}/episodes`)}
                size="sm"
                className="bg-primary hover:bg-primary/90"
              >
                Generate
              </Button>
            </div>
          </div>
        ) : (
          <div className="p-4 rounded-xl bg-secondary/50 border border-border">
            <p className="text-body-sm text-muted-foreground">
              {stats.total} {stats.total === 1 ? 'episode' : 'episodes'} generated
              {publicCount > 0 && (
                <span className="text-primary ml-1">
                  ({publicCount} public)
                </span>
              )}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
