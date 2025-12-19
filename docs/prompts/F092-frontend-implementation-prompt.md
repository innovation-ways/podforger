# Implementation Prompt: F092 - User Profile Deletion (Frontend)

**Feature ID**: F092
**Design Document**: `docs/design/DD-F092-User-Profile-Deletion.md`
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

You are an **AI Frontend Developer Agent** implementing the frontend portion of F092 - User Profile Deletion.

**Scope**: Settings page component + API integration + E2E tests

**Read These Documents Completely**:
1. Design Document: `docs/design/DD-F092-User-Profile-Deletion.md`
2. PodForger Guidelines: `CLAUDE.md`
3. Frontend Architecture: `docs/frontend-architecture.md`
4. Settings Page: `frontend/app/(dashboard)/dashboard/settings/page.tsx`
5. Existing Settings Components: `frontend/components/settings/`

---

## Implementation Tasks

### Task 1: Create TypeScript Types

**File**: `frontend/src/types/api/user-deletion.generated.ts` (NEW)

```typescript
/**
 * F092: User Profile Deletion Types
 * Auto-generated from OpenAPI schema
 */

export interface DeleteAccountRequest {
  /** Current password for verification */
  password: string;
  /** Must be exactly 'DELETE MY ACCOUNT' */
  confirmation: string;
}

export interface DeleteAccountResponse {
  success: boolean;
  message: string;
  deleted_at: string;
}

export interface DeletionStatusResponse {
  user_id: number;
  email_original: string;
  email_current: string;
  status: 'active' | 'deleted' | 'suspended' | 'under_review' | 'reported';
  deleted_at: string | null;
  is_recoverable: boolean;
  affected_podcasts: number;
  affected_episodes: number;
  retention_expires_at: string | null;
}
```

---

### Task 2: Create API Client Function

**File**: `frontend/lib/api/user-deletion.ts` (NEW)

```typescript
/**
 * F092: User Profile Deletion API Client
 */
import { apiClient } from './client';
import type {
  DeleteAccountRequest,
  DeleteAccountResponse,
} from '@/src/types/api/user-deletion.generated';

/**
 * Delete the current user's account (soft delete).
 *
 * F092: Requires password verification and exact confirmation text.
 * User will be signed out after successful deletion.
 *
 * @param request - Password and confirmation text
 * @returns Success response with deletion timestamp
 * @throws Error with message for display to user
 */
export async function deleteAccount(
  request: DeleteAccountRequest
): Promise<DeleteAccountResponse> {
  const response = await apiClient.delete<DeleteAccountResponse>(
    '/users/me/account',
    { data: request }
  );
  return response.data;
}
```

---

### Task 3: Create React Query Hook

**File**: `frontend/lib/hooks/useDeleteAccount.ts` (NEW)

```typescript
/**
 * F092: Delete Account Hook
 */
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { deleteAccount } from '@/lib/api/user-deletion';
import type {
  DeleteAccountRequest,
  DeleteAccountResponse,
} from '@/src/types/api/user-deletion.generated';

/**
 * Hook for deleting user account.
 *
 * F092: Invalidates all user-related queries on success.
 */
export function useDeleteAccount() {
  const queryClient = useQueryClient();

  return useMutation<DeleteAccountResponse, Error, DeleteAccountRequest>({
    mutationFn: deleteAccount,
    onSuccess: () => {
      // Invalidate all user-related queries
      queryClient.invalidateQueries({ queryKey: ['user'] });
      queryClient.invalidateQueries({ queryKey: ['profile'] });
      queryClient.invalidateQueries({ queryKey: ['preferences'] });
      queryClient.invalidateQueries({ queryKey: ['subscription'] });
    },
  });
}
```

---

### Task 4: Create DeleteAccountSection Component

**File**: `frontend/components/settings/DeleteAccountSection.tsx` (NEW)

