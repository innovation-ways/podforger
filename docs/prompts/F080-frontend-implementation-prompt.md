# Frontend Implementation Prompt: F080 - User Feedback & Communication System

**Feature ID**: F080
**Design Document**: `docs/design/DD-F080-Feedback-System.md`
**Target Agent**: Frontend Implementation Agent
**Created**: 2025-12-06
**Workflow**: Workflow B - Phase 3 (Implementation)

---

## AI Development Strategy Context

This implementation follows the **AI Development Strategy** specialized agent prompts:
- **Primary Agent**: `docs/prompts/agents/05_FRONTEND_IMPLEMENTATION_AGENT.md`
- **Contract-First**: TypeScript types defined in Design Document Section 4.3
- **TDD Mandatory**: RED-GREEN-REFACTOR cycle required
- **Coverage Target**: 85%+ required

**Reference Documents**:
- Design Document: `docs/design/DD-F080-Feedback-System.md`
- TypeScript Types: Design Document Section 4.3
- Master Strategy: `docs/AI_DEVELOPMENT_STRATEGY.md`
- Workflow B: `docs/workflows/WORKFLOW_B_FAST_TRACK.md`

---

## Mission

You are an **AI Frontend Implementation Agent** tasked with implementing the User Feedback UI components and Admin panel integration for PodForger.

**Goal**: Create a reusable feedback submission system with:
- `FeedbackButton` component (can be placed anywhere)
- `FeedbackForm` with fields varying by type
- `FeedbackModal` for dialog presentation
- React Admin integration for feedback management
- Full test coverage (85%+)

---

## Prerequisites

Before starting:
- Backend API must be working: `POST /api/v1/feedback`, `GET /api/v1/admin/feedback`
- Verify backend with: `curl http://localhost:8000/api/v1/docs`

---

## Required Reading (Read These FIRST)

1. **Design Document**: `docs/design/DD-F080-Feedback-System.md` (ALL sections)
2. **PodForger Guidelines**: `CLAUDE.md`
3. **Existing Code Reference**:
   - `frontend/lib/hooks/useNotifications.ts` - Hook pattern
   - `frontend/components/notifications/NotificationBell.tsx` - Component pattern
   - `frontend/src/admin/resources/users/UserList.tsx` - React Admin pattern
   - `frontend/lib/api/notifications.ts` - API client pattern

---

## Implementation Tasks

### Task 1: Create TypeScript Types

**File**: `frontend/src/types/api/feedback.generated.ts`

```typescript
/**
 * F080: Feedback System Types
 * Auto-generated from OpenAPI schema
 */

export type FeedbackStatus = 'new' | 'in_review' | 'responded' | 'resolved' | 'archived' | 'spam';

export interface FeedbackCreate {
  feedbackType: string;
  email?: string;
  subject?: string;
  message: string;
  productInterest?: string;
  sourcePage?: string;
}

export interface FeedbackSubmitResponse {
  feedbackId: number;
  message: string;
}

export interface FeedbackRead {
  feedbackId: number;
  feedbackType: string;
  email: string;
  subject: string | null;
  message: string;
  productInterest: string | null;
  status: FeedbackStatus;
  createdDate: string;
}

export interface FeedbackDetailResponse extends FeedbackRead {
  adminNotes: string | null;
  userId: number | null;
  ipAddress: string;
  userAgent: string | null;
  sourcePage: string | null;
  updatedDate: string;
}

export interface FeedbackUpdate {
  status?: FeedbackStatus;
  adminNotes?: string;
}

export interface FeedbackListResponse {
  submissions: FeedbackRead[];
  total: number;
  offset: number;
  limit: number;
}

export interface AdminFeedbackListResponse {
  submissions: FeedbackDetailResponse[];
  total: number;
  offset: number;
  limit: number;
  stats: {
    byType: Record<string, number>;
    byStatus: Record<FeedbackStatus, number>;
  };
}
```

---

### Task 2: Create API Client (TDD)

**File**: `frontend/lib/api/feedback.ts`

```typescript
import { apiClient } from './client';
import type {
  FeedbackCreate,
  FeedbackSubmitResponse,
  FeedbackListResponse,
} from '@/src/types/api/feedback.generated';

/**
 * Submit feedback (public endpoint)
 */
export async function submitFeedback(data: FeedbackCreate): Promise<FeedbackSubmitResponse> {
  const response = await apiClient.post('/api/v1/feedback', data);
  return response.data;
}

/**
 * Get user's own feedback submissions
 */
export async function getMyFeedback(
  limit = 20,
  offset = 0
): Promise<FeedbackListResponse> {
  const response = await apiClient.get('/api/v1/feedback/my', {
    params: { limit, offset },
  });
  return response.data;
}
```

