/**
 * ContentAreasDisplay Component
 * Displays selected content areas for a podcast
 */

'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { FolderOpen, Cpu, TrendingUp, Flower, Home, HeartPulse, Briefcase } from 'lucide-react';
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
    <Card data-testid="content-areas-display">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FolderOpen className="w-5 h-5" />
          Content Areas
        </CardTitle>
      </CardHeader>
      <CardContent>
        {selectedContentAreas.length > 0 ? (
          <div className="space-y-3">
            <p className="text-sm text-gray-600 dark:text-gray-300 mb-3">
              Selected {selectedContentAreas.length} of 5 content areas
            </p>
            <div className="flex flex-wrap gap-2">
              {selectedContentAreas.map(contentArea => {
                const Icon = getIcon(contentArea.iconName);
                return (
                  <Badge
                    key={contentArea.contentAreaId}
                    data-testid="content-area-badge"
                    variant="secondary"
                    className="flex items-center gap-2 px-3 py-1.5 bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200"
                  >
                    <Icon className="w-4 h-4" />
                    {contentArea.name}
                  </Badge>
                );
              })}
            </div>

            {/* Content area descriptions */}
            <div className="mt-4 space-y-2">
              {selectedContentAreas.map(contentArea => (
                <div
                  key={contentArea.contentAreaId}
                  className="text-sm p-2 bg-gray-50 dark:bg-gray-700 rounded"
                >
                  <p className="font-medium text-gray-900 dark:text-white">
                    {contentArea.name}
                  </p>
                  <p className="text-xs text-gray-600 dark:text-gray-300">
                    {contentArea.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-gray-500 dark:text-gray-400">
            No content areas selected
          </p>
        )}
      </CardContent>
    </Card>
  );
}
