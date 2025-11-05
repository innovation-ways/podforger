# DD-F002 Implementation Prompt: Landing Page, Headers & Navigation

**Module**: Frontend Module 2 - Landing Page & Navigation
**Estimated Time**: 24-32 hours
**Prerequisites**: DD-F001 (Foundation & Authentication) MUST BE COMPLETE

---

## Overview

You are implementing **Module 2: Landing Page, Headers & Navigation** for PodForger, an AI-powered podcast generation platform. This module builds the public landing page, navigation headers (public and authenticated), and sidebar navigation using **strict TDD with Playwright**.

**CRITICAL TDD Workflow**:
1. **🔴 RED**: Write Playwright test FIRST (test should FAIL)
2. **🟢 GREEN**: Implement minimal code to make test PASS
3. **🔵 REFACTOR**: Clean up code while keeping tests green

---

## Required Reading (READ BEFORE STARTING)

**MANDATORY**: Read these documents in order to understand context:

1. **`CLAUDE.md`** - PodForger development philosophy, TDD enforcement, quality standards
2. **`docs/frontend-architecture.md`** - Frontend tech stack, project structure, design system
3. **`docs/design/DD-F002-Landing-Page-Navigation.md`** - Complete specification for this module (THIS IS YOUR BLUEPRINT)
4. **Mockup Images** in `frontent_mockup_images/`:
   - `draft_light_landing_Page.png` - Landing page light mode
   - `draft_dark_landing_page.png` - Landing page dark mode (USE THIS COLOR SCHEME)
   - `draft_light_used_dashboard.png` - Dashboard layout
   - `Draft_dark_user_dashboard.png` - Dashboard dark mode
   - `draft_light_my_podcasts.png` - My Podcasts layout
   - `draft_dark_my_Podcasts.png` - My Podcasts dark mode (USE THIS COLOR SCHEME)

**Color Scheme Reference**: Use colors from `draft_dark_new_podcast.png` and `draft_dark_my_Podcasts.png`:
- Background: `#0F172A` (bg-slate-900)
- Surface: `#1E293B` (bg-slate-800)
- Primary: `#8B5CF6` (bg-purple-500)
- Accent: `#6366F1` (bg-indigo-500)

---

## Project Context

**Current State**:
- DD-F001 completed: Authentication, theme system, base layout working
- Backend APIs available: `GET /api/v1/public/podcasts`, `GET /api/v1/public/podcasts/{podcast_id}`
- NextAuth.js authentication functional
- Playwright testing setup complete

**What You're Building**:
- Landing page with hero, features, sample podcasts, pricing, footer
- Public header for unauthenticated users
- Authenticated header for logged-in users
- Sidebar navigation for authenticated pages
- Full responsive design (mobile 375px → desktop 1024px+)
- WCAG 2.1 AA accessibility compliance
- 30 comprehensive Playwright tests

---

## Implementation Phases

### Phase 1: Setup and Mock Data (Day 1 - 2 hours)

#### 🔴 RED: Write Landing Page Tests FIRST

**File**: `tests/e2e/landing-page.spec.ts`

Copy the complete test specification from DD-F002, lines 619-789:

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

**Run tests** (should FAIL - EXPECTED):
```bash
npx playwright test tests/e2e/landing-page.spec.ts
# Expected: All 6 tests fail (components don't exist yet)
```

#### 📦 Create Mock Data

**File**: `lib/mock-data/podcasts.ts`

```typescript
export interface FeaturedPodcast {
  podcast_id: number;
  title: string;
  description: string;
  thumbnail_url: string;
  episode_count: number;
  topic_keywords: string[];
}

export interface SamplePodcast {
  podcast_id: number;
  title: string;
  description: string;
  thumbnail_url: string;
  episode_count: number;
  language_code: string;
  is_public: boolean;
}

export const FEATURED_PODCAST: FeaturedPodcast = {
  podcast_id: 1,
  title: "Tech News Daily",
  description: "Your daily dose of technology news and analysis powered by AI",
  thumbnail_url: "/images/podcasts/featured-tech-news.jpg",
  episode_count: 147,
  topic_keywords: ["technology", "AI", "software", "innovation"],
};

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

// Mock hook mimicking TanStack Query API
export function useSamplePodcasts() {
  return {
    data: SAMPLE_PODCASTS,
    isLoading: false,
    error: null,
  };
}
```