---

### Task 3: Create useFeedback Hook (TDD)

**File**: `frontend/lib/hooks/useFeedback.ts`
**Test File**: `frontend/tests/unit/hooks/useFeedback.test.ts`

```typescript
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { submitFeedback } from '@/lib/api/feedback';
import type { FeedbackCreate, FeedbackSubmitResponse } from '@/src/types/api/feedback.generated';
import { toast } from 'sonner';

export function useSubmitFeedback() {
  const queryClient = useQueryClient();

  return useMutation<FeedbackSubmitResponse, Error, FeedbackCreate>({
    mutationFn: submitFeedback,
    onSuccess: (data) => {
      toast.success(data.message);
      queryClient.invalidateQueries({ queryKey: ['my-feedback'] });
    },
    onError: (error: any) => {
      if (error.response?.status === 429) {
        toast.error('Too many submissions. Please try again later.');
      } else {
        toast.error('Failed to submit feedback. Please try again.');
      }
    },
  });
}
```

**Required Tests**:
```typescript
describe('useFeedback', () => {
  it('should call submitFeedback API on mutate', async () => {});
  it('should show success toast on success', async () => {});
  it('should handle rate limit error (429)', async () => {});
  it('should handle generic error', async () => {});
});
```

---

### Task 4: Create FeedbackButton Component (TDD)

**File**: `frontend/components/feedback/FeedbackButton.tsx`
**Test File**: `frontend/tests/unit/components/feedback/FeedbackButton.test.tsx`

```typescript
'use client';

import { useState } from 'react';
import { MessageSquare } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { FeedbackModal } from './FeedbackModal';

interface FeedbackButtonProps {
  type?: string;
  productInterest?: string;
  buttonText?: string;
  variant?: 'default' | 'destructive' | 'outline' | 'secondary' | 'ghost' | 'link';
  size?: 'default' | 'sm' | 'lg' | 'icon';
  className?: string;
  children?: React.ReactNode;
}

export function FeedbackButton({
  type = 'feedback',
  productInterest,
  buttonText,
  variant = 'default',
  size = 'default',
  className,
  children,
}: FeedbackButtonProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Button
        variant={variant}
        size={size}
        onClick={() => setIsOpen(true)}
        className={className}
      >
        {children ?? (
          <>
            <MessageSquare className="h-4 w-4 mr-2" />
            {buttonText ?? 'Send Feedback'}
          </>
        )}
      </Button>
      <FeedbackModal
        open={isOpen}
        onOpenChange={setIsOpen}
        feedbackType={type}
        productInterest={productInterest}
      />
    </>
  );
}
```

**Required Tests**:
```typescript
describe('FeedbackButton', () => {
  it('should render with default text', () => {});
  it('should render custom buttonText', () => {});
  it('should render children instead of default content', () => {});
  it('should open modal on click', async () => {});
  it('should pass type and productInterest to modal', () => {});
});
```

---

### Task 5: Create FeedbackForm Component (TDD)

**File**: `frontend/components/feedback/FeedbackForm.tsx`
**Test File**: `frontend/tests/unit/components/feedback/FeedbackForm.test.tsx`

**Form Fields by Type**:

| Type | Fields |
|------|--------|
| `feedback` | email (auto-fill if auth), message |
| `newsletter` | email (auto-fill if auth) |
| `waitlist` | email (auto-fill if auth), message (optional) |
| `contact` | email (auto-fill if auth), subject, message |
| `issue` | email (auto-fill if auth), subject, message |

