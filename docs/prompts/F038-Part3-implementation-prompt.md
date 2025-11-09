# Implementation Prompt: F038-Part3 - Podcast Star Ratings (Frontend UI & Integration)

**AI Agent Role**: Developer Agent (Frontend Focus)
**Feature**: F038-Part3 - Frontend UI & Integration
**Design Document**: `docs/design/F038-Part3-Frontend-UI.md`
**Workflow**: Component-Driven Development + TDD

---

## Instructions for AI Developer Agent

Implement **F038-Part3: Podcast Star Ratings - Frontend UI & Integration** following component-driven development with comprehensive testing.

### Your Task

Create React components and integrate ratings UI with backend API:

1. **React Components** (4 components)
   - StarRating (interactive 5-star selector)
   - StarDisplay (read-only rating display)
   - RatingDistribution (histogram visualization)
   - RatingForm (submit/edit form)

2. **API Hooks** (4 hooks)
   - useRatings (fetch aggregates)
   - useMyRating (fetch user's rating)
   - useSubmitRating (submit/update)
   - useDeleteRating (delete rating)

3. **Page Integration**
   - Update podcast detail page
   - Update podcast card component

4. **Tests**
   - Component tests (35+ tests)
   - E2E tests (10+ scenarios)
   - Storybook stories

---

## Development Workflow

### STEP 1: Create Components (Test-First)

For each component:
1. Write Storybook story FIRST
2. Write component tests FIRST (will fail)
3. Implement component (tests pass)
4. Verify accessibility (keyboard + screen reader)

**Order**:
1. StarRating → StarDisplay → RatingDistribution → RatingForm

### STEP 2: Create API Hooks

1. Write hook tests first
2. Implement hooks with React Query
3. Add error handling + optimistic updates

### STEP 3: Integration

1. Update podcast detail page
2. Update podcast card component
3. Write E2E tests

### STEP 4: Accessibility & Mobile

1. Test keyboard navigation
2. Test on mobile viewports (320px+)
3. Verify ARIA labels

---

## Component Implementation Examples

### StarRating Component

```typescript
// frontend/components/ratings/StarRating.tsx
import { useState } from 'react';

interface StarRatingProps {
  value: number;
  onChange: (value: number) => void;
  disabled?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export function StarRating({ value, onChange, disabled, size = 'md' }: StarRatingProps) {
  const [hoverValue, setHoverValue] = useState(0);

  const handleClick = (rating: number) => {
    if (!disabled) {
      onChange(rating);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent, rating: number) => {
    if (e.key === 'Enter' && !disabled) {
      onChange(rating);
    }
  };

  const stars = [1, 2, 3, 4, 5];

  return (
    <div
      role="radiogroup"
      aria-label="Rate this podcast"
      className="star-rating"
    >
      {stars.map((star) => (
        <button
          key={star}
          role="radio"
          aria-checked={value === star}
          aria-label={`Rate ${star} out of 5 stars`}
          disabled={disabled}
          onClick={() => handleClick(star)}
          onKeyDown={(e) => handleKeyDown(e, star)}
          onMouseEnter={() => setHoverValue(star)}
          onMouseLeave={() => setHoverValue(0)}
          className={`star ${star <= (hoverValue || value) ? 'filled' : 'empty'}`}
        >
          {star <= (hoverValue || value) ? '★' : '☆'}
        </button>
      ))}
    </div>
  );
}
```

### useSubmitRating Hook

```typescript
// frontend/lib/hooks/useSubmitRating.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import { api } from '@/lib/api';

export function useSubmitRating(podcastId: number, existingRating?: any) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: { rating_value: number; review_text?: string }) => {
      const endpoint = `/podcasts/${podcastId}/ratings`;
      return existingRating
        ? api.put(endpoint, data)
        : api.post(endpoint, data);
    },

    onMutate: async (newRating) => {
      // Optimistic update
      await queryClient.cancelQueries(['ratings', podcastId]);

      const previousData = queryClient.getQueryData(['ratings', podcastId]);

      queryClient.setQueryData(['ratings', podcastId], (old: any) => ({
        ...old,
        avg_rating: newRating.rating_value, // Simplified for demo
        rating_count: (old?.rating_count || 0) + 1,
      }));

      return { previousData };
    },

    onError: (error, variables, context) => {
      // Rollback on error
      if (context?.previousData) {
        queryClient.setQueryData(['ratings', podcastId], context.previousData);
      }

      if (error.status === 403) {
        toast.error("You cannot rate your own podcast");
      } else if (error.status === 409) {
        toast.error("You already rated this podcast");
      } else {
        toast.error("Failed to submit rating");
      }
    },

    onSuccess: () => {
      queryClient.invalidateQueries(['ratings', podcastId]);
      queryClient.invalidateQueries(['my-rating', podcastId]);
      toast.success("Rating submitted!");
    },
  });
}
```

---

## Test Examples

### Component Test

```typescript
// frontend/components/ratings/__tests__/StarRating.test.tsx
import { render, screen, fireEvent } from '@testing-library/react';
import { StarRating } from '../StarRating';

describe('StarRating', () => {
  it('renders 5 stars', () => {
    const onChange = jest.fn();
    render(<StarRating value={0} onChange={onChange} />);

    const stars = screen.getAllByRole('radio');
    expect(stars).toHaveLength(5);
  });

  it('calls onChange when star clicked', () => {
    const onChange = jest.fn();
    render(<StarRating value={0} onChange={onChange} />);

    const star5 = screen.getByLabelText('Rate 5 out of 5 stars');
    fireEvent.click(star5);

    expect(onChange).toHaveBeenCalledWith(5);
  });

  it('does not call onChange when disabled', () => {
    const onChange = jest.fn();
    render(<StarRating value={0} onChange={onChange} disabled />);

    const star5 = screen.getByLabelText('Rate 5 out of 5 stars');
    fireEvent.click(star5);

    expect(onChange).not.toHaveBeenCalled();
  });

  it('supports keyboard navigation', () => {
    const onChange = jest.fn();
    render(<StarRating value={0} onChange={onChange} />);

    const star3 = screen.getByLabelText('Rate 3 out of 5 stars');
    fireEvent.keyDown(star3, { key: 'Enter' });

    expect(onChange).toHaveBeenCalledWith(3);
  });
});
```

### E2E Test

```typescript
// frontend/tests/e2e/ratings.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Podcast Ratings', () => {
  test('user can submit rating', async ({ page }) => {
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'password123');
    await page.click('button[type="submit"]');

    await page.goto('/dashboard/podcasts/1');

    await page.click('[aria-label="Rate 5 out of 5 stars"]');
    await page.fill('[name="review_text"]', 'Excellent!');
    await page.click('button:has-text("Submit")');

    await expect(page.locator('text=Rating submitted!')).toBeVisible();
  });

  test('rating form is accessible via keyboard', async ({ page }) => {
    await page.goto('/dashboard/podcasts/1');

    await page.keyboard.press('Tab'); // Focus first star
    await page.keyboard.press('Enter'); // Select

    expect(page.locator('.star.filled')).toHaveCount(1);
  });
});
```

---

## Critical Requirements

✅ Component tests written BEFORE implementation
✅ All components keyboard accessible
✅ Touch targets ≥ 44px on mobile
✅ ARIA labels on all interactive elements
✅ Optimistic UI updates with rollback on error
✅ Error handling with toast notifications
✅ Mobile responsive (320px to 1920px)
✅ Storybook stories for visual testing
✅ E2E tests for critical user flows

---

## Definition of Done

- [ ] All 4 components implemented and tested
- [ ] All 4 API hooks implemented
- [ ] Podcast detail page integrated
- [ ] Component tests pass (35+)
- [ ] E2E tests pass (10+)
- [ ] Storybook stories created
- [ ] Accessibility tested (keyboard + ARIA)
- [ ] Mobile responsive verified
- [ ] Implementation report created

Create report: `docs/reports/F038-Part3-implementation-report.md`

**END OF IMPLEMENTATION PROMPT**
