/**
 * NewsArticlesSection Component
 *
 * F093: Episode Segment Enhancement
 * Section displaying news segment articles.
 * Hidden if articles array is empty.
 */

import { Newspaper } from 'lucide-react';
import { NewsArticlePopover } from './NewsArticlePopover';
import type { NewsArticle } from '@/lib/types/episode';

interface NewsArticlesSectionProps {
  articles: NewsArticle[];
}

export function NewsArticlesSection({ articles }: NewsArticlesSectionProps) {
  // Hide section if no articles
  if (!articles || articles.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2" data-testid="news-articles-section">
      <div className="flex items-center gap-2 text-muted-foreground">
        <Newspaper className="h-4 w-4" />
        <span className="text-sm font-medium">Sources</span>
        <span className="text-xs">({articles.length})</span>
      </div>
      <div className="space-y-1 pl-6">
        {articles.map((article) => (
          <NewsArticlePopover key={article.articleId} article={article} />
        ))}
      </div>
    </div>
  );
}
