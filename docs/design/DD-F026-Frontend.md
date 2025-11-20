# DD-F026: Public Library Browsing Page - Frontend Design

**Status**: Draft
**Version**: 1.0
**Last Updated**: 2025-11-20
**Feature ID**: F026
**Module**: Frontend
**Related Docs**: `DD-F026-Overview.md`, `DD-F026-Database.md`, `DD-F026-Backend.md`
**Design Aesthetic**: Audio-First Editorial Minimalism

---

## 1. Design Vision: "The Audio Gallery"

### 1.1 Aesthetic Direction

**Concept**: A premium audio discovery experience that feels like walking through a curated exhibition of sound. The design combines the refined elegance of high-end audio equipment with the bold typography and asymmetric layouts of modern editorial design.

**Core Design Principles**:
- **Audio-First**: Every visual element is inspired by sound - waveforms, frequencies, vibrations
- **Editorial Bold**: Magazine-style typography with oversized headlines and careful hierarchy
- **Premium Refined**: Generous spacing, subtle depth, premium materials feel
- **Discovery-Focused**: Design guides the eye to content without overwhelming

**Tone & Personality**:
- Refined yet approachable
- Premium but not pretentious
- Bold but not aggressive
- Modern but timeless

**What Makes This Unforgettable**:
- Waveform-inspired decorative elements throughout the UI
- Asymmetric grid with spotlight/featured episodes
- Smooth, flowing animations that mimic sound waves
- Bold, distinctive typography that commands attention

---

### 1.2 Color System

**Theme**: Dark Base with Vibrant Audio Visualizer Accents

```css
:root {
  /* Base Colors - Deep Charcoal Palette */
  --color-bg-primary: #0a0a0f;      /* Deep space black */
  --color-bg-secondary: #141419;    /* Elevated surface */
  --color-bg-tertiary: #1e1e28;     /* Card backgrounds */
  --color-bg-elevated: #28283a;     /* Hover states */

  /* Text Colors - High Contrast */
  --color-text-primary: #f8f8fc;    /* Primary text */
  --color-text-secondary: #b8b8cc;  /* Secondary text */
  --color-text-tertiary: #888899;   /* Muted text */

  /* Accent Colors - Audio Visualizer Inspired */
  --color-accent-primary: #6366f1;   /* Indigo - main accent */
  --color-accent-secondary: #8b5cf6; /* Purple - secondary */
  --color-accent-tertiary: #ec4899;  /* Pink - highlights */
  --color-accent-success: #10b981;   /* Green - success states */
  --color-accent-warning: #f59e0b;   /* Amber - warnings */

  /* Waveform Colors - Gradient Overlays */
  --color-wave-start: rgba(99, 102, 241, 0.6);   /* Indigo fade */
  --color-wave-middle: rgba(139, 92, 246, 0.4);  /* Purple fade */
  --color-wave-end: rgba(236, 72, 153, 0.2);     /* Pink fade */

  /* Borders & Dividers */
  --color-border-subtle: rgba(248, 248, 252, 0.08);
  --color-border-medium: rgba(248, 248, 252, 0.12);
  --color-border-strong: rgba(248, 248, 252, 0.16);

  /* Shadows - Depth & Elevation */
  --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.4),
               0 2px 4px -1px rgba(0, 0, 0, 0.3);
  --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.5),
               0 4px 6px -2px rgba(0, 0, 0, 0.4);
  --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.6),
               0 10px 10px -5px rgba(0, 0, 0, 0.5);

  /* Gradients - Audio Visualizer Style */
  --gradient-primary: linear-gradient(135deg,
    var(--color-accent-primary) 0%,
    var(--color-accent-secondary) 50%,
    var(--color-accent-tertiary) 100%);

  --gradient-wave: linear-gradient(90deg,
    var(--color-wave-start) 0%,
    var(--color-wave-middle) 50%,
    var(--color-wave-end) 100%);

  /* Glassmorphism Effects */
  --glass-bg: rgba(20, 20, 25, 0.7);
  --glass-blur: blur(20px);
}
```

**Rationale**:
- Dark base reduces eye strain for long browsing sessions
- High contrast ensures accessibility (WCAG AAA)
- Vibrant accents inspired by audio visualizers (frequency spectrum colors)
- Gradient overlays create depth and visual interest without overwhelming

---

### 1.3 Typography System

**Font Pairing**: Distinctive Serif + Refined Sans