**Create Placeholder Images**:
```bash
mkdir -p public/images/podcasts
# Add placeholder images or use placeholder URLs like:
# https://placehold.co/600x400/8B5CF6/FFFFFF?text=Tech+News+Daily
```

**Verification**:
```bash
# Tests should still fail (no components yet)
npx playwright test tests/e2e/landing-page.spec.ts
```

---

### Phase 2: Landing Page Components (Day 1-2 - 10 hours)

#### 🟢 GREEN: Implement Hero Section

**File**: `components/landing/HeroSection.tsx`

Copy implementation from DD-F002, lines 108-141:

```typescript
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";

interface HeroSectionProps {
  className?: string;
}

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

**Add to Landing Page**: `app/page.tsx`

```typescript
import { HeroSection } from "@/components/landing/HeroSection";

export default function LandingPage() {
  return (
    <main id="main-content">
      <HeroSection />
    </main>
  );
}
```

**Run Test**:
```bash
npx playwright test -g "should render hero section"
# Expected: PASS ✅
```

---

#### 🟢 GREEN: Implement Featured Podcast Card

**File**: `components/landing/FeaturedPodcastCard.tsx`

Copy implementation from DD-F002, lines 156-209:

```typescript
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { FeaturedPodcast } from "@/lib/mock-data/podcasts";

interface FeaturedPodcastCardProps {
  podcast: FeaturedPodcast;
  className?: string;
}

