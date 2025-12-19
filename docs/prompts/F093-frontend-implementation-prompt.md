# Implementation Prompt: F093 - Episode Segment Enhancement (Frontend)

**Feature ID**: F093
**Design Document**: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
**Target Agent**: AI Frontend Developer Agent
**Created**: 2025-12-19
**Workflow**: Workflow A - Phase 3 (Implementation)

---

## AI Development Strategy Context

This prompt follows the AI Development Strategy. For detailed agent behavior, reference:
- **Frontend Implementation Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`

**Key Requirements**:
- Type-safe implementations using generated types
- Component tests before implementation
- Accessibility compliance (WCAG 2.1 AA)
- Responsive design (mobile-first)

---

## Mission

You are an **AI Frontend Developer Agent** implementing the frontend portion of F093 - Episode Segment Enhancement.

**Scope**: SegmentDetailPanel UI enhancements, new popover components, TypeScript types

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F093-Episode-Segment-Enhancement.md`
2. PodForger Guidelines: `CLAUDE.md`
3. Frontend Architecture: `docs/frontend-architecture.md`
4. API Design: `docs/api-design.md`

---

## Implementation Tasks

### Task 1: Add TypeScript Types for Enhanced Segment Data

**File**: `frontend/lib/types/episode.ts`

Add these new types (matching backend Pydantic schemas):

```typescript
/**
 * Topic information for topic segments.
 * F093: Episode Segment Enhancement
 */
export interface TopicInfo {
  topicId: number;
  topicTitle: string;
  topicDescription: string | null;
}

/**
 * Research reference from topic_search_results.
 * F093: Episode Segment Enhancement
 */
export interface TopicReference {
  resultId: number;
  title: string;
  source: string; // Extracted domain (e.g., "mckinsey.com")
  url: string;
  summary: string | null;
  fetchedDate: string; // ISO date string
  relevanceScore: number | null;
}

/**
 * RSS article used in news segment.
 * F093: Episode Segment Enhancement
 */
export interface NewsArticle {
  articleId: number;
  title: string;
  source: string; // Extracted domain (e.g., "techcrunch.com")
  url: string;
  author: string | null;
  publishedDate: string | null; // ISO date string
  summary: string | null;
  articleOrder: number;
}

/**
 * Enhanced episode segment with topic/news details.
 * F093: Episode Segment Enhancement
 */
export interface EpisodeSegmentEnhanced extends EpisodeSegmentResponse {
  topicInfo?: TopicInfo | null;
  references?: TopicReference[] | null;
  newsArticles?: NewsArticle[] | null;
}
```

Update the existing `EpisodeSegmentResponse` interface or ensure it's compatible.

---

### Task 2: Create ReferencePopover Component

**File**: `frontend/components/episodes/ReferencePopover.tsx` (NEW)

```tsx
"use client";

import { ExternalLink } from "lucide-react";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import type { TopicReference } from "@/lib/types/episode";

interface ReferencePopoverProps {
  reference: TopicReference;
}

/**
 * Popover component for topic research references.
 * Shows source domain, title, and on hover/click displays:
 * - Full summary text
 * - "Article retrieved on [date]" footer
 *
 * F093: Episode Segment Enhancement
 */
export function ReferencePopover({ reference }: ReferencePopoverProps) {
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  };

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          className="flex items-center gap-2 w-full text-left cursor-pointer hover:bg-muted/50 p-2 rounded transition-colors group"
          data-testid="reference-item"
        >
          <ExternalLink className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0" />
          <div className="flex-1 min-w-0">
            <span className="text-sm font-medium line-clamp-1 group-hover:text-primary transition-colors">
              {reference.title}
            </span>
            <span className="text-xs text-muted-foreground ml-2">
              {reference.source}
            </span>
          </div>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 p-4" side="right" align="start">
        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-sm leading-snug">
              {reference.title}
            </h4>
            <a
              href={reference.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-primary hover:underline flex items-center gap-1 mt-1"
            >
              <span>{reference.source}</span>
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>

          {reference.summary && (
            <p className="text-sm text-muted-foreground leading-relaxed">
              {reference.summary}
            </p>
          )}

          <div className="text-xs text-muted-foreground pt-2 border-t">
            Article retrieved on {formatDate(reference.fetchedDate)}
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}
```

---

### Task 3: Create NewsArticlePopover Component

**File**: `frontend/components/episodes/NewsArticlePopover.tsx` (NEW)

