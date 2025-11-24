/**
 * TopicCards Component
 * Displays episode topics with expandable research sources
 */

'use client';

import { useState } from 'react';
import { Sparkles, ExternalLink, ChevronDown, ChevronUp } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import type { components } from '@/src/types/api/episodes.generated';

type EpisodeTopicResponse = components['schemas']['EpisodeTopicResponse'];

interface TopicCardsProps {
  topics: EpisodeTopicResponse[];
}

export function TopicCards({ topics }: TopicCardsProps) {
  const [expandedTopicId, setExpandedTopicId] = useState<number | null>(null);

  if (topics.length === 0) {
    return null;
  }

  const toggleTopic = (topicId: number) => {
    setExpandedTopicId(expandedTopicId === topicId ? null : topicId);
  };

  return (
    <div data-testid="topics-section" className="mb-8">
      <div className="flex items-center gap-2 mb-4">
        <Sparkles className="h-6 w-6 text-primary" />
        <h2 className="text-2xl font-bold">Topics Covered</h2>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {topics.map((topic) => {
          const isExpanded = expandedTopicId === topic.topicId;
          const hasResearchSources = topic.researchSources && topic.researchSources.length > 0;

          return (
            <div
              key={topic.topicId}
              data-testid={`topic-card-${topic.topicId}`}
              className="bg-card border rounded-lg overflow-hidden transition-all hover:shadow-md"
            >
              {/* Gradient Top Accent - Sonic Noir theme */}
              <div className="h-1 bg-gradient-to-r from-primary/70 via-primary to-primary/70" />

              <div className="p-5">
                {/* Topic Header */}
                <div className="mb-3">
                  <h3 className="text-lg font-semibold mb-2 group-hover:text-primary transition-colors">
                    {topic.title}
                  </h3>

                  {/* Topic Metadata */}
                  <div className="flex flex-wrap items-center gap-2">
                    {topic.topicSource && (
                      <Badge variant="outline" className="text-xs">
                        {topic.topicSource === 'llm' ? 'AI Generated' : topic.topicSource === 'manual' ? 'Manual' : 'Search'}
                      </Badge>
                    )}
                    {topic.relevanceScore !== null && topic.relevanceScore !== undefined && (
                      <Badge variant="secondary" className="text-xs">
                        Relevance: {topic.relevanceScore}%
                      </Badge>
                    )}
                    {topic.sourceArticleCount > 0 && (
                      <Badge variant="secondary" className="text-xs">
                        {topic.sourceArticleCount} {topic.sourceArticleCount === 1 ? 'Article' : 'Articles'}
                      </Badge>
                    )}
                  </div>
                </div>

                {/* Topic Description */}
                {topic.description && (
                  <p className="text-sm text-muted-foreground mb-4">
                    {topic.description}
                  </p>
                )}

                {/* Research Sources Toggle */}
                {hasResearchSources && (
                  <div>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="w-full justify-between px-0 hover:bg-transparent"
                      onClick={() => toggleTopic(topic.topicId)}
                      data-testid={`show-sources-topic-${topic.topicId}`}
                    >
                      <span className="text-sm font-medium">
                        Show {topic.researchSources.length} Research {topic.researchSources.length === 1 ? 'Source' : 'Sources'}
                      </span>
                      {isExpanded ? (
                        <ChevronUp className="h-4 w-4" />
                      ) : (
                        <ChevronDown className="h-4 w-4" />
                      )}
                    </Button>

                    {/* Expandable Research Sources */}
                    {isExpanded && (
                      <div
                        data-testid={`research-sources-topic-${topic.topicId}`}
                        className="mt-3 space-y-2 animate-in slide-in-from-top-2 duration-200"
                      >
                        {topic.researchSources.map((source) => (
                          <a
                            key={source.sourceId}
                            href={source.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            data-testid={`research-source-${source.sourceId}`}
                            className="flex items-start gap-3 p-3 bg-muted/50 rounded-lg hover:bg-muted transition-colors group"
                          >
                            <ExternalLink className="h-4 w-4 text-muted-foreground group-hover:text-primary mt-0.5 flex-shrink-0" />
                            <div className="flex-1 min-w-0">
                              <div className="font-medium text-sm mb-1 group-hover:text-primary transition-colors">
                                {source.title}
                              </div>
                              {source.description && (
                                <p className="text-xs text-muted-foreground line-clamp-2">
                                  {source.description}
                                </p>
                              )}
                              {source.retrievedAt && (
                                <div className="text-xs text-muted-foreground mt-1">
                                  Retrieved: {new Date(source.retrievedAt).toLocaleDateString('en-US', {
                                    year: 'numeric',
                                    month: 'short',
                                    day: 'numeric',
                                  })}
                                </div>
                              )}
                            </div>
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* No Research Sources Message */}
                {!hasResearchSources && (
                  <p className="text-sm text-muted-foreground italic">
                    No research sources available
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