export function FeaturedPodcastCard({ podcast, className }: FeaturedPodcastCardProps) {
  const handlePlayClick = () => {
    toast.info("Audio player coming soon!");
  };

  return (
    <Card className={cn("overflow-hidden", className)} data-testid="featured-podcast-card">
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

**Add to Landing Page**: `app/page.tsx`

```typescript
import { HeroSection } from "@/components/landing/HeroSection";
import { FeaturedPodcastCard } from "@/components/landing/FeaturedPodcastCard";
import { FEATURED_PODCAST } from "@/lib/mock-data/podcasts";

export default function LandingPage() {
  return (
    <main id="main-content">
      <HeroSection />

      {/* Featured Podcast Section */}
      <section className="py-16 px-4 max-w-7xl mx-auto">
        <h2 className="text-2xl md:text-3xl font-bold text-center mb-8">
          🎙️ Podcast of the Day
        </h2>
        <div className="max-w-2xl mx-auto">
          <FeaturedPodcastCard podcast={FEATURED_PODCAST} />
        </div>
      </section>
    </main>
  );
}
```

**Install Sonner** (toast library):
```bash
npm install sonner
```

**Add Toaster to Layout**: `app/layout.tsx`

```typescript
import { Toaster } from "sonner";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        {children}
        <Toaster />
      </body>
    </html>
  );
}
```

**Run Test**:
```bash
npx playwright test -g "should display featured podcast"
# Expected: PASS ✅
```

---

#### 🟢 GREEN: Implement Feature Cards Section

**File**: `components/landing/FeatureCardsSection.tsx`

Copy implementation from DD-F002, lines 224-286:

```typescript
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { SparklesIcon, UsersIcon, CalendarIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface Feature {
  id: string;
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
}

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

interface FeatureCardsSectionProps {
  className?: string;
}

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
            <Card key={feature.id} className="text-center" data-testid="feature-card">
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

**Add to Landing Page**:
```typescript
// app/page.tsx
import { FeatureCardsSection } from "@/components/landing/FeatureCardsSection";

// Add after Featured Podcast section
<FeatureCardsSection />
```

**Run Test**:
```bash
npx playwright test -g "should render feature cards"
# Expected: PASS ✅
```

---

#### 🟢 GREEN: Implement Sample Podcasts Section

**File**: `components/podcasts/PodcastCard.tsx` (reusable component)

Copy implementation from DD-F002, lines 389-432:

```typescript
import { Card, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { PlayIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { SamplePodcast } from "@/lib/mock-data/podcasts";

interface PodcastCardProps {
  podcast: SamplePodcast;
  onPlayClick?: () => void;
  className?: string;
}

export function PodcastCard({ podcast, onPlayClick, className }: PodcastCardProps) {
  return (
    <Card className={cn("overflow-hidden hover:shadow-lg transition-shadow", className)} data-testid="podcast-card">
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

**File**: `components/landing/SamplePodcastsSection.tsx`

Copy implementation from DD-F002, lines 304-352:

```typescript
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { useSamplePodcasts } from "@/lib/mock-data/podcasts";
import { PodcastCard } from "@/components/podcasts/PodcastCard";

interface SamplePodcastsSectionProps {
  className?: string;
}

export function SamplePodcastsSection({ className }: SamplePodcastsSectionProps) {
  const { data: podcasts, isLoading } = useSamplePodcasts();

  if (isLoading) {
    return <div>Loading...</div>; // TODO: Add skeleton loader
  }

  return (
    <section
      className={cn("py-16 px-4 md:py-24 bg-gray-50 dark:bg-gray-900/50", className)}
      data-testid="sample-podcasts-section"
    >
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

**Add to Landing Page**:
```typescript
// app/page.tsx
import { SamplePodcastsSection } from "@/components/landing/SamplePodcastsSection";

// Add after Feature Cards section
<SamplePodcastsSection />
```

**Run Test**:
```bash
npx playwright test -g "should display sample podcasts"
# Expected: PASS ✅
```

---

#### 🟢 GREEN: Implement Pricing Section

**File**: `components/landing/PricingSection.tsx`

Copy implementation from DD-F002, lines 473-572:

```typescript
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import { CheckIcon } from "lucide-react";
import { cn } from "@/lib/utils";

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

interface PricingSectionProps {
  className?: string;
}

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
              data-testid={`pricing-card${tier.highlighted ? "-pro" : ""}`}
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

**Add to Landing Page**:
```typescript
// app/page.tsx
import { PricingSection } from "@/components/landing/PricingSection";

// Add after Sample Podcasts section
<PricingSection />
```

**Run Test**:
```bash
npx playwright test -g "should render pricing section"
# Expected: PASS ✅
```

---

#### 🟢 GREEN: Implement Footer

**File**: `components/layout/Footer.tsx`

Copy implementation from DD-F002, lines 591-655:

```typescript
import Link from "next/link";
import { MicrophoneIcon } from "lucide-react";
import { cn } from "@/lib/utils";

// Using placeholder icons - replace with actual social media icons
const TwitterIcon = ({ className }: { className?: string }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M8.29 20.251c7.547 0 11.675-6.253 11.675-11.675 0-.178 0-.355-.012-.53A8.348 8.348 0 0022 5.92a8.19 8.19 0 01-2.357.646 4.118 4.118 0 001.804-2.27 8.224 8.224 0 01-2.605.996 4.107 4.107 0 00-6.993 3.743 11.65 11.65 0 01-8.457-4.287 4.106 4.106 0 001.27 5.477A4.072 4.072 0 012.8 9.713v.052a4.105 4.105 0 003.292 4.022 4.095 4.095 0 01-1.853.07 4.108 4.108 0 003.834 2.85A8.233 8.233 0 012 18.407a11.616 11.616 0 006.29 1.84" />
  </svg>
);

const GithubIcon = ({ className }: { className?: string }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
    <path fillRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" clipRule="evenodd" />
  </svg>
);

const LinkedinIcon = ({ className }: { className?: string }) => (
  <svg className={className} fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
  </svg>
);

interface FooterProps {
  className?: string;
}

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

**Add to Landing Page**:
```typescript
// app/page.tsx
import { Footer } from "@/components/layout/Footer";

// Add as last element after all sections
<Footer />
```

**Run Test**:
```bash
npx playwright test -g "should render footer"
# Expected: PASS ✅
```

**🎉 Phase 2 Complete**: All 6 landing page tests should now PASS!

```bash
npx playwright test tests/e2e/landing-page.spec.ts
# Expected: 6/6 tests passing ✅
```

---

### Phase 3: Public Header Navigation (Day 2 - 4 hours)

#### 🔴 RED: Write Public Header Tests FIRST

Copy test files from DD-F002:
- `tests/e2e/public-header.spec.ts` (lines 791-886)
- `tests/e2e/mobile-header.spec.ts` (lines 888-983)

Run tests (should FAIL):
```bash
npx playwright test tests/e2e/public-header.spec.ts
npx playwright test tests/e2e/mobile-header.spec.ts
# Expected: All tests fail
```

#### 🟢 GREEN: Implement Public Header

**File**: `components/layout/PublicHeader.tsx`

Copy implementation from DD-F002, lines 669-735.

**Add to Layout**: `app/layout.tsx`

```typescript
import { PublicHeader } from "@/components/layout/PublicHeader";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const session = await getServerSession(authOptions);

  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        {!session && <PublicHeader />}
        {children}
        <Toaster />
      </body>
    </html>
  );
}
```

**Run Tests**:
```bash
npx playwright test tests/e2e/public-header.spec.ts
npx playwright test tests/e2e/mobile-header.spec.ts
# Expected: 9/9 tests passing ✅
```

---

### Phase 4: Authenticated Header (Day 3 - 4 hours)

#### 🔴 RED: Write Tests FIRST

Copy `tests/e2e/authenticated-header.spec.ts` from DD-F002 (lines 985-1094).

Run tests (should FAIL):
```bash
npx playwright test tests/e2e/authenticated-header.spec.ts
# Expected: All tests fail
```

#### 🟢 GREEN: Implement Authenticated Header

**File**: `components/layout/AuthenticatedHeader.tsx`

Copy implementation from DD-F002, lines 753-881.

**Add to Layout**: `app/layout.tsx`

```typescript
import { AuthenticatedHeader } from "@/components/layout/AuthenticatedHeader";

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const session = await getServerSession(authOptions);

  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        {!session && <PublicHeader />}
        {session && <AuthenticatedHeader />}
        {children}
        <Toaster />
      </body>
    </html>
  );
}
```

**Run Tests**:
```bash
npx playwright test tests/e2e/authenticated-header.spec.ts
# Expected: 6/6 tests passing ✅
```

---

### Phase 5: Sidebar Navigation (Day 3 - 3 hours)

#### 🔴 RED: Write Tests FIRST

Copy `tests/e2e/sidebar-navigation.spec.ts` from DD-F002 (lines 1096-1175).

Run tests (should FAIL):
```bash
npx playwright test tests/e2e/sidebar-navigation.spec.ts
# Expected: All tests fail
```

#### 🟢 GREEN: Implement Sidebar

**File**: `components/layout/Sidebar.tsx`

Copy implementation from DD-F002, lines 896-974.

**Add to Authenticated Layouts**:

```typescript
// app/dashboard/layout.tsx
import { Sidebar } from "@/components/layout/Sidebar";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex">
      <Sidebar />
      <main className="flex-1 ml-64">{children}</main>
    </div>
  );
}
```

**Run Tests**:
```bash
npx playwright test tests/e2e/sidebar-navigation.spec.ts
# Expected: 4/4 tests passing ✅
```

---

### Phase 6: Accessibility & Polish (Day 4 - 5 hours)

#### 🔴 RED: Write Accessibility Tests FIRST

Copy `tests/e2e/accessibility.spec.ts` from DD-F002 (lines 1177-1226).

**Install Axe**:
```bash
npm install --save-dev @axe-core/playwright
```

Run tests (may have violations):
```bash
npx playwright test tests/e2e/accessibility.spec.ts
# Expected: Some violations initially
```

#### 🟢 GREEN: Fix Accessibility Issues

**Add Skip Link**: `app/layout.tsx`

```typescript
<body>
  {/* Skip to main content link */}
  <a
    href="#main-content"
    className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-purple-600 focus:text-white focus:rounded"
  >
    Skip to main content
  </a>

  {!session && <PublicHeader />}
  {session && <AuthenticatedHeader />}
  {children}
  <Toaster />