```typescript
/**
 * F092: Delete Account Section Component
 *
 * Renders the "Danger Zone" section in settings with account deletion functionality.
 * Includes confirmation dialog with password verification and explicit consent.
 */
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { signOut } from 'next-auth/react';
import { AlertTriangle, Trash2, Loader2, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { useDeleteAccount } from '@/lib/hooks/useDeleteAccount';
import { toast } from 'sonner';

interface DeleteAccountSectionProps {
  /** Whether the user has an active subscription that must be cancelled first */
  hasActiveSubscription?: boolean;
}

/**
 * Danger zone section for account deletion.
 *
 * Features:
 * - Red-themed warning styling
 * - Multi-step confirmation (password + typed confirmation)
 * - Blocks deletion if user has active subscription
 * - Handles sign-out and redirect after deletion
 */
export function DeleteAccountSection({
  hasActiveSubscription = false,
}: DeleteAccountSectionProps) {
  const router = useRouter();
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const deleteAccount = useDeleteAccount();

  const isConfirmationValid = confirmation === 'DELETE MY ACCOUNT';
  const canSubmit =
    password.length > 0 && isConfirmationValid && !hasActiveSubscription;

  const handleDelete = async () => {
    if (!canSubmit) return;

    try {
      await deleteAccount.mutateAsync({ password, confirmation });
      toast.success('Your account has been deleted.');

      // Sign out and redirect to login with deleted flag
      await signOut({ redirect: false });
      router.push('/auth/signin?deleted=true');
    } catch (error) {
      if (error instanceof Error) {
        // Handle specific error messages from API
        if (error.message.includes('password')) {
          toast.error('Invalid password. Please try again.');
        } else if (error.message.includes('subscription')) {
          toast.error('Please cancel your subscription before deleting your account.');
        } else {
          toast.error(error.message);
        }
      } else {
        toast.error('Failed to delete account. Please try again.');
      }
    }
  };

  const handleClose = () => {
    setIsDialogOpen(false);
    setPassword('');
    setConfirmation('');
  };

  return (
    <div
      className="rounded-xl border border-red-500/30 bg-red-500/5 p-6"
      data-testid="delete-account-section"
    >
      {/* Section Header */}
      <div className="flex items-start gap-3 mb-5">
        <div className="p-2 rounded-lg bg-red-500/10 text-red-500">
          <AlertTriangle className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-base font-semibold tracking-tight text-red-400">
            Danger Zone
          </h2>
          <p className="text-sm text-muted-foreground mt-0.5">
            Permanently delete your account and all associated data
          </p>
        </div>
      </div>

      {/* Delete Button */}
      <Button
        type="button"
        variant="destructive"
        onClick={() => setIsDialogOpen(true)}
        data-testid="delete-account-button"
        className="bg-red-600 hover:bg-red-700"
      >
        <Trash2 className="w-4 h-4 mr-2" />
        Delete Account
      </Button>

      {/* Confirmation Dialog */}
      <AlertDialog open={isDialogOpen} onOpenChange={handleClose}>
        <AlertDialogContent className="bg-card border-red-500/20 max-w-md">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-red-400 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5" />
              Delete Your Account
            </AlertDialogTitle>
            <AlertDialogDescription asChild>
              <div className="space-y-3">
                <p className="font-semibold text-foreground">
                  This action cannot be undone.
                </p>

                {/* Warning List */}
                <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-3 space-y-2 text-sm">
                  <p>• You will no longer be able to log in</p>
                  <p>• All your podcasts and episodes will no longer be accessible</p>
                  <p>• Public podcasts you created will be removed from the library</p>
                  <p>
                    • <strong>Make a local backup of any audio files</strong> before
                    proceeding
                  </p>
                </div>

                {/* Active Subscription Warning */}
                {hasActiveSubscription && (
                  <div className="bg-amber-500/10 border border-amber-500/20 rounded-lg p-3 text-sm text-amber-400">
                    <strong className="flex items-center gap-1">
                      <AlertTriangle className="w-4 h-4" />
                      Active Subscription Detected
                    </strong>
                    <p className="mt-1">
                      Please cancel your subscription first before deleting your
                      account.
                    </p>
                    <Button
                      variant="link"
                      className="text-amber-400 p-0 h-auto mt-2"
                      onClick={() => {
                        handleClose();
                        router.push('/dashboard/settings?tab=billing');
                      }}
                    >
                      Go to Billing Settings
                      <ExternalLink className="w-3 h-3 ml-1" />
                    </Button>
                  </div>
                )}
              </div>
            </AlertDialogDescription>
          </AlertDialogHeader>

          {/* Input Fields */}
          <div className="space-y-4 py-4">
            <div>
              <Label htmlFor="delete-password" className="text-sm">
                Enter your password to confirm
              </Label>
              <Input
                id="delete-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Your current password"
                className="mt-1.5"
                data-testid="delete-password-input"
                disabled={hasActiveSubscription}
                autoComplete="current-password"
              />
            </div>

            <div>
              <Label htmlFor="delete-confirmation" className="text-sm">
                Type{' '}
                <span className="font-mono text-red-400 select-all">
                  DELETE MY ACCOUNT
                </span>{' '}
                to confirm
              </Label>
              <Input
                id="delete-confirmation"
                type="text"
                value={confirmation}
                onChange={(e) => setConfirmation(e.target.value)}
                placeholder="DELETE MY ACCOUNT"
                className="mt-1.5"
                data-testid="delete-confirmation-input"
                disabled={hasActiveSubscription}
                autoComplete="off"
              />
            </div>
          </div>

          {/* Actions */}
          <AlertDialogFooter>
            <Button
              variant="ghost"
              onClick={handleClose}
              className="border-white/[0.1]"
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={!canSubmit || deleteAccount.isPending}
              data-testid="confirm-delete-button"
              className="bg-red-600 hover:bg-red-700"
            >
              {deleteAccount.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="w-4 h-4 mr-2" />
                  Confirm Deletion
                </>
              )}
            </Button>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

export default DeleteAccountSection;
```

