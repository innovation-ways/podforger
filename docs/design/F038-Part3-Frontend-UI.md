# Design Document: F038-Part3 - Podcast Star Ratings (Frontend UI & Integration)

**Feature ID**: F038-Part3
**Feature Name**: Podcast Star Ratings - Frontend UI & Integration
**Priority**: MEDIUM
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F038-Part2 (Backend API & Services) COMPLETE
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Ready for Implementation

---

## 1. Overview

### 1.1 Purpose

Implement React components and UI integration for podcast ratings, allowing users to view, submit, and update ratings through an intuitive interface.

### 1.2 Problem Statement

**Current State**:
- Backend API complete (Part 2)
- No UI components for ratings
- Users cannot interact with ratings system
- No visual feedback for rating submission

**Required Capabilities**:
1. **View Ratings**: Display avg rating + distribution on podcast pages
2. **Submit Rating**: Interactive star rating component
3. **Update Rating**: Edit existing rating
4. **Delete Rating**: Remove rating with confirmation
5. **Real-time Feedback**: Optimistic updates + error handling

### 1.3 Goals

**Primary Goals**:
- StarRating component (interactive 5-star selector)
- StarDisplay component (read-only rating display)
- RatingDistribution component (histogram visualization)
- RatingForm component (submit/edit with review text)
- Integration with podcast detail pages
- API hooks for rating operations (useRatings, useSubmitRating)
- Optimistic UI updates
- Error handling + toast notifications

**Secondary Goals**:
- Accessibility (keyboard navigation, ARIA labels)
- Mobile-responsive design
- Loading states and skeletons
- Storybook stories for all components
- E2E tests with Playwright

### 1.4 Non-Goals

- **Rating moderation UI** (separate admin feature)
- **Rating analytics dashboard** (separate feature)
- **Email notifications** (backend feature)
- **Social sharing** (future feature)

### 1.5 Success Criteria

✅ StarRating component functional and accessible
✅ Users can submit ratings via form
✅ Users can update their ratings
✅ Users can delete ratings with confirmation
✅ Avg rating + distribution displayed on podcast pages
✅ Optimistic UI updates working
✅ Error handling with toast notifications
✅ Mobile responsive (tested on 320px width)
✅ Keyboard accessible (tab navigation, Enter to submit)
✅ E2E tests pass (10+ scenarios)
✅ Storybook stories for all 4 components

---

## 2. Database Changes

**No database changes** (frontend only).

---

## 3. Component Architecture

### 3.1 Component Hierarchy

```
PodcastDetailPage
├── StarDisplay (avg rating, read-only)
├── RatingDistribution (histogram)
└── RatingForm
    ├── StarRating (interactive selector)
    └── TextArea (review text)
```

---

### 3.2 StarRating Component (Interactive)

**File**: `frontend/components/ratings/StarRating.tsx`

**Purpose**: Interactive 5-star selector with hover effects

**Props**:
```typescript
interface StarRatingProps {
  value: number;               // Current rating (1-5)
  onChange: (value: number) => void;  // Callback when rating changes
  disabled?: boolean;          // Disabled state
  size?: 'sm' | 'md' | 'lg';   // Star size
  className?: string;          // Additional CSS classes
}
```

**Features**:
- Hover effect (preview rating before click)
- Half-star support (optional, for 4.5 display)
- Keyboard navigation (Arrow keys, Enter to submit)
- ARIA labels ("Rate 5 out of 5 stars")
- Touch-friendly (44px+ touch targets on mobile)

**Example Usage**:
```tsx
<StarRating
  value={rating}
  onChange={(value) => setRating(value)}
  size="lg"
/>
```

**Accessibility**:
- `role="radiogroup"` on container
- `aria-label="Rate this podcast"` on container
- Each star: `role="radio"`, `aria-checked`, `aria-label="5 stars"`
- Keyboard: Tab to focus, Arrow keys to change, Enter to confirm

---

### 3.3 StarDisplay Component (Read-Only)

**File**: `frontend/components/ratings/StarDisplay.tsx`

**Purpose**: Display average rating as stars (read-only, no interaction)

**Props**:
```typescript
interface StarDisplayProps {
  rating: number;              // Rating to display (0-5, supports decimals)
  count?: number;              // Number of ratings (optional)
  size?: 'sm' | 'md' | 'lg';
  showNumber?: boolean;        // Show "4.5" next to stars
  showCount?: boolean;         // Show "(127 ratings)"
  className?: string;
}
```

**Features**:
- Half-star rendering (e.g., 4.5 shows 4.5 stars)
- Empty stars for unrated (0 rating)
- Compact mode for podcast cards
- Detailed mode for podcast detail page

**Example Usage**:
```tsx
<StarDisplay
  rating={4.35}
  count={127}
  size="md"
  showNumber
  showCount
/>
// Renders: ★★★★☆ 4.4 (127 ratings)
```

---

### 3.4 RatingDistribution Component

**File**: `frontend/components/ratings/RatingDistribution.tsx`

**Purpose**: Horizontal bar chart showing rating distribution

