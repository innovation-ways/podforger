/**
 * ContentAreasDisplay Component
 *
 * Displays selected content areas for a podcast with Spotify-inspired design.
 * Shows badges with hover tooltips for descriptions.
 * Uses real API data via useContentAreas hook.
 */

'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { FolderOpen, Cpu, TrendingUp, Flower, Home, HeartPulse, Briefcase, Tag, Loader2 } from 'lucide-react';
import { Podcast } from '@/lib/types/wizard';
import { useContentAreas } from '@/lib/hooks/useContentAreas';

interface ContentAreasDisplayProps {
  podcast: Podcast;
}

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  cpu: Cpu,
  'trending-up': TrendingUp,
  flower: Flower,
  home: Home,
  'heart-pulse': HeartPulse,
  briefcase: Briefcase,
};

export function ContentAreasDisplay({ podcast }: ContentAreasDisplayProps) {
  // Fetch real content areas from API
  const { data: allContentAreas, isLoading } = useContentAreas();

  // Filter to only the podcast's selected content areas
  const selectedContentAreas = (allContentAreas ?? []).filter(ca =>
    podcast.contentAreaIds.includes(ca.contentAreaId)
  );

  const getIcon = (iconName?: string) => {
    if (!iconName) return FolderOpen;
    return iconMap[iconName] || FolderOpen;
  };

  return (
    <Card data-testid="content-areas-display" className="sonic-card border-border overflow-visible">
      <CardHeader className="pb-4">
        <CardTitle className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10">
            <Tag className="w-5 h-5 text-primary" />
          </div>
          <span className="text-display-sm">Content Areas</span>
          <Badge variant="secondary" className="ml-auto">
            {selectedContentAreas.length} selected
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="overflow-visible">
        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-primary" />
          </div>
        ) : selectedContentAreas.length > 0 ? (
          <TooltipProvider delayDuration={300}>
            <div className="flex flex-wrap gap-2 overflow-visible">
              {selectedContentAreas.map(contentArea => {
                const Icon = getIcon(contentArea.iconName);
                return (
                  <Tooltip key={contentArea.contentAreaId}>
                    <TooltipTrigger asChild>
                      <Badge
                        data-testid="content-area-badge"
                        variant="secondary"
                        className="flex items-center gap-2 px-4 py-2 bg-primary/10 text-primary border border-primary/20 hover:bg-primary/20 transition-colors cursor-help"
                      >
                        <Icon className="w-4 h-4" />
                        {contentArea.name}
                      </Badge>
                    </TooltipTrigger>
                    <TooltipContent
                      side="top"
                      sideOffset={8}
                      className="max-w-sm bg-popover border-border text-foreground z-50 shadow-lg"
                    >
                      <p className="text-sm">{contentArea.description}</p>
                    </TooltipContent>
                  </Tooltip>
                );
              })}
            </div>
          </TooltipProvider>
        ) : podcast.contentAreaIds.length > 0 ? (
          <div className="text-center py-8">
            <Loader2 className="w-8 h-8 animate-spin text-muted-foreground/50 mx-auto mb-3" />
            <p className="text-body-sm text-muted-foreground">
              Loading content areas...
            </p>
          </div>
        ) : (
          <div className="text-center py-8">
            <FolderOpen className="w-12 h-12 text-muted-foreground/50 mx-auto mb-3" />
            <p className="text-body-sm text-muted-foreground">
              No content areas selected
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