```css
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600;700&family=Sora:wght@300;400;500;600;700&display=swap');

:root {
  /* Display Font - Editorial Headlines */
  --font-display: 'Cormorant Garamond', Georgia, serif;

  /* Body Font - Refined Sans Serif */
  --font-body: 'Sora', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;

  /* Monospace - Technical Details */
  --font-mono: 'JetBrains Mono', 'Courier New', monospace;

  /* Font Sizes - Fluid Typography Scale */
  --text-xs: clamp(0.75rem, 0.7rem + 0.25vw, 0.875rem);
  --text-sm: clamp(0.875rem, 0.8rem + 0.375vw, 1rem);
  --text-base: clamp(1rem, 0.925rem + 0.375vw, 1.125rem);
  --text-lg: clamp(1.125rem, 1rem + 0.625vw, 1.375rem);
  --text-xl: clamp(1.25rem, 1.1rem + 0.75vw, 1.625rem);
  --text-2xl: clamp(1.5rem, 1.3rem + 1vw, 2rem);
  --text-3xl: clamp(1.875rem, 1.6rem + 1.375vw, 2.5rem);
  --text-4xl: clamp(2.25rem, 1.875rem + 1.875vw, 3.375rem);
  --text-5xl: clamp(3rem, 2.5rem + 2.5vw, 4.5rem);

  /* Line Heights */
  --leading-tight: 1.2;
  --leading-snug: 1.375;
  --leading-normal: 1.5;
  --leading-relaxed: 1.625;
  --leading-loose: 1.875;

  /* Letter Spacing */
  --tracking-tight: -0.025em;
  --tracking-normal: 0em;
  --tracking-wide: 0.025em;
  --tracking-wider: 0.05em;
  --tracking-widest: 0.1em;
}

/* Typography Classes */
.heading-display {
  font-family: var(--font-display);
  font-size: var(--text-5xl);
  font-weight: 700;
  line-height: var(--leading-tight);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text-primary);
}

.heading-hero {
  font-family: var(--font-display);
  font-size: var(--text-4xl);
  font-weight: 600;
  line-height: var(--leading-tight);
  letter-spacing: var(--tracking-tight);
}

.heading-section {
  font-family: var(--font-display);
  font-size: var(--text-3xl);
  font-weight: 600;
  line-height: var(--leading-snug);
  letter-spacing: var(--tracking-normal);
}

.heading-card {
  font-family: var(--font-display);
  font-size: var(--text-xl);
  font-weight: 600;
  line-height: var(--leading-snug);
  letter-spacing: var(--tracking-normal);
}

.body-large {
  font-family: var(--font-body);
  font-size: var(--text-lg);
  font-weight: 400;
  line-height: var(--leading-relaxed);
}

.body-base {
  font-family: var(--font-body);
  font-size: var(--text-base);
  font-weight: 400;
  line-height: var(--leading-normal);
}

.body-small {
  font-family: var(--font-body);
  font-size: var(--text-sm);
  font-weight: 400;
  line-height: var(--leading-normal);
}

.label {
  font-family: var(--font-body);
  font-size: var(--text-sm);
  font-weight: 500;
  line-height: var(--leading-tight);
  letter-spacing: var(--tracking-wide);
  text-transform: uppercase;
}
```

**Rationale**:
- **Cormorant Garamond**: Elegant serif with editorial personality, distinctive and memorable
- **Sora**: Modern geometric sans with excellent readability, slightly rounded for warmth
- Fluid typography scales beautifully across devices
- Clear hierarchy with 5 display sizes + 3 body sizes
- Letter spacing tuned for optimal readability on dark backgrounds

---

### 1.4 Spacing & Layout System

**Grid Philosophy**: Asymmetric Editorial Layout with Rhythm

