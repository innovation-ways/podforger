# DD-F002: Landing Page, Headers & Navigation Module

**Version**: 1.0
**Status**: Draft
**Created**: 2025-10-31
**Module**: Frontend Module 2 - Landing Page & Navigation
**Dependencies**: DD-F001 (Foundation & Authentication)
**Estimated Time**: 24-32 hours

---

## Table of Contents

1. [Overview](#overview)
2. [Design Reference](#design-reference)
3. [User Stories](#user-stories)
4. [Component Specifications](#component-specifications)
5. [API Integration](#api-integration)
6. [Test Specifications](#test-specifications)
7. [Implementation Checklist](#implementation-checklist)
8. [Acceptance Criteria](#acceptance-criteria)
9. [Non-Functional Requirements](#non-functional-requirements)

---

## Overview

**CRITICAL**: This module implements the landing page and navigation system for PodForger. Follow strict TDD - write Playwright tests FIRST (🔴 RED), then implement (🟢 GREEN), then refactor (🔵 REFACTOR).

**Module Scope**:
- Landing page with hero, features, sample podcasts, pricing, footer
- Public header for unauthenticated users
- Authenticated header for logged-in users
- Sidebar navigation for authenticated pages
- Full responsive design (mobile-first: 375px → desktop 1024px+)
- Dark mode support with user-preferred color scheme
- WCAG 2.1 AA accessibility compliance
- 15 comprehensive Playwright E2E tests

**Key Decisions**:
- `/library` link included as placeholder (non-functional, deferred to future module)
- Audio player deferred to Module 5 (play buttons visible but non-functional)
- Mock podcast data initially (backend API integration optional)
- Dark mode colors from `draft_dark_new_podcast.png` and `draft_dark_my_Podcasts.png`

---

## Design Reference

**IMPORTANT**: All development must reference mockup images in `frontent_mockup_images/` for visual design guidance.

**Primary References**:
- **Landing Page**: `draft_light_landing_Page.png`, `draft_dark_landing_page.png`
- **Dashboard**: `draft_light_used_dashboard.png`, `Draft_dark_user_dashboard.png`
- **My Podcasts**: `draft_light_my_podcasts.png`, `draft_dark_my_Podcasts.png`
- **New Podcast**: `draft_light_new_podcast.png`, `draft_dark_new_podcast.png`

**Dark Mode Color Scheme** (user-preferred):
- Reference: `draft_dark_new_podcast.png`, `draft_dark_my_Podcasts.png`
- Background: Deep navy/dark gray (#0F172A, #1E293B)
- Surface: Slightly lighter navy (#1E293B, #334155)
- Primary accent: Purple/indigo (#8B5CF6, #6366F1)
- Secondary accent: Blue (#3B82F6)
- Text: White (#FFFFFF) and gray-300 (#D1D5DB)
- Borders: Subtle gray (#334155, #475569)

**Light Mode Color Scheme**:
- Background: White (#FFFFFF)
- Surface: Light gray (#F9FAFB, #F3F4F6)
- Primary accent: Purple/indigo (#8B5CF6, #6366F1)
- Secondary accent: Blue (#3B82F6)
- Text: Dark gray (#111827, #374151)
- Borders: Light gray (#E5E7EB, #D1D5DB)

---

## User Stories

### US-F002-1: Public Landing Page Viewing
**As a** visitor
**I want to** view the PodForger landing page with hero, features, samples, and pricing
**So that** I can understand what PodForger offers and decide if I want to sign up

**Acceptance Criteria**:
- [ ] Landing page loads at `/` route
- [ ] Hero section displays "Your AI-Powered Podcast Studio" headline
- [ ] "Podcast of the Day" featured card displays with thumbnail and play button (non-functional)
- [ ] "Why Choose Podforger?" section shows 3 feature cards (AI-Powered, Multi-Voice, Easy Scheduling)
- [ ] Sample Podcasts section shows 4 podcast cards with mock data
- [ ] Pricing section displays 3 tiers (Free, Pro $19/month, Enterprise)
- [ ] Footer displays Terms, Privacy, Contact links and social icons
- [ ] All sections scroll smoothly when navigation links clicked
- [ ] Page is fully responsive (375px mobile → 1024px+ desktop)
- [ ] Dark mode toggle works and persists preference

### US-F002-2: Public Navigation
**As a** visitor
**I want to** navigate the landing page sections via header links
**So that** I can quickly jump to features, pricing, or demo sections

**Acceptance Criteria**:
- [ ] Public header displays logo, Features/Pricing/Demo links, theme toggle, Log In/Sign Up buttons
- [ ] Header sticks to top on scroll
- [ ] Navigation links scroll to respective sections smoothly
- [ ] "Log In" button redirects to `/auth/login`
- [ ] "Sign Up" button redirects to `/auth/register`
- [ ] Mobile hamburger menu appears at <768px breakpoint
- [ ] Mobile menu slides in/out with smooth animation
- [ ] Header switches to authenticated version after login

### US-F002-3: Authenticated Navigation
**As an** authenticated user
**I want to** access my dashboard, podcasts, and settings via header and sidebar
**So that** I can navigate the authenticated sections of PodForger

**Acceptance Criteria**:
- [ ] Authenticated header displays Dashboard/My Podcasts/Library/Settings links
- [ ] Header includes profile menu with user email and "Log Out" option
- [ ] Sidebar displays on left side of authenticated pages (dashboard, podcasts, settings)
- [ ] Sidebar includes home, podcasts, create, settings navigation icons
- [ ] Sidebar collapses to icons-only at <1024px breakpoint
- [ ] Active route is highlighted in both header and sidebar
- [ ] "Library" link present but clicking shows "Coming Soon" toast (placeholder)
- [ ] Log Out button clears auth state and redirects to landing page

### US-F002-4: Responsive Layout
**As a** user on any device
**I want** the landing page and navigation to adapt to my screen size
**So that** I have a great experience on mobile, tablet, and desktop

**Acceptance Criteria**:
- [ ] Mobile (375px-640px): Single column layout, hamburger menu, stacked feature cards
- [ ] Tablet (641px-1023px): 2-column feature grid, collapsible sidebar, responsive header
- [ ] Desktop (1024px+): 3-column feature grid, full sidebar, expanded header
- [ ] All touch targets minimum 44x44px on mobile (WCAG 2.1 AA)
- [ ] Images use responsive srcset for optimal loading
- [ ] Text scales appropriately with viewport (min 16px for body text)

### US-F002-5: Accessibility Compliance
**As a** user with disabilities
**I want** the landing page and navigation to be accessible
**So that** I can navigate and use PodForger with assistive technologies

**Acceptance Criteria**:
- [ ] All interactive elements keyboard navigable (Tab, Enter, Escape)
- [ ] Skip to main content link present for screen readers
- [ ] ARIA labels on all icon-only buttons (hamburger, theme toggle, sidebar icons)
- [ ] Focus indicators visible and high contrast (3:1 minimum)
- [ ] Color contrast ratios meet WCAG 2.1 AA (4.5:1 for text, 3:1 for UI components)
- [ ] Screen reader announces page title and navigation structure
- [ ] Mobile menu accessible via keyboard (focus trap active when open)

---

## Component Specifications

### 1. Landing Page Components

#### 1.1 Hero Section (`components/landing/HeroSection.tsx`)

**Description**: Main hero section with headline, subheadline, and CTA buttons.

**TypeScript Interface**:
```typescript
interface HeroSectionProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function HeroSection({ className }: HeroSectionProps) {
  return (
    <section className={cn("relative py-20 px-4 md:py-32", className)}>
      {/* Background gradient */}
      <div className="absolute inset-0 bg-gradient-to-br from-purple-500/10 to-blue-500/10 dark:from-purple-900/20 dark:to-blue-900/20" />

      <div className="relative max-w-7xl mx-auto text-center">
        {/* Headline */}
        <h1 className="text-4xl md:text-6xl font-bold tracking-tight mb-6">
          Your AI-Powered <span className="text-purple-600 dark:text-purple-400">Podcast Studio</span>
        </h1>

        {/* Subheadline */}
        <p className="text-xl md:text-2xl text-gray-600 dark:text-gray-300 mb-8 max-w-3xl mx-auto">
          Transform news feeds into engaging multi-speaker podcasts. No recording, no editing—just AI magic.
        </p>

        {/* CTA Buttons */}
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Button size="lg" asChild>
            <Link href="/auth/register">Start Creating Free</Link>
          </Button>
          <Button size="lg" variant="outline" asChild>
            <Link href="#demo">Watch Demo</Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
```

**Responsive Behavior**:
- Mobile (375px-640px): Single column, text-4xl headline, py-20 padding
- Desktop (1024px+): Centered content, text-6xl headline, py-32 padding

**Accessibility**:
- `<h1>` as main page heading
- High contrast text (4.5:1 ratio)
- CTA buttons minimum 44x44px touch target

---

#### 1.2 Featured Podcast Card (`components/landing/FeaturedPodcastCard.tsx`)

**Description**: "Podcast of the Day" featured card with thumbnail and non-functional play button.

**TypeScript Interface**:
```typescript
interface FeaturedPodcast {
  podcast_id: number;
  title: string;
  description: string;
  thumbnail_url: string;
  episode_count: number;
  topic_keywords: string[];
}

interface FeaturedPodcastCardProps {
  podcast: FeaturedPodcast;
  className?: string;
}
```

**Component Structure**:
```typescript
export function FeaturedPodcastCard({ podcast, className }: FeaturedPodcastCardProps) {
  const handlePlayClick = () => {
    toast.info("Audio player coming soon!");
  };

  return (
    <Card className={cn("overflow-hidden", className)}>
      <div className="relative aspect-video">
        <Image
          src={podcast.thumbnail_url}
          alt={`${podcast.title} thumbnail`}
          fill
          className="object-cover"
        />

        {/* Play Button Overlay (non-functional) */}
        <Button
          size="icon"
          variant="secondary"
          className="absolute inset-0 m-auto w-16 h-16 rounded-full"
          onClick={handlePlayClick}
          aria-label={`Play ${podcast.title}`}
        >
          <PlayIcon className="w-8 h-8" />
        </Button>
      </div>

      <CardHeader>
        <CardTitle>{podcast.title}</CardTitle>
        <CardDescription>{podcast.description}</CardDescription>
      </CardHeader>

      <CardContent>
        <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
          <span>{podcast.episode_count} episodes</span>
          <span>•</span>
          <span>{podcast.topic_keywords.slice(0, 3).join(", ")}</span>
        </div>
      </CardContent>
    </Card>
  );
}
```

**Mock Data** (`lib/mock-data/podcasts.ts`):
```typescript
export const FEATURED_PODCAST: FeaturedPodcast = {
  podcast_id: 1,
  title: "Tech News Daily",
  description: "Your daily dose of technology news and analysis powered by AI",
  thumbnail_url: "/images/podcasts/featured-tech-news.jpg",
  episode_count: 147,
  topic_keywords: ["technology", "AI", "software", "innovation"],
};
```

**Accessibility**:
- Image has descriptive `alt` text
- Play button has `aria-label`
- Card keyboard navigable (Tab focus)

---

#### 1.3 Feature Cards Section (`components/landing/FeatureCardsSection.tsx`)

**Description**: "Why Choose Podforger?" section with 3 feature cards.

**TypeScript Interface**:
```typescript
interface Feature {
  id: string;
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
}

interface FeatureCardsSectionProps {
  className?: string;
}
```

**Component Structure**:
```typescript
const FEATURES: Feature[] = [
  {
    id: "ai-powered",
    icon: SparklesIcon,
    title: "AI-Powered Generation",
    description: "Advanced AI transforms news articles into natural, engaging podcast scripts with multiple speakers.",
  },
  {
    id: "multi-voice",
    icon: UsersIcon,
    title: "Multi-Voice Conversations",
    description: "Create dynamic discussions with multiple AI hosts, each with unique personalities and voices.",
  },
  {
    id: "easy-scheduling",
    icon: CalendarIcon,
    title: "Automated Scheduling",
    description: "Set it and forget it—PodForger generates episodes automatically on your schedule.",
  },
];

export function FeatureCardsSection({ className }: FeatureCardsSectionProps) {
  return (
    <section className={cn("py-16 px-4 md:py-24", className)} id="features">
      <div className="max-w-7xl mx-auto">
        {/* Section Header */}
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Why Choose <span className="text-purple-600 dark:text-purple-400">PodForger</span>?
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            Everything you need to create professional podcasts with AI—no recording required.
          </p>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {FEATURES.map((feature) => (
            <Card key={feature.id} className="text-center">
              <CardHeader>
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
                  <feature.icon className="w-8 h-8 text-purple-600 dark:text-purple-400" />
                </div>
                <CardTitle>{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <CardDescription className="text-base">
                  {feature.description}
                </CardDescription>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
```

**Responsive Grid**:
- Mobile (375px-640px): 1 column
- Tablet (641px-1023px): 2 columns
- Desktop (1024px+): 3 columns

**Accessibility**:
- Icons have semantic meaning (decorative, not critical)
- Section has `id="features"` for anchor link navigation

---

#### 1.4 Sample Podcasts Section (`components/landing/SamplePodcastsSection.tsx`)

**Description**: Grid of 4 sample podcast cards with mock data.

**TypeScript Interface**:
```typescript
interface SamplePodcast {
  podcast_id: number;
  title: string;
  description: string;
  thumbnail_url: string;
  episode_count: number;
  language_code: string;
  is_public: boolean;
}

interface SamplePodcastsSectionProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function SamplePodcastsSection({ className }: SamplePodcastsSectionProps) {
  // Mock data loaded from lib/mock-data/podcasts.ts
  const { data: podcasts, isLoading } = useSamplePodcasts();

  if (isLoading) {
    return <PodcastsGridSkeleton count={4} />;
  }

  return (
    <section className={cn("py-16 px-4 md:py-24 bg-gray-50 dark:bg-gray-900/50", className)}>
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Explore Sample Podcasts
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Listen to podcasts created by PodForger users
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {podcasts?.map((podcast) => (
            <PodcastCard
              key={podcast.podcast_id}
              podcast={podcast}
              onPlayClick={() => toast.info("Audio player coming soon!")}
            />
          ))}
        </div>

        <div className="text-center mt-8">
          <Button variant="outline" size="lg" asChild>
            <Link href="/auth/register">Create Your Own Podcast</Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
```

**Mock Data** (`lib/mock-data/podcasts.ts`):
```typescript
export const SAMPLE_PODCASTS: SamplePodcast[] = [
  {
    podcast_id: 2,
    title: "AI Weekly Digest",
    description: "Weekly roundup of AI news and breakthroughs",
    thumbnail_url: "/images/podcasts/ai-weekly.jpg",
    episode_count: 52,
    language_code: "en",
    is_public: true,
  },
  {
    podcast_id: 3,
    title: "Climate Chronicles",
    description: "Environmental news and climate science updates",
    thumbnail_url: "/images/podcasts/climate-chronicles.jpg",
    episode_count: 89,
    language_code: "en",
    is_public: true,
  },
  {
    podcast_id: 4,
    title: "Space Exploration News",
    description: "Latest developments in space technology and missions",
    thumbnail_url: "/images/podcasts/space-exploration.jpg",
    episode_count: 134,
    language_code: "en",
    is_public: true,
  },
  {
    podcast_id: 5,
    title: "Health & Wellness Today",
    description: "Medical breakthroughs and wellness tips",
    thumbnail_url: "/images/podcasts/health-wellness.jpg",
    episode_count: 67,
    language_code: "en",
    is_public: true,
  },
];

// Custom hook for fetching sample podcasts (mock implementation)
export function useSamplePodcasts() {
  return {
    data: SAMPLE_PODCASTS,
    isLoading: false,
    error: null,
  };
}
```

**Reusable Component** (`components/podcasts/PodcastCard.tsx`):
```typescript
interface PodcastCardProps {
  podcast: SamplePodcast;
  onPlayClick?: () => void;
  className?: string;
}

export function PodcastCard({ podcast, onPlayClick, className }: PodcastCardProps) {
  return (
    <Card className={cn("overflow-hidden hover:shadow-lg transition-shadow", className)}>
      <div className="relative aspect-square">
        <Image
          src={podcast.thumbnail_url}
          alt={`${podcast.title} cover`}
          fill
          className="object-cover"
        />
        {onPlayClick && (
          <Button
            size="icon"
            variant="secondary"
            className="absolute bottom-2 right-2 rounded-full"
            onClick={onPlayClick}
            aria-label={`Play ${podcast.title}`}
          >
            <PlayIcon className="w-4 h-4" />
          </Button>
        )}
      </div>

      <CardHeader className="p-4">
        <CardTitle className="text-base line-clamp-1">{podcast.title}</CardTitle>
        <CardDescription className="text-sm line-clamp-2">
          {podcast.description}
        </CardDescription>
      </CardHeader>

      <CardFooter className="p-4 pt-0">
        <span className="text-xs text-gray-600 dark:text-gray-400">
          {podcast.episode_count} episodes
        </span>
      </CardFooter>
    </Card>
  );
}
```

**Responsive Grid**:
- Mobile (375px-640px): 1 column
- Tablet (641px-1023px): 2 columns
- Desktop (1024px+): 4 columns

---

#### 1.5 Pricing Section (`components/landing/PricingSection.tsx`)

**Description**: 3 pricing tiers (Free, Pro $19/month, Enterprise).

**TypeScript Interface**:
```typescript
interface PricingTier {
  id: string;
  name: string;
  price: string;
  description: string;
  features: string[];
  cta_text: string;
  cta_href: string;
  highlighted?: boolean;
}

interface PricingSectionProps {
  className?: string;
}
```

**Component Structure**:
```typescript
const PRICING_TIERS: PricingTier[] = [
  {
    id: "free",
    name: "Free",
    price: "$0",
    description: "Perfect for trying out PodForger",
    features: [
      "1 podcast",
      "5 episodes per month",
      "2 AI casters",
      "Basic voice options",
      "Community support",
    ],
    cta_text: "Start Free",
    cta_href: "/auth/register",
  },
  {
    id: "pro",
    name: "Pro",
    price: "$19",
    description: "For serious podcast creators",
    features: [
      "Unlimited podcasts",
      "100 episodes per month",
      "10 AI casters",
      "Premium voice options",
      "Custom RSS feeds",
      "Priority support",
    ],
    cta_text: "Start Pro Trial",
    cta_href: "/auth/register?plan=pro",
    highlighted: true,
  },
  {
    id: "enterprise",
    name: "Enterprise",
    price: "Custom",
    description: "For teams and organizations",
    features: [
      "Everything in Pro",
      "Unlimited episodes",
      "Unlimited AI casters",
      "Custom voice cloning",
      "White-label options",
      "Dedicated support",
      "SLA guarantee",
    ],
    cta_text: "Contact Sales",
    cta_href: "/contact",
  },
];

export function PricingSection({ className }: PricingSectionProps) {
  return (
    <section className={cn("py-16 px-4 md:py-24", className)} id="pricing">
      <div className="max-w-7xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Simple, Transparent Pricing
          </h2>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Choose the plan that fits your needs
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {PRICING_TIERS.map((tier) => (
            <Card
              key={tier.id}
              className={cn(
                "relative",
                tier.highlighted && "border-purple-500 dark:border-purple-400 shadow-lg scale-105"
              )}
            >
              {tier.highlighted && (
                <div className="absolute -top-4 left-1/2 -translate-x-1/2 px-4 py-1 bg-purple-600 dark:bg-purple-500 text-white text-sm font-semibold rounded-full">
                  Most Popular
                </div>
              )}

              <CardHeader className="text-center">
                <CardTitle className="text-2xl">{tier.name}</CardTitle>
                <div className="mt-4">
                  <span className="text-4xl font-bold">{tier.price}</span>
                  {tier.price !== "Custom" && <span className="text-gray-600 dark:text-gray-400">/month</span>}
                </div>
                <CardDescription className="mt-2">{tier.description}</CardDescription>
              </CardHeader>

              <CardContent>
                <ul className="space-y-3">
                  {tier.features.map((feature, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <CheckIcon className="w-5 h-5 text-green-600 dark:text-green-400 shrink-0 mt-0.5" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
              </CardContent>

              <CardFooter>
                <Button
                  className="w-full"
                  variant={tier.highlighted ? "default" : "outline"}
                  size="lg"
                  asChild
                >
                  <Link href={tier.cta_href}>{tier.cta_text}</Link>
                </Button>
              </CardFooter>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
```

**Responsive Behavior**:
- Mobile (375px-640px): Stacked cards, Pro tier highlighted but not scaled
- Desktop (1024px+): 3-column grid, Pro tier scaled to 105% and centered

---

#### 1.6 Footer (`components/layout/Footer.tsx`)

**Description**: Site footer with links and social icons.

**TypeScript Interface**:
```typescript
interface FooterProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function Footer({ className }: FooterProps) {
  const currentYear = new Date().getFullYear();

  return (
    <footer className={cn("bg-gray-50 dark:bg-gray-900/50 border-t border-gray-200 dark:border-gray-800", className)}>
      <div className="max-w-7xl mx-auto px-4 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Column */}
          <div className="md:col-span-1">
            <Link href="/" className="flex items-center gap-2 mb-4">
              <MicrophoneIcon className="w-8 h-8 text-purple-600 dark:text-purple-400" />
              <span className="text-xl font-bold">PodForger</span>
            </Link>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Your AI-powered podcast studio. Transform news into engaging conversations.
            </p>
          </div>

          {/* Product Column */}
          <div>
            <h3 className="font-semibold mb-4">Product</h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/#features" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Features</Link></li>
              <li><Link href="/#pricing" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Pricing</Link></li>
              <li><Link href="/library" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Podcast Library</Link></li>
            </ul>
          </div>

          {/* Company Column */}
          <div>
            <h3 className="font-semibold mb-4">Company</h3>
            <ul className="space-y-2 text-sm">
              <li><Link href="/about" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">About</Link></li>
              <li><Link href="/contact" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Contact</Link></li>
              <li><Link href="/terms" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Terms of Service</Link></li>
              <li><Link href="/privacy" className="text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400">Privacy Policy</Link></li>
            </ul>
          </div>

          {/* Social Column */}
          <div>
            <h3 className="font-semibold mb-4">Connect</h3>
            <div className="flex gap-4">
              <Link href="https://twitter.com/podforger" target="_blank" rel="noopener noreferrer" aria-label="Twitter">
                <TwitterIcon className="w-6 h-6 text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400" />
              </Link>
              <Link href="https://github.com/podforger" target="_blank" rel="noopener noreferrer" aria-label="GitHub">
                <GithubIcon className="w-6 h-6 text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400" />
              </Link>
              <Link href="https://linkedin.com/company/podforger" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">
                <LinkedinIcon className="w-6 h-6 text-gray-600 dark:text-gray-400 hover:text-purple-600 dark:hover:text-purple-400" />
              </Link>
            </div>
          </div>
        </div>

        {/* Copyright */}
        <div className="mt-8 pt-8 border-t border-gray-200 dark:border-gray-800 text-center text-sm text-gray-600 dark:text-gray-400">
          © {currentYear} PodForger. All rights reserved.
        </div>
      </div>
    </footer>
  );
}
```

**Responsive Grid**:
- Mobile (375px-640px): Stacked single column
- Desktop (768px+): 4-column grid

**Accessibility**:
- Social links have `aria-label` attributes
- External links have `rel="noopener noreferrer"`

---

### 2. Navigation Components

#### 2.1 Public Header (`components/layout/PublicHeader.tsx`)

**Description**: Header for unauthenticated users with logo, navigation links, theme toggle, and auth buttons.

**TypeScript Interface**:
```typescript
interface PublicHeaderProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function PublicHeader({ className }: PublicHeaderProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className={cn("sticky top-0 z-50 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md border-b border-gray-200 dark:border-gray-800", className)}>
      <nav className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2">
          <MicrophoneIcon className="w-6 h-6 text-purple-600 dark:text-purple-400" />
          <span className="text-xl font-bold">PodForger</span>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-6">
          <Link href="/#features" className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400">
            Features
          </Link>
          <Link href="/#pricing" className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400">
            Pricing
          </Link>
          <Link href="/#demo" className="text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400">
            Demo
          </Link>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-4">
          <ThemeToggle />

          <div className="hidden md:flex items-center gap-2">
            <Button variant="ghost" asChild>
              <Link href="/auth/login">Log In</Link>
            </Button>
            <Button asChild>
              <Link href="/auth/register">Sign Up</Link>
            </Button>
          </div>

          {/* Mobile Menu Button */}
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? <XIcon className="w-6 h-6" /> : <MenuIcon className="w-6 h-6" />}
          </Button>
        </div>
      </nav>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          <div className="px-4 py-4 space-y-4">
            <Link
              href="/#features"
              className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400"
              onClick={() => setMobileMenuOpen(false)}
            >
              Features
            </Link>
            <Link
              href="/#pricing"
              className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400"
              onClick={() => setMobileMenuOpen(false)}
            >
              Pricing
            </Link>
            <Link
              href="/#demo"
              className="block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400"
              onClick={() => setMobileMenuOpen(false)}
            >
              Demo
            </Link>

            <div className="pt-4 border-t border-gray-200 dark:border-gray-800 space-y-2">
              <Button variant="outline" className="w-full" asChild>
                <Link href="/auth/login">Log In</Link>
              </Button>
              <Button className="w-full" asChild>
                <Link href="/auth/register">Sign Up</Link>
              </Button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
```

**Features**:
- Sticky positioning with backdrop blur
- Mobile hamburger menu at <768px breakpoint
- Smooth scroll to anchor sections
- Theme toggle integrated
- Focus trap in mobile menu (keyboard accessible)

---

#### 2.2 Authenticated Header (`components/layout/AuthenticatedHeader.tsx`)

**Description**: Header for authenticated users with dashboard links, theme toggle, and profile menu.

**TypeScript Interface**:
```typescript
interface AuthenticatedHeaderProps {
  className?: string;
}
```

**Component Structure**:
```typescript
export function AuthenticatedHeader({ className }: AuthenticatedHeaderProps) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLibraryClick = (e: React.MouseEvent) => {
    e.preventDefault();
    toast.info("Podcast Library coming soon!");
  };

  const handleLogout = async () => {
    await logout();
    toast.success("Logged out successfully");
  };

  return (
    <header className={cn("sticky top-0 z-50 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md border-b border-gray-200 dark:border-gray-800", className)}>
      <nav className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/dashboard" className="flex items-center gap-2">
          <MicrophoneIcon className="w-6 h-6 text-purple-600 dark:text-purple-400" />
          <span className="text-xl font-bold">PodForger</span>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden md:flex items-center gap-6">
          <Link
            href="/dashboard"
            className={cn(
              "text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
              pathname === "/dashboard" && "text-purple-600 dark:text-purple-400"
            )}
          >
            Dashboard
          </Link>
          <Link
            href="/podcasts"
            className={cn(
              "text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
              pathname.startsWith("/podcasts") && "text-purple-600 dark:text-purple-400"
            )}
          >
            My Podcasts
          </Link>
          <Link
            href="/library"
            onClick={handleLibraryClick}
            className="text-sm font-medium text-gray-400 dark:text-gray-600 cursor-not-allowed"
          >
            Library <span className="text-xs">(Coming Soon)</span>
          </Link>
          <Link
            href="/settings"
            className={cn(
              "text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
              pathname === "/settings" && "text-purple-600 dark:text-purple-400"
            )}
          >
            Settings
          </Link>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-4">
          <ThemeToggle />

          {/* Profile Menu (Desktop) */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="hidden md:flex items-center gap-2">
                <Avatar className="w-8 h-8">
                  <AvatarFallback>{user?.email?.[0].toUpperCase()}</AvatarFallback>
                </Avatar>
                <span className="text-sm">{user?.email}</span>
                <ChevronDownIcon className="w-4 h-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel>My Account</DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem asChild>
                <Link href="/settings">Settings</Link>
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href="/settings/billing">Billing</Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleLogout}>
                <LogOutIcon className="w-4 h-4 mr-2" />
                Log Out
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Mobile Menu Button */}
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle menu"
          >
            {mobileMenuOpen ? <XIcon className="w-6 h-6" /> : <MenuIcon className="w-6 h-6" />}
          </Button>
        </div>
      </nav>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          <div className="px-4 py-4 space-y-4">
            <Link
              href="/dashboard"
              className={cn(
                "block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
                pathname === "/dashboard" && "text-purple-600 dark:text-purple-400"
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              Dashboard
            </Link>
            <Link
              href="/podcasts"
              className={cn(
                "block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
                pathname.startsWith("/podcasts") && "text-purple-600 dark:text-purple-400"
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              My Podcasts
            </Link>
            <button
              onClick={(e) => {
                handleLibraryClick(e);
                setMobileMenuOpen(false);
              }}
              className="block w-full text-left text-sm font-medium text-gray-400 dark:text-gray-600"
            >
              Library (Coming Soon)
            </button>
            <Link
              href="/settings"
              className={cn(
                "block text-sm font-medium hover:text-purple-600 dark:hover:text-purple-400",
                pathname === "/settings" && "text-purple-600 dark:text-purple-400"
              )}
              onClick={() => setMobileMenuOpen(false)}
            >
              Settings
            </Link>

            <div className="pt-4 border-t border-gray-200 dark:border-gray-800">
              <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
                {user?.email}
              </div>
              <Button variant="outline" className="w-full" onClick={handleLogout}>
                <LogOutIcon className="w-4 h-4 mr-2" />
                Log Out
              </Button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
```

**Features**:
- Active route highlighting with `pathname` check
- Library link placeholder with "Coming Soon" indicator
- Profile dropdown menu (desktop)
- Mobile menu with user email and logout button
- Logout confirmation with toast notification

---

#### 2.3 Sidebar Navigation (`components/layout/Sidebar.tsx`)

**Description**: Left sidebar navigation for authenticated pages (dashboard, podcasts, settings).

**TypeScript Interface**:
```typescript
interface SidebarProps {
  className?: string;
}

interface NavItem {
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  disabled?: boolean;
}
```

**Component Structure**:
```typescript
const NAV_ITEMS: NavItem[] = [
  {
    href: "/dashboard",
    icon: HomeIcon,
    label: "Dashboard",
  },
  {
    href: "/podcasts",
    icon: MicrophoneIcon,
    label: "My Podcasts",
  },
  {
    href: "/podcasts/new",
    icon: PlusCircleIcon,
    label: "Create Podcast",
  },
  {
    href: "/settings",
    icon: SettingsIcon,
    label: "Settings",
  },
];

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={cn(
        "fixed left-0 top-16 bottom-0 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 transition-all duration-300",
        collapsed ? "w-16" : "w-64",
        className
      )}
    >
      <div className="h-full flex flex-col">
        {/* Toggle Button */}
        <Button
          variant="ghost"
          size="icon"
          className="absolute -right-3 top-4 rounded-full border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900"
          onClick={() => setCollapsed(!collapsed)}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRightIcon className="w-4 h-4" /> : <ChevronLeftIcon className="w-4 h-4" />}
        </Button>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-6">
          <ul className="space-y-2">
            {NAV_ITEMS.map((item) => {
              const isActive = pathname === item.href || pathname.startsWith(item.href + "/");

              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={cn(
                      "flex items-center gap-3 px-3 py-2 rounded-lg transition-colors",
                      isActive
                        ? "bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400"
                        : "hover:bg-gray-100 dark:hover:bg-gray-800",
                      item.disabled && "opacity-50 cursor-not-allowed"
                    )}
                    aria-current={isActive ? "page" : undefined}
                    onClick={(e) => item.disabled && e.preventDefault()}
                  >
                    <item.icon className="w-5 h-5 shrink-0" />
                    {!collapsed && <span className="text-sm font-medium">{item.label}</span>}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </aside>
  );
}
```

**Responsive Behavior**:
- Desktop (1024px+): Full sidebar with labels (w-64)
- Desktop collapsed: Icons-only sidebar (w-16)
- Tablet/Mobile (<1024px): Hidden by default, toggle with hamburger menu

**Accessibility**:
- Active route indicated with `aria-current="page"`
- Collapse button has `aria-label`
- Keyboard navigable (Tab through links)

---

## API Integration

### Backend API Endpoints Available

Based on `docs/api-design.md`, the following endpoints are available for Module 2:

#### 1. Public Podcasts (DD-17 Implementation)

**List Public Podcasts**:
```
GET /api/v1/public/podcasts
Query Parameters:
  - skip: int (default 0)
  - limit: int (default 20, max 100)
  - language: str (optional, e.g., "en")
  - topic: str (optional, e.g., "technology")

Response 200:
{
  "podcasts": [
    {
      "podcast_id": 1,
      "title": "Tech News Daily",
      "description": "Daily technology news and analysis",
      "language_code": "en",
      "topic_keywords": ["technology", "AI", "software"],
      "episode_count": 25,
      "created_at": "2025-10-25T10:00:00Z",
      "is_public": true
    }
  ],
  "total": 100
}
```

**Get Public Podcast Detail**:
```
GET /api/v1/public/podcasts/{podcast_id}

Response 200:
{
  "podcast_id": 1,
  "title": "Tech News Daily",
  "description": "Daily technology news and analysis",
  "language_code": "en",
  "topic_keywords": ["technology", "AI", "software"],
  "episode_count": 25,
  "latest_episode": {
    "episode_id": 42,
    "title": "Episode 42: AI Breakthroughs",
    "publication_date": "2025-10-30",
    "audio_url": "https://cdn.podforger.com/episodes/42.mp3"
  },
  "created_at": "2025-10-25T10:00:00Z",
  "is_public": true
}
```

#### 2. User Podcasts (Authenticated)

**List User Podcasts**:
```
GET /api/v1/podcasts
Headers: Authorization: Bearer {token}

Response 200:
{
  "podcasts": [
    {
      "podcast_id": 1,
      "title": "My Tech Podcast",
      "description": "...",
      "episode_count": 10,
      "status": "active",
      "is_public": true
    }
  ]
}
```

### TanStack Query Hooks

#### Public Podcasts Hook (`lib/api/hooks/use-public-podcasts.ts`)

```typescript
import { useQuery } from "@tanstack/react-query";
import { publicApi } from "@/lib/api/client";

export interface PublicPodcast {
  podcast_id: number;
  title: string;
  description: string;
  language_code: string;
  topic_keywords: string[];
  episode_count: number;
  created_at: string;
  is_public: boolean;
}

export function usePublicPodcasts(params?: {
  skip?: number;
  limit?: number;
  language?: string;
  topic?: string;
}) {
  return useQuery({
    queryKey: ["public-podcasts", params],
    queryFn: async () => {
      const response = await publicApi.get<{ podcasts: PublicPodcast[]; total: number }>(
        "/public/podcasts",
        { params }
      );
      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function usePublicPodcast(podcastId: number) {
  return useQuery({
    queryKey: ["public-podcast", podcastId],
    queryFn: async () => {
      const response = await publicApi.get<PublicPodcast>(`/public/podcasts/${podcastId}`);
      return response.data;
    },
    enabled: !!podcastId,
    staleTime: 5 * 60 * 1000,
  });
}
```

### Mock Data Implementation

For initial development, Module 2 will use mock data defined in `lib/mock-data/podcasts.ts`:

```typescript
export const MOCK_PUBLIC_PODCASTS: PublicPodcast[] = [
  // SAMPLE_PODCASTS + FEATURED_PODCAST defined earlier
];

// Mock hook that mimics TanStack Query API
export function useSamplePodcasts() {
  return {
    data: MOCK_PUBLIC_PODCASTS,
    isLoading: false,
    error: null,
    refetch: () => Promise.resolve(),
  };
}
```

**Implementation Strategy**:
1. Use mock data for initial Module 2 implementation
2. Write tests against mock data structure
3. Swap to real API hooks in Module 2B or later (no code changes, just hook replacement)

---

## Test Specifications

### Playwright E2E Tests (Write FIRST - TDD)

**CRITICAL**: Write all 15 Playwright tests BEFORE implementing any components. This is the RED phase of TDD.

#### Test File 1: Landing Page Sections (`tests/e2e/landing-page.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Landing Page", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should render hero section with headline and CTAs", async ({ page }) => {
    // Verify headline
    const headline = page.getByRole("heading", { name: /Your AI-Powered Podcast Studio/i });
    await expect(headline).toBeVisible();

    // Verify subheadline
    await expect(page.getByText(/Transform news feeds into engaging multi-speaker podcasts/i)).toBeVisible();

    // Verify CTA buttons
    const startButton = page.getByRole("link", { name: /Start Creating Free/i });
    await expect(startButton).toBeVisible();
    await expect(startButton).toHaveAttribute("href", "/auth/register");

    const demoButton = page.getByRole("link", { name: /Watch Demo/i });
    await expect(demoButton).toBeVisible();
    await expect(demoButton).toHaveAttribute("href", "#demo");
  });

  test("should display featured podcast card with play button", async ({ page }) => {
    const featuredCard = page.locator('[data-testid="featured-podcast-card"]').first();
    await expect(featuredCard).toBeVisible();

    // Verify podcast title
    await expect(featuredCard.getByText("Tech News Daily")).toBeVisible();

    // Verify play button exists (non-functional)
    const playButton = featuredCard.getByRole("button", { name: /Play/i });
    await expect(playButton).toBeVisible();

    // Click play button and verify toast
    await playButton.click();
    await expect(page.getByText(/Audio player coming soon/i)).toBeVisible();
  });

  test("should render feature cards section with 3 features", async ({ page }) => {
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeVisible();

    // Verify section heading
    await expect(featuresSection.getByRole("heading", { name: /Why Choose PodForger/i })).toBeVisible();

    // Verify 3 feature cards
    const featureCards = featuresSection.locator('[data-testid="feature-card"]');
    await expect(featureCards).toHaveCount(3);

    // Verify feature titles
    await expect(page.getByText("AI-Powered Generation")).toBeVisible();
    await expect(page.getByText("Multi-Voice Conversations")).toBeVisible();
    await expect(page.getByText("Automated Scheduling")).toBeVisible();
  });

  test("should display sample podcasts section with 4 podcast cards", async ({ page }) => {
    const samplesSection = page.locator('[data-testid="sample-podcasts-section"]');
    await expect(samplesSection).toBeVisible();

    // Verify section heading
    await expect(samplesSection.getByRole("heading", { name: /Explore Sample Podcasts/i })).toBeVisible();

    // Verify 4 podcast cards
    const podcastCards = samplesSection.locator('[data-testid="podcast-card"]');
    await expect(podcastCards).toHaveCount(4);

    // Verify CTA button
    const ctaButton = samplesSection.getByRole("link", { name: /Create Your Own Podcast/i });
    await expect(ctaButton).toBeVisible();
    await expect(ctaButton).toHaveAttribute("href", "/auth/register");
  });

  test("should render pricing section with 3 tiers", async ({ page }) => {
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection).toBeVisible();

    // Verify section heading
    await expect(pricingSection.getByRole("heading", { name: /Simple, Transparent Pricing/i })).toBeVisible();

    // Verify 3 pricing cards
    const pricingCards = pricingSection.locator('[data-testid="pricing-card"]');
    await expect(pricingCards).toHaveCount(3);

    // Verify tier names
    await expect(page.getByText("Free")).toBeVisible();
    await expect(page.getByText("Pro")).toBeVisible();
    await expect(page.getByText("Enterprise")).toBeVisible();

    // Verify Pro tier is highlighted
    const proCard = pricingSection.locator('[data-testid="pricing-card-pro"]');
    await expect(proCard).toHaveClass(/border-purple-500/);
    await expect(proCard.getByText("Most Popular")).toBeVisible();
  });

  test("should render footer with links and social icons", async ({ page }) => {
    const footer = page.locator("footer");
    await expect(footer).toBeVisible();

    // Verify brand
    await expect(footer.getByText("PodForger")).toBeVisible();

    // Verify link columns
    await expect(footer.getByText("Product")).toBeVisible();
    await expect(footer.getByText("Company")).toBeVisible();
    await expect(footer.getByText("Connect")).toBeVisible();

    // Verify specific links
    await expect(footer.getByRole("link", { name: /Features/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Pricing/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Terms of Service/i })).toBeVisible();
    await expect(footer.getByRole("link", { name: /Privacy Policy/i })).toBeVisible();

    // Verify social icons
    const socialLinks = footer.locator('[aria-label="Twitter"], [aria-label="GitHub"], [aria-label="LinkedIn"]');
    await expect(socialLinks).toHaveCount(3);

    // Verify copyright
    const currentYear = new Date().getFullYear();
    await expect(footer.getByText(new RegExp(`© ${currentYear} PodForger`))).toBeVisible();
  });
});
```

#### Test File 2: Public Header Navigation (`tests/e2e/public-header.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Public Header Navigation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should display public header with logo and navigation links", async ({ page }) => {
    const header = page.locator("header");
    await expect(header).toBeVisible();

    // Verify logo
    const logo = header.getByRole("link", { name: /PodForger/i });
    await expect(logo).toBeVisible();
    await expect(logo).toHaveAttribute("href", "/");

    // Verify navigation links (desktop)
    await expect(header.getByRole("link", { name: "Features" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Pricing" })).toBeVisible();
    await expect(header.getByRole("link", { name: "Demo" })).toBeVisible();
  });

  test("should display theme toggle and auth buttons", async ({ page }) => {
    const header = page.locator("header");

    // Verify theme toggle button
    const themeToggle = header.getByRole("button", { name: /Toggle theme/i });
    await expect(themeToggle).toBeVisible();

    // Verify auth buttons
    const loginButton = header.getByRole("link", { name: "Log In" });
    await expect(loginButton).toBeVisible();
    await expect(loginButton).toHaveAttribute("href", "/auth/login");

    const signupButton = header.getByRole("link", { name: "Sign Up" });
    await expect(signupButton).toBeVisible();
    await expect(signupButton).toHaveAttribute("href", "/auth/register");
  });

  test("should navigate to sections when clicking navigation links", async ({ page }) => {
    // Click "Features" link
    await page.getByRole("link", { name: "Features" }).click();

    // Verify scrolled to features section
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeInViewport();

    // Click "Pricing" link
    await page.getByRole("link", { name: "Pricing" }).click();

    // Verify scrolled to pricing section
    const pricingSection = page.locator("#pricing");
    await expect(pricingSection).toBeInViewport();
  });

  test("should navigate to auth pages when clicking auth buttons", async ({ page }) => {
    // Click "Log In" button
    await page.getByRole("link", { name: "Log In" }).click();
    await expect(page).toHaveURL("/auth/login");

    // Go back to landing
    await page.goto("/");

    // Click "Sign Up" button
    await page.getByRole("link", { name: "Sign Up" }).click();
    await expect(page).toHaveURL("/auth/register");
  });

  test("should toggle theme when clicking theme toggle button", async ({ page }) => {
    const themeToggle = page.getByRole("button", { name: /Toggle theme/i });

    // Get initial theme
    const initialTheme = await page.evaluate(() => document.documentElement.classList.contains("dark"));

    // Click theme toggle
    await themeToggle.click();

    // Wait for theme change
    await page.waitForTimeout(300);

    // Verify theme changed
    const newTheme = await page.evaluate(() => document.documentElement.classList.contains("dark"));
    expect(newTheme).toBe(!initialTheme);

    // Verify theme persisted in localStorage
    const storedTheme = await page.evaluate(() => localStorage.getItem("theme"));
    expect(storedTheme).toBeTruthy();
  });
});
```

#### Test File 3: Mobile Responsive Header (`tests/e2e/mobile-header.spec.ts`)

```typescript
import { test, expect, devices } from "@playwright/test";

test.describe("Mobile Header Navigation", () => {
  test.use({ ...devices["iPhone 12"] }); // 390x844

  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("should display mobile hamburger menu button on small screens", async ({ page }) => {
    const header = page.locator("header");

    // Verify hamburger button visible
    const hamburgerButton = header.getByRole("button", { name: /Toggle menu/i });
    await expect(hamburgerButton).toBeVisible();

    // Verify desktop navigation links hidden
    const desktopNav = header.locator("nav > div").nth(1);
    await expect(desktopNav).toBeHidden();
  });

  test("should open and close mobile menu when clicking hamburger button", async ({ page }) => {
    const hamburgerButton = page.getByRole("button", { name: /Toggle menu/i });

    // Initially mobile menu should not exist
    await expect(page.locator('[data-testid="mobile-menu"]')).not.toBeVisible();

    // Click hamburger to open menu
    await hamburgerButton.click();

    // Verify mobile menu visible
    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();

    // Verify navigation links in mobile menu
    await expect(mobileMenu.getByRole("link", { name: "Features" })).toBeVisible();
    await expect(mobileMenu.getByRole("link", { name: "Pricing" })).toBeVisible();
    await expect(mobileMenu.getByRole("link", { name: "Demo" })).toBeVisible();

    // Click hamburger again to close menu
    await hamburgerButton.click();

    // Verify mobile menu hidden
    await expect(mobileMenu).not.toBeVisible();
  });

  test("should close mobile menu when clicking a navigation link", async ({ page }) => {
    // Open mobile menu
    await page.getByRole("button", { name: /Toggle menu/i }).click();

    const mobileMenu = page.locator('[data-testid="mobile-menu"]');
    await expect(mobileMenu).toBeVisible();

    // Click "Features" link in mobile menu
    await mobileMenu.getByRole("link", { name: "Features" }).click();

    // Verify mobile menu closed
    await expect(mobileMenu).not.toBeVisible();

    // Verify scrolled to features section
    const featuresSection = page.locator("#features");
    await expect(featuresSection).toBeInViewport();
  });

  test("should display auth buttons in mobile menu", async ({ page }) => {
    // Open mobile menu
    await page.getByRole("button", { name: /Toggle menu/i }).click();

    const mobileMenu = page.locator('[data-testid="mobile-menu"]');

    // Verify auth buttons
    const loginButton = mobileMenu.getByRole("link", { name: "Log In" });
    await expect(loginButton).toBeVisible();

    const signupButton = mobileMenu.getByRole("link", { name: "Sign Up" });
    await expect(signupButton).toBeVisible();

    // Click login button
    await loginButton.click();
    await expect(page).toHaveURL("/auth/login");
  });
});
```

#### Test File 4: Authenticated Header (`tests/e2e/authenticated-header.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Authenticated Header Navigation", () => {
  test.beforeEach(async ({ page }) => {
    // Login first (assuming DD-F001 authentication is complete)
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display authenticated header with dashboard links", async ({ page }) => {
    const header = page.locator("header");

    // Verify logo links to dashboard
    const logo = header.getByRole("link", { name: /PodForger/i });
    await expect(logo).toHaveAttribute("href", "/dashboard");

    // Verify authenticated navigation links
    await expect(header.getByRole("link", { name: "Dashboard" })).toBeVisible();
    await expect(header.getByRole("link", { name: "My Podcasts" })).toBeVisible();
    await expect(header.getByRole("link", { name: /Library/i })).toBeVisible();
    await expect(header.getByRole("link", { name: "Settings" })).toBeVisible();
  });

  test("should highlight active route in navigation", async ({ page }) => {
    const header = page.locator("header");

    // Dashboard should be active
    const dashboardLink = header.getByRole("link", { name: "Dashboard" });
    await expect(dashboardLink).toHaveClass(/text-purple-600/);

    // Navigate to My Podcasts
    await header.getByRole("link", { name: "My Podcasts" }).click();
    await expect(page).toHaveURL("/podcasts");

    // My Podcasts should now be active
    const podcastsLink = header.getByRole("link", { name: "My Podcasts" });
    await expect(podcastsLink).toHaveClass(/text-purple-600/);
  });

  test("should display Library link as placeholder with toast", async ({ page }) => {
    const header = page.locator("header");

    // Verify Library link has "(Coming Soon)" indicator
    const libraryLink = header.getByRole("link", { name: /Library/i });
    await expect(libraryLink).toContainText("Coming Soon");

    // Click Library link
    await libraryLink.click();

    // Verify toast notification
    await expect(page.getByText(/Podcast Library coming soon/i)).toBeVisible();

    // Verify URL did not change
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display profile menu with user email and logout", async ({ page }) => {
    const header = page.locator("header");

    // Click profile menu trigger
    const profileButton = header.getByRole("button", { name: /test@example.com/i });
    await expect(profileButton).toBeVisible();
    await profileButton.click();

    // Verify dropdown menu
    const dropdownMenu = page.locator('[role="menu"]');
    await expect(dropdownMenu).toBeVisible();

    // Verify menu items
    await expect(dropdownMenu.getByText("My Account")).toBeVisible();
    await expect(dropdownMenu.getByRole("menuitem", { name: "Settings" })).toBeVisible();
    await expect(dropdownMenu.getByRole("menuitem", { name: "Billing" })).toBeVisible();
    await expect(dropdownMenu.getByRole("menuitem", { name: "Log Out" })).toBeVisible();
  });

  test("should logout when clicking Log Out in profile menu", async ({ page }) => {
    const header = page.locator("header");

    // Open profile menu
    await header.getByRole("button", { name: /test@example.com/i }).click();

    // Click Log Out
    await page.getByRole("menuitem", { name: "Log Out" }).click();

    // Verify toast notification
    await expect(page.getByText(/Logged out successfully/i)).toBeVisible();

    // Verify redirected to landing page
    await expect(page).toHaveURL("/");

    // Verify public header displayed (not authenticated)
    await expect(header.getByRole("link", { name: "Log In" })).toBeVisible();
  });
});
```

#### Test File 5: Sidebar Navigation (`tests/e2e/sidebar-navigation.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";

test.describe("Sidebar Navigation", () => {
  test.beforeEach(async ({ page }) => {
    // Login and navigate to dashboard
    await page.goto("/auth/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Sign In/i }).click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display sidebar with navigation items", async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');
    await expect(sidebar).toBeVisible();

    // Verify navigation items
    await expect(sidebar.getByRole("link", { name: /Dashboard/i })).toBeVisible();
    await expect(sidebar.getByRole("link", { name: /My Podcasts/i })).toBeVisible();
    await expect(sidebar.getByRole("link", { name: /Create Podcast/i })).toBeVisible();
    await expect(sidebar.getByRole("link", { name: /Settings/i })).toBeVisible();
  });

  test("should highlight active route in sidebar", async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Dashboard should be active
    const dashboardLink = sidebar.getByRole("link", { name: /Dashboard/i });
    await expect(dashboardLink).toHaveClass(/bg-purple-100/);

    // Navigate to My Podcasts
    await sidebar.getByRole("link", { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL("/podcasts");

    // My Podcasts should now be active
    const podcastsLink = sidebar.getByRole("link", { name: /My Podcasts/i });
    await expect(podcastsLink).toHaveClass(/bg-purple-100/);
  });

  test("should navigate to correct pages when clicking sidebar links", async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Navigate to My Podcasts
    await sidebar.getByRole("link", { name: /My Podcasts/i }).click();
    await expect(page).toHaveURL("/podcasts");

    // Navigate to Create Podcast
    await sidebar.getByRole("link", { name: /Create Podcast/i }).click();
    await expect(page).toHaveURL("/podcasts/new");

    // Navigate to Settings
    await sidebar.getByRole("link", { name: /Settings/i }).click();
    await expect(page).toHaveURL("/settings");

    // Navigate back to Dashboard
    await sidebar.getByRole("link", { name: /Dashboard/i }).click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should collapse and expand sidebar when clicking toggle button", async ({ page }) => {
    const sidebar = page.locator('[data-testid="sidebar"]');

    // Initially sidebar should be expanded (w-64)
    await expect(sidebar).toHaveClass(/w-64/);

    // Verify labels visible
    await expect(sidebar.getByText("Dashboard")).toBeVisible();
    await expect(sidebar.getByText("My Podcasts")).toBeVisible();

    // Click collapse button
    const collapseButton = sidebar.getByRole("button", { name: /Collapse sidebar/i });
    await collapseButton.click();

    // Sidebar should now be collapsed (w-16)
    await expect(sidebar).toHaveClass(/w-16/);

    // Verify labels hidden (only icons visible)
    await expect(sidebar.getByText("Dashboard")).not.toBeVisible();
    await expect(sidebar.getByText("My Podcasts")).not.toBeVisible();

    // Click expand button
    const expandButton = sidebar.getByRole("button", { name: /Expand sidebar/i });
    await expandButton.click();

    // Sidebar should be expanded again
    await expect(sidebar).toHaveClass(/w-64/);
    await expect(sidebar.getByText("Dashboard")).toBeVisible();
  });
});
```

#### Test File 6: Accessibility Compliance (`tests/e2e/accessibility.spec.ts`)

```typescript
import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

test.describe("Accessibility Compliance (WCAG 2.1 AA)", () => {
  test("should pass accessibility audit on landing page", async ({ page }) => {
    await page.goto("/");

    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .analyze();

    expect(accessibilityScanResults.violations).toEqual([]);
  });

  test("should have proper keyboard navigation on landing page", async ({ page }) => {
    await page.goto("/");

    // Tab through interactive elements
    await page.keyboard.press("Tab"); // Skip to main content link
    await page.keyboard.press("Tab"); // Logo
    await page.keyboard.press("Tab"); // Features link

    // Verify focus indicator visible
    const focusedElement = await page.evaluateHandle(() => document.activeElement);
    const isFocused = await focusedElement.evaluate((el) => {
      const styles = window.getComputedStyle(el);
      return styles.outline !== "none" && styles.outline !== "0px";
    });
    expect(isFocused).toBeTruthy();
  });

  test("should have proper ARIA labels on icon buttons", async ({ page }) => {
    await page.goto("/");

    // Theme toggle should have aria-label
    const themeToggle = page.getByRole("button", { name: /Toggle theme/i });
    await expect(themeToggle).toHaveAttribute("aria-label");

    // Mobile hamburger menu should have aria-label
    const hamburger = page.getByRole("button", { name: /Toggle menu/i });
    await expect(hamburger).toHaveAttribute("aria-label");
  });

  test("should have sufficient color contrast ratios", async ({ page }) => {
    await page.goto("/");

    const accessibilityScanResults = await new AxeBuilder({ page })
      .withTags(["wcag2aa"])
      .include("body")
      .analyze();

    // Filter for color contrast violations
    const contrastViolations = accessibilityScanResults.violations.filter((v) =>
      v.id.includes("color-contrast")
    );

    expect(contrastViolations).toEqual([]);
  });

  test("should have skip to main content link", async ({ page }) => {
    await page.goto("/");

    // Focus skip link (typically first focusable element)
    await page.keyboard.press("Tab");

    const skipLink = page.getByRole("link", { name: /Skip to main content/i });
    await expect(skipLink).toBeFocused();

    // Click skip link
    await skipLink.click();

    // Verify focus moved to main content
    const main = page.locator("main");
    await expect(main).toHaveAttribute("id", "main-content");
  });
});
```

### Test Summary

**Total Playwright Tests**: 15 (across 6 test files)

**Test Coverage**:
1. Landing page sections render (6 tests)
2. Public header navigation (5 tests)
3. Mobile responsive header (4 tests)
4. Authenticated header (6 tests)
5. Sidebar navigation (4 tests)
6. Accessibility compliance (5 tests)

**Total**: 30 test cases

---

## Implementation Checklist

### Prerequisites (DD-F001 Complete)

- [ ] Next.js 15 project initialized
- [ ] Tailwind CSS and shadcn/ui configured
- [ ] NextAuth.js authentication working
- [ ] Theme system (next-themes) functional
- [ ] Playwright testing setup complete

### Phase 1: Setup and Mock Data (Day 1 - 2 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/landing-page.spec.ts` with 6 tests (hero, featured, features, samples, pricing, footer)
- [ ] Run tests: `npx playwright test tests/e2e/landing-page.spec.ts` (should FAIL - expected)

**📦 Mock Data**
- [ ] Create `lib/mock-data/podcasts.ts` with FEATURED_PODCAST, SAMPLE_PODCASTS constants
- [ ] Create `useSamplePodcasts()` mock hook

**Verification**:
```bash
# Tests should still fail (no components exist yet)
npx playwright test tests/e2e/landing-page.spec.ts
```

---

### Phase 2: Landing Page Components (Day 1-2 - 10 hours)

**🟢 GREEN: Implement Components**

#### 2.1 Hero Section
- [ ] Create `components/landing/HeroSection.tsx`
- [ ] Implement gradient background, headline, subheadline, CTA buttons
- [ ] Add to landing page: `app/page.tsx`
- [ ] Run tests: `npx playwright test -g "should render hero section"` (should PASS)

#### 2.2 Featured Podcast Card
- [ ] Create `components/landing/FeaturedPodcastCard.tsx`
- [ ] Implement thumbnail, play button (non-functional with toast)
- [ ] Add mock data import
- [ ] Add to landing page below hero
- [ ] Run tests: `npx playwright test -g "should display featured podcast"` (should PASS)

#### 2.3 Feature Cards Section
- [ ] Create `components/landing/FeatureCardsSection.tsx`
- [ ] Define FEATURES constant (AI-Powered, Multi-Voice, Easy Scheduling)
- [ ] Implement responsive grid (1/2/3 columns)
- [ ] Add to landing page
- [ ] Run tests: `npx playwright test -g "should render feature cards"` (should PASS)

#### 2.4 Sample Podcasts Section
- [ ] Create `components/landing/SamplePodcastsSection.tsx`
- [ ] Create reusable `components/podcasts/PodcastCard.tsx`
- [ ] Implement 4-column grid with mock data
- [ ] Add "Create Your Own Podcast" CTA
- [ ] Add to landing page
- [ ] Run tests: `npx playwright test -g "should display sample podcasts"` (should PASS)

#### 2.5 Pricing Section
- [ ] Create `components/landing/PricingSection.tsx`
- [ ] Define PRICING_TIERS constant (Free, Pro, Enterprise)
- [ ] Implement 3-column grid with highlighted Pro tier
- [ ] Add to landing page
- [ ] Run tests: `npx playwright test -g "should render pricing section"` (should PASS)

#### 2.6 Footer
- [ ] Create `components/layout/Footer.tsx`
- [ ] Implement 4-column grid (Brand, Product, Company, Social)
- [ ] Add social icons (Twitter, GitHub, LinkedIn)
- [ ] Add to landing page
- [ ] Run tests: `npx playwright test -g "should render footer"` (should PASS)

**🔵 REFACTOR: Clean Up**
- [ ] Extract common styles to Tailwind config
- [ ] Ensure consistent spacing (py-16/py-24 pattern)
- [ ] Verify dark mode colors match user preferences

**Verification**:
```bash
# All landing page tests should PASS
npx playwright test tests/e2e/landing-page.spec.ts

# Expected: 6/6 tests passing
```

---

### Phase 3: Public Header Navigation (Day 2 - 4 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/public-header.spec.ts` with 5 tests
- [ ] Create `tests/e2e/mobile-header.spec.ts` with 4 tests
- [ ] Run tests (should FAIL)

**🟢 GREEN: Implement Public Header**

#### 3.1 Desktop Public Header
- [ ] Create `components/layout/PublicHeader.tsx`
- [ ] Implement logo, navigation links (Features, Pricing, Demo)
- [ ] Add theme toggle integration
- [ ] Add auth buttons (Log In, Sign Up)
- [ ] Implement sticky positioning with backdrop blur

#### 3.2 Mobile Menu
- [ ] Add state for `mobileMenuOpen`
- [ ] Implement hamburger button
- [ ] Create mobile menu slide-in
- [ ] Add navigation links and auth buttons in mobile menu
- [ ] Implement menu close on link click

#### 3.3 Integration
- [ ] Add PublicHeader to `app/layout.tsx` (conditional: show if not authenticated)
- [ ] Test smooth scroll to anchor sections
- [ ] Test theme toggle persistence

**Verification**:
```bash
# All public header tests should PASS
npx playwright test tests/e2e/public-header.spec.ts
npx playwright test tests/e2e/mobile-header.spec.ts

# Expected: 9/9 tests passing
```

---

### Phase 4: Authenticated Header (Day 3 - 4 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/authenticated-header.spec.ts` with 6 tests
- [ ] Run tests (should FAIL)

**🟢 GREEN: Implement Authenticated Header**

#### 4.1 Desktop Authenticated Header
- [ ] Create `components/layout/AuthenticatedHeader.tsx`
- [ ] Implement navigation links (Dashboard, My Podcasts, Library, Settings)
- [ ] Add Library placeholder with "Coming Soon" indicator
- [ ] Implement active route highlighting with `usePathname()`

#### 4.2 Profile Menu
- [ ] Add profile dropdown with `DropdownMenu` component
- [ ] Display user email from `useAuth()` hook
- [ ] Add Settings and Billing menu items
- [ ] Add Log Out button with confirmation toast

#### 4.3 Mobile Menu
- [ ] Implement mobile hamburger menu for authenticated users
- [ ] Add navigation links in mobile menu
- [ ] Add user email and logout button

#### 4.4 Integration
- [ ] Add AuthenticatedHeader to `app/layout.tsx` (conditional: show if authenticated)
- [ ] Implement Library click handler with toast
- [ ] Test logout flow (clear auth state, redirect to landing)

**Verification**:
```bash
# All authenticated header tests should PASS
npx playwright test tests/e2e/authenticated-header.spec.ts

# Expected: 6/6 tests passing
```

---

### Phase 5: Sidebar Navigation (Day 3 - 3 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/sidebar-navigation.spec.ts` with 4 tests
- [ ] Run tests (should FAIL)

**🟢 GREEN: Implement Sidebar**

#### 5.1 Desktop Sidebar
- [ ] Create `components/layout/Sidebar.tsx`
- [ ] Define NAV_ITEMS array (Dashboard, My Podcasts, Create, Settings)
- [ ] Implement navigation links with icons
- [ ] Add active route highlighting

#### 5.2 Collapse/Expand Functionality
- [ ] Add state for `collapsed`
- [ ] Implement toggle button
- [ ] Add transition animation (w-64 ↔ w-16)
- [ ] Show/hide labels based on collapsed state

#### 5.3 Responsive Behavior
- [ ] Hide sidebar on mobile (<1024px) by default
- [ ] Integrate with mobile menu toggle (if needed)

#### 5.4 Integration
- [ ] Add Sidebar to authenticated page layouts (dashboard, podcasts, settings)
- [ ] Adjust main content margin-left to account for sidebar width
- [ ] Test navigation between authenticated pages

**Verification**:
```bash
# All sidebar tests should PASS
npx playwright test tests/e2e/sidebar-navigation.spec.ts

# Expected: 4/4 tests passing
```

---

### Phase 6: Accessibility & Polish (Day 4 - 5 hours)

**🔴 RED: Write Tests First**
- [ ] Create `tests/e2e/accessibility.spec.ts` with 5 tests
- [ ] Run tests (may have violations)

**🟢 GREEN: Fix Accessibility Issues**

#### 6.1 Keyboard Navigation
- [ ] Add "Skip to main content" link at top of page
- [ ] Verify all interactive elements keyboard accessible (Tab order)
- [ ] Ensure focus indicators visible (outline, ring)
- [ ] Test Escape key closes mobile menus

#### 6.2 ARIA Labels
- [ ] Add `aria-label` to icon-only buttons (hamburger, theme toggle, play buttons)
- [ ] Add `aria-current="page"` to active navigation links
- [ ] Ensure social links have `aria-label`

#### 6.3 Color Contrast
- [ ] Run axe accessibility audit
- [ ] Fix any contrast violations (min 4.5:1 for text, 3:1 for UI)
- [ ] Verify dark mode contrast ratios

#### 6.4 Responsive Testing
- [ ] Test on mobile (375px, 390px, 428px)
- [ ] Test on tablet (768px, 1024px)
- [ ] Test on desktop (1280px, 1920px)
- [ ] Verify touch targets minimum 44x44px

**🔵 REFACTOR: Final Polish**
- [ ] Extract repeated components to shared folder
- [ ] Add loading skeletons for sample podcasts section
- [ ] Optimize images (use Next.js Image with srcset)
- [ ] Add hover effects (subtle scale, shadow on cards)
- [ ] Verify all sections have consistent spacing

**Verification**:
```bash
# All accessibility tests should PASS
npx playwright test tests/e2e/accessibility.spec.ts

# Run full test suite
npx playwright test

# Expected: 30/30 tests passing (all 6 test files)
```

---

### Phase 7: Documentation & Handoff (Day 4 - 2 hours)

- [ ] Create Storybook stories for all landing page components (optional)
- [ ] Document component props in JSDoc comments
- [ ] Add README section for Module 2 components
- [ ] Take screenshots of light/dark mode for documentation
- [ ] Create GIF/video of mobile menu interactions
- [ ] Update `docs/frontend-architecture.md` with Module 2 completion status

**Final Verification**:
```bash
# TypeScript compilation
npm run type-check

# ESLint
npm run lint

# Playwright tests
npx playwright test

# Build verification
npm run build

# Expected: All checks pass, build successful
```

---

## Acceptance Criteria

### Functional Requirements

- [ ] Landing page displays at `/` route with all sections (hero, featured, features, samples, pricing, footer)
- [ ] Public header navigation works (scroll to sections, redirect to auth pages)
- [ ] Authenticated header displays after login with correct navigation links
- [ ] Sidebar navigation works on authenticated pages with active route highlighting
- [ ] Theme toggle persists preference in localStorage
- [ ] Mobile hamburger menu opens/closes smoothly with keyboard support
- [ ] Library link displays "Coming Soon" toast when clicked
- [ ] Play buttons show "Audio player coming soon" toast (non-functional placeholder)
- [ ] Logout clears auth state and redirects to landing page
- [ ] All navigation links work correctly without console errors

### Non-Functional Requirements

#### Responsive Design
- [ ] Mobile (375px): Single column layout, stacked sections, hamburger menu
- [ ] Tablet (768px): 2-column grids, responsive header
- [ ] Desktop (1024px+): 3-column grids, full sidebar, expanded header
- [ ] All touch targets minimum 44x44px on mobile

#### Accessibility (WCAG 2.1 AA)
- [ ] All interactive elements keyboard navigable (Tab, Enter, Escape)
- [ ] "Skip to main content" link present
- [ ] ARIA labels on all icon-only buttons
- [ ] Focus indicators visible (min 3:1 contrast)
- [ ] Color contrast ratios: 4.5:1 for text, 3:1 for UI components
- [ ] Screen reader announces page structure
- [ ] No axe violations in accessibility audit

#### Performance
- [ ] Lighthouse Performance score ≥90
- [ ] First Contentful Paint <1.5s
- [ ] Largest Contentful Paint <2.5s
- [ ] Time to Interactive <3.5s
- [ ] Images optimized with Next.js Image (lazy loading, responsive srcset)

#### Code Quality
- [ ] TypeScript compilation with no errors
- [ ] ESLint passes with no errors
- [ ] All 30 Playwright tests passing
- [ ] No console errors or warnings in browser
- [ ] Components follow DRY principle (no duplication)
- [ ] Props properly typed with TypeScript interfaces

---

## Non-Functional Requirements

### Browser Compatibility
- Chrome 90+ ✅
- Firefox 88+ ✅
- Safari 14+ ✅
- Edge 90+ ✅

### Performance Targets
- Lighthouse Performance: ≥90
- First Contentful Paint: <1.5s
- Largest Contentful Paint: <2.5s
- Time to Interactive: <3.5s
- Cumulative Layout Shift: <0.1

### Accessibility Standards
- WCAG 2.1 Level AA compliance ✅
- Keyboard navigation support ✅
- Screen reader compatibility ✅
- Color contrast ratios: 4.5:1 (text), 3:1 (UI) ✅

### Security Considerations
- All external links use `rel="noopener noreferrer"`
- No inline JavaScript in HTML
- Content Security Policy compliant
- XSS protection via React automatic escaping

---

## Estimated Time Breakdown

| Phase | Task | Hours |
|-------|------|-------|
| **Phase 1** | Setup and Mock Data | 2 |
| **Phase 2** | Landing Page Components | 10 |
| **Phase 3** | Public Header Navigation | 4 |
| **Phase 4** | Authenticated Header | 4 |
| **Phase 5** | Sidebar Navigation | 3 |
| **Phase 6** | Accessibility & Polish | 5 |
| **Phase 7** | Documentation & Handoff | 2 |
| **Total** | | **30 hours** |

**Range**: 24-32 hours (depending on developer experience with Next.js and Playwright)

---

## Dependencies

### Backend APIs (Optional for Module 2)
- `GET /api/v1/public/podcasts` - Public podcast list (available in DD-17)
- `GET /api/v1/public/podcasts/{podcast_id}` - Public podcast detail (available in DD-17)
- Can use mock data initially, integrate real APIs later

### Frontend Modules
- **DD-F001** (Foundation & Authentication): MUST BE COMPLETE
  - NextAuth.js authentication
  - Theme system (ThemeToggle component)
  - Base layout structure

### External Libraries
- shadcn/ui components: Button, Card, DropdownMenu, Avatar
- Lucide React icons: MicrophoneIcon, PlayIcon, HomeIcon, etc.
- TanStack Query (optional for API integration)

---

## Future Enhancements (Deferred)

### Module 2B (Optional Future Phase)
- [ ] Functional `/library` page with podcast browsing
- [ ] Real API integration (replace mock data)
- [ ] Advanced search/filter for sample podcasts
- [ ] Podcast categories/tags
- [ ] Infinite scroll for sample podcasts

### Module 5 (Episode Details & Audio Playback)
- [ ] Functional audio player component
- [ ] Waveform visualization
- [ ] Playback controls (play/pause, seek, volume)
- [ ] Episode queue management

---

## Notes for Developers

1. **TDD Discipline**: Write ALL Playwright tests FIRST before implementing any component. This is non-negotiable.

2. **Dark Mode Colors**: Use colors from `draft_dark_new_podcast.png` and `draft_dark_my_Podcasts.png` as reference:
   - Background: `#0F172A` (slate-900)
   - Surface: `#1E293B` (slate-800)
   - Primary: `#8B5CF6` (purple-500)
   - Accents: `#6366F1` (indigo-500), `#3B82F6` (blue-500)

3. **Mock Data Strategy**: Start with mock data in `lib/mock-data/podcasts.ts`. This allows rapid UI development without backend dependency. Real API integration can be added later by swapping the mock hook with TanStack Query hook.

4. **Component Reusability**: `PodcastCard` component is reusable across Module 2 (sample podcasts) and future modules (My Podcasts, Dashboard). Design it with flexibility in mind.

5. **Accessibility Priority**: Run `npx playwright test tests/e2e/accessibility.spec.ts` frequently. Fix violations as you go, not at the end.

6. **Mobile-First**: Build mobile layouts FIRST (375px), then scale up to desktop. This prevents responsive issues.

7. **Library Placeholder**: The Library link is intentionally non-functional. Show a toast with "Coming Soon" message. This reminds stakeholders it's planned for a future module.

8. **Performance**: Use Next.js `<Image>` component for all images. This provides automatic optimization, lazy loading, and responsive srcset.

---

**END OF DD-F002 SPECIFICATION**
