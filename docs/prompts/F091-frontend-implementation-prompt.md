# Implementation Prompt: F091 - Landing Page Enhancement (Frontend)

**Feature ID**: F091
**Design Document**: `docs/design/DD-F091-Landing-Page-Enhancement.md`
**Target Agent**: AI Frontend Developer Agent
**Created**: 2025-12-18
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

You are an **AI Frontend Developer Agent** implementing the frontend portion of F091 - Landing Page Enhancement.

**Scope**: Landing page UI components, API integration, page structure updates

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F091-Landing-Page-Enhancement.md`
2. PodForger Guidelines: `CLAUDE.md`
3. Frontend Architecture: `docs/frontend-architecture.md`
4. API Design: `docs/api-design.md`

---

## Implementation Tasks

### Task 1: Update PublicHeader - Transparent with Blur on Scroll

**File**: `frontend/components/layout/PublicHeader.tsx`

**Changes**:
- Initial state: `bg-transparent`
- On scroll (>20px): `bg-background/80 backdrop-blur-lg border-b border-border/50`
- Smooth transition with `transition-all duration-300`

```tsx
"use client";

import { useState, useEffect } from "react";

export function PublicHeader() {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };

    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <header
      className={cn(
        "fixed top-0 left-0 right-0 z-50 transition-all duration-300",
        scrolled
          ? "bg-background/80 backdrop-blur-lg border-b border-border/50"
          : "bg-transparent"
      )}
    >
      {/* ... existing header content ... */}
    </header>
  );
}
```

---

### Task 2: Update HeroSection - New Subtitle, Audio Preview, Value Props

**File**: `frontend/components/landing/HeroSection.tsx`

**Changes**:

1. **New Subtitle**:
```
"Stay informed with personalized AI podcasts. We gather and curate the latest news and topics you care about—delivered as engaging audio you can listen to anywhere."
```

2. **Audio Preview Button**:
- Add "Listen to a Sample" button with play icon
- Create simple audio player (inline or modal)
- Audio file: `frontend/public/assets/sample-podcast.mp3`

3. **Replace Stats with Value Props** (2-color style):

| Headline (Green) | Description (Grey) |
|------------------|-------------------|
| Personalized to your interests | Topics and news curated just for you |
| Scheduled delivery, your time | Listen when and where you want |
| Fresh content, always current | New stories every day |

```tsx
const VALUE_PROPS = [
  {
    headline: "Personalized to your interests",
    description: "Topics and news curated just for you",
  },
  {
    headline: "Scheduled delivery, your time",
    description: "Listen when and where you want",
  },
  {
    headline: "Fresh content, always current",
    description: "New stories every day",
  },
];

// Render with green headline, grey description
{VALUE_PROPS.map((prop) => (
  <div key={prop.headline} className="text-center">
    <p className="text-primary font-semibold">{prop.headline}</p>
    <p className="text-muted-foreground text-sm">{prop.description}</p>
  </div>
))}
```

4. **Library Hint Text**:
```
"Sign up and instantly access our library of curated podcasts - tech news, science updates, market insights and more."
```

---

### Task 3: Create HowItWorksSection - New Component

**File**: `frontend/components/landing/HowItWorksSection.tsx` (NEW)

3-step visual flow:

```tsx
const STEPS = [
  {
    number: 1,
    title: "Choose Your Topics",
    description: "Pick news categories and interests that matter to you",
  },
  {
    number: 2,
    title: "We Gather & Curate",
    description: "AI finds and curates relevant stories daily",
  },
  {
    number: 3,
    title: "Listen Anywhere",
    description: "Episodes ready when you are, on any device",
  },
];