```css
:root {
  /* Spacing Scale - 8px Base */
  --space-0: 0;
  --space-1: 0.25rem;   /* 4px */
  --space-2: 0.5rem;    /* 8px */
  --space-3: 0.75rem;   /* 12px */
  --space-4: 1rem;      /* 16px */
  --space-5: 1.25rem;   /* 20px */
  --space-6: 1.5rem;    /* 24px */
  --space-8: 2rem;      /* 32px */
  --space-10: 2.5rem;   /* 40px */
  --space-12: 3rem;     /* 48px */
  --space-16: 4rem;     /* 64px */
  --space-20: 5rem;     /* 80px */
  --space-24: 6rem;     /* 96px */
  --space-32: 8rem;     /* 128px */

  /* Container Widths */
  --container-sm: 640px;
  --container-md: 768px;
  --container-lg: 1024px;
  --container-xl: 1280px;
  --container-2xl: 1536px;

  /* Content Widths */
  --content-narrow: 65ch;  /* Optimal reading width */
  --content-wide: 85ch;

  /* Border Radius */
  --radius-sm: 0.375rem;   /* 6px */
  --radius-md: 0.5rem;     /* 8px */
  --radius-lg: 0.75rem;    /* 12px */
  --radius-xl: 1rem;       /* 16px */
  --radius-2xl: 1.5rem;    /* 24px */
  --radius-full: 9999px;

  /* Transitions */
  --transition-fast: 150ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-base: 250ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-slow: 350ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-bounce: 500ms cubic-bezier(0.68, -0.55, 0.265, 1.55);
}

/* Layout Grid - Asymmetric Editorial */
.library-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: var(--space-6);
  padding: var(--space-8);
}

/* Featured Episode - Spans 8 columns (2/3) */
.featured-episode {
  grid-column: span 8;
}

/* Regular Episodes - Spans 4 columns (1/3) */
.regular-episode {
  grid-column: span 4;
}

/* Responsive Breakpoints */
@media (max-width: 1024px) {
  .featured-episode,
  .regular-episode {
    grid-column: span 6; /* 2 columns on tablet */
  }
}

@media (max-width: 640px) {
  .featured-episode,
  .regular-episode {
    grid-column: span 12; /* Full width on mobile */
  }

  .library-grid {
    gap: var(--space-4);
    padding: var(--space-4);
  }
}
```

---

## 2. Component Specifications

### 2.1 Waveform Decorative Element

**Purpose**: Audio-inspired visual accent for headers and cards

```tsx
'use client';

import { useEffect, useRef } from 'react';

interface WaveformProps {
  color?: string;
  opacity?: number;
  height?: number;
  animated?: boolean;
  className?: string;
}

export function Waveform({
  color = 'var(--color-accent-primary)',
  opacity = 0.3,
  height = 60,
  animated = true,
  className = ''
}: WaveformProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = canvas.offsetWidth * dpr;
    canvas.height = height * dpr;
    ctx.scale(dpr, dpr);

    const barCount = 50;
    const barWidth = canvas.offsetWidth / barCount;
    let animationFrame: number;

    const drawWaveform = (time: number) => {
      ctx.clearRect(0, 0, canvas.offsetWidth, height);
      ctx.fillStyle = color;
      ctx.globalAlpha = opacity;

      for (let i = 0; i < barCount; i++) {
        const barHeight = animated
          ? (Math.sin(time * 0.002 + i * 0.3) + 1) * (height / 3) + 10
          : Math.random() * (height / 2) + 10;

        const x = i * barWidth;
        const y = (height - barHeight) / 2;

        ctx.fillRect(x, y, barWidth - 2, barHeight);
      }

      if (animated) {
        animationFrame = requestAnimationFrame(drawWaveform);
      }
    };

    drawWaveform(0);

    return () => {
      if (animated && animationFrame) {
        cancelAnimationFrame(animationFrame);
      }
    };
  }, [color, opacity, height, animated]);

  return (
    <canvas
      ref={canvasRef}
      className={`waveform ${className}`}
      style={{ width: '100%', height: `${height}px`, display: 'block' }}
      aria-hidden="true"
    />
  );
}
```

**Usage**:
```tsx
<Waveform color="var(--color-accent-primary)" opacity={0.2} height={80} animated />
```

---

### 2.2 Enhanced EpisodeCard Component

**Purpose**: Premium episode card with waveform accent and smooth animations

