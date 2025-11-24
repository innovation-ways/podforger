/**
 * Source Articles Section Component
 * Displays list of RSS articles used in episode
 */

'use client';

import { ExternalLink, Newspaper } from 'lucide-react';
import type { SourceArticle } from '@/lib/types/episode';

interface SourceArticlesSectionProps {
  articles: SourceArticle[];
}

export function SourceArticlesSection({ articles }: SourceArticlesSectionProps) {
  if (articles.length === 0) {
    return null;
  }

  return (
    <div data-testid="source-articles-section">
      <h2 className="text-2xl font-bold mb-4">Source Articles</h2>

      <div className="grid gap-4 md:grid-cols-2">
        {articles.map((article, index) => (
          <a
            key={article.article_id ?? `article-${index}`}
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            className="block bg-card border rounded-lg p-4 hover:bg-accent transition-colors group"
            data-testid={`article-${article.article_id}`}
          >
            {/* Article Header */}
            <div className="flex items-start justify-between gap-3 mb-3">
              <div className="flex items-start gap-3 flex-1 min-w-0">
                <div className="bg-accent rounded-lg p-2 flex-shrink-0">
                  <Newspaper className="w-4 h-4 text-primary" />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold mb-1 line-clamp-2 group-hover:text-primary transition-colors">
                    {article.title}
                  </h3>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="font-medium">{article.rss_source?.name || 'Unknown Source'}</span>
                    <span>•</span>
                    <time>
                      {new Date(article.published_at).toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                      })}
                    </time>
                  </div>
                </div>
              </div>
              <ExternalLink className="w-4 h-4 text-muted-foreground group-hover:text-primary transition-colors flex-shrink-0" />
            </div>

            {/* Article Summary */}
            <p className="text-sm text-muted-foreground line-clamp-3">
              {article.summary}
            </p>
          </a>
        ))}
      </div>
    </div>
  );
}