export function HowItWorksSection() {
  return (
    <section className="py-20 bg-muted/30">
      <div className="container mx-auto px-4">
        <h2 className="text-3xl font-bold text-center mb-12">How It Works</h2>
        <div className="grid md:grid-cols-3 gap-8">
          {STEPS.map((step, index) => (
            <div key={step.number} className="text-center relative">
              {/* Number circle */}
              <div className="w-12 h-12 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-xl font-bold mx-auto mb-4">
                {step.number}
              </div>
              {/* Connecting line (except last) */}
              {index < STEPS.length - 1 && (
                <div className="hidden md:block absolute top-6 left-1/2 w-full h-0.5 bg-border" />
              )}
              <h3 className="text-xl font-semibold mb-2">{step.title}</h3>
              <p className="text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
```

---

### Task 4: Create PersonasSection - New Component

**File**: `frontend/components/landing/PersonasSection.tsx` (NEW)

3 persona cards:

```tsx
const PERSONAS = [
  {
    title: "The Commuter",
    tagline: "Catch up on the drive",
    description: "Tech news during your commute",
    icon: "Car", // Lucide icon
  },
  {
    title: "The Busy Professional",
    tagline: "Stay informed, save time",
    description: "Key updates without endless reading",
    icon: "Briefcase",
  },
  {
    title: "The Curious Mind",
    tagline: "Explore new topics",
    description: "Discover stories you'd never have time to read",
    icon: "Lightbulb",
  },
];

export function PersonasSection() {
  return (
    <section className="py-20">
      <div className="container mx-auto px-4">
        <h2 className="text-3xl font-bold text-center mb-4">Perfect For You</h2>
        <p className="text-muted-foreground text-center mb-12 max-w-2xl mx-auto">
          Whether you're commuting, working, or just curious, PodForger delivers news your way.
        </p>
        <div className="grid md:grid-cols-3 gap-6">
          {PERSONAS.map((persona) => (
            <Card key={persona.title} className="text-center p-6">
              {/* Icon */}
              <div className="mb-4">{/* Lucide icon */}</div>
              <h3 className="text-xl font-semibold mb-1">{persona.title}</h3>
              <p className="text-primary text-sm mb-2">"{persona.tagline}"</p>
              <p className="text-muted-foreground text-sm">{persona.description}</p>
            </Card>
          ))}
        </div>
      </div>
    </section>
  );
}
```

---

### Task 5: Update FeatureCardsSection - New Content

**File**: `frontend/components/landing/FeatureCardsSection.tsx`

Update to 5 features with benefit-focused copy:

```tsx
const FEATURES = [
  {
    title: "News that matters to you",
    description: "We find and curate stories based on your interests",
    icon: "Target",
  },
  {
    title: "Conversations, not monotone",
    description: "Multiple AI voices create engaging dialogue",
    icon: "Users",
  },
  {
    title: "Wake up to your podcast",
    description: "New episodes ready when you are",
    icon: "Sunrise",
  },
  {
    title: "Your podcast, your rules",
    description: "Choose how long, what topics, what news",
    icon: "Sliders",
  },
  {
    title: "Verify any story",
    description: "Every fact links to original sources",
    icon: "Link",
  },
];
```

---

### Task 6: Update SamplePodcastsSection - Horizontal Carousel

**File**: `frontend/components/landing/SamplePodcastsSection.tsx`

**Changes**:
- Replace 4-column grid with horizontal carousel
- Center card elevated with play button
- Swipe/drag on mobile, arrow buttons on desktop
- Connect to new landing page API

```tsx
"use client";

import { useLandingPagePodcasts } from "@/lib/hooks/usePublicPodcasts";
import { ChevronLeft, ChevronRight, Play } from "lucide-react";

export function SamplePodcastsSection() {
  const { data, isLoading } = useLandingPagePodcasts();
  const [currentIndex, setCurrentIndex] = useState(0);

  // Carousel navigation
  const next = () => setCurrentIndex((i) => Math.min(i + 1, data.podcasts.length - 1));
  const prev = () => setCurrentIndex((i) => Math.max(i - 1, 0));

  return (
    <section className="py-20 overflow-hidden">
      <div className="container mx-auto px-4">
        <h2 className="text-3xl font-bold text-center mb-12">Listen Now</h2>

        <div className="relative">
          {/* Navigation arrows */}
          <button onClick={prev} className="absolute left-0 top-1/2 -translate-y-1/2 z-10">
            <ChevronLeft className="w-8 h-8" />
          </button>
          <button onClick={next} className="absolute right-0 top-1/2 -translate-y-1/2 z-10">
            <ChevronRight className="w-8 h-8" />
          </button>

          {/* Carousel container */}
          <div
            className="flex transition-transform duration-300"
            style={{ transform: `translateX(-${currentIndex * 100}%)` }}
          >
            {data?.podcasts.map((podcast, index) => (
              <div
                key={podcast.podcast_id}
                className={cn(
                  "flex-shrink-0 w-full md:w-1/3 px-4 transition-all duration-300",
                  index === currentIndex && "scale-110 z-10"
                )}
              >
                <PodcastCard podcast={podcast} featured={index === currentIndex} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
```

---

### Task 7: Update PricingSection - Remove Enterprise and Trusted By

**File**: `frontend/components/landing/PricingSection.tsx`

**Changes**:
1. Delete `EnterpriseCard` component (lines 312-378)
2. Remove the `<EnterpriseCard />` rendering call
3. Delete "Trusted by creators worldwide" section (lines 104-111)

---

### Task 8: Create CreatorModeBanner - New Component

**File**: `frontend/components/landing/CreatorModeBanner.tsx` (NEW)

```tsx
"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { submitFeedback } from "@/lib/api/feedback";
import { toast } from "sonner";

export function CreatorModeBanner() {
  const [email, setEmail] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await submitFeedback({
        feedback_type: "creator_alert",
        content: email,
      });
      toast.success("You're on the list! We'll notify you when Creator Mode launches.");
      setEmail("");
      setShowModal(false);
    } catch (error) {
      toast.error("Something went wrong. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="py-12 bg-muted/50">
      <div className="container mx-auto px-4">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6 max-w-4xl mx-auto">
          <div>
            <h3 className="text-xl font-semibold flex items-center gap-2">
              <span>Creator Mode Coming Soon</span>
            </h3>
            <p className="text-muted-foreground mt-1">
              Full editorial control. Edit scripts, curate stories, publish anywhere.
            </p>
          </div>
          <Button onClick={() => setShowModal(true)} variant="outline">
            Notify Me
          </Button>
        </div>
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-background p-6 rounded-lg max-w-md w-full mx-4">
            <h4 className="text-lg font-semibold mb-4">Get Notified</h4>
            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <div className="flex gap-2 justify-end">
                <Button type="button" variant="ghost" onClick={() => setShowModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? "Submitting..." : "Notify Me"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
```

---

### Task 9: Add API Hook

**File**: `frontend/lib/hooks/usePublicPodcasts.ts`

Add hook for landing page podcasts:

```tsx
import { useQuery } from "@tanstack/react-query";
import { getLandingPagePodcasts } from "@/lib/api/public-podcasts";

export function useLandingPagePodcasts() {
  return useQuery({
    queryKey: ["landing-page-podcasts"],
    queryFn: getLandingPagePodcasts,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}
```

**File**: `frontend/lib/api/public-podcasts.ts`

Add API function:

```tsx
export async function getLandingPagePodcasts(): Promise<LandingPageResponse> {
  const response = await fetch("/api/v1/public/podcasts/landing-page");
  if (!response.ok) {
    throw new Error("Failed to fetch landing page podcasts");
  }
  return response.json();
}
```

---

### Task 10: Update Landing Page Structure

**File**: `frontend/app/page.tsx`

Update page structure:

```tsx
import { HeroSection } from "@/components/landing/HeroSection";
import { HowItWorksSection } from "@/components/landing/HowItWorksSection";
import { FeatureCardsSection } from "@/components/landing/FeatureCardsSection";
import { PersonasSection } from "@/components/landing/PersonasSection";
import { SamplePodcastsSection } from "@/components/landing/SamplePodcastsSection";
import { PricingSection } from "@/components/landing/PricingSection";
import { CreatorModeBanner } from "@/components/landing/CreatorModeBanner";

export default function LandingPage() {
  return (
    <>
      {/* 1. Header - handled in layout */}
      {/* 2. Hero */}
      <HeroSection />
      {/* 3. How It Works */}
      <HowItWorksSection />
      {/* 4. Podcast of the Day - included in HeroSection or SamplePodcasts */}
      {/* 5. Features */}
      <FeatureCardsSection />
      {/* 6. Use Case Personas */}
      <PersonasSection />
      {/* 7. Sample Podcasts */}
      <SamplePodcastsSection />
      {/* 8. Pricing */}
      <PricingSection />
      {/* 9. Creator Mode Banner */}
      <CreatorModeBanner />
      {/* 10. Footer - handled in layout */}
    </>
  );
}
```

---

## Test Requirements

### Unit Tests

**Files to Create**:
- `frontend/tests/unit/components/landing/HowItWorksSection.test.tsx`
- `frontend/tests/unit/components/landing/PersonasSection.test.tsx`
- `frontend/tests/unit/components/landing/CreatorModeBanner.test.tsx`
- `frontend/tests/unit/components/landing/SamplePodcastsSection.test.tsx`

### E2E Tests

**File**: `frontend/tests/e2e/specs/landing-page-enhancement.spec.ts`

```typescript
import { test, expect } from "@playwright/test";

test.describe("Landing Page Enhancement (F091)", () => {
  test("header transitions on scroll", async ({ page }) => {
    await page.goto("/");

    // Initially transparent
    const header = page.locator("header");
    await expect(header).toHaveCSS("background-color", "transparent");

    // Scroll down
    await page.evaluate(() => window.scrollTo(0, 100));
    await page.waitForTimeout(500);

    // Should now be blurred
    await expect(header).toHaveClass(/backdrop-blur/);
  });

  test("how it works section displays 3 steps", async ({ page }) => {
    await page.goto("/");

    const steps = page.locator('[data-testid="how-it-works-step"]');
    await expect(steps).toHaveCount(3);
  });

  test("personas section displays 3 personas", async ({ page }) => {
    await page.goto("/");

    const personas = page.locator('[data-testid="persona-card"]');
    await expect(personas).toHaveCount(3);
  });

  test("creator mode email capture works", async ({ page }) => {
    await page.goto("/");

    // Click notify me
    await page.click('button:has-text("Notify Me")');

    // Fill email
    await page.fill('input[type="email"]', "test@example.com");

    // Submit
    await page.click('button[type="submit"]');

    // Should show success toast
    await expect(page.locator('text="You\'re on the list"')).toBeVisible();
  });

  test("pricing section has no enterprise card", async ({ page }) => {
    await page.goto("/");

    // Should not have enterprise card
    await expect(page.locator('text="Enterprise"')).not.toBeVisible();
  });

  test("sample podcasts carousel navigates", async ({ page }) => {
    await page.goto("/");

    // Find carousel
    const carousel = page.locator('[data-testid="podcast-carousel"]');

    // Click next
    await page.click('[data-testid="carousel-next"]');

    // Should have moved
    // (specific assertions depend on implementation)
  });
});
```

---

## Critical Requirements

- [ ] PublicHeader transitions on scroll
- [ ] HeroSection has new subtitle and value props
- [ ] Audio preview button works (or placeholder for audio file)
- [ ] HowItWorksSection displays 3 steps
- [ ] PersonasSection displays 3 personas
- [ ] FeatureCardsSection has 5 benefit-focused features
- [ ] SamplePodcastsSection is horizontal carousel
- [ ] PricingSection has no Enterprise card
- [ ] PricingSection has no "Trusted by" section
- [ ] CreatorModeBanner captures email via feedback API
- [ ] All components are responsive
- [ ] Accessibility requirements met
- [ ] All tests pass

---

## Assets Needed

1. **Audio file**: `frontend/public/assets/sample-podcast.mp3` (user to provide)
2. **Optional**: Feature icons, persona illustrations

---

## Deliverables

1. Updated `PublicHeader.tsx`
2. Updated `HeroSection.tsx`
3. New `HowItWorksSection.tsx`
4. New `PersonasSection.tsx`
5. Updated `FeatureCardsSection.tsx`
6. Updated `SamplePodcastsSection.tsx`
7. Updated `PricingSection.tsx`
8. New `CreatorModeBanner.tsx`
9. Updated `app/page.tsx`
10. Updated API hooks
11. Test files
12. Implementation report: `docs/reports/F091-frontend-implementation-report.md`

---

**Prompt End**
