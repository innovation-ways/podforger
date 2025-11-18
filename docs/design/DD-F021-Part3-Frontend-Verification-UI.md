# DD-F021-Part3: Email Verification Enforcement - Frontend UI

**Status**: Phase 0 - Design & Specification
**Created**: 2025-11-18
**Author**: AI Development (Workflow A)
**Priority**: CRITICAL (Launch Critical Path F021)
**Complexity**: MEDIUM (Risk Score: 22/50)
**Part**: 3 of 3 (Frontend Layer)
**Dependencies**: Part 1 (Database) and Part 2 (Backend) must be completed first

---

## Executive Summary

This document specifies the frontend UI components and user experience for **F021: Email Verification Enforcement**. This part implements the user-facing verification flows, error handling, and admin UI.

### Scope of Part 3

**Frontend Implementation:**
- ✅ Verification banner component (persistent notification for unverified users)
- ✅ Verification pending page (redirect target when blocked)
- ✅ Resend verification email functionality with cooldown timer
- ✅ Email change UI in settings page
- ✅ Email change confirmation modal
- ✅ Error handling and toast notifications
- ✅ Admin manual verification UI
- ✅ Verification event history viewer (admin)

**Out of Scope (Other Parts):**
- Database schema (Part 1)
- Backend services (Part 2)

### Key Decisions

1. **Component Library**: Use existing shadcn/ui components (Alert, Badge, Button, Dialog, Toast)
2. **State Management**: TanStack Query for API state
3. **Error Handling**: Toast notifications (Sonner library)
4. **Accessibility**: WCAG 2.1 AA compliant, keyboard navigation, screen reader support
5. **Mobile First**: Responsive design, touch-friendly buttons

### Success Metrics

- Verification banner visible to 100% of unverified users
- Resend button cooldown prevents spam
- Email change flow completion rate > 80%
- Zero accessibility violations (automated testing)
- Mobile-responsive across all screen sizes

---

## Table of Contents

