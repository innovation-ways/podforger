/**
 * TopicsOverview Component (F058 Phase 2)
 *
 * Expandable cards showing episode topics and research sources
 * Features: Expand/collapse, source links, manual/auto indicators
 */

'use client';

import { useState } from 'react';
import { ChevronDown, ChevronUp, Link as LinkIcon, BookOpen } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import type { EpisodeTopic } from '@/lib/types/episode';

interface TopicsOverviewProps {
  topics: EpisodeTopic[];
}

export function TopicsOverview({ topics }: TopicsOverviewProps) {
  const [expandedTopics, setExpandedTopics] = useState<Set<number>>(new Set());

  const toggleTopic = (topicId: number) => {
    setExpandedTopics((prev: Set<number>) => {
      const newSet = new Set(prev);
      if (newSet.has(topicId)) {
        newSet.delete(topicId);
      } else {
        newSet.add(topicId);
      }
      return newSet;
    });
  };

  if (topics.length === 0) {
    return (
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
          Topics Covered
        </h3>
        <Card>
          <CardContent className="p-6 text-center">
            <BookOpen className="w-10 h-10 mx-auto mb-2 text-slate-300 dark:text-slate-700" />
            <p className="text-sm text-slate-500 dark:text-slate-400">
              No topics available
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
        Topics Covered ({topics.length})
      </h3>

      <div className="space-y-2">
        {topics.map((topic) => {
          const isExpanded = expandedTopics.has(topic.topicId);

          return (
            <Card
              key={topic.topicId}
              className="overflow-hidden"
              data-testid={`topic-card-${topic.topicId}`}
            >
              <CardContent className="p-4">
                {/* Topic Header */}
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h4 className="font-medium text-slate-900 dark:text-white">
                        {topic.title}
                      </h4>
                      {topic.topicSource === 'manual' && (
                        <Badge variant="secondary" className="text-xs">
                          Manual
                        </Badge>
                      )}
                    </div>
                    <p className="text-sm text-slate-600 dark:text-slate-400">
                      {topic.description}
                    </p>
                  </div>

                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => toggleTopic(topic.topicId)}
                    className="flex-shrink-0"
                  >
                    {isExpanded ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                  </Button>
                </div>

                {/* Research Sources (Expandable) */}
                {isExpanded && topic.researchSources.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700">
                    <p className="text-xs font-medium text-slate-700 dark:text-slate-300 mb-2">
                      Research Sources ({topic.researchSources.length})
                    </p>
                    <div className="space-y-2">
                      {topic.researchSources.map((source) => (
                        <a
                          key={source.sourceId}
                          href={source.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-start gap-2 p-2 rounded-md hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors group"
                        >
                          <LinkIcon className="w-4 h-4 flex-shrink-0 text-slate-400 group-hover:text-purple-600 mt-0.5" />
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-slate-900 dark:text-white group-hover:text-purple-600 truncate">
                              {source.title}
                            </p>
                            <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                              {source.url}
                            </p>
                          </div>
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                {isExpanded && topic.researchSources.length === 0 && (
                  <p className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700 text-xs text-slate-500 dark:text-slate-400">
                    No research sources available
                  </p>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
