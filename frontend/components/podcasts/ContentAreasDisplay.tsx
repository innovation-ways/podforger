/**
 * ContentAreasDisplay Component
 *
 * Displays selected content areas for a podcast with Spotify-inspired design.
 */

'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { FolderOpen, Cpu, TrendingUp, Flower, Home, HeartPulse, Briefcase, Tag } from 'lucide-react';
import { Podcast } from '@/lib/types/wizard';
import { MOCK_CONTENT_AREAS } from '@/lib/mock-data/podcasts-module';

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
  const selectedContentAreas = MOCK_CONTENT_AREAS.filter(ca =>
    podcast.contentAreaIds.includes(ca.contentAreaId)
  );

  const getIcon = (iconName?: string) => {
    if (!iconName) return FolderOpen;
    return iconMap[iconName] || FolderOpen;
  };

  return (
    <Card data-testid="content-areas-display" className="sonic-card border-border">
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
      <CardContent>
        {selectedContentAreas.length > 0 ? (
          <div className="space-y-4">
            {/* Content area tags */}
            <div className="flex flex-wrap gap-2">
              {selectedContentAreas.map(contentArea => {
                const Icon = getIcon(contentArea.iconName);
                return (
                  <Badge
                    key={contentArea.contentAreaId}
                    data-testid="content-area-badge"
                    variant="secondary"
                    className="flex items-center gap-2 px-4 py-2 bg-primary/10 text-primary border border-primary/20 hover:bg-primary/20 transition-colors"
                  >
                    <Icon className="w-4 h-4" />
                    {contentArea.name}
                  </Badge>
                );
              })}
            </div>

            {/* Content area descriptions */}
            <div className="space-y-3">
              {selectedContentAreas.map(contentArea => (
                <div
                  key={contentArea.contentAreaId}
                  className="p-4 rounded-xl bg-secondary/30 border border-border hover:border-primary/30 transition-colors"
                >
                  <div className="flex items-center gap-3 mb-2">
                    {(() => {
                      const Icon = getIcon(contentArea.iconName);
                      return <Icon className="w-4 h-4 text-primary" />;
                    })()}
                    <p className="font-medium text-foreground">
                      {contentArea.name}
                    </p>
                  </div>
                  <p className="text-body-sm text-muted-foreground">
                    {contentArea.description}
                  </p>
                </div>
              ))}
            </div>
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