```tsx
"use client";

import { Newspaper, ExternalLink } from "lucide-react";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import type { NewsArticle } from "@/lib/types/episode";

interface NewsArticlePopoverProps {
  article: NewsArticle;
}

/**
 * Popover component for news segment articles.
 * Shows source domain, title, and on hover/click displays:
 * - Article summary/description
 * - Author (if available)
 * - "Published on [date]" footer
 *
 * F093: Episode Segment Enhancement
 */
export function NewsArticlePopover({ article }: NewsArticlePopoverProps) {
  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return "Unknown date";
    const date = new Date(dateStr);
    return date.toLocaleDateString("en-US", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  };

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          className="flex items-center gap-2 w-full text-left cursor-pointer hover:bg-muted/50 p-2 rounded transition-colors group"
          data-testid="news-article-item"
        >
          <Newspaper className="h-4 w-4 text-muted-foreground group-hover:text-primary flex-shrink-0" />
          <div className="flex-1 min-w-0">
            <span className="text-sm font-medium line-clamp-1 group-hover:text-primary transition-colors">
              {article.title}
            </span>
            <span className="text-xs text-muted-foreground ml-2">
              {article.source}
            </span>
          </div>
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 p-4" side="right" align="start">
        <div className="space-y-3">
          <div>
            <h4 className="font-semibold text-sm leading-snug">
              {article.title}
            </h4>
            <div className="flex items-center gap-2 mt-1">
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-primary hover:underline flex items-center gap-1"
              >
                <span>{article.source}</span>
                <ExternalLink className="h-3 w-3" />
              </a>
              {article.author && (
                <span className="text-xs text-muted-foreground">
                  by {article.author}
                </span>
              )}
            </div>
          </div>

          {article.summary && (
            <p className="text-sm text-muted-foreground leading-relaxed">
              {article.summary}
            </p>
          )}

          <div className="text-xs text-muted-foreground pt-2 border-t">
            Published on {formatDate(article.publishedDate)}
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}
```

---

### Task 4: Create ReferencesSection Component

**File**: `frontend/components/episodes/ReferencesSection.tsx` (NEW)

```tsx
import { BookOpen } from "lucide-react";
import { ReferencePopover } from "./ReferencePopover";
import type { TopicReference } from "@/lib/types/episode";

interface ReferencesSectionProps {
  references: TopicReference[];
}

/**
 * Section displaying topic research references.
 * Hidden if references array is empty.
 *
 * F093: Episode Segment Enhancement
 */
export function ReferencesSection({ references }: ReferencesSectionProps) {
  // Hide section if no references
  if (!references || references.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2" data-testid="references-section">
      <div className="flex items-center gap-2 text-muted-foreground">
        <BookOpen className="h-4 w-4" />
        <span className="text-sm font-medium">References</span>
        <span className="text-xs">({references.length})</span>
      </div>
      <div className="space-y-1 pl-6">
        {references.map((ref) => (
          <ReferencePopover key={ref.resultId} reference={ref} />
        ))}
      </div>
    </div>
  );
}
```

---

### Task 5: Create NewsArticlesSection Component

**File**: `frontend/components/episodes/NewsArticlesSection.tsx` (NEW)

```tsx
import { Newspaper } from "lucide-react";
import { NewsArticlePopover } from "./NewsArticlePopover";
import type { NewsArticle } from "@/lib/types/episode";

interface NewsArticlesSectionProps {
  articles: NewsArticle[];
}

/**
 * Section displaying news segment articles.
 * Hidden if articles array is empty.
 *
 * F093: Episode Segment Enhancement
 */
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
```

---

### Task 6: Create ScriptDisplay Component

**File**: `frontend/components/episodes/ScriptDisplay.tsx` (NEW)