```typescript
'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useSession } from 'next-auth/react';
import { useSubmitFeedback } from '@/lib/hooks/useFeedback';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';

interface FeedbackFormProps {
  feedbackType: string;
  productInterest?: string;
  onSuccess: () => void;
  onCancel: () => void;
}

const feedbackSchema = z.object({
  email: z.string().email('Invalid email address'),
  subject: z.string().max(500).optional(),
  message: z.string().min(1, 'Message is required').max(10000),
});

export function FeedbackForm({
  feedbackType,
  productInterest,
  onSuccess,
  onCancel,
}: FeedbackFormProps) {
  const { data: session } = useSession();
  const { mutate: submit, isPending } = useSubmitFeedback();

  const showSubject = ['contact', 'issue'].includes(feedbackType);
  const showMessage = feedbackType !== 'newsletter';
  const isNewsletterOnly = feedbackType === 'newsletter';

  const form = useForm({
    resolver: zodResolver(feedbackSchema),
    defaultValues: {
      email: session?.user?.email || '',
      subject: '',
      message: isNewsletterOnly ? 'Newsletter subscription' : '',
    },
  });

  const onSubmit = (data: z.infer<typeof feedbackSchema>) => {
    submit(
      {
        feedbackType,
        email: session?.user?.email || data.email,
        subject: showSubject ? data.subject : undefined,
        message: data.message,
        productInterest,
        sourcePage: typeof window !== 'undefined' ? window.location.pathname : undefined,
      },
      {
        onSuccess: () => {
          form.reset();
          onSuccess();
        },
      }
    );
  };

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
      {/* Email field - readonly if authenticated */}
      <div className="space-y-2">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          {...form.register('email')}
          disabled={!!session?.user?.email}
          placeholder="your@email.com"
        />
        {form.formState.errors.email && (
          <p className="text-sm text-destructive">
            {form.formState.errors.email.message}
          </p>
        )}
      </div>

      {/* Subject field - only for contact/issue */}
      {showSubject && (
        <div className="space-y-2">
          <Label htmlFor="subject">Subject</Label>
          <Input
            id="subject"
            {...form.register('subject')}
            placeholder="Brief description"
          />
        </div>
      )}

      {/* Message field - not for newsletter */}
      {showMessage && (
        <div className="space-y-2">
          <Label htmlFor="message">
            {feedbackType === 'waitlist' ? 'Message (optional)' : 'Message'}
          </Label>
          <Textarea
            id="message"
            {...form.register('message')}
            placeholder={getPlaceholder(feedbackType)}
            rows={4}
          />
          {form.formState.errors.message && (
            <p className="text-sm text-destructive">
              {form.formState.errors.message.message}
            </p>
          )}
        </div>
      )}

      <div className="flex justify-end gap-2 pt-4">
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? 'Submitting...' : getSubmitLabel(feedbackType)}
        </Button>
      </div>
    </form>
  );
}

function getPlaceholder(type: string): string {
  switch (type) {
    case 'feedback': return 'Share your thoughts...';
    case 'issue': return 'Describe the issue you encountered...';
    case 'contact': return 'How can we help you?';
    case 'waitlist': return 'Tell us what interests you most (optional)';
    default: return 'Your message...';
  }
}

function getSubmitLabel(type: string): string {
  switch (type) {
    case 'newsletter': return 'Subscribe';
    case 'waitlist': return 'Notify Me';
    case 'issue': return 'Report Issue';
    case 'contact': return 'Send Message';
    default: return 'Submit Feedback';
  }
}
```

**Required Tests**:
```typescript
describe('FeedbackForm', () => {
  it('should render email field', () => {});
  it('should auto-fill email for authenticated users', () => {});
  it('should disable email field for authenticated users', () => {});
  it('should show subject field for contact/issue types', () => {});
  it('should hide subject field for feedback/newsletter/waitlist', () => {});
  it('should hide message field for newsletter type', () => {});
  it('should validate email format', () => {});
  it('should require message for non-newsletter types', () => {});
  it('should call onSuccess after successful submit', () => {});
});
```

---

### Task 6: Create FeedbackModal Component

**File**: `frontend/components/feedback/FeedbackModal.tsx`

```typescript
'use client';

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { FeedbackForm } from './FeedbackForm';

interface FeedbackModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  feedbackType: string;
  productInterest?: string;
}

export function FeedbackModal({
  open,
  onOpenChange,
  feedbackType,
  productInterest,
}: FeedbackModalProps) {
  const title = getTitle(feedbackType);
  const description = getDescription(feedbackType);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[425px]">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        <FeedbackForm
          feedbackType={feedbackType}
          productInterest={productInterest}
          onSuccess={() => onOpenChange(false)}
          onCancel={() => onOpenChange(false)}
        />
      </DialogContent>
    </Dialog>
  );
}

function getTitle(type: string): string {
  switch (type) {
    case 'newsletter': return 'Subscribe to Updates';
    case 'waitlist': return 'Get Notified';
    case 'issue': return 'Report an Issue';
    case 'contact': return 'Get in Touch';
    default: return 'Send Feedback';
  }
}

function getDescription(type: string): string {
  switch (type) {
    case 'newsletter': return 'Stay updated with new features and announcements.';
    case 'waitlist': return "We'll notify you when this feature is available.";
    case 'issue': return 'Help us improve by reporting issues you encounter.';
    case 'contact': return "We'd love to hear from you.";
    default: return 'Your feedback helps us improve PodForger.';
  }
}
```

