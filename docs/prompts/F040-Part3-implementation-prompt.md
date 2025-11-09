# Implementation Prompt: F040-Part3 - Content Moderation Frontend UI

**Feature ID**: F040-Part3
**Design**: `docs/design/F040-Part3-Content-Moderation-Frontend.md`
**Dependencies**: F040-Part2 COMPLETE (Backend API)
**Target**: 2-3 days | E2E tests for all workflows

---

## TDD WORKFLOW (Frontend)

**Test-Driven Validation (TDV)**:
1. Write E2E test for user flow
2. Implement component to pass test
3. Verify in browser manually
4. Refactor for polish

---

## Implementation Checklist

### Day 1: Admin Pages (6 hours)

#### Task 1.1: Admin Moderation Queue Page

**File**: `frontend/app/admin/moderation/page.tsx`

**E2E Test First**:
```typescript
// frontend/tests/e2e/moderation-queue.spec.ts
test('admin can view moderation queue', async ({ page }) => {
  await page.goto('/admin/moderation')
  await expect(page.getByRole('heading', { name: 'Moderation Queue' })).toBeVisible()
  await expect(page.getByRole('table')).toBeVisible()
})

test('admin can filter by status', async ({ page }) => {
  await page.goto('/admin/moderation')
  await page.getByLabel('Status').selectOption('pending')
  await page.getByRole('button', { name: 'Apply Filters' }).click()
  await expect(page.getByText('Pending')).toBeVisible()
})
```

**Components to Create**:
1. `components/moderation/ModerationQueue.tsx` (main container)
2. `components/moderation/ModerationFilters.tsx` (filters)
3. `components/moderation/ModerationTable.tsx` (data table)
4. `components/moderation/ModerationPagination.tsx`
5. `lib/api/moderation.ts` (API client)

**API Integration**:
```typescript
const { data, isLoading } = useQuery({
  queryKey: ['moderation-jobs', filters],
  queryFn: () => fetchModerationJobs(filters),
  refetchInterval: 30000 // Auto-refresh every 30s
})
```

---

#### Task 1.2: Admin Review Details Page

**File**: `frontend/app/admin/moderation/[id]/page.tsx`

**E2E Test**:
```typescript
test('admin can view job details and approve', async ({ page }) => {
  await page.goto('/admin/moderation/123')
  await expect(page.getByText('CONTENT PREVIEW')).toBeVisible()
  await expect(page.getByText('VIOLATION DETAILS')).toBeVisible()

  await page.getByPlaceholder('Reason (required)').fill('False positive')
  await page.getByRole('button', { name: 'Approve with Override' }).click()

  await expect(page).toHaveURL('/admin/moderation')
  await expect(page.getByText('Job approved successfully')).toBeVisible()
})
```

**Components**:
1. `components/moderation/ModerationReview.tsx`
2. `components/moderation/ContentPreview.tsx`
3. `components/moderation/ViolationDetails.tsx`
4. `components/moderation/AdminActions.tsx`

---

### Day 2: User Components (4 hours)

#### Task 2.1: Episode Status Badges

**File**: `components/episodes/EpisodeStatusBadge.tsx`

**E2E Test**:
```typescript
test('user sees pending moderation badge', async ({ page }) => {
  await page.goto('/dashboard/episodes')
  await expect(page.getByText('Pending Moderation')).toBeVisible()
  await expect(page.getByText('under review')).toBeVisible()
})

test('user sees rejection alert with details', async ({ page }) => {
  await page.goto('/dashboard/episodes/rejected-episode')
  await expect(page.getByRole('alert')).toContainText('rejected due to policy violations')
})
```

**Component**:
```typescript
export function EpisodeStatusBadge({ status }: { status: ModerationStatus }) {
  const variants = {
    pending: { color: 'yellow', label: 'Pending Moderation' },
    approved: { color: 'green', label: 'Approved' },
    rejected: { color: 'red', label: 'Rejected' },
    exempt: { color: 'blue', label: 'Exempt' },
  }
  
  const variant = variants[status]
  return <Badge variant={variant.color}>{variant.label}</Badge>
}
```

---

#### Task 2.2: Podcast Settings UI

**File**: `components/podcasts/ModerationSettings.tsx`

**E2E Test**:
```typescript
test('user can toggle moderation settings', async ({ page }) => {
  await page.goto('/dashboard/podcasts/123/settings')
  await page.getByRole('tab', { name: 'Moderation' }).click()

  const toggle = page.getByRole('switch', { name: 'Enable automatic content moderation' })
  await toggle.click()

  await expect(page.getByText('Settings saved')).toBeVisible()
})
```

---

### Day 3: Notifications & Polish (4 hours)

#### Task 3.1: Email Template

**File**: `backend/app/templates/emails/moderation_rejection.html`

```html
<!DOCTYPE html>
<html>
<head>...</head>
<body>
  <h1>Episode Rejected - Policy Violation</h1>
  <p>Hi {{ user_name }},</p>
  <p>Your episode "{{ episode_title }}" for podcast "{{ podcast_name }}" could not be published:</p>

  {% for violation in flagged_categories %}
  <div class="violation">
    <strong>{{ violation.category }}</strong> ({{ violation.score }}%)
    <p>{{ violation.explanation }}</p>
  </div>
  {% endfor %}

  <p><a href="{{ content_policy_url }}">Review Content Policy</a></p>
</body>
</html>
```

---

#### Task 3.2: Responsive Design & Accessibility

**Verify**:
- [ ] Mobile-responsive (test iPhone SE, iPad)
- [ ] Touch targets ≥ 44px (WCAG)
- [ ] Keyboard navigation works
- [ ] Screen reader announces status badges
- [ ] Color contrast sufficient (WCAG AA)

---

## Definition of Done

**Pages**:
- [ ] /admin/moderation (queue)
- [ ] /admin/moderation/{id} (review)
- [ ] Episode badges on all episode cards
- [ ] Settings tab on podcast settings

**Notifications**:
- [ ] Email on rejection
- [ ] In-app notification

**Tests**:
- [ ] 10+ E2E tests passing
- [ ] All workflows tested

**Polish**:
- [ ] Mobile-responsive
- [ ] Accessible (WCAG AA)
- [ ] No console errors

---

**BEGIN IMPLEMENTATION!**