```tsx
import { useMemo } from "react";
import type { CasterInfo } from "@/lib/types/episode";

interface ScriptDisplayProps {
  scriptText: string;
  participatingCasters: number[] | null;
  casters: Record<string, CasterInfo>;
}

/**
 * Enhanced script display that replaces "Speaker X:" with actual caster names.
 * Caster names are styled bold with accent color.
 *
 * F093: Episode Segment Enhancement
 */
export function ScriptDisplay({
  scriptText,
  participatingCasters,
  casters,
}: ScriptDisplayProps) {
  // Parse and enhance script with caster names
  const enhancedScript = useMemo(() => {
    if (!scriptText) return [];

    // Map Speaker X to caster names
    const speakerMap: Record<string, string> = {};
    if (participatingCasters && participatingCasters.length > 0) {
      participatingCasters.forEach((casterId, index) => {
        const speakerKey = `Speaker ${index + 1}`;
        const caster = casters[String(casterId)];
        if (caster) {
          speakerMap[speakerKey] = caster.casterName || speakerKey;
        }
      });
    }

    // Split script into lines and parse speaker prefixes
    const lines = scriptText.split("\n");
    return lines.map((line, lineIndex) => {
      // Match "Speaker X:" at the start of a line
      const speakerMatch = line.match(/^(Speaker \d+):\s*/);

      if (speakerMatch) {
        const speakerKey = speakerMatch[1];
        const casterName = speakerMap[speakerKey] || speakerKey;
        const restOfLine = line.substring(speakerMatch[0].length);

        return {
          key: lineIndex,
          speakerName: casterName,
          content: restOfLine,
          hasSpeaker: true,
        };
      }

      return {
        key: lineIndex,
        speakerName: null,
        content: line,
        hasSpeaker: false,
      };
    });
  }, [scriptText, participatingCasters, casters]);

  return (
    <div className="space-y-2 text-sm leading-relaxed" data-testid="script-display">
      {enhancedScript.map((line) => (
        <p key={line.key} className={line.content.trim() === "" ? "h-2" : ""}>
          {line.hasSpeaker && (
            <span className="font-bold text-primary">{line.speakerName}: </span>
          )}
          {line.content}
        </p>
      ))}
    </div>
  );
}
```

---

### Task 7: Update SegmentDetailPanel Component

**File**: `frontend/components/episodes/SegmentDetailPanel.tsx`

This is the main component to modify. Key changes:

1. **Header**: Show topic title for topic segments, remove "Segment X" for non-topic segments
2. **Topic Description**: New section after casters
3. **References**: New section for topic segments (after description)
4. **News Articles**: New section for news segments (after casters)
5. **Script**: Use new ScriptDisplay component

```tsx
"use client";

import { FileText, Users } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CasterPopover } from "./CasterPopover";
import { ReferencesSection } from "./ReferencesSection";
import { NewsArticlesSection } from "./NewsArticlesSection";
import { ScriptDisplay } from "./ScriptDisplay";
import type { EpisodeSegmentEnhanced, CasterInfo } from "@/lib/types/episode";

interface SegmentDetailPanelProps {
  segment: EpisodeSegmentEnhanced;
  casters: Record<string, CasterInfo>;
}

/**
 * Panel displaying detailed information about a selected segment.
 *
 * F093 Enhancements:
 * - Topic segments: Show topic title (not "Segment X"), description, and references
 * - News segments: Show articles list below casters
 * - Script: Display caster names instead of "Speaker X"
 * - Non-topic segments (Intro, Transition, Outro): Remove "Segment X" label
 */
export function SegmentDetailPanel({
  segment,
  casters,
}: SegmentDetailPanelProps) {
  // Determine segment header title
  const getSegmentTitle = () => {
    // Topic segments: use topic title
    if (segment.segmentType === "topic" && segment.topicInfo?.topicTitle) {
      return segment.topicInfo.topicTitle;
    }

    // Non-topic segments: use human-readable type name (no "Segment X")
    const typeLabels: Record<string, string> = {
      intro: "Introduction",
      news: "News Headlines",
      main_transition: "Transition",
      quick_transition: "Transition",
      outro: "Closing",
    };

    return typeLabels[segment.segmentType] || segment.segmentType;
  };

  // Get segment type badge text
  const getTypeBadge = () => {
    if (segment.segmentType === "topic") return "Topic";
    if (segment.segmentType === "news") return "News";
    if (segment.segmentType === "intro") return "Intro";
    if (segment.segmentType === "outro") return "Outro";
    if (
      segment.segmentType === "main_transition" ||
      segment.segmentType === "quick_transition"
    )
      return "Transition";
    return segment.segmentType;
  };

  return (
    <Card className="mt-4" data-testid="segment-detail-panel">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-lg leading-snug">
            {getSegmentTitle()}
          </CardTitle>
          <span className="text-xs px-2 py-1 rounded-full bg-primary/10 text-primary font-medium flex-shrink-0">
            {getTypeBadge()}
          </span>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Casters Section */}
        {segment.participatingCasters && segment.participatingCasters.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-muted-foreground">
              <Users className="h-4 w-4" />
              <span className="text-sm font-medium">Casters</span>
            </div>
            <div className="flex flex-wrap gap-2 pl-6">
              {segment.participatingCasters.map((casterId) => {
                const caster = casters[String(casterId)];
                if (!caster) return null;
                return (
                  <CasterPopover key={casterId} caster={caster} />
                );
              })}
            </div>
          </div>
        )}

        {/* Topic Description (F093: for topic segments only) */}
        {segment.segmentType === "topic" && segment.topicInfo?.topicDescription && (
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-muted-foreground">
              <FileText className="h-4 w-4" />
              <span className="text-sm font-medium">About This Topic</span>
            </div>
            <p className="text-sm text-muted-foreground pl-6 leading-relaxed">
              {segment.topicInfo.topicDescription}
            </p>
          </div>
        )}

        {/* References Section (F093: for topic segments only) */}
        {segment.segmentType === "topic" && segment.references && (
          <ReferencesSection references={segment.references} />
        )}

        {/* News Articles Section (F093: for news segments only) */}
        {segment.segmentType === "news" && segment.newsArticles && (
          <NewsArticlesSection articles={segment.newsArticles} />
        )}

        {/* Script Section */}
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-muted-foreground">
            <FileText className="h-4 w-4" />
            <span className="text-sm font-medium">Script</span>
          </div>
          <div className="pl-6 max-h-64 overflow-y-auto">
            <ScriptDisplay
              scriptText={segment.scriptText}
              participatingCasters={segment.participatingCasters}
              casters={casters}
            />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
```

