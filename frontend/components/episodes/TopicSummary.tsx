/**
 * Topic Summary Component
 * Displays episode topics as clickable badges
 */

'use client';

import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import type { EpisodeTopic } from '@/lib/types/episode';
import { TopicResearchModal } from './TopicResearchModal';

interface TopicSummaryProps {
  topics: EpisodeTopic[];
}

export function TopicSummary({ topics }: TopicSummaryProps) {
  const [selectedTopic, setSelectedTopic] = useState<EpisodeTopic | null>(null);

  if (topics.length === 0) {
    return null;
  }

  return (
    <>
      <div data-testid="topic-summary">
        <h2 className="text-2xl font-bold mb-4">Topics</h2>

        <div className="flex flex-wrap gap-2">
          {topics.map((topic) => (
            <button
              key={topic.topicId}
              onClick={() => setSelectedTopic(topic)}
              className="inline-flex"
            >
              <Badge
                data-testid="topic-badge"
                variant="secondary"
                className="text-sm py-2 px-4 hover:bg-secondary/80 transition-colors cursor-pointer"
              >
                {topic.title}
              </Badge>
            </button>
          ))}
        </div>

        {/* Topic descriptions */}
        <div className="mt-4 space-y-3">
          {topics.map((topic) => (
            <div
              key={topic.topicId}
              className="bg-accent rounded-lg p-4 cursor-pointer hover:bg-accent/80 transition-colors"
              onClick={() => setSelectedTopic(topic)}
            >
              <h3 className="font-semibold mb-1">{topic.title}</h3>
              <p className="text-sm text-muted-foreground">{topic.description}</p>
              {topic.researchSources.length > 0 && (
                <p className="text-xs text-muted-foreground mt-2">
                  {topic.researchSources.length} research source
                  {topic.researchSources.length !== 1 ? 's' : ''}
                </p>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Topic Research Modal */}
      {selectedTopic && (
        <TopicResearchModal
          topic={selectedTopic}
          isOpen={Boolean(selectedTopic)}
          onClose={() => setSelectedTopic(null)}
        />
      )}
    </>
  );
}