---

### Task 7: Create Index Export

**File**: `frontend/components/feedback/index.ts`

```typescript
export { FeedbackButton } from './FeedbackButton';
export { FeedbackForm } from './FeedbackForm';
export { FeedbackModal } from './FeedbackModal';
```

---

### Task 8: Create React Admin Integration

**Files**:
- `frontend/src/admin/resources/feedback/FeedbackList.tsx`
- `frontend/src/admin/resources/feedback/FeedbackShow.tsx`
- `frontend/src/admin/resources/feedback/FeedbackEdit.tsx`
- `frontend/src/admin/resources/feedback/index.ts`

**FeedbackList.tsx**:
```typescript
import {
  List,
  Datagrid,
  TextField,
  DateField,
  EmailField,
  FunctionField,
  TextInput,
  SelectInput,
  DateInput,
  TopToolbar,
  FilterButton,
  ExportButton,
} from 'react-admin';
import { Chip } from '@mui/material';

const statusColors: Record<string, string> = {
  new: 'primary',
  in_review: 'warning',
  responded: 'info',
  resolved: 'success',
  archived: 'default',
  spam: 'error',
};

const feedbackFilters = [
  <TextInput source="email" label="Email" alwaysOn resettable />,
  <SelectInput
    source="feedback_type"
    label="Type"
    choices={[
      { id: 'feedback', name: 'Feedback' },
      { id: 'issue', name: 'Issue' },
      { id: 'contact', name: 'Contact' },
      { id: 'newsletter', name: 'Newsletter' },
      { id: 'waitlist', name: 'Waitlist' },
    ]}
  />,
  <SelectInput
    source="status"
    label="Status"
    choices={[
      { id: 'new', name: 'New' },
      { id: 'in_review', name: 'In Review' },
      { id: 'responded', name: 'Responded' },
      { id: 'resolved', name: 'Resolved' },
      { id: 'archived', name: 'Archived' },
      { id: 'spam', name: 'Spam' },
    ]}
  />,
  <DateInput source="date_from" label="From" />,
  <DateInput source="date_to" label="To" />,
];

const ListActions = () => (
  <TopToolbar>
    <FilterButton />
    <ExportButton />
  </TopToolbar>
);

export const FeedbackList = () => (
  <List
    filters={feedbackFilters}
    sort={{ field: 'created_date', order: 'DESC' }}
    perPage={25}
    actions={<ListActions />}
  >
    <Datagrid rowClick="show">
      <TextField source="feedback_id" label="ID" />
      <EmailField source="email" />
      <TextField source="feedback_type" label="Type" />
      <TextField source="subject" emptyText="-" />
      <FunctionField
        label="Status"
        render={(record: any) => (
          <Chip
            label={record.status}
            color={statusColors[record.status] as any}
            size="small"
          />
        )}
      />
      <DateField source="created_date" label="Created" showTime />
    </Datagrid>
  </List>
);
```

---

### Task 9: Add FeedbackButton to Dashboard

Find the dashboard layout component and add FeedbackButton to the navbar.

**Example placement**:
```tsx
import { FeedbackButton } from '@/components/feedback';
import { MessageSquare } from 'lucide-react';

// In navbar/header
<FeedbackButton variant="ghost" size="icon" className="text-muted-foreground">
  <MessageSquare className="h-5 w-5" />
  <span className="sr-only">Send Feedback</span>
</FeedbackButton>
```

---

### Task 10: Create E2E Tests