---

### Task 8: Update Components Index File

**File**: `frontend/components/episodes/index.ts`

Add exports for new components:

```typescript
export { ReferencePopover } from "./ReferencePopover";
export { NewsArticlePopover } from "./NewsArticlePopover";
export { ReferencesSection } from "./ReferencesSection";
export { NewsArticlesSection } from "./NewsArticlesSection";
export { ScriptDisplay } from "./ScriptDisplay";
// ... existing exports
```

---

## Test Requirements

### Unit Tests

**File**: `frontend/tests/unit/components/episodes/SegmentDetailPanel.test.tsx`

Update existing tests and add new ones:

```typescript
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SegmentDetailPanel } from "@/components/episodes/SegmentDetailPanel";

describe("SegmentDetailPanel - F093 Enhancements", () => {
  const mockCasters = {
    "1": {
      casterId: 1,
      casterName: "Jamie Parker",
      voiceId: "voice-1",
      avatarUrl: null,
    },
    "2": {
      casterId: 2,
      casterName: "Alex Sterling",
      voiceId: "voice-2",
      avatarUrl: null,
    },
  };

  describe("Topic Segments", () => {
    test("displays topic title instead of Segment X", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        segmentOrder: 4,
        scriptText: "Speaker 1: Welcome...",
        participatingCasters: [1, 2],
        topicInfo: {
          topicId: 45,
          topicTitle: "Energy Drinks: A Dangerous Jolt?",
          topicDescription: "An exploration of health risks...",
        },
        references: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(
        screen.getByText("Energy Drinks: A Dangerous Jolt?")
      ).toBeInTheDocument();
      expect(screen.queryByText(/Segment 4/i)).not.toBeInTheDocument();
    });

    test("displays topic description section", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        topicInfo: {
          topicId: 45,
          topicTitle: "Test Topic",
          topicDescription: "This is the topic description text.",
        },
        references: [],
        scriptText: "",
        participatingCasters: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByText("About This Topic")).toBeInTheDocument();
      expect(
        screen.getByText("This is the topic description text.")
      ).toBeInTheDocument();
    });

    test("displays references section when references exist", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        topicInfo: { topicId: 1, topicTitle: "Test", topicDescription: null },
        references: [
          {
            resultId: 101,
            title: "Research Article",
            source: "example.com",
            url: "https://example.com/article",
            summary: "Article summary",
            fetchedDate: "2025-12-17T10:00:00Z",
            relevanceScore: 85,
          },
        ],
        scriptText: "",
        participatingCasters: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByTestId("references-section")).toBeInTheDocument();
      expect(screen.getByText("References")).toBeInTheDocument();
      expect(screen.getByText("Research Article")).toBeInTheDocument();
    });

    test("hides references section when empty", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        topicInfo: { topicId: 1, topicTitle: "Test", topicDescription: null },
        references: [],
        scriptText: "",
        participatingCasters: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.queryByTestId("references-section")).not.toBeInTheDocument();
    });
  });

  describe("News Segments", () => {
    test("displays news articles section", () => {
      const segment = {
        segmentId: 2,
        segmentType: "news",
        scriptText: "Speaker 1: In today's headlines...",
        participatingCasters: [1],
        newsArticles: [
          {
            articleId: 501,
            title: "AI Breakthrough",
            source: "techcrunch.com",
            url: "https://techcrunch.com/article",
            author: "John Doe",
            publishedDate: "2025-12-15T08:00:00Z",
            summary: "Summary of the article",
            articleOrder: 1,
          },
        ],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByTestId("news-articles-section")).toBeInTheDocument();
      expect(screen.getByText("Sources")).toBeInTheDocument();
      expect(screen.getByText("AI Breakthrough")).toBeInTheDocument();
    });
  });

  describe("Script Enhancement", () => {
    test("replaces Speaker X with caster names", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        scriptText:
          "Speaker 1: Hello everyone.\nSpeaker 2: Thanks for joining us.",
        participatingCasters: [1, 2],
        topicInfo: { topicId: 1, topicTitle: "Test", topicDescription: null },
        references: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByText(/Jamie Parker:/)).toBeInTheDocument();
      expect(screen.getByText(/Alex Sterling:/)).toBeInTheDocument();
      expect(screen.queryByText(/Speaker 1:/)).not.toBeInTheDocument();
      expect(screen.queryByText(/Speaker 2:/)).not.toBeInTheDocument();
    });

    test("caster names are styled with primary color", () => {
      const segment = {
        segmentId: 1,
        segmentType: "topic",
        scriptText: "Speaker 1: Hello.",
        participatingCasters: [1],
        topicInfo: { topicId: 1, topicTitle: "Test", topicDescription: null },
        references: [],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      const casterName = screen.getByText(/Jamie Parker:/);
      expect(casterName).toHaveClass("text-primary");
      expect(casterName).toHaveClass("font-bold");
    });
  });

  describe("Non-Topic Segments", () => {
    test("intro segment shows 'Introduction' not 'Segment X'", () => {
      const segment = {
        segmentId: 1,
        segmentType: "intro",
        segmentOrder: 1,
        scriptText: "Welcome to the show!",
        participatingCasters: [1],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByText("Introduction")).toBeInTheDocument();
      expect(screen.queryByText(/Segment 1/i)).not.toBeInTheDocument();
    });

    test("outro segment shows 'Closing' not 'Segment X'", () => {
      const segment = {
        segmentId: 5,
        segmentType: "outro",
        segmentOrder: 5,
        scriptText: "Thanks for listening!",
        participatingCasters: [1, 2],
      };

      render(<SegmentDetailPanel segment={segment} casters={mockCasters} />);

      expect(screen.getByText("Closing")).toBeInTheDocument();
    });
  });
});
```