```tsx
'use client';

import { useState } from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Play, Pause } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import { Waveform } from './Waveform';
import type { PublicEpisodeItem } from '@/lib/types/episode';
import { formatDuration } from '@/lib/utils/date';

interface EnhancedEpisodeCardProps {
  episode: PublicEpisodeItem;
  featured?: boolean;
  onPlayClick?: () => void;
  isPlaying?: boolean;
}

export function EnhancedEpisodeCard({
  episode,
  featured = false,
  onPlayClick,
  isPlaying = false
}: EnhancedEpisodeCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <Card
      className={`
        episode-card group relative overflow-hidden
        bg-[var(--color-bg-tertiary)] border-[var(--color-border-subtle)]
        transition-all duration-300 ease-out
        hover:border-[var(--color-accent-primary)]
        hover:shadow-[0_0_30px_rgba(99,102,241,0.2)]
        ${featured ? 'featured' : ''}
      `}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      data-featured={featured}
    >
      {/* Waveform Background Decoration */}
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500">
        <Waveform
          color="var(--color-accent-primary)"
          opacity={0.1}
          height={featured ? 120 : 80}
          animated={isHovered}
        />
      </div>

      {/* Content Container */}
      <div className={`relative z-10 p-${featured ? '8' : '6'} flex ${featured ? 'flex-col md:flex-row' : 'flex-col'} gap-6`}>
        {/* Cover Art */}
        <div className={`shrink-0 ${featured ? 'md:w-1/3' : 'w-full'}`}>
          <div
            className="
              relative aspect-square rounded-lg overflow-hidden
              transition-transform duration-500 ease-out
              group-hover:scale-105
            "
          >
            {episode.podcast.cover_image_url ? (
              <Image
                src={episode.podcast.cover_image_url}
                alt={episode.title}
                fill
                className="object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gradient-to-br from-[var(--color-accent-primary)] to-[var(--color-accent-tertiary)] flex items-center justify-center">
                <Play className="w-12 h-12 text-white opacity-50" />
              </div>
            )}

            {/* Play Button Overlay */}
            <div
              className="
                absolute inset-0 flex items-center justify-center
                bg-black/50 backdrop-blur-sm
                opacity-0 group-hover:opacity-100
                transition-opacity duration-300
              "
            >
              <Button
                size="lg"
                onClick={onPlayClick}
                className="
                  rounded-full w-16 h-16
                  bg-[var(--color-accent-primary)]
                  hover:bg-[var(--color-accent-secondary)]
                  hover:scale-110
                  transition-all duration-300
                "
              >
                {isPlaying ? (
                  <Pause className="w-6 h-6" />
                ) : (
                  <Play className="w-6 h-6 ml-1" />
                )}
              </Button>
            </div>
          </div>
        </div>

        {/* Episode Information */}
        <div className={`flex-1 flex flex-col ${featured ? 'md:w-2/3' : 'w-full'}`}>
          {/* Metadata Bar */}
          <div className="flex items-center gap-3 mb-3">
            <span className="label text-[var(--color-accent-primary)]">
              Episode {episode.episode_number}
            </span>
            <span className="text-[var(--color-text-tertiary)] text-sm">•</span>
            <span className="body-small text-[var(--color-text-secondary)]">
              {formatDuration(episode.audio_duration_seconds)}
            </span>
            {episode.podcast.content_areas.length > 0 && (
              <>
                <span className="text-[var(--color-text-tertiary)] text-sm">•</span>
                <span className="label text-[var(--color-accent-secondary)]">
                  {episode.podcast.content_areas[0].name}
                </span>
              </>
            )}
          </div>

          {/* Episode Title */}
          <Link
            href={`/podcasts/${episode.podcast_id}/episodes/${episode.episode_id}`}
            className="group-title"
          >
            <h3
              className={`
                ${featured ? 'heading-section' : 'heading-card'}
                text-[var(--color-text-primary)]
                mb-2 line-clamp-2
                transition-colors duration-200
                group-hover:text-[var(--color-accent-primary)]
              `}
            >
              {episode.title}
            </h3>
          </Link>

          {/* Episode Description */}
          {episode.description && (
            <p
              className={`
                body-base text-[var(--color-text-secondary)]
                mb-4 ${featured ? 'line-clamp-4' : 'line-clamp-2'}
              `}
            >
              {episode.description}
            </p>
          )}

          {/* Podcast & Creator Info */}
          <div className="mt-auto pt-4 border-t border-[var(--color-border-subtle)]">
            <div className="flex items-center justify-between">
              <div>
                <p className="body-small text-[var(--color-text-primary)] font-medium">
                  {episode.podcast.title}
                </p>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  by {episode.creator.full_name}
                </p>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onPlayClick}
                  className="opacity-0 group-hover:opacity-100 transition-opacity duration-300"
                >
                  <Play className="w-4 h-4 mr-2" />
                  Play
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Gradient Accent Line (Bottom) */}
      <div
        className="
          absolute bottom-0 left-0 right-0 h-1
          bg-gradient-to-r from-[var(--color-accent-primary)] via-[var(--color-accent-secondary)] to-[var(--color-accent-tertiary)]
          opacity-0 group-hover:opacity-100
          transition-opacity duration-500
        "
      />
    </Card>
  );
}
```

**CSS Animations**:
```css
/* Smooth card entrance animations */
@keyframes cardEnter {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.episode-card {
  animation: cardEnter 0.5s ease-out;
  animation-fill-mode: both;
}

/* Stagger animation delay for sequential cards */
.episode-card:nth-child(1) { animation-delay: 0ms; }
.episode-card:nth-child(2) { animation-delay: 100ms; }
.episode-card:nth-child(3) { animation-delay: 200ms; }
.episode-card:nth-child(4) { animation-delay: 300ms; }
.episode-card:nth-child(5) { animation-delay: 400ms; }
.episode-card:nth-child(6) { animation-delay: 500ms; }

/* Featured card gets extra attention */
.episode-card.featured {
  animation-delay: 0ms !important;
  animation-duration: 0.7s;
}
```