---

### Task 5: Export from Settings Index

**File**: `frontend/components/settings/index.ts`

Add export for the new component:

```typescript
// Add this export
export { DeleteAccountSection } from './DeleteAccountSection';
```

---

### Task 6: Update Settings Page

**File**: `frontend/app/(dashboard)/dashboard/settings/page.tsx`

Add the DeleteAccountSection after the Security section:

```typescript
// Add import at top
import { DeleteAccountSection } from '@/components/settings/DeleteAccountSection';
import { useSubscription } from '@/lib/hooks/useSubscription';

// Inside the component, add subscription check:
const { data: subscription } = useSubscription();
const hasActiveSubscription = subscription?.status === 'active';

// Add DeleteAccountSection at the bottom of the form, before the sticky footer:
{/* Security Section */}
<SettingsCard className="p-6">
  {/* ... existing security content ... */}
</SettingsCard>

{/* F092: Delete Account Section */}
<DeleteAccountSection hasActiveSubscription={hasActiveSubscription} />

{/* Sticky Footer with Actions */}
{/* ... existing footer ... */}
```

---

### Task 7: Handle Deleted User Redirect on Sign-in Page

**File**: `frontend/app/(auth)/auth/signin/page.tsx`

Add handling for the `deleted=true` query parameter:

```typescript
'use client';

import { useSearchParams } from 'next/navigation';
import { useEffect } from 'react';
import { toast } from 'sonner';

export default function SignInPage() {
  const searchParams = useSearchParams();

  useEffect(() => {
    // F092: Show message if user was redirected after account deletion
    if (searchParams.get('deleted') === 'true') {
      toast.info('Your account has been deleted successfully.', {
        duration: 5000,
      });
      // Clean up the URL
      window.history.replaceState({}, '', '/auth/signin');
    }
  }, [searchParams]);

  // ... rest of component
}
```

---

## Test Requirements

### Unit Tests

**File**: `frontend/tests/unit/components/settings/DeleteAccountSection.test.tsx` (NEW)