**Props**:
```typescript
interface RatingDistributionProps {
  distribution: {
    5_star: number;
    4_star: number;
    3_star: number;
    2_star: number;
    1_star: number;
  };
  totalCount: number;
  className?: string;
}
```

**Visual Design**:
```
5 ★★★★★  ████████████████████████  65  (51%)
4 ★★★★☆  ████████████████          42  (33%)
3 ★★★☆☆  ████                      15  (12%)
2 ★★☆☆☆  █                          3  (2%)
1 ★☆☆☆☆  █                          2  (2%)
```

**Features**:
- Responsive bars (width based on percentage)
- Color coding (5-star: green, 1-star: red, gradient)
- Clickable bars (future: filter reviews by rating)
- Tooltip on hover (percentage)

---

### 3.5 RatingForm Component

**File**: `frontend/components/ratings/RatingForm.tsx`

**Purpose**: Complete form for submitting/editing ratings

**Props**:
```typescript
interface RatingFormProps {
  podcastId: number;
  existingRating?: {
    rating_value: number;
    review_text?: string;
  };
  onSuccess?: () => void;
  onCancel?: () => void;
}
```

**Features**:
- StarRating selector
- Optional review textarea (0-2000 chars)
- Character counter (e.g., "1850/2000")
- Submit button (disabled until rating selected)
- Delete button (if editing existing rating)
- Loading state during submission
- Error handling with toast notifications

**Validation**:
- Rating value required (1-5)
- Review text optional, max 2000 chars
- Cannot submit without rating

**Example Usage**:
```tsx
<RatingForm
  podcastId={podcast.id}
  existingRating={myRating}
  onSuccess={() => toast.success("Rating submitted!")}
/>
```

---

## 4. API Hooks

### 4.1 useRatings Hook

**File**: `frontend/lib/hooks/useRatings.ts`

**Purpose**: Fetch rating aggregates for a podcast

```typescript
function useRatings(podcastId: number) {
  return useQuery({
    queryKey: ['ratings', podcastId],
    queryFn: () => api.get(`/podcasts/${podcastId}/ratings`),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// Usage
const { data: ratings, isLoading } = useRatings(podcastId);
```

### 4.2 useMyRating Hook

**File**: `frontend/lib/hooks/useMyRating.ts`

**Purpose**: Fetch authenticated user's rating for a podcast

```typescript
function useMyRating(podcastId: number) {
  return useQuery({
    queryKey: ['my-rating', podcastId],
    queryFn: () => api.get(`/podcasts/${podcastId}/ratings/me`),
    enabled: !!user, // Only if authenticated
  });
}
```

### 4.3 useSubmitRating Mutation

**File**: `frontend/lib/hooks/useSubmitRating.ts`

**Purpose**: Submit or update rating

```typescript
function useSubmitRating(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: { rating_value: number; review_text?: string }) => {
      // POST if new, PUT if updating
      return existingRating
        ? api.put(`/podcasts/${podcastId}/ratings`, data)
        : api.post(`/podcasts/${podcastId}/ratings`, data);
    },
    onSuccess: () => {
      // Invalidate queries to refetch
      queryClient.invalidateQueries(['ratings', podcastId]);
      queryClient.invalidateQueries(['my-rating', podcastId]);
      toast.success("Rating submitted!");
    },
    onError: (error) => {
      if (error.status === 403) {
        toast.error("You cannot rate your own podcast");
      } else if (error.status === 409) {
        toast.error("You already rated this podcast. Use edit instead.");
      } else {
        toast.error("Failed to submit rating. Please try again.");
      }
    },
  });
}
```

### 4.4 useDeleteRating Mutation

**File**: `frontend/lib/hooks/useDeleteRating.ts`

**Purpose**: Delete user's rating

```typescript
function useDeleteRating(podcastId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => api.delete(`/podcasts/${podcastId}/ratings`),
    onSuccess: () => {
      queryClient.invalidateQueries(['ratings', podcastId]);
      queryClient.invalidateQueries(['my-rating', podcastId]);
      toast.success("Rating deleted");
    },
    onError: () => {
      toast.error("Failed to delete rating");
    },
  });
}
```

---

## 5. Page Integration

### 5.1 Podcast Detail Page

**File**: `frontend/app/dashboard/podcasts/[id]/page.tsx`

**Updates**:

```tsx
export default function PodcastDetailPage({ params }) {
  const podcastId = params.id;
  const { data: podcast } = usePodcast(podcastId);
  const { data: ratings } = useRatings(podcastId);
  const { data: myRating } = useMyRating(podcastId);

  return (
    <div>
      <PodcastHeader podcast={podcast} />

      {/* Rating Summary */}
      <div className="rating-summary">
        <StarDisplay
          rating={ratings?.avg_rating}
          count={ratings?.rating_count}
          size="lg"
          showNumber
          showCount
        />

        <RatingDistribution
          distribution={ratings?.distribution}
          totalCount={ratings?.rating_count}
        />
      </div>

      {/* User Rating Form */}
      <div className="my-rating">
        <h3>Your Rating</h3>
        <RatingForm
          podcastId={podcastId}
          existingRating={myRating}
        />
      </div>

      {/* Rest of podcast details */}
    </div>
  );
}
```