</body>
```

**Ensure Focus Styles**: `app/globals.css`

```css
@layer base {
  /* Ensure focus indicators visible */
  *:focus-visible {
    @apply outline-2 outline-offset-2 outline-purple-600 dark:outline-purple-400;
  }
}
```

**Run Tests**:
```bash
npx playwright test tests/e2e/accessibility.spec.ts
# Expected: 5/5 tests passing ✅
```

---

### Phase 7: Final Verification (Day 4 - 2 hours)

**Run Full Test Suite**:
```bash
npx playwright test
# Expected: 30/30 tests passing ✅
```

**TypeScript Check**:
```bash
npm run type-check
# Expected: No errors
```

**Linting**:
```bash
npm run lint
# Expected: No errors
```

**Build Check**:
```bash
npm run build
# Expected: Successful build
```

**Lighthouse Audit**:
```bash
npx playwright test --headed
# Manually run Lighthouse in Chrome DevTools on landing page
# Expected: Performance ≥90
```

---

## Success Criteria

**Before Marking Module 2 Complete**:

### Functional Requirements
- [ ] All 30 Playwright tests passing (6 test files)
- [ ] Landing page displays at `/` with all sections
- [ ] Public header navigation works (scroll to sections, auth redirects)
- [ ] Authenticated header displays after login
- [ ] Sidebar navigation functional on authenticated pages
- [ ] Theme toggle persists preference
- [ ] Mobile menus work on all viewports
- [ ] Library link shows "Coming Soon" toast
- [ ] Play buttons show "Audio player coming soon" toast
- [ ] Logout clears auth and redirects to landing

### Non-Functional Requirements
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] Lighthouse Performance: ≥90
- [ ] Axe accessibility audit: 0 violations (WCAG 2.1 AA)
- [ ] Responsive design works (375px mobile → 1920px desktop)
- [ ] Dark mode colors match user-preferred mockups

### Code Quality
- [ ] All components have TypeScript interfaces
- [ ] No console errors or warnings in browser
- [ ] Components follow DRY principle
- [ ] Mock data properly structured in `lib/mock-data/`

---

## Deliverables

1. **Code**:
   - [ ] All landing page components (`components/landing/`)
   - [ ] Navigation components (`components/layout/`)
   - [ ] Reusable podcast card (`components/podcasts/PodcastCard.tsx`)
   - [ ] Mock data (`lib/mock-data/podcasts.ts`)

2. **Tests**:
   - [ ] 6 Playwright test files with 30 test cases
   - [ ] All tests passing

3. **Documentation**:
   - [ ] Component JSDoc comments
   - [ ] Update `docs/frontend-architecture.md` (mark Module 2 complete)

4. **Assets**:
   - [ ] Placeholder podcast images in `public/images/podcasts/`

---

## Common Issues & Solutions

**Issue**: Playwright tests fail with "element not found"
**Solution**: Add `data-testid` attributes to components as specified in DD-F002

**Issue**: Dark mode colors don't match mockups
**Solution**: Verify Tailwind config uses slate color palette for backgrounds (`bg-slate-900`, `bg-slate-800`)

**Issue**: Mobile menu doesn't close on link click
**Solution**: Ensure `setMobileMenuOpen(false)` called in link onClick handlers

**Issue**: Theme toggle doesn't persist
**Solution**: Verify `next-themes` configured correctly in `app/layout.tsx` with `ThemeProvider`

**Issue**: Axe accessibility violations for color contrast
**Solution**: Use Tailwind `text-gray-600` (light mode) and `dark:text-gray-300` (dark mode) for body text

---

## Next Steps (After Module 2 Complete)

1. **Code Review**: Request AI code reviewer to run DD-F002-Code-Review-Prompt.md
2. **Module 3**: User Dashboard implementation
3. **Optional**: Integrate real backend APIs (replace mock data with TanStack Query hooks)

---

**GOOD LUCK! Follow TDD discipline and you'll succeed!** 🚀
