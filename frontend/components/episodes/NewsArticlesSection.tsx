/**
 * NewsArticlesSection Component
 *
 * F093: Episode Segment Enhancement
 * Section displaying news segment articles.
 * Hidden if articles array is empty.
 */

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
    <div className="space-y-1" data-testid="news-articles-section">
      {articles.map((article) => (
        <NewsArticlePopover key={article.articleId} article={article} />
      ))}
    </div>
  );
}