**Additional Unit Tests**:

- `frontend/tests/unit/components/episodes/ReferencePopover.test.tsx`
- `frontend/tests/unit/components/episodes/NewsArticlePopover.test.tsx`
- `frontend/tests/unit/components/episodes/ScriptDisplay.test.tsx`

---

### E2E Tests

**File**: `frontend/tests/e2e/specs/episode-segment-enhancement.spec.ts`

```typescript
import { test, expect } from "@playwright/test";
import { login } from "../fixtures";

test.describe("Episode Segment Enhancement (F093)", () => {
  test.beforeEach(async ({ page }) => {
    // Login and navigate to an episode with topic segments
    await login(page);
  });

  test("topic segment shows topic title instead of segment number", async ({
    page,
  }) => {
    await page.goto("/podcasts/9/episodes/163");

    // Click on a topic segment in the timeline
    await page.click('[data-testid="segment-topic"]');

    // Verify topic title is shown
    const panel = page.locator('[data-testid="segment-detail-panel"]');
    await expect(panel).toBeVisible();

    // Should show actual topic title, not "Segment X"
    await expect(panel.locator("h3, h4")).not.toContainText(/Segment \d/);
  });

  test("topic segment shows description section", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    await page.click('[data-testid="segment-topic"]');

    await expect(page.getByText("About This Topic")).toBeVisible();
  });

  test("references section shows sources with popovers", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    // Find and click topic segment
    await page.click('[data-testid="segment-topic"]');

    // Check references section exists
    const referencesSection = page.locator('[data-testid="references-section"]');

    // Only check if references exist for this segment
    if (await referencesSection.isVisible()) {
      // Click on a reference to open popover
      const referenceItem = page
        .locator('[data-testid="reference-item"]')
        .first();
      await referenceItem.click();

      // Popover should show summary
      await expect(page.locator('[role="dialog"]')).toBeVisible();
      await expect(page.getByText("Article retrieved on")).toBeVisible();
    }
  });

  test("news segment shows articles section", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    // Click on news segment
    const newsSegment = page.locator('[data-testid="segment-news"]');
    if (await newsSegment.isVisible()) {
      await newsSegment.click();

      // Check news articles section
      await expect(
        page.locator('[data-testid="news-articles-section"]')
      ).toBeVisible();
      await expect(page.getByText("Sources")).toBeVisible();
    }
  });

  test("script shows caster names instead of Speaker X", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    // Click on any segment
    await page.click('[data-testid^="segment-"]');

    // Script should show caster names, not Speaker X
    const scriptDisplay = page.locator('[data-testid="script-display"]');
    await expect(scriptDisplay).toBeVisible();
    await expect(scriptDisplay).not.toContainText("Speaker 1:");
  });

  test("intro segment shows Introduction not Segment X", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    // Click on intro segment
    const introSegment = page.locator('[data-testid="segment-intro"]');
    if (await introSegment.isVisible()) {
      await introSegment.click();

      const panel = page.locator('[data-testid="segment-detail-panel"]');
      await expect(panel).toContainText("Introduction");
      await expect(panel).not.toContainText(/Segment 1/);
    }
  });

  test("reference links open in new tab", async ({ page }) => {
    await page.goto("/podcasts/9/episodes/163");

    await page.click('[data-testid="segment-topic"]');

    const referencesSection = page.locator('[data-testid="references-section"]');

    if (await referencesSection.isVisible()) {
      // Click to open popover
      await page.locator('[data-testid="reference-item"]').first().click();

      // Check link has correct attributes
      const externalLink = page.locator('[role="dialog"] a[target="_blank"]');
      await expect(externalLink).toHaveAttribute("rel", /noopener/);
      await expect(externalLink).toHaveAttribute("rel", /noreferrer/);
    }
  });

  test("responsive design on mobile", async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await page.goto("/podcasts/9/episodes/163");

    await page.click('[data-testid^="segment-"]');

    // Panel should still be visible and usable
    const panel = page.locator('[data-testid="segment-detail-panel"]');
    await expect(panel).toBeVisible();

    // Popovers should work with tap
    const referenceItem = page.locator('[data-testid="reference-item"]').first();
    if (await referenceItem.isVisible()) {
      await referenceItem.tap();
      await expect(page.locator('[role="dialog"]')).toBeVisible();
    }
  });
});
```

