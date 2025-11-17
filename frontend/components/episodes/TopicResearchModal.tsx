/**
 * Topic Research Modal Component
 * Displays topic details and research sources
 */

'use client';

import { ExternalLink } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import type { EpisodeTopic } from '@/lib/types/episode';

interface TopicResearchModalProps {
  topic: EpisodeTopic;
  isOpen: boolean;
  onClose: () => void;
}

export function TopicResearchModal({
  topic,
  isOpen,
  onClose,
}: TopicResearchModalProps) {
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent
        data-testid="topic-research-modal"
        className="max-w-3xl max-h-[80vh] overflow-y-auto"
      >
        <DialogHeader>
          <DialogTitle>{topic.title}</DialogTitle>
          <DialogDescription>{topic.description}</DialogDescription>
        </DialogHeader>

        {/* Research Sources */}
        {topic.researchSources.length > 0 && (
          <div className="space-y-4">
            <h4 className="font-semibold">Research Sources</h4>

            <div className="space-y-3">
              {topic.researchSources.map((source) => (
                <a
                  key={source.sourceId}
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block bg-accent rounded-lg p-4 hover:bg-accent/80 transition-colors group"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <h5 className="font-medium mb-1 group-hover:text-primary transition-colors">
                        {source.title}
                      </h5>
                      <p className="text-sm text-muted-foreground mb-2">
                        {source.description}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Retrieved:{' '}
                        {new Date(source.retrievedAt).toLocaleDateString('en-US', {
                          year: 'numeric',
                          month: 'short',
                          day: 'numeric',
                        })}
                      </p>
                    </div>
                    <ExternalLink className="w-4 h-4 text-muted-foreground group-hover:text-primary transition-colors flex-shrink-0 mt-1" />
                  </div>
                </a>
              ))}
            </div>
          </div>
        )}

        {/* No sources message */}
        {topic.researchSources.length === 0 && (
          <div className="text-center py-6">
            <p className="text-sm text-muted-foreground">
              No research sources available for this topic
            </p>
          </div>
        )}

        {/* Close Button */}
        <div className="flex justify-end pt-4">
          <Button onClick={onClose} variant="outline">
            Close
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