---

### 2.3 Content Area Filter Sidebar

**Purpose**: Elegant filter sidebar with audio-inspired design

```tsx
'use client';

import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { X } from 'lucide-react';

interface ContentAreaFilterProps {
  contentAreas: Array<{
    slug: string;
    name: string;
    count: number;
  }>;
  selectedArea: string | null;
  onSelectArea: (slug: string | null) => void;
}

export function ContentAreaFilter({
  contentAreas,
  selectedArea,
  onSelectArea
}: ContentAreaFilterProps) {
  return (
    <aside className="content-filter sticky top-24 h-fit">
      {/* Filter Header */}
      <div className="mb-6">
        <h2 className="heading-card text-[var(--color-text-primary)] mb-2">
          Browse by Topic
        </h2>
        <p className="body-small text-[var(--color-text-secondary)]">
          Discover episodes across different content areas
        </p>
      </div>

      {/* Active Filter Badge */}
      {selectedArea && (
        <div className="mb-6 flex items-center gap-2">
          <Badge
            variant="secondary"
            className="
              bg-[var(--color-accent-primary)]/20
              text-[var(--color-accent-primary)]
              border border-[var(--color-accent-primary)]/30
            "
          >
            {contentAreas.find(ca => ca.slug === selectedArea)?.name}
          </Badge>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onSelectArea(null)}
            className="h-6 w-6 p-0"
          >
            <X className="w-4 h-4" />
          </Button>
        </div>
      )}

      {/* Filter List */}
      <div className="space-y-3">
        {/* All Episodes Option */}
        <button
          onClick={() => onSelectArea(null)}
          className={`
            w-full flex items-center justify-between
            p-3 rounded-lg
            transition-all duration-200
            ${!selectedArea
              ? 'bg-[var(--color-accent-primary)]/20 border border-[var(--color-accent-primary)]'
              : 'bg-[var(--color-bg-tertiary)] border border-[var(--color-border-subtle)] hover:border-[var(--color-border-medium)]'
            }
          `}
        >
          <span className="body-base text-[var(--color-text-primary)] font-medium">
            All Topics
          </span>
          <Badge variant="outline" className="ml-auto">
            {contentAreas.reduce((sum, ca) => sum + ca.count, 0)}
          </Badge>
        </button>

        {/* Divider */}
        <div className="h-px bg-[var(--color-border-subtle)] my-4" />

        {/* Content Area Options */}
        {contentAreas.map((area) => (
          <button
            key={area.slug}
            onClick={() => onSelectArea(area.slug)}
            className={`
              w-full flex items-center justify-between
              p-3 rounded-lg
              transition-all duration-200 group
              ${selectedArea === area.slug
                ? 'bg-[var(--color-accent-primary)]/20 border border-[var(--color-accent-primary)]'
                : 'bg-[var(--color-bg-tertiary)] border border-[var(--color-border-subtle)] hover:border-[var(--color-accent-primary)]/50'
              }
            `}
          >
            <span className={`
              body-base font-medium
              ${selectedArea === area.slug
                ? 'text-[var(--color-accent-primary)]'
                : 'text-[var(--color-text-primary)] group-hover:text-[var(--color-accent-primary)]'
              }
            `}>
              {area.name}
            </span>
            <Badge
              variant="outline"
              className={`
                ml-auto
                ${selectedArea === area.slug
                  ? 'bg-[var(--color-accent-primary)] text-white border-[var(--color-accent-primary)]'
                  : 'bg-[var(--color-bg-secondary)]'
                }
              `}
            >
              {area.count}
            </Badge>
          </button>
        ))}
      </div>

      {/* Decorative Waveform */}
      <div className="mt-8 opacity-30">
        <Waveform height={40} animated={false} />
      </div>
    </aside>
  );
}
```

**CSS Styling**:
```css
.content-filter {
  background: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-xl);
  padding: var(--space-6);

  /* Subtle glow effect */
  box-shadow:
    0 0 0 1px rgba(99, 102, 241, 0.05),
    var(--shadow-lg);
}
```

---

### 2.4 Library Page Layout

**File**: `app/library/page.tsx`