---

## Critical Requirements

- [ ] TypeScript types added for TopicInfo, TopicReference, NewsArticle
- [ ] ReferencePopover component created with accessible popover
- [ ] NewsArticlePopover component created with accessible popover
- [ ] ReferencesSection component (hides when empty)
- [ ] NewsArticlesSection component (hides when empty)
- [ ] ScriptDisplay component replaces "Speaker X" with caster names
- [ ] SegmentDetailPanel updated with all enhancements
- [ ] Topic segments show topic title (not "Segment X")
- [ ] Non-topic segments show descriptive labels
- [ ] External links have `target="_blank"` and `rel="noopener noreferrer"`
- [ ] Responsive design works on mobile
- [ ] Popovers work with touch (tap to open)
- [ ] Accessibility: focus states, ARIA attributes
- [ ] All unit tests pass
- [ ] All E2E tests pass

---

## Verification Commands

```bash
# Run type check
cd frontend && npm run type-check

# Run unit tests
npm run test -- --testPathPattern="episodes"

# Run E2E tests
npm run test:e2e -- --grep "Segment Enhancement"

# Run lint
npm run lint

# Build
npm run build
```

---

## Deliverables

1. TypeScript types: `frontend/lib/types/episode.ts`
2. New component: `frontend/components/episodes/ReferencePopover.tsx`
3. New component: `frontend/components/episodes/NewsArticlePopover.tsx`
4. New component: `frontend/components/episodes/ReferencesSection.tsx`
5. New component: `frontend/components/episodes/NewsArticlesSection.tsx`
6. New component: `frontend/components/episodes/ScriptDisplay.tsx`
7. Updated: `frontend/components/episodes/SegmentDetailPanel.tsx`
8. Updated: `frontend/components/episodes/index.ts`
9. Unit tests for all new/modified components
10. E2E tests: `frontend/tests/e2e/specs/episode-segment-enhancement.spec.ts`
11. Implementation report: `docs/reports/F093-frontend-implementation-report.md`

---

**Prompt End**