```typescript
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DeleteAccountSection } from '@/components/settings/DeleteAccountSection';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { vi } from 'vitest';

// Mock next-auth
vi.mock('next-auth/react', () => ({
  signOut: vi.fn(),
}));

// Mock next/navigation
vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
  }),
}));

// Mock the hook
vi.mock('@/lib/hooks/useDeleteAccount', () => ({
  useDeleteAccount: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}));

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

const renderComponent = (props = {}) => {
  return render(
    <QueryClientProvider client={queryClient}>
      <DeleteAccountSection {...props} />
    </QueryClientProvider>
  );
};

describe('DeleteAccountSection', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders delete account button', () => {
    renderComponent();
    expect(
      screen.getByRole('button', { name: /delete account/i })
    ).toBeInTheDocument();
  });

  it('renders danger zone styling', () => {
    renderComponent();
    const section = screen.getByTestId('delete-account-section');
    expect(section).toHaveClass('border-red-500/30');
  });

  it('opens confirmation dialog when delete button clicked', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    await waitFor(() => {
      expect(
        screen.getByText(/this action cannot be undone/i)
      ).toBeInTheDocument();
    });
  });

  it('requires password input in confirmation dialog', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    const confirmButton = screen.getByTestId('confirm-delete-button');
    expect(confirmButton).toBeDisabled();
  });

  it('requires typing DELETE MY ACCOUNT to enable confirm', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    // Type password
    const passwordInput = screen.getByTestId('delete-password-input');
    await userEvent.type(passwordInput, 'password123');

    // Confirm button still disabled without confirmation text
    expect(screen.getByTestId('confirm-delete-button')).toBeDisabled();

    // Type confirmation
    const confirmInput = screen.getByTestId('delete-confirmation-input');
    await userEvent.type(confirmInput, 'DELETE MY ACCOUNT');

    // Now enabled
    expect(screen.getByTestId('confirm-delete-button')).toBeEnabled();
  });

  it('shows all warning messages in dialog', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    expect(
      screen.getByText(/you will no longer be able to log in/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/make a local backup/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/podcasts.*will no longer be accessible/i)
    ).toBeInTheDocument();
  });

  it('shows subscription warning when user has active subscription', async () => {
    renderComponent({ hasActiveSubscription: true });
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    expect(
      screen.getByText(/active subscription detected/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/cancel your subscription first/i)
    ).toBeInTheDocument();
  });

  it('disables inputs when user has active subscription', async () => {
    renderComponent({ hasActiveSubscription: true });
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    expect(screen.getByTestId('delete-password-input')).toBeDisabled();
    expect(screen.getByTestId('delete-confirmation-input')).toBeDisabled();
    expect(screen.getByTestId('confirm-delete-button')).toBeDisabled();
  });

  it('closes dialog when cancel is clicked', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    expect(
      screen.getByText(/this action cannot be undone/i)
    ).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /cancel/i }));

    await waitFor(() => {
      expect(
        screen.queryByText(/this action cannot be undone/i)
      ).not.toBeInTheDocument();
    });
  });

  it('clears inputs when dialog is closed', async () => {
    renderComponent();
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    // Type in inputs
    await userEvent.type(
      screen.getByTestId('delete-password-input'),
      'password'
    );
    await userEvent.type(
      screen.getByTestId('delete-confirmation-input'),
      'test'
    );

    // Close dialog
    await userEvent.click(screen.getByRole('button', { name: /cancel/i }));

    // Reopen
    await userEvent.click(
      screen.getByRole('button', { name: /delete account/i })
    );

    // Inputs should be empty
    expect(screen.getByTestId('delete-password-input')).toHaveValue('');
    expect(screen.getByTestId('delete-confirmation-input')).toHaveValue('');
  });
});
```

---

### E2E Tests

**File**: `frontend/tests/e2e/specs/user-deletion.spec.ts` (NEW)