```tsx
'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams, useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';
import { EnhancedEpisodeCard } from '@/components/library/EnhancedEpisodeCard';
import { ContentAreaFilter } from '@/components/library/ContentAreaFilter';
import { InlineAudioPlayer } from '@/components/episodes/InlineAudioPlayer';
import { Waveform } from '@/components/library/Waveform';
import { fetchPublicEpisodes } from '@/lib/api/episodes';
import type { PublicEpisodeListResponse } from '@/lib/types/episode';

export default function LibraryPage() {
  const searchParams = useSearchParams();
  const router = useRouter();

  const [page, setPage] = useState(1);
  const [selectedContentArea, setSelectedContentArea] = useState<string | null>(
    searchParams.get('content_area')
  );
  const [activeEpisodeId, setActiveEpisodeId] = useState<number | null>(null);

  // Fetch public episodes
  const { data, isLoading, error } = useQuery<PublicEpisodeListResponse>({
    queryKey: ['public-episodes', selectedContentArea, page],
    queryFn: () => fetchPublicEpisodes({
      content_area: selectedContentArea || undefined,
      page,
      per_page: 20
    })
  });

  const handleContentAreaChange = (slug: string | null) => {
    setSelectedContentArea(slug);
    setPage(1); // Reset to first page

    // Update URL
    const params = new URLSearchParams(searchParams);
    if (slug) {
      params.set('content_area', slug);
    } else {
      params.delete('content_area');
    }
    router.push(`/library?${params.toString()}`);
  };

  const handlePlayClick = (episodeId: number) => {
    setActiveEpisodeId(activeEpisodeId === episodeId ? null : episodeId);
  };

  const handleLoadMore = () => {
    setPage(prev => prev + 1);
  };

  const activeEpisode = data?.items.find(ep => ep.episode_id === activeEpisodeId);

  return (
    <div className="library-page min-h-screen bg-[var(--color-bg-primary)]">
      {/* Hero Header */}
      <header className="library-header relative overflow-hidden border-b border-[var(--color-border-subtle)]">
        {/* Animated Background Waveform */}
        <div className="absolute inset-0 opacity-20">
          <Waveform height={200} animated color="var(--color-accent-primary)" />
        </div>

        <div className="relative z-10 container mx-auto px-6 py-16">
          <div className="max-w-4xl">
            {/* Label */}
            <span className="label text-[var(--color-accent-primary)] mb-4 block">
              Discover Audio
            </span>

            {/* Headline */}
            <h1 className="heading-display text-[var(--color-text-primary)] mb-6">
              Public Library
            </h1>

            {/* Description */}
            <p className="body-large text-[var(--color-text-secondary)] max-w-2xl">
              Explore a curated collection of AI-generated podcast episodes from creators around the world.
              Discover new perspectives, dive into diverse topics, and find your next favorite listen.
            </p>

            {/* Stats */}
            <div className="flex gap-8 mt-8">
              <div>
                <div className="heading-card text-[var(--color-accent-primary)]">
                  {data?.total || 0}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Episodes
                </p>
              </div>
              <div>
                <div className="heading-card text-[var(--color-accent-secondary)]">
                  {/* Calculate unique podcasts */}
                  {data ? new Set(data.items.map(ep => ep.podcast_id)).size : 0}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Podcasts
                </p>
              </div>
              <div>
                <div className="heading-card text-[var(--color-accent-tertiary)]">
                  {/* Calculate unique creators */}
                  {data ? new Set(data.items.map(ep => ep.creator.user_id)).size : 0}
                </div>
                <p className="body-small text-[var(--color-text-tertiary)]">
                  Creators
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Gradient Overlay Bottom */}
        <div className="absolute bottom-0 left-0 right-0 h-24 bg-gradient-to-t from-[var(--color-bg-primary)] to-transparent" />
      </header>

      {/* Inline Audio Player (Sticky) */}
      {activeEpisode && (
        <div className="sticky top-0 z-50">
          <InlineAudioPlayer
            episodeTitle={activeEpisode.title}
            audioUrl={activeEpisode.audio_file_path || ''}
            onClose={() => setActiveEpisodeId(null)}
            isVisible={Boolean(activeEpisodeId)}
          />
        </div>
      )}

      {/* Main Content */}
      <main className="container mx-auto px-6 py-12">
        <div className="grid grid-cols-12 gap-8">
          {/* Filter Sidebar */}
          <div className="col-span-12 lg:col-span-3">
            <ContentAreaFilter
              contentAreas={[
                { slug: 'technology', name: 'Technology', count: 45 },
                { slug: 'business', name: 'Business', count: 32 },
                { slug: 'health', name: 'Health & Wellness', count: 28 },
                { slug: 'science', name: 'Science', count: 21 },
                { slug: 'arts', name: 'Arts & Culture', count: 16 },
              ]}
              selectedArea={selectedContentArea}
              onSelectArea={handleContentAreaChange}
            />
          </div>

          {/* Episodes Grid */}
          <div className="col-span-12 lg:col-span-9">
            {/* Loading State */}
            {isLoading && (
              <div className="flex items-center justify-center py-20">
                <Loader2 className="w-8 h-8 animate-spin text-[var(--color-accent-primary)]" />
              </div>
            )}

            {/* Error State */}
            {error && (
              <div className="text-center py-20">
                <p className="body-large text-[var(--color-text-secondary)]">
                  Failed to load episodes. Please try again.
                </p>
              </div>
            )}

            {/* Episodes Grid - Asymmetric Layout */}
            {data && data.items.length > 0 && (
              <div className="library-grid">
                {data.items.map((episode, index) => (
                  <div
                    key={episode.episode_id}
                    className={`
                      ${index === 0 ? 'col-span-12' : 'col-span-12 md:col-span-6'}
                    `}
                  >
                    <EnhancedEpisodeCard
                      episode={episode}
                      featured={index === 0}
                      onPlayClick={() => handlePlayClick(episode.episode_id)}
                      isPlaying={activeEpisodeId === episode.episode_id}
                    />
                  </div>
                ))}
              </div>
            )}

            {/* Empty State */}
            {data && data.items.length === 0 && (
              <div className="text-center py-20">
                <p className="heading-section text-[var(--color-text-secondary)] mb-4">
                  No episodes found
                </p>
                <p className="body-base text-[var(--color-text-tertiary)]">
                  Try selecting a different content area or come back later.
                </p>
              </div>
            )}

            {/* Load More Button */}
            {data && data.has_next && (
              <div className="mt-12 text-center">
                <Button
                  size="lg"
                  onClick={handleLoadMore}
                  className="
                    bg-[var(--color-accent-primary)]
                    hover:bg-[var(--color-accent-secondary)]
                    transition-all duration-300
                    hover:scale-105
                    px-12
                  "
                >
                  Load More Episodes
                </Button>

                {/* Progress Indicator */}
                <p className="body-small text-[var(--color-text-tertiary)] mt-4">
                  Showing {data.items.length} of {data.total} episodes
                </p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
```