### 5.2 Podcast Card Component

**File**: `frontend/components/podcast-card.tsx`

**Update**: Add compact star display to podcast cards

```tsx
<PodcastCard podcast={podcast}>
  <StarDisplay
    rating={podcast.avg_rating}
    count={podcast.rating_count}
    size="sm"
    showNumber
  />
</PodcastCard>
```

---

## 6. Test Requirements

### 6.1 Component Tests

**File**: `frontend/components/ratings/__tests__/StarRating.test.tsx`

**Test Cases** (15+ tests):
1. Renders 5 stars
2. Clicking star updates value
3. Hover preview works
4. Keyboard navigation (Arrow keys)
5. Accessibility (ARIA labels)
6. Disabled state prevents interaction
7. Different sizes render correctly

**File**: `frontend/components/ratings/__tests__/RatingForm.test.tsx`

**Test Cases** (20+ tests):
1. Submit button disabled without rating
2. Character counter updates
3. Review text max length enforced
4. Submit success shows toast
5. Submit error shows error toast
6. Delete confirmation dialog
7. Loading state during submission

### 6.2 E2E Tests

**File**: `frontend/tests/e2e/ratings.spec.ts`

**Test Scenarios** (10+ tests):

```typescript
test('User can submit podcast rating', async ({ page }) => {
  // Login
  await page.goto('/login');
  await page.fill('[name="email"]', 'test@example.com');
  await page.fill('[name="password"]', 'password');
  await page.click('button[type="submit"]');

  // Navigate to podcast
  await page.goto('/dashboard/podcasts/1');

  // Submit rating
  await page.click('[aria-label="Rate 5 out of 5 stars"]');
  await page.fill('[name="review_text"]', 'Excellent podcast!');
  await page.click('button:has-text("Submit Rating")');

  // Verify success
  await expect(page.locator('text=Rating submitted!')).toBeVisible();
  await expect(page.locator('.star-display')).toContainText('5.0');
});

test('User cannot rate their own podcast', async ({ page }) => {
  // Login as podcast owner
  await loginAsPodcastOwner(page);

  // Navigate to own podcast
  await page.goto('/dashboard/podcasts/1');

  // Attempt to rate
  await page.click('[aria-label="Rate 5 out of 5 stars"]');
  await page.click('button:has-text("Submit Rating")');

  // Verify error
  await expect(page.locator('text=You cannot rate your own podcast')).toBeVisible();
});
```

### 6.3 Storybook Stories

**File**: `frontend/components/ratings/StarRating.stories.tsx`

```typescript
export default {
  title: 'Ratings/StarRating',
  component: StarRating,
};

export const Default = {
  args: { value: 0, onChange: () => {} },
};

export const Selected = {
  args: { value: 4, onChange: () => {} },
};

export const Disabled = {
  args: { value: 3, onChange: () => {}, disabled: true },
};

export const SmallSize = {
  args: { value: 5, onChange: () => {}, size: 'sm' },
};
```

---

## 7. Security Considerations

### 7.1 Authorization

- Rating form only visible to authenticated users
- Cannot rate own podcast (UI + API enforcement)
- Delete requires confirmation dialog

### 7.2 Input Sanitization

**Review Text Sanitization**:
```typescript
import DOMPurify from 'isomorphic-dompurify';

const sanitizedReview = DOMPurify.sanitize(reviewText, {
  ALLOWED_TAGS: [], // Strip all HTML
  KEEP_CONTENT: true,
});
```

---

## 8. Accessibility Requirements

### 8.1 WCAG 2.1 AA Compliance

**StarRating**:
- Touch targets ≥ 44x44px
- Keyboard navigation (Tab, Arrow keys, Enter)
- ARIA labels on each star
- Focus indicators visible
- Screen reader friendly

**RatingForm**:
- Form labels associated with inputs
- Error messages in aria-live regions
- Required fields indicated
- Focus management (focus first error on submit fail)

---

## 9. Definition of Done

**Part 3 Complete When**:

- [ ] StarRating component implemented and tested
- [ ] StarDisplay component implemented and tested
- [ ] RatingDistribution component implemented
- [ ] RatingForm component implemented and tested
- [ ] All 4 API hooks implemented
- [ ] Podcast detail page integration complete
- [ ] Podcast card integration complete
- [ ] Component tests pass (35+ tests)
- [ ] E2E tests pass (10+ tests)
- [ ] Storybook stories created for all components
- [ ] Mobile responsive (tested 320px-1920px)
- [ ] Accessibility tested (keyboard + screen reader)
- [ ] Code review passed

---

## 10. Dependencies

**Required Before Starting**:
- F038-Part2 COMPLETE (backend API working)
- Authentication system functional
- Toast notification system available (e.g., react-hot-toast)

**Enables**:
- Users can rate podcasts
- Podcast discovery by rating (future)
- Creator feedback loop

---

**Document End**