1. [Background & Context](#1-background--context)
2. [User Flows](#2-user-flows)
3. [Components](#3-components)
4. [Pages](#4-pages)
5. [API Integration](#5-api-integration)
6. [Error Handling](#6-error-handling)
7. [Admin Interface](#7-admin-interface)
8. [Testing Strategy](#8-testing-strategy)
9. [Accessibility](#9-accessibility)
10. [Mobile Responsiveness](#10-mobile-responsiveness)

---

## 1. Background & Context

### 1.1 User Experience Goals

**Clarity**: Users must understand WHY they need to verify email
**Simplicity**: One-click verification from email
**Helpfulness**: Clear path to resend verification if needed
**Security**: Users understand email change security implications

### 1.2 Technical Context

**Frontend Stack:**
- Next.js 16 (App Router)
- React 19
- TypeScript 5.6+
- Tailwind CSS 4
- shadcn/ui components
- TanStack Query v5
- Sonner (toast notifications)

**Integration Points:**
- Backend API (Part 2)
- NextAuth.js session management
- Settings page (existing)
- Dashboard layout (existing)

---

## 2. User Flows

### 2.1 Initial Verification Flow

```
User registers
    │
    ├─> Registration successful
    │
    ├─> Redirect to dashboard
    │
    ├─> 🔔 Verification banner appears (persistent)
    │   "Please verify your email address. Check your inbox."
    │   [Resend verification email] button
    │
    ├─> User tries to create podcast
    │
    ├─> Blocked with modal:
    │   "Email verification required"
    │   "Please verify your email address before creating content"
    │   [Resend verification email] [Go to settings]
    │
    └─> User clicks verification link in email
            │
            ├─> Redirect to /auth/verify?token=abc123
            │
            ├─> Backend verifies token
            │
            ├─> Success toast: "Email verified successfully!"
            │
            └─> Banner disappears, full access granted
```

### 2.2 Email Change Flow

```
User navigates to Settings → Account
    │
    ├─> Clicks "Change email" button
    │
    ├─> Modal appears:
    │   "Change your email address"
    │   [New email input field]
    │   Warning: "You'll need to verify the new email"
    │   [Cancel] [Send verification email]
    │
    ├─> User clicks "Send verification email"
    │
    ├─> API call: POST /api/v1/users/me/change-email
    │
    ├─> Success toast: "Verification emails sent. Check both your old and new email."
    │
    ├─> 🔔 Verification banner reappears
    │   "Email change pending. Please verify your new email address."
    │
    ├─> User receives 2 emails:
    │   1. NEW email: "Verify your new email" → verification link
    │   2. OLD email: "Email change requested" → cancellation link
    │
    └─> User clicks verification link in NEW email
            │
            ├─> Redirect to /email-change/verify/{token}
            │
            ├─> Backend updates user.email = new email
            │
            ├─> Success toast: "Email updated successfully!"
            │
            └─> Settings page shows new email

Alternative: User clicks "I didn't request this" in OLD email
    │
    ├─> Redirect to /email-change/cancel/{token}
    │
    ├─> Backend cancels request, logs security incident
    │
    └─> Success page: "Email change cancelled. Your account is secure."
```

---

## 3. Components

### 3.1 Verification Banner Component

**File**: `frontend/components/auth/VerificationBanner.tsx`

```typescript
/**
 * Persistent banner shown to unverified users.
 *
 * Features:
 * - Visible on all dashboard pages
 * - Dismissible (hides for session, reappears on reload)
 * - Resend email button with cooldown timer
 * - Accessible (keyboard navigation, screen reader support)
 */

import { useState, useEffect } from 'react';
import { useSession } from 'next-auth/react';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { AlertCircle, Mail, X } from 'lucide-react';
import { useResendVerificationEmail } from '@/lib/api/hooks/useAuth';
import { toast } from 'sonner';

export function VerificationBanner() {
  const { data: session } = useSession();
  const [isDismissed, setIsDismissed] = useState(false);
  const [cooldownSeconds, setCooldownSeconds] = useState(0);

  const resendMutation = useResendVerificationEmail();

  // Check if user is verified
  const isVerified = session?.user?.is_verified ?? true;

  // Don't show if verified or dismissed
  if (isVerified || isDismissed) {
    return null;
  }

  // Cooldown timer
  useEffect(() => {
    if (cooldownSeconds > 0) {
      const timer = setTimeout(() => setCooldownSeconds(cooldownSeconds - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [cooldownSeconds]);

  const handleResend = async () => {
    try {
      await resendMutation.mutateAsync();
      toast.success('Verification email sent! Check your inbox.');
      setCooldownSeconds(60); // 60-second cooldown
    } catch (error: any) {
      if (error.response?.status === 429) {
        toast.error(error.response.data.detail);
      } else {
        toast.error('Failed to send verification email. Please try again.');
      }
    }
  };

  return (
    <Alert
      variant="warning"
      className="mb-4 border-orange-200 bg-orange-50 dark:bg-orange-950/20"
      role="alert"
      aria-live="polite"
    >
      <AlertCircle className="h-4 w-4 text-orange-600 dark:text-orange-400" />
      <AlertDescription className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-orange-800 dark:text-orange-200">
            Please verify your email address
          </p>
          <p className="text-sm text-orange-700 dark:text-orange-300">
            Check your inbox for the verification email. You'll need to verify before creating content.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            onClick={handleResend}
            disabled={cooldownSeconds > 0 || resendMutation.isPending}
            className="border-orange-300 hover:bg-orange-100 dark:hover:bg-orange-900"
          >
            <Mail className="mr-2 h-3 w-3" />
            {cooldownSeconds > 0
              ? `Resend (${cooldownSeconds}s)`
              : resendMutation.isPending
              ? 'Sending...'
              : 'Resend email'
            }
          </Button>

          <Button
            size="sm"
            variant="ghost"
            onClick={() => setIsDismissed(true)}
            className="h-8 w-8 p-0"
            aria-label="Dismiss verification reminder"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      </AlertDescription>
    </Alert>
  );
}
```

### 3.2 Verification Required Modal

**File**: `frontend/components/auth/VerificationRequiredModal.tsx`

```typescript
/**
 * Modal shown when unverified user tries to create content.
 *
 * Triggered by 403 error with error code "email_not_verified"
 */

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Mail, Settings } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useResendVerificationEmail } from '@/lib/api/hooks/useAuth';
import { toast } from 'sonner';

interface VerificationRequiredModalProps {
  isOpen: boolean;
  onClose: () => void;
  userEmail?: string;
}

export function VerificationRequiredModal({
  isOpen,
  onClose,
  userEmail,
}: VerificationRequiredModalProps) {
  const router = useRouter();
  const resendMutation = useResendVerificationEmail();

  const handleResend = async () => {
    try {
      await resendMutation.mutateAsync();
      toast.success('Verification email sent! Check your inbox.');
      onClose();
    } catch (error: any) {
      if (error.response?.status === 429) {
        toast.error(error.response.data.detail);
      } else {
        toast.error('Failed to send verification email.');
      }
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Mail className="h-5 w-5 text-orange-500" />
            Email Verification Required
          </DialogTitle>
          <DialogDescription className="space-y-2 pt-2">
            <p>
              Please verify your email address before creating content.
            </p>
            {userEmail && (
              <p className="text-sm">
                We sent a verification email to <strong>{userEmail}</strong>
              </p>
            )}
          </DialogDescription>
        </DialogHeader>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            onClick={() => {
              router.push('/settings/account');
              onClose();
            }}
            className="w-full sm:w-auto"
          >
            <Settings className="mr-2 h-4 w-4" />
            Go to Settings
          </Button>

          <Button
            onClick={handleResend}
            disabled={resendMutation.isPending}
            className="w-full sm:w-auto"
          >
            <Mail className="mr-2 h-4 w-4" />
            {resendMutation.isPending ? 'Sending...' : 'Resend Verification Email'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
```

### 3.3 Email Change Form Component

**File**: `frontend/components/settings/EmailChangeForm.tsx`

```typescript
/**
 * Email change form in Settings page.
 *
 * Features:
 * - Email validation
 * - Confirmation modal explaining double verification
 * - Rate limit error handling
 */

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Mail, AlertTriangle } from 'lucide-react';
import { useRequestEmailChange } from '@/lib/api/hooks/useUsers';
import { toast } from 'sonner';

const emailSchema = z.object({
  newEmail: z.string().email('Please enter a valid email address'),
  confirmEmail: z.string().email('Please enter a valid email address'),
}).refine(data => data.newEmail === data.confirmEmail, {
  message: "Email addresses don't match",
  path: ['confirmEmail'],
});

type EmailFormValues = z.infer<typeof emailSchema>;

interface EmailChangeFormProps {
  currentEmail: string;
}

export function EmailChangeForm({ currentEmail }: EmailChangeFormProps) {
  const [showConfirmDialog, setShowConfirmDialog] = useState(false);
  const [newEmail, setNewEmail] = useState('');

  const requestMutation = useRequestEmailChange();

  const form = useForm<EmailFormValues>({
    resolver: zodResolver(emailSchema),
    defaultValues: {
      newEmail: '',
      confirmEmail: '',
    },
  });

  const onSubmit = (values: EmailFormValues) => {
    setNewEmail(values.newEmail);
    setShowConfirmDialog(true);
  };

  const handleConfirm = async () => {
    try {
      await requestMutation.mutateAsync({ newEmail });
      toast.success('Verification emails sent! Check both your old and new email.');
      setShowConfirmDialog(false);
      form.reset();
    } catch (error: any) {
      setShowConfirmDialog(false);

      if (error.response?.status === 429) {
        toast.error(error.response.data.detail);
      } else if (error.response?.status === 400) {
        toast.error(error.response.data.detail);
      } else {
        toast.error('Failed to request email change. Please try again.');
      }
    }
  };

  return (
    <>
      <Form {...form}>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
          <div className="rounded-lg border p-4">
            <p className="text-sm text-muted-foreground mb-2">Current email</p>
            <p className="font-medium">{currentEmail}</p>
          </div>

          <FormField
            control={form.control}
            name="newEmail"
            render={({ field }) => (
              <FormItem>
                <FormLabel>New email address</FormLabel>
                <FormControl>
                  <Input
                    type="email"
                    placeholder="newemail@example.com"
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="confirmEmail"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Confirm new email</FormLabel>
                <FormControl>
                  <Input
                    type="email"
                    placeholder="newemail@example.com"
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />

          <Alert>
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription className="text-sm">
              After submitting, you'll receive verification emails at both your old and new addresses.
              Your email won't change until you verify the new address.
            </AlertDescription>
          </Alert>

          <Button type="submit" disabled={requestMutation.isPending}>
            <Mail className="mr-2 h-4 w-4" />
            {requestMutation.isPending ? 'Requesting...' : 'Change Email'}
          </Button>
        </form>
      </Form>

      {/* Confirmation Dialog */}
      <Dialog open={showConfirmDialog} onOpenChange={setShowConfirmDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Confirm Email Change</DialogTitle>
            <DialogDescription className="space-y-2 pt-2">
              <p>
                You're about to change your email from:
              </p>
              <div className="rounded-lg bg-muted p-3 space-y-1 text-sm">
                <p><strong>Old:</strong> {currentEmail}</p>
                <p><strong>New:</strong> {newEmail}</p>
              </div>
              <p className="text-sm">
                We'll send verification emails to <strong>both</strong> addresses:
              </p>
              <ul className="list-disc list-inside text-sm space-y-1">
                <li><strong>New email:</strong> Click to verify and complete the change</li>
                <li><strong>Old email:</strong> Notification with cancellation link</li>
              </ul>
              <Alert variant="warning" className="mt-4">
                <AlertTriangle className="h-4 w-4" />
                <AlertDescription className="text-sm">
                  You won't be able to create content until you verify the new email.
                </AlertDescription>
              </Alert>
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setShowConfirmDialog(false)}
            >
              Cancel
            </Button>
            <Button
              onClick={handleConfirm}
              disabled={requestMutation.isPending}
            >
              {requestMutation.isPending ? 'Sending...' : 'Send Verification Emails'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
```

---

## 4. Pages

### 4.1 Email Verification Success Page

**File**: `frontend/app/auth/verify/page.tsx`

```typescript
/**
 * Email verification success page.
 *
 * URL: /auth/verify?token={token}
 * Handled by FastAPI-Users on backend
 */

'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function VerifyEmailPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');

  useEffect(() => {
    const token = searchParams.get('token');

    if (!token) {
      setStatus('error');
      return;
    }

    // Token verification handled by FastAPI-Users backend
    // This page is just for displaying the result
    // Backend will redirect to this page with success/error query param

    const result = searchParams.get('result');
    if (result === 'success') {
      setStatus('success');
    } else if (result === 'error') {
      setStatus('error');
    }
  }, [searchParams]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {status === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Verifying your email...</CardTitle>
              <CardDescription>Please wait while we verify your email address</CardDescription>
            </>
          )}

          {status === 'success' && (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Verified Successfully!</CardTitle>
              <CardDescription>You can now create podcasts and episodes</CardDescription>
            </>
          )}

          {status === 'error' && (
            <>
              <XCircle className="h-12 w-12 mx-auto mb-4 text-red-500" />
              <CardTitle>Verification Failed</CardTitle>
              <CardDescription>
                This verification link is invalid or has expired
              </CardDescription>
            </>
          )}
        </CardHeader>

        <CardContent className="text-center">
          {status === 'success' && (
            <Button onClick={() => router.push('/dashboard')} className="w-full">
              Go to Dashboard
            </Button>
          )}

          {status === 'error' && (
            <Button onClick={() => router.push('/settings/account')} className="w-full">
              Go to Settings
            </Button>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
```

### 4.2 Email Change Verification Pages

**File**: `frontend/app/email-change/verify/[token]/page.tsx`

```typescript
/**
 * Email change verification page (NEW email).
 *
 * URL: /email-change/verify/{token}
 */

'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { CheckCircle, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useVerifyEmailChange } from '@/lib/api/hooks/useUsers';
import { toast } from 'sonner';

export default function VerifyEmailChangePage() {
  const router = useRouter();
  const params = useParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');

  const verifyMutation = useVerifyEmailChange();

  useEffect(() => {
    const token = params.token as string;

    if (!token) {
      setStatus('error');
      return;
    }

    // Call API to verify email change
    verifyMutation.mutate(token, {
      onSuccess: (data) => {
        setStatus('success');
        toast.success(`Email updated to ${data.email}`);
      },
      onError: (error: any) => {
        setStatus('error');
        toast.error(error.response?.data?.detail || 'Verification failed');
      },
    });
  }, [params.token]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {status === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Verifying your new email...</CardTitle>
            </>
          )}

          {status === 'success' && (
            <>
              <CheckCircle className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Updated Successfully!</CardTitle>
              <CardDescription>Your email address has been changed</CardDescription>
            </>
          )}

          {status === 'error' && (
            <>
              <XCircle className="h-12 w-12 mx-auto mb-4 text-red-500" />
              <CardTitle>Verification Failed</CardTitle>
              <CardDescription>
                This verification link is invalid or has expired
              </CardDescription>
            </>
          )}
        </CardHeader>

        <CardContent className="text-center">
          <Button onClick={() => router.push('/settings/account')} className="w-full">
            Go to Settings
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
```

**File**: `frontend/app/email-change/cancel/[token]/page.tsx`

```typescript
/**
 * Email change cancellation page (OLD email).
 *
 * URL: /email-change/cancel/{token}
 */

'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { Shield, XCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { useCancelEmailChange } from '@/lib/api/hooks/useUsers';
import { toast } from 'sonner';

export default function CancelEmailChangePage() {
  const router = useRouter();
  const params = useParams();
  const [status, setStatus] = useState<'loading' | 'success' | 'error'>('loading');

  const cancelMutation = useCancelEmailChange();

  useEffect(() => {
    const token = params.token as string;

    if (!token) {
      setStatus('error');
      return;
    }

    // Call API to cancel email change
    cancelMutation.mutate(token, {
      onSuccess: () => {
        setStatus('success');
        toast.success('Email change cancelled. Your account is secure.');
      },
      onError: (error: any) => {
        setStatus('error');
        toast.error(error.response?.data?.detail || 'Cancellation failed');
      },
    });
  }, [params.token]);

  return (
    <div className="container max-w-md mx-auto mt-20">
      <Card>
        <CardHeader className="text-center">
          {status === 'loading' && (
            <>
              <Loader2 className="h-12 w-12 mx-auto mb-4 animate-spin text-primary" />
              <CardTitle>Cancelling email change...</CardTitle>
            </>
          )}

          {status === 'success' && (
            <>
              <Shield className="h-12 w-12 mx-auto mb-4 text-green-500" />
              <CardTitle>Email Change Cancelled</CardTitle>
              <CardDescription>Your email address remains unchanged</CardDescription>
            </>
          )}

          {status === 'error' && (
            <>
              <XCircle className="h-12 w-12 mx-auto mb-4 text-red-500" />
              <CardTitle>Cancellation Failed</CardTitle>
              <CardDescription>
                This cancellation link is invalid or has already been used
              </CardDescription>
            </>
          )}
        </CardHeader>

        <CardContent className="space-y-4">
          {status === 'success' && (
            <Alert>
              <AlertDescription>
                We've logged this security event. If you didn't request an email change,
                we recommend updating your password immediately.
              </AlertDescription>
            </Alert>
          )}

          <div className="flex gap-2">
            <Button
              onClick={() => router.push('/settings/account')}
              className="flex-1"
            >
              Go to Settings
            </Button>

            {status === 'success' && (
              <Button
                variant="outline"
                onClick={() => router.push('/settings/security')}
                className="flex-1"
              >
                Update Password
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
```

---

## 5. API Integration

### 5.1 TanStack Query Hooks

**File**: `frontend/lib/api/hooks/useAuth.ts`

```typescript
import { useMutation } from '@tanstack/react-query';
import { apiClient } from '../client';

export function useResendVerificationEmail() {
  return useMutation({
    mutationFn: async () => {
      const response = await apiClient.post('/api/v1/auth/resend-verification');
      return response.data;
    },
  });
}
```

**File**: `frontend/lib/api/hooks/useUsers.ts`

```typescript
import { useMutation } from '@tanstack/react-query';
import { apiClient } from '../client';

export function useRequestEmailChange() {
  return useMutation({
    mutationFn: async ({ newEmail }: { newEmail: string }) => {
      const response = await apiClient.post('/api/v1/users/me/change-email', { new_email: newEmail });
      return response.data;
    },
  });
}

export function useVerifyEmailChange() {
  return useMutation({
    mutationFn: async (token: string) => {
      const response = await apiClient.get(`/api/v1/users/email-change/verify/${token}`);
      return response.data;
    },
  });
}

export function useCancelEmailChange() {
  return useMutation({
    mutationFn: async (token: string) => {
      const response = await apiClient.get(`/api/v1/users/email-change/cancel/${token}`);
      return response.data;
    },
  });
}
```

---

## 6. Error Handling

### 6.1 403 Error Interceptor

**File**: `frontend/lib/api/client.ts`

Add interceptor to show modal on 403 with `email_not_verified` error:

```typescript
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // Handle email verification required error
    if (
      error.response?.status === 403 &&
      error.response?.data?.detail?.error === 'email_not_verified'
    ) {
      // Show verification required modal
      window.dispatchEvent(new CustomEvent('show-verification-modal', {
        detail: {
          userEmail: error.response.data.detail.user_email,
        },
      }));
    }

    return Promise.reject(error);
  }
);
```

### 6.2 Global Verification Modal Handler

**File**: `frontend/app/(dashboard)/layout.tsx`

```typescript
'use client';

import { useState, useEffect } from 'react';
import { VerificationRequiredModal } from '@/components/auth/VerificationRequiredModal';
import { VerificationBanner } from '@/components/auth/VerificationBanner';

export default function DashboardLayout({ children }: { children: React.Node }) {
  const [showModal, setShowModal] = useState(false);
  const [userEmail, setUserEmail] = useState<string>();

  useEffect(() => {
    const handleShowModal = (event: CustomEvent) => {
      setUserEmail(event.detail.userEmail);
      setShowModal(true);
    };

    window.addEventListener('show-verification-modal', handleShowModal as EventListener);

    return () => {
      window.removeEventListener('show-verification-modal', handleShowModal as EventListener);
    };
  }, []);

  return (
    <>
      <VerificationBanner />

      {/* Dashboard content */}
      {children}

      <VerificationRequiredModal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        userEmail={userEmail}
      />
    </>
  );
}
```

---

## 7. Admin Interface

### 7.1 Manual Verification Button

**File**: `frontend/app/admin/users/[id]/page.tsx`

Add to user detail page:

```typescript
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Shield, CheckCircle } from 'lucide-react';
import { useManuallyVerifyUser } from '@/lib/api/hooks/useAdmin';
import { toast } from 'sonner';

function UserDetailPage({ userId }: { userId: number }) {
  const verifyMutation = useManuallyVerifyUser();

  const handleManualVerification = async () => {
    const confirmed = confirm(
      'Manually verify this user? This bypasses email verification and will be logged as a security event.'
    );

    if (!confirmed) return;

    try {
      await verifyMutation.mutateAsync(userId);
      toast.success('User verified successfully');
    } catch (error) {
      toast.error('Failed to verify user');
    }
  };

  return (
    <div>
      {/* User details */}

      <div className="flex items-center gap-2">
        <span className="text-sm font-medium">Email Status:</span>
        {user.is_verified ? (
          <Badge variant="success">
            <CheckCircle className="mr-1 h-3 w-3" />
            Verified
          </Badge>
        ) : (
          <>
            <Badge variant="warning">Unverified</Badge>
            <Button
              size="sm"
              variant="outline"
              onClick={handleManualVerification}
              disabled={verifyMutation.isPending}
            >
              <Shield className="mr-2 h-3 w-3" />
              Manually Verify
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
```

---

## 8. Testing Strategy

### 8.1 E2E Tests (Playwright)

**File**: `frontend/tests/e2e/email-verification.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Email Verification Flow', () => {
  test('shows verification banner for unverified users', async ({ page }) => {
    // Login as unverified user
    await page.goto('/login');
    await page.fill('[name="email"]', 'unverified@example.com');
    await page.fill('[name="password"]', 'password');
    await page.click('button[type="submit"]');

    // Verify banner appears
    await expect(page.getByText('Please verify your email address')).toBeVisible();
    await expect(page.getByRole('button', { name: /resend email/i })).toBeVisible();
  });

  test('blocks unverified users from creating podcasts', async ({ page }) => {
    // Login as unverified user and try to create podcast
    // ... login code ...

    await page.goto('/podcasts/new');
    await page.fill('[name="title"]', 'Test Podcast');
    await page.click('button[type="submit"]');

    // Verify modal appears
    await expect(page.getByText('Email Verification Required')).toBeVisible();
  });

  test('resend email button has cooldown', async ({ page }) => {
    // ... login code ...

    await page.click('button:has-text("Resend email")');
    await expect(page.getByText(/sending/i)).toBeVisible();

    // Wait for success
    await expect(page.getByText('Verification email sent')).toBeVisible();

    // Verify cooldown timer appears
    await expect(page.getByText(/resend \(\d+s\)/i)).toBeVisible();
  });
});
```

---

## 9. Accessibility

### 9.1 WCAG 2.1 AA Compliance

**Requirements:**
- ✅ All interactive elements keyboard accessible (Tab, Enter, Escape)
- ✅ Proper ARIA labels and roles
- ✅ Screen reader announcements for dynamic content
- ✅ Focus management (modal traps focus)
- ✅ Minimum color contrast ratios (4.5:1 for text)
- ✅ Touch targets minimum 44x44px

**Testing:**
```bash
# Automated accessibility testing
npm run test:a11y

# Manual testing with screen reader
# - NVDA (Windows)
# - JAWS (Windows)
# - VoiceOver (macOS/iOS)
```

---

## 10. Mobile Responsiveness

### 10.1 Breakpoints

- **Mobile**: < 640px (1 column, stacked buttons)
- **Tablet**: 640px - 1024px (2 columns)
- **Desktop**: > 1024px (full layout)

### 10.2 Touch Optimization

- All buttons minimum 44x44px
- Banner dismissible on mobile (X button)
- Modal full-screen on mobile
- Form inputs large enough for thumb typing

---

**Document Version**: 1.0
**Last Updated**: 2025-11-18
**Dependencies**: Parts 1 (Database) and 2 (Backend) must be completed first
**Next Steps**: Implementation checklist and agent prompts (F021-Implementation-Checklist.md)