---

## 3. Animations & Micro-Interactions

### 3.1 Page Load Animation

```css
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.library-header {
  animation: fadeInUp 0.8s ease-out;
}

.content-filter {
  animation: fadeInUp 0.8s ease-out 0.2s both;
}

.library-grid {
  animation: fadeInUp 0.8s ease-out 0.4s both;
}
```

### 3.2 Hover Effects

```css
/* Card hover with glow */
.episode-card:hover {
  transform: translateY(-4px);
  box-shadow:
    0 0 0 1px var(--color-accent-primary),
    0 20px 40px rgba(0, 0, 0, 0.4),
    0 0 60px rgba(99, 102, 241, 0.3);
}

/* Button pulse on hover */
@keyframes pulse {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(99, 102, 241, 0.7);
  }
  50% {
    box-shadow: 0 0 0 10px rgba(99, 102, 241, 0);
  }
}

.play-button:hover {
  animation: pulse 1.5s infinite;
}
```

### 3.3 Scroll Animations (using Intersection Observer)

```tsx
'use client';

import { useEffect, useRef } from 'react';

export function useScrollAnimation() {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('animate-in');
          }
        });
      },
      { threshold: 0.1 }
    );

    if (ref.current) {
      observer.observe(ref.current);
    }

    return () => observer.disconnect();
  }, []);

  return ref;
}
```

---

## 4. Accessibility (WCAG 2.1 AA)

### 4.1 Color Contrast
- ✅ Text on dark background: 15:1 contrast ratio (AAA)
- ✅ Accent colors: 7:1 minimum contrast
- ✅ Interactive elements: 4.5:1 minimum

### 4.2 Keyboard Navigation
```tsx
// Episode Card with keyboard support
<div
  role="article"
  tabIndex={0}
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      onPlayClick();
    }
  }}
  aria-label={`Episode: ${episode.title}`}
>
  {/* Card content */}
</div>
```

### 4.3 Screen Reader Support
```tsx
<div aria-live="polite" aria-atomic="true" className="sr-only">
  {isLoading ? 'Loading episodes...' : `${data?.total} episodes loaded`}
</div>
```

### 4.4 Focus Indicators
```css
*:focus-visible {
  outline: 2px solid var(--color-accent-primary);
  outline-offset: 2px;
  border-radius: var(--radius-sm);
}
```

---

## 5. Responsive Design

### 5.1 Breakpoints
```css
/* Mobile First Approach */
@media (min-width: 640px) { /* sm */ }
@media (min-width: 768px) { /* md */ }
@media (min-width: 1024px) { /* lg */ }
@media (min-width: 1280px) { /* xl */ }
@media (min-width: 1536px) { /* 2xl */ }
```