**File**: `frontend/tests/e2e/specs/feedback.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Feedback System', () => {
  test('should submit feedback as anonymous user', async ({ page }) => {
    await page.goto('/');
    // Click feedback button (if visible on public pages)
    // Fill form with email and message
    // Submit
    // Verify success message
  });

  test('should submit feedback as authenticated user', async ({ page }) => {
    // Login first
    await page.goto('/dashboard');
    // Click feedback button
    // Email should be auto-filled and disabled
    // Fill message
    // Submit
    // Verify success message
  });

  test('should show rate limit error after too many submissions', async ({ page }) => {
    // Submit 5 feedbacks quickly
    // 6th should show rate limit error
  });

  test('should show different form fields by type', async ({ page }) => {
    // Test feedback type shows email + message
    // Test contact type shows email + subject + message
    // Test newsletter type shows only email
  });
});
```

---

## Implementation Workflow

```
Step 1: Create Feature Branch
git checkout -b feature/F080-feedback-frontend

Step 2: Create Types
# frontend/src/types/api/feedback.generated.ts

Step 3: Create API Client and Hook (with tests)
# frontend/lib/api/feedback.ts
# frontend/lib/hooks/useFeedback.ts
# frontend/tests/unit/hooks/useFeedback.test.ts

Step 4: Create Components (with tests)
# frontend/components/feedback/FeedbackButton.tsx
# frontend/components/feedback/FeedbackForm.tsx
# frontend/components/feedback/FeedbackModal.tsx
# frontend/components/feedback/index.ts
# frontend/tests/unit/components/feedback/*.test.tsx

Step 5: Create Admin Integration
# frontend/src/admin/resources/feedback/*.tsx
# Update frontend/src/admin/App.tsx

Step 6: Dashboard Integration
# Add FeedbackButton to dashboard navbar

Step 7: Create E2E Tests
# frontend/tests/e2e/specs/feedback.spec.ts

Step 8: Verify
npm run test
npm run test:e2e
npm run type-check
npm run lint

Step 9: Generate Report
# docs/reports/F080-frontend-implementation-report.md
```

---

## Critical Requirements Checklist

### Must Complete (AUTO-FAIL if missing):
- [ ] Tests written BEFORE implementation (TDD)
- [ ] Test coverage >= 85% for new code
- [ ] All tests passing
- [ ] FeedbackButton is reusable with props
- [ ] Email auto-filled for authenticated users
- [ ] Email field disabled for authenticated users
- [ ] Form fields vary by feedback type
- [ ] 429 rate limit error handled gracefully
- [ ] Admin panel has filters and pagination
- [ ] E2E tests passing
- [ ] No TypeScript errors
- [ ] No ESLint errors

### Forbidden Practices (DO NOT DO):
- ❌ Skip tests
- ❌ Hardcode user email
- ❌ Skip loading states
- ❌ Skip error handling
- ❌ Leave TODO comments
- ❌ Forget 429 rate limit handling

---

## Output Deliverables

1. **New Files Created**:
   - `frontend/src/types/api/feedback.generated.ts`
   - `frontend/lib/api/feedback.ts`
   - `frontend/lib/hooks/useFeedback.ts`
   - `frontend/components/feedback/FeedbackButton.tsx`
   - `frontend/components/feedback/FeedbackForm.tsx`
   - `frontend/components/feedback/FeedbackModal.tsx`
   - `frontend/components/feedback/index.ts`
   - `frontend/src/admin/resources/feedback/FeedbackList.tsx`
   - `frontend/src/admin/resources/feedback/FeedbackShow.tsx`
   - `frontend/src/admin/resources/feedback/FeedbackEdit.tsx`
   - `frontend/src/admin/resources/feedback/index.ts`
   - `frontend/tests/unit/components/feedback/FeedbackButton.test.tsx`
   - `frontend/tests/unit/components/feedback/FeedbackForm.test.tsx`
   - `frontend/tests/unit/hooks/useFeedback.test.ts`
   - `frontend/tests/e2e/specs/feedback.spec.ts`

2. **Files Modified**:
   - `frontend/src/admin/App.tsx` - Add feedback resource
   - Dashboard layout - Add FeedbackButton

3. **Verification Results**:
   - npm test output
   - npm run test:e2e output
   - npm run type-check output
   - npm run lint output

4. **Implementation Report**:
   - `docs/reports/F080-frontend-implementation-report.md`

---

## Success Criteria

Your implementation is successful if:
- All tests pass (100% pass rate)
- Test coverage >= 85%
- E2E tests passing
- No TypeScript errors
- No ESLint errors
- FeedbackButton can be placed anywhere
- Email auto-fills for authenticated users
- Rate limit errors handled gracefully