```typescript
import { test, expect } from '@playwright/test';
import { loginAsTestUser, createTestUser } from '../fixtures';

test.describe('User Account Deletion (F092)', () => {
  test('user can access delete account option in settings', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    // Scroll to find delete section
    const deleteSection = page.locator('[data-testid="delete-account-section"]');
    await expect(deleteSection).toBeVisible();
    await expect(
      deleteSection.getByRole('button', { name: /delete account/i })
    ).toBeVisible();
  });

  test('delete confirmation dialog shows all warnings', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');

    // Verify all warning messages
    await expect(page.getByText(/this action cannot be undone/i)).toBeVisible();
    await expect(
      page.getByText(/you will no longer be able to log in/i)
    ).toBeVisible();
    await expect(page.getByText(/make a local backup/i)).toBeVisible();
    await expect(
      page.getByText(/podcasts.*will no longer be accessible/i)
    ).toBeVisible();
  });

  test('cannot delete account with wrong password', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'wrong_password');
    await page.fill(
      '[data-testid="delete-confirmation-input"]',
      'DELETE MY ACCOUNT'
    );
    await page.click('[data-testid="confirm-delete-button"]');

    // Should show error toast
    await expect(page.getByText(/invalid password/i)).toBeVisible();
  });

  test('cannot delete account without typing confirmation', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'correct_password');

    // Confirm button should be disabled
    const confirmButton = page.locator('[data-testid="confirm-delete-button"]');
    await expect(confirmButton).toBeDisabled();
  });

  test('confirm button enables only with exact confirmation text', async ({
    page,
  }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'password');

    // Wrong confirmation (lowercase)
    await page.fill(
      '[data-testid="delete-confirmation-input"]',
      'delete my account'
    );
    await expect(
      page.locator('[data-testid="confirm-delete-button"]')
    ).toBeDisabled();

    // Correct confirmation
    await page.fill(
      '[data-testid="delete-confirmation-input"]',
      'DELETE MY ACCOUNT'
    );
    await expect(
      page.locator('[data-testid="confirm-delete-button"]')
    ).toBeEnabled();
  });

  test('successful account deletion redirects to login', async ({ page }) => {
    // Create a fresh test user for this test
    const testUser = await createTestUser(page);

    await page.goto('/dashboard/settings');
    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', testUser.password);
    await page.fill(
      '[data-testid="delete-confirmation-input"]',
      'DELETE MY ACCOUNT'
    );
    await page.click('[data-testid="confirm-delete-button"]');

    // Should redirect to login page
    await expect(page).toHaveURL(/\/auth\/signin/);
    await expect(page.getByText(/account.*deleted/i)).toBeVisible();
  });

  test('deleted user cannot log in again', async ({ page }) => {
    // Create and delete a test user
    const testUser = await createTestUser(page);
    await page.goto('/dashboard/settings');
    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', testUser.password);
    await page.fill(
      '[data-testid="delete-confirmation-input"]',
      'DELETE MY ACCOUNT'
    );
    await page.click('[data-testid="confirm-delete-button"]');
    await expect(page).toHaveURL(/\/auth\/signin/);

    // Try to login again
    await page.fill('[name="email"]', testUser.email);
    await page.fill('[name="password"]', testUser.password);
    await page.click('button[type="submit"]');

    // Should fail with error
    await expect(
      page.getByText(/invalid credentials|user not found/i)
    ).toBeVisible();
  });

  test('cancel button closes dialog without deleting', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    await page.click('[data-testid="delete-account-button"]');
    await expect(
      page.getByText(/this action cannot be undone/i)
    ).toBeVisible();

    await page.click('button:has-text("Cancel")');

    // Dialog should close
    await expect(
      page.getByText(/this action cannot be undone/i)
    ).not.toBeVisible();

    // User should still be logged in
    await expect(page).toHaveURL(/\/dashboard\/settings/);
  });

  test('dialog inputs are cleared after closing', async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard/settings');

    // Open dialog and type something
    await page.click('[data-testid="delete-account-button"]');
    await page.fill('[data-testid="delete-password-input"]', 'somepassword');
    await page.fill('[data-testid="delete-confirmation-input"]', 'PARTIAL');

    // Close dialog
    await page.click('button:has-text("Cancel")');

    // Reopen dialog
    await page.click('[data-testid="delete-account-button"]');

    // Inputs should be empty
    await expect(page.locator('[data-testid="delete-password-input"]')).toHaveValue(
      ''
    );
    await expect(
      page.locator('[data-testid="delete-confirmation-input"]')
    ).toHaveValue('');
  });
});
```

---

## Critical Requirements

- [ ] TypeScript types created matching backend schemas
- [ ] API client function created with proper error handling
- [ ] React Query hook created with query invalidation
- [ ] DeleteAccountSection component implemented with:
  - [ ] Red-themed danger zone styling
  - [ ] Confirmation dialog with warnings
  - [ ] Password input field
  - [ ] Confirmation text input ("DELETE MY ACCOUNT")
  - [ ] Active subscription blocking
  - [ ] Loading state during deletion
  - [ ] Error handling with toast messages
- [ ] Component exported from settings index
- [ ] Settings page updated with DeleteAccountSection
- [ ] Sign-in page handles deleted=true redirect
- [ ] All unit tests pass
- [ ] All E2E tests pass
- [ ] Accessibility requirements met (WCAG 2.1 AA)
- [ ] Responsive on mobile devices

---

## Verification Commands

```bash
# Run unit tests
cd frontend && npm run test -- --grep "DeleteAccountSection"

# Run E2E tests
cd frontend && npx playwright test user-deletion.spec.ts

# Type check
cd frontend && npm run type-check

# Lint
cd frontend && npm run lint
```

---

## Deliverables

1. `frontend/src/types/api/user-deletion.generated.ts`
2. `frontend/lib/api/user-deletion.ts`
3. `frontend/lib/hooks/useDeleteAccount.ts`
4. `frontend/components/settings/DeleteAccountSection.tsx`
5. Updated `frontend/components/settings/index.ts`
6. Updated `frontend/app/(dashboard)/dashboard/settings/page.tsx`
7. Updated `frontend/app/(auth)/auth/signin/page.tsx`
8. `frontend/tests/unit/components/settings/DeleteAccountSection.test.tsx`
9. `frontend/tests/e2e/specs/user-deletion.spec.ts`
10. Implementation report: `docs/reports/F092-frontend-implementation-report.md`

---

**Prompt End**