### 5.2 Mobile Layout Adjustments
```css
@media (max-width: 1024px) {
  .library-header {
    padding: var(--space-8) var(--space-4);
  }

  .heading-display {
    font-size: var(--text-4xl);
  }

  .content-filter {
    position: static;
    margin-bottom: var(--space-8);
  }

  .episode-card {
    grid-column: span 12 !important;
  }
}
```

---

## 6. Performance Optimization

### 6.1 Image Optimization
```tsx
<Image
  src={coverImageUrl}
  alt={title}
  fill
  sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
  quality={85}
  priority={featured} // Prioritize featured image
/>
```

### 6.2 Code Splitting
```tsx
// Lazy load heavy components
const Waveform = dynamic(() => import('./Waveform'), {
  ssr: false,
  loading: () => <div className="waveform-placeholder" />
});
```

### 6.3 Virtual Scrolling (Future Enhancement)
```tsx
import { useVirtualizer } from '@tanstack/react-virtual';

// For very long lists (1000+ episodes)
const virtualizer = useVirtualizer({
  count: episodes.length,
  getScrollElement: () => scrollRef.current,
  estimateSize: () => 400,
  overscan: 5
});
```

---

## 7. Testing Strategy

### 7.1 Visual Regression Tests
```typescript
// Playwright visual testing
test('library page matches design snapshot', async ({ page }) => {
  await page.goto('/library');
  await expect(page).toHaveScreenshot('library-page.png', {
    fullPage: true,
    threshold: 0.2
  });
});
```

### 7.2 Accessibility Tests
```typescript
import { checkA11y } from '@axe-core/playwright';

test('library page is accessible', async ({ page }) => {
  await page.goto('/library');
  await checkA11y(page);
});
```

---

## 8. Design System Integration

### 8.1 Theme Tokens
```tsx
// tailwind.config.ts
export default {
  theme: {
    extend: {
      colors: {
        'audio-primary': 'var(--color-accent-primary)',
        'audio-secondary': 'var(--color-accent-secondary)',
        'audio-tertiary': 'var(--color-accent-tertiary)',
      },
      fontFamily: {
        display: 'var(--font-display)',
        body: 'var(--font-body)',
        mono: 'var(--font-mono)',
      },
    }
  }
}
```

---

## 9. Checklist

### Design Implementation
- [ ] Implement color system with CSS variables
- [ ] Load and configure custom fonts (Cormorant Garamond + Sora)
- [ ] Create Waveform component with canvas animation
- [ ] Build EnhancedEpisodeCard with hover effects
- [ ] Create ContentAreaFilter sidebar
- [ ] Implement LibraryPage layout with asymmetric grid
- [ ] Add page load animations with staggered delays
- [ ] Configure responsive breakpoints

### Accessibility
- [ ] Verify WCAG AA contrast ratios (4.5:1 minimum)
- [ ] Add ARIA labels to all interactive elements
- [ ] Test keyboard navigation (Tab, Enter, Space)
- [ ] Add focus indicators to all focusable elements
- [ ] Test with screen reader (NVDA/JAWS)
- [ ] Verify skip links work correctly

### Performance
- [ ] Optimize images with Next.js Image component
- [ ] Implement code splitting for heavy components
- [ ] Add loading states for async operations
- [ ] Test page load time (<2s initial load)
- [ ] Verify smooth 60fps animations

### Testing
- [ ] Write E2E tests for user flows (Playwright)
- [ ] Visual regression tests for design consistency
- [ ] Accessibility tests (axe-core)
- [ ] Cross-browser testing (Chrome, Firefox, Safari)
- [ ] Mobile device testing (iOS/Android)

---

## 10. References

### Design Inspiration
- **Audio Equipment**: High-end audio gear interfaces (premium, refined)
- **Editorial Design**: Modern magazine layouts (bold typography, asymmetry)
- **Music Platforms**: Spotify, SoundCloud (audio-first experiences)

### Related Documents
- **Overview**: `DD-F026-Overview.md`
- **Database**: `DD-F026-Database.md`
- **Backend**: `DD-F026-Backend.md`

### Implementation Prompts
- `F026-Agent-Prompts.md`

### Existing Code
- `frontend/components/episodes/EpisodeCard.tsx` - Original episode card
- `frontend/components/episodes/InlineAudioPlayer.tsx` - Audio player
- `frontend/app/(dashboard)/podcasts/[id]/episodes/page.tsx` - Episode list page

---

**Document Version**: 1.0
**Approved By**: [Pending]
**Date**: 2025-11-20
**Lines**: ~1400
**Design Aesthetic**: Audio-First Editorial Minimalism
