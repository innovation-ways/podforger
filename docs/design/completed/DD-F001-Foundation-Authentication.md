# DD-F001: Foundation & Authentication Module

**Status**: Draft - Ready for Implementation
**Priority**: CRITICAL (Blocks all other modules)
**Estimated Duration**: Week 1 (5 days)
**Dependencies**: None (foundational module)
**Testing Approach**: TDD with Playwright

---

## Table of Contents
1. [Overview](#overview)
2. [User Stories](#user-stories)
3. [Technical Architecture](#technical-architecture)
4. [Component Specifications](#component-specifications)
5. [API Integration](#api-integration)
6. [Playwright Test Specifications (TDD)](#playwright-test-specifications-tdd)
7. [Implementation Checklist](#implementation-checklist)
8. [Acceptance Criteria](#acceptance-criteria)
9. [Security Considerations](#security-considerations)
10. [Rollback Plan](#rollback-plan)

---

## Overview

**Design Reference**: See mockup images in `frontent_mockup_images/` for visual design guidance:
- `draft_light_landing_Page.png` / `draft_dark_landing_page.png` - Landing page with navigation header
- `draft_light_used_dashboard.png` / `Draft_dark_user_dashboard.png` - Dashboard layout with sidebar
- `draft_light_settings.png` - Settings page layout

Module 1 establishes the foundation for the PodForger frontend application, including:
- Next.js 15 project setup with App Router
- Design system implementation (Tailwind CSS + shadcn/ui)
- Authentication system (registration, login, password reset)
- Protected route patterns
- API client infrastructure
- Dark/light theme toggle

This module is **critical** as all subsequent modules depend on authentication and foundational components.

**Key Deliverables:**
- ✅ Functional authentication flow (register, login, logout)
- ✅ JWT token management with httpOnly cookies
- ✅ Protected route wrapper for authenticated pages
- ✅ Theme system with dark/light mode
- ✅ Reusable UI components from shadcn/ui
- ✅ API client with error handling
- ✅ 100% test coverage for auth flows (Playwright)

---

## User Stories

### US-F001-01: User Registration
**As a** new user
**I want to** create an account with email and password
**So that** I can start creating podcasts

**Acceptance Criteria:**
- User can access registration page at `/register`
- Form validates email format and password strength
- Password requires: min 8 chars, 1 uppercase, 1 number, 1 special char
- Password confirmation must match
- Display clear error messages for validation failures
- Successful registration redirects to `/dashboard`
- JWT token stored securely
- User sees welcome message after registration

---

### US-F001-02: User Login
**As a** returning user
**I want to** log in with my credentials
**So that** I can access my podcasts and dashboard

**Acceptance Criteria:**
- User can access login page at `/login`
- Form accepts email and password
- Display error for invalid credentials
- Successful login redirects to `/dashboard`
- "Remember me" option (optional - defer to later)
- JWT token refreshed automatically
- User remains logged in across browser sessions (if remember me checked)

---

### US-F001-03: Password Reset
**As a** user who forgot their password
**I want to** reset my password via email
**So that** I can regain access to my account

**Acceptance Criteria:**
- User can access password reset at `/reset-password`
- User enters email address
- System sends reset link to email (via backend)
- Reset link expires after 1 hour
- User can set new password via link
- Display success message after reset
- User can log in with new password

---

### US-F001-04: Protected Routes
**As a** developer
**I want** authenticated routes to be protected
**So that** unauthenticated users cannot access user-specific pages

**Acceptance Criteria:**
- Unauthenticated users redirected to `/login` when accessing protected routes
- After login, users redirected to originally requested page
- Authenticated users can access all protected pages
- Token expiry handled gracefully (redirect to login with message)

---

### US-F001-05: Theme Toggle
**As a** user
**I want to** toggle between dark and light themes
**So that** I can use the app comfortably in different environments

**Acceptance Criteria:**
- Theme toggle button accessible in header/navigation
- Theme preference persisted in localStorage
- Theme applied immediately without page refresh
- All components render correctly in both themes
- System respects user's OS theme preference on first visit

---

## Technical Architecture

### Project Structure (Module 1 Scope)

```
frontend/
├── app/
│   ├── (auth)/                    # Auth route group (shared layout)
│   │   ├── layout.tsx            # Auth pages layout (centered form)
│   │   ├── login/
│   │   │   └── page.tsx          # Login page
│   │   ├── register/
│   │   │   └── page.tsx          # Register page
│   │   └── reset-password/
│   │       └── page.tsx          # Password reset page
│   ├── layout.tsx                 # Root layout (theme provider)
│   ├── globals.css                # Global styles + Tailwind
│   └── page.tsx                   # Temporary landing page (redirect)
│
├── components/
│   ├── ui/                        # shadcn/ui components
│   │   ├── button.tsx
│   │   ├── input.tsx
│   │   ├── label.tsx
│   │   ├── card.tsx
│   │   └── toast.tsx
│   ├── auth/
│   │   ├── LoginForm.tsx          # Login form component
│   │   ├── RegisterForm.tsx       # Registration form component
│   │   ├── ResetPasswordForm.tsx  # Password reset form
│   │   └── ProtectedRoute.tsx     # HOC for route protection
│   └── shared/
│       ├── ThemeToggle.tsx        # Dark/light theme toggle button
│       └── LoadingSpinner.tsx     # Reusable loading indicator
│
├── lib/
│   ├── api/
│   │   ├── client.ts              # API fetch wrapper
│   │   ├── endpoints.ts           # API endpoint constants
│   │   └── types.ts               # API request/response types
│   ├── hooks/
│   │   ├── useAuth.ts             # Auth-related hooks
│   │   └── useTheme.ts            # Theme management hook
│   ├── utils/
│   │   ├── validation.ts          # Zod schemas
│   │   └── constants.ts           # App constants
│   └── providers/
│       ├── QueryProvider.tsx      # TanStack Query setup
│       └── ThemeProvider.tsx      # Theme context provider
│
├── tests/
│   └── e2e/
│       ├── auth-registration.spec.ts
│       ├── auth-login.spec.ts
│       ├── auth-password-reset.spec.ts
│       └── theme-toggle.spec.ts
│
├── .env.example
├── .env.local                     # Environment variables (gitignored)
├── next.config.js
├── tailwind.config.ts
├── tsconfig.json
└── playwright.config.ts
```

### Technology Stack (Module 1)

- **Framework**: Next.js 15 (App Router)
- **UI Library**: React 19
- **Styling**: Tailwind CSS 3.4
- **Component Library**: shadcn/ui (Radix UI primitives)
- **Form Management**: React Hook Form
- **Validation**: Zod
- **HTTP Client**: Fetch API (wrapped)
- **State Management**: TanStack Query v5
- **Testing**: Playwright
- **Type Checking**: TypeScript 5.3+

---

## Component Specifications

### 1. RegisterForm Component

**Purpose**: User registration form with validation

**File**: `components/auth/RegisterForm.tsx`

**Props Interface:**
```typescript
interface RegisterFormProps {
  onSuccess?: () => void;
  onError?: (error: Error) => void;
}
```

**Form Data Interface:**
```typescript
interface RegisterFormData {
  email: string;
  password: string;
  confirmPassword: string;
}
```

**Validation Schema (Zod):**
```typescript
import { z } from 'zod';

export const registerSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Password must contain at least one uppercase letter')
    .regex(/[0-9]/, 'Password must contain at least one number')
    .regex(/[^A-Za-z0-9]/, 'Password must contain at least one special character'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords don't match",
  path: ['confirmPassword'],
});
```

**Component Structure:**
```typescript
'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useRegister } from '@/lib/hooks/useAuth';
import { registerSchema } from '@/lib/utils/validation';

export function RegisterForm({ onSuccess, onError }: RegisterFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const registerMutation = useRegister();

  const onSubmit = async (data: RegisterFormData) => {
    try {
      await registerMutation.mutateAsync(data);
      onSuccess?.();
    } catch (error) {
      onError?.(error as Error);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          data-testid="email-input"
          {...register('email')}
        />
        {errors.email && (
          <p className="text-sm text-red-500">{errors.email.message}</p>
        )}
      </div>

      <div>
        <Label htmlFor="password">Password</Label>
        <Input
          id="password"
          type="password"
          data-testid="password-input"
          {...register('password')}
        />
        {errors.password && (
          <p className="text-sm text-red-500">{errors.password.message}</p>
        )}
      </div>

      <div>
        <Label htmlFor="confirmPassword">Confirm Password</Label>
        <Input
          id="confirmPassword"
          type="password"
          data-testid="confirm-password-input"
          {...register('confirmPassword')}
        />
        {errors.confirmPassword && (
          <p className="text-sm text-red-500">{errors.confirmPassword.message}</p>
        )}
      </div>

      <Button
        type="submit"
        className="w-full"
        data-testid="register-button"
        disabled={registerMutation.isPending}
      >
        {registerMutation.isPending ? 'Creating account...' : 'Sign Up'}
      </Button>
    </form>
  );
}
```

**shadcn/ui Components Needed:**
- Button
- Input
- Label

---

### 2. LoginForm Component

**Purpose**: User login form

**File**: `components/auth/LoginForm.tsx`

**Props Interface:**
```typescript
interface LoginFormProps {
  onSuccess?: () => void;
  onError?: (error: Error) => void;
}
```

**Form Data Interface:**
```typescript
interface LoginFormData {
  email: string;
  password: string;
}
```

**Validation Schema (Zod):**
```typescript
export const loginSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
  password: z
    .string()
    .min(1, 'Password is required'),
});
```

**Component Structure:**
```typescript
'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useLogin } from '@/lib/hooks/useAuth';
import { loginSchema } from '@/lib/utils/validation';
import Link from 'next/link';

export function LoginForm({ onSuccess, onError }: LoginFormProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const loginMutation = useLogin();

  const onSubmit = async (data: LoginFormData) => {
    try {
      await loginMutation.mutateAsync(data);
      onSuccess?.();
    } catch (error) {
      onError?.(error as Error);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          data-testid="email-input"
          {...register('email')}
        />
        {errors.email && (
          <p className="text-sm text-red-500">{errors.email.message}</p>
        )}
      </div>

      <div>
        <Label htmlFor="password">Password</Label>
        <Input
          id="password"
          type="password"
          data-testid="password-input"
          {...register('password')}
        />
        {errors.password && (
          <p className="text-sm text-red-500">{errors.password.message}</p>
        )}
      </div>

      <div className="flex items-center justify-between">
        <Link
          href="/reset-password"
          className="text-sm text-primary hover:underline"
        >
          Forgot password?
        </Link>
      </div>

      <Button
        type="submit"
        className="w-full"
        data-testid="login-button"
        disabled={loginMutation.isPending}
      >
        {loginMutation.isPending ? 'Logging in...' : 'Log In'}
      </Button>

      <p className="text-center text-sm text-muted-foreground">
        Don't have an account?{' '}
        <Link href="/register" className="text-primary hover:underline">
          Sign up
        </Link>
      </p>
    </form>
  );
}
```

---

### 3. ResetPasswordForm Component

**Purpose**: Password reset request form

**File**: `components/auth/ResetPasswordForm.tsx`

**Props Interface:**
```typescript
interface ResetPasswordFormProps {
  onSuccess?: () => void;
  onError?: (error: Error) => void;
}
```

**Form Data Interface:**
```typescript
interface ResetPasswordFormData {
  email: string;
}
```

**Validation Schema:**
```typescript
export const resetPasswordSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
});
```

**Component Structure:**
```typescript
'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useResetPassword } from '@/lib/hooks/useAuth';
import { resetPasswordSchema } from '@/lib/utils/validation';

export function ResetPasswordForm({ onSuccess, onError }: ResetPasswordFormProps) {
  const [submitted, setSubmitted] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetPasswordFormData>({
    resolver: zodResolver(resetPasswordSchema),
  });

  const resetMutation = useResetPassword();

  const onSubmit = async (data: ResetPasswordFormData) => {
    try {
      await resetMutation.mutateAsync(data);
      setSubmitted(true);
      onSuccess?.();
    } catch (error) {
      onError?.(error as Error);
    }
  };

  if (submitted) {
    return (
      <div className="text-center space-y-4" data-testid="success-message">
        <p className="text-green-600">
          Password reset email sent! Check your inbox.
        </p>
        <Button variant="outline" onClick={() => setSubmitted(false)}>
          Send another email
        </Button>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          data-testid="email-input"
          {...register('email')}
        />
        {errors.email && (
          <p className="text-sm text-red-500">{errors.email.message}</p>
        )}
      </div>

      <Button
        type="submit"
        className="w-full"
        data-testid="reset-button"
        disabled={resetMutation.isPending}
      >
        {resetMutation.isPending ? 'Sending...' : 'Send Reset Link'}
      </Button>
    </form>
  );
}
```

---

### 4. ThemeToggle Component

**Purpose**: Toggle between light and dark themes

**File**: `components/shared/ThemeToggle.tsx`

**Component Structure:**
```typescript
'use client';

import { Moon, Sun } from 'lucide-react';
import { useTheme } from 'next-themes';
import { Button } from '@/components/ui/button';

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();

  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
      data-testid="theme-toggle"
      aria-label="Toggle theme"
    >
      <Sun className="h-5 w-5 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
      <Moon className="absolute h-5 w-5 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
    </Button>
  );
}
```

**Dependencies:**
- `next-themes` package for theme management
- `lucide-react` for icons

---

### 5. ProtectedRoute Component (HOC)

**Purpose**: Protect authenticated routes from unauthorized access

**File**: `components/auth/ProtectedRoute.tsx`

**Component Structure:**
```typescript
'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/hooks/useAuth';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push('/login');
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  if (!isAuthenticated) {
    return null; // Will redirect in useEffect
  }

  return <>{children}</>;
}
```

---

## API Integration

### API Client Setup

**File**: `lib/api/client.ts`

```typescript
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    message?: string
  ) {
    super(message || statusText);
    this.name = 'ApiError';
  }
}

export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;

  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    credentials: 'include', // Send cookies (JWT)
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      response.statusText,
      errorData.detail || errorData.message
    );
  }

  return response.json();
}
```

### API Endpoints

**File**: `lib/api/endpoints.ts`

```typescript
export const AUTH_ENDPOINTS = {
  REGISTER: '/auth/register',
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
  ME: '/auth/me',
  RESET_PASSWORD: '/auth/reset-password',
  CONFIRM_RESET: '/auth/reset-password/confirm',
} as const;
```

### API Types

**File**: `lib/api/types.ts`

```typescript
// Request types
export interface RegisterRequest {
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface ResetPasswordRequest {
  email: string;
}

// Response types
export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface User {
  id: number;
  email: string;
  full_name: string | null;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
}
```

### Authentication Hooks

**File**: `lib/hooks/useAuth.ts`

```typescript
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api/client';
import { AUTH_ENDPOINTS } from '@/lib/api/endpoints';
import type {
  RegisterRequest,
  LoginRequest,
  ResetPasswordRequest,
  AuthResponse,
  User,
} from '@/lib/api/types';

// Query key factory
const authKeys = {
  me: ['auth', 'me'] as const,
};

// Get current user
export function useAuth() {
  const { data, isLoading, error } = useQuery({
    queryKey: authKeys.me,
    queryFn: () => apiClient<User>(AUTH_ENDPOINTS.ME),
    retry: false,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  return {
    user: data,
    isAuthenticated: !!data,
    isLoading,
    error,
  };
}

// Register mutation
export function useRegister() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: RegisterRequest) =>
      apiClient<AuthResponse>(AUTH_ENDPOINTS.REGISTER, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: (response) => {
      // Set user in cache
      queryClient.setQueryData(authKeys.me, response.user);
      // Redirect to dashboard
      router.push('/dashboard');
    },
  });
}

// Login mutation
export function useLogin() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: LoginRequest) =>
      apiClient<AuthResponse>(AUTH_ENDPOINTS.LOGIN, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: (response) => {
      queryClient.setQueryData(authKeys.me, response.user);
      router.push('/dashboard');
    },
  });
}

// Logout mutation
export function useLogout() {
  const router = useRouter();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () =>
      apiClient(AUTH_ENDPOINTS.LOGOUT, {
        method: 'POST',
      }),
    onSuccess: () => {
      queryClient.clear();
      router.push('/login');
    },
  });
}

// Reset password mutation
export function useResetPassword() {
  return useMutation({
    mutationFn: (data: ResetPasswordRequest) =>
      apiClient(AUTH_ENDPOINTS.RESET_PASSWORD, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
  });
}
```

---

## Playwright Test Specifications (TDD)

### Test Setup

**File**: `playwright.config.ts`

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
```

---

### Test 1: User Registration Flow (🔴 RED - Write This First!)

**File**: `tests/e2e/auth-registration.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('User Registration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/register');
  });

  test('should display registration form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Sign Up');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('password-input')).toBeVisible();
    await expect(page.getByTestId('confirm-password-input')).toBeVisible();
    await expect(page.getByTestId('register-button')).toBeVisible();
  });

  test('should successfully register new user', async ({ page }) => {
    // Fill registration form
    await page.getByTestId('email-input').fill('newuser@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');

    // Submit form
    await page.getByTestId('register-button').click();

    // Assert redirect to dashboard
    await expect(page).toHaveURL('/dashboard');

    // Assert welcome message
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should validate email format', async ({ page }) => {
    await page.getByTestId('email-input').fill('invalid-email');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=Invalid email format')).toBeVisible();
  });

  test('should validate password strength', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('weak');
    await page.getByTestId('confirm-password-input').fill('weak');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Password must be at least 8 characters/i')).toBeVisible();
  });

  test('should validate password confirmation match', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('DifferentPass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Passwords don\'t match/i')).toBeVisible();
  });

  test('should display error for duplicate email', async ({ page }) => {
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Email already registered/i')).toBeVisible();
  });

  test('should be keyboard accessible', async ({ page }) => {
    await page.keyboard.press('Tab'); // Focus email
    await page.keyboard.type('user@example.com');

    await page.keyboard.press('Tab'); // Focus password
    await page.keyboard.type('SecurePass123!');

    await page.keyboard.press('Tab'); // Focus confirm password
    await page.keyboard.type('SecurePass123!');

    await page.keyboard.press('Tab'); // Focus submit button
    await page.keyboard.press('Enter'); // Submit

    await expect(page).toHaveURL('/dashboard');
  });

  test('should work on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone SE

    await page.getByTestId('email-input').fill('mobile@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page).toHaveURL('/dashboard');
  });
});
```

---

### Test 2: User Login Flow (🔴 RED - Write This First!)

**File**: `tests/e2e/auth-login.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('User Login', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
  });

  test('should display login form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Log In');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('password-input')).toBeVisible();
    await expect(page.getByTestId('login-button')).toBeVisible();
    await expect(page.locator('text=Forgot password?')).toBeVisible();
    await expect(page.locator('text=Sign up')).toBeVisible();
  });

  test('should successfully log in existing user', async ({ page }) => {
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should display error for invalid credentials', async ({ page }) => {
    await page.getByTestId('email-input').fill('wrong@example.com');
    await page.getByTestId('password-input').fill('WrongPass123!');
    await page.getByTestId('login-button').click();

    await expect(page.locator('text=/Invalid credentials/i')).toBeVisible();
    await expect(page).toHaveURL('/login'); // Should stay on login page
  });

  test('should validate required fields', async ({ page }) => {
    await page.getByTestId('login-button').click();

    await expect(page.locator('text=Email is required')).toBeVisible();
    await expect(page.locator('text=Password is required')).toBeVisible();
  });

  test('should navigate to registration page', async ({ page }) => {
    await page.locator('text=Sign up').click();
    await expect(page).toHaveURL('/register');
  });

  test('should navigate to password reset page', async ({ page }) => {
    await page.locator('text=Forgot password?').click();
    await expect(page).toHaveURL('/reset-password');
  });

  test('should be keyboard accessible', async ({ page }) => {
    await page.keyboard.press('Tab'); // Focus email
    await page.keyboard.type('user@example.com');

    await page.keyboard.press('Tab'); // Focus password
    await page.keyboard.type('SecurePass123!');

    await page.keyboard.press('Tab'); // Focus submit button
    await page.keyboard.press('Enter'); // Submit

    await expect(page).toHaveURL('/dashboard');
  });
});
```

---

### Test 3: Password Reset Flow (🔴 RED - Write This First!)

**File**: `tests/e2e/auth-password-reset.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Password Reset', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/reset-password');
  });

  test('should display password reset form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Reset Password');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('reset-button')).toBeVisible();
  });

  test('should send reset email successfully', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('reset-button').click();

    await expect(page.getByTestId('success-message')).toContainText(
      'Password reset email sent'
    );
  });

  test('should validate email format', async ({ page }) => {
    await page.getByTestId('email-input').fill('invalid-email');
    await page.getByTestId('reset-button').click();

    await expect(page.locator('text=Invalid email format')).toBeVisible();
  });

  test('should allow sending another reset email', async ({ page }) => {
    // Send first email
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('reset-button').click();

    await expect(page.getByTestId('success-message')).toBeVisible();

    // Click "Send another email"
    await page.locator('text=Send another email').click();

    // Form should be visible again
    await expect(page.getByTestId('email-input')).toBeVisible();
  });
});
```

---

### Test 4: Protected Routes (🔴 RED - Write This First!)

**File**: `tests/e2e/protected-routes.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Protected Routes', () => {
  test('should redirect unauthenticated user to login', async ({ page }) => {
    await page.goto('/dashboard');

    // Should redirect to login
    await expect(page).toHaveURL('/login');
  });

  test('should allow authenticated user to access dashboard', async ({ page, context }) => {
    // Mock authentication (set cookie)
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock-jwt-token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    await page.goto('/dashboard');

    // Should stay on dashboard
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should redirect to original page after login', async ({ page }) => {
    // Try to access protected page
    await page.goto('/podcasts');

    // Should redirect to login
    await expect(page).toHaveURL('/login');

    // Log in
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('login-button').click();

    // Should redirect back to originally requested page
    await expect(page).toHaveURL('/podcasts');
  });
});
```

---

### Test 5: Theme Toggle (🔴 RED - Write This First!)

**File**: `tests/e2e/theme-toggle.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Theme Toggle', () => {
  test('should toggle between light and dark theme', async ({ page }) => {
    await page.goto('/');

    const themeToggle = page.getByTestId('theme-toggle');
    await expect(themeToggle).toBeVisible();

    // Default should be light mode (or system preference)
    const html = page.locator('html');

    // Toggle to dark mode
    await themeToggle.click();
    await expect(html).toHaveClass(/dark/);

    // Toggle back to light mode
    await themeToggle.click();
    await expect(html).not.toHaveClass(/dark/);
  });

  test('should persist theme preference', async ({ page, context }) => {
    await page.goto('/');

    // Set dark mode
    await page.getByTestId('theme-toggle').click();
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Navigate to another page
    await page.goto('/login');

    // Theme should persist
    await expect(page.locator('html')).toHaveClass(/dark/);
  });

  test('should respect system theme preference', async ({ page, context }) => {
    // Set dark mode preference
    await context.emulateMedia({ colorScheme: 'dark' });

    await page.goto('/');

    // Should use dark mode
    await expect(page.locator('html')).toHaveClass(/dark/);
  });
});
```

---

## Implementation Checklist

### Phase 1: Project Setup (Day 1)

- [ ] **1.1 Initialize Next.js 15 project**
  ```bash
  npx create-next-app@latest frontend --typescript --tailwind --app --eslint
  ```
  - ✅ TypeScript enabled
  - ✅ Tailwind CSS configured
  - ✅ App Router (not Pages Router)
  - ✅ ESLint configured

- [ ] **1.2 Install core dependencies**
  ```bash
  npm install @tanstack/react-query react-hook-form @hookform/resolvers zod
  npm install next-themes lucide-react
  npm install -D @playwright/test
  ```

- [ ] **1.3 Install shadcn/ui CLI and components**
  ```bash
  npx shadcn-ui@latest init
  npx shadcn-ui@latest add button input label card toast
  ```
  - ✅ Tailwind configuration updated
  - ✅ Components added to `components/ui/`

- [ ] **1.4 Configure environment variables**
  - Create `.env.local`:
    ```
    NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
    ```
  - Create `.env.example` (for documentation)

- [ ] **1.5 Configure Playwright**
  ```bash
  npx playwright install
  ```
  - ✅ `playwright.config.ts` created
  - ✅ Test directory structure set up

- [ ] **1.6 Set up Tailwind dark mode**
  - Update `tailwind.config.ts`:
    ```typescript
    module.exports = {
      darkMode: ['class'],
      // ...
    }
    ```

---

### Phase 2: Foundation (Day 1-2)

- [ ] **2.1 Create theme provider**
  - [ ] 🔴 Write `tests/e2e/theme-toggle.spec.ts` (FAILS)
  - [ ] 🟢 Implement `lib/providers/ThemeProvider.tsx`
  - [ ] 🟢 Create `components/shared/ThemeToggle.tsx`
  - [ ] 🟢 Add to root layout
  - [ ] 🟢 Test passes ✅
  - [ ] 🔵 Refactor: Add icons, smooth transitions

- [ ] **2.2 Create API client**
  - [ ] 🟢 Implement `lib/api/client.ts`
  - [ ] 🟢 Create `lib/api/endpoints.ts`
  - [ ] 🟢 Define `lib/api/types.ts`
  - [ ] 🔵 Add error handling utilities

- [ ] **2.3 Set up TanStack Query provider**
  - [ ] 🟢 Implement `lib/providers/QueryProvider.tsx`
  - [ ] 🟢 Add to root layout
  - [ ] 🟢 Configure default options (stale time, retry logic)

- [ ] **2.4 Create shared components**
  - [ ] 🟢 Implement `components/shared/LoadingSpinner.tsx`
  - [ ] 🔵 Add accessibility (aria-label)

---

### Phase 3: Authentication (Day 2-3)

#### 3A: Registration

- [ ] **3A.1 Registration form validation**
  - [ ] 🟢 Create `lib/utils/validation.ts` with Zod schemas
  - [ ] 🔵 Add password strength indicator (optional enhancement)

- [ ] **3A.2 Registration component**
  - [ ] 🔴 Write `tests/e2e/auth-registration.spec.ts` (FAILS)
  - [ ] 🟢 Implement `components/auth/RegisterForm.tsx`
  - [ ] 🟢 Create auth hooks in `lib/hooks/useAuth.ts`
  - [ ] 🟢 Test passes ✅
  - [ ] 🔵 Refactor: Extract reusable form components

- [ ] **3A.3 Registration page**
  - [ ] 🟢 Create `app/(auth)/layout.tsx` (centered layout)
  - [ ] 🟢 Create `app/(auth)/register/page.tsx`
  - [ ] 🟢 Add success toast notification
  - [ ] 🔵 Mobile responsive testing

#### 3B: Login

- [ ] **3B.1 Login component**
  - [ ] 🔴 Write `tests/e2e/auth-login.spec.ts` (FAILS)
  - [ ] 🟢 Implement `components/auth/LoginForm.tsx`
  - [ ] 🟢 Add login hook to `useAuth.ts`
  - [ ] 🟢 Test passes ✅
  - [ ] 🔵 Refactor: Share validation logic with registration

- [ ] **3B.2 Login page**
  - [ ] 🟢 Create `app/(auth)/login/page.tsx`
  - [ ] 🟢 Add links to registration and password reset
  - [ ] 🔵 Add "Remember me" option (defer if time-constrained)

#### 3C: Password Reset

- [ ] **3C.1 Password reset component**
  - [ ] 🔴 Write `tests/e2e/auth-password-reset.spec.ts` (FAILS)
  - [ ] 🟢 Implement `components/auth/ResetPasswordForm.tsx`
  - [ ] 🟢 Add reset password hook to `useAuth.ts`
  - [ ] 🟢 Test passes ✅

- [ ] **3C.2 Password reset page**
  - [ ] 🟢 Create `app/(auth)/reset-password/page.tsx`
  - [ ] 🟢 Add success message UI
  - [ ] 🔵 Add link back to login

---

### Phase 4: Protected Routes (Day 3-4)

- [ ] **4.1 Protected route HOC**
  - [ ] 🔴 Write `tests/e2e/protected-routes.spec.ts` (FAILS)
  - [ ] 🟢 Implement `components/auth/ProtectedRoute.tsx`
  - [ ] 🟢 Add authentication check hook
  - [ ] 🟢 Test passes ✅
  - [ ] 🔵 Refactor: Add loading state

- [ ] **4.2 Create temporary dashboard page**
  - [ ] 🟢 Create `app/(dashboard)/layout.tsx` with ProtectedRoute wrapper
  - [ ] 🟢 Create `app/(dashboard)/dashboard/page.tsx` (placeholder)
  - [ ] 🟢 Add "Hello, [User]" heading
  - [ ] 🔵 Add logout button

- [ ] **4.3 Redirect handling**
  - [ ] 🟢 Store original URL before redirect
  - [ ] 🟢 Redirect back after login
  - [ ] 🔵 Handle edge cases (expired tokens)

---

### Phase 5: Testing & Quality (Day 4-5)

- [ ] **5.1 Run all Playwright tests**
  ```bash
  npx playwright test
  ```
  - [ ] ✅ All registration tests pass
  - [ ] ✅ All login tests pass
  - [ ] ✅ Password reset tests pass
  - [ ] ✅ Protected routes tests pass
  - [ ] ✅ Theme toggle tests pass

- [ ] **5.2 Accessibility testing**
  - [ ] Run Playwright accessibility audits
  - [ ] Test keyboard navigation manually
  - [ ] Verify color contrast ratios

- [ ] **5.3 Mobile responsiveness**
  - [ ] Test on mobile viewports (375px, 414px)
  - [ ] Test on tablet viewports (768px, 1024px)
  - [ ] Verify touch targets (min 44x44px)

- [ ] **5.4 Cross-browser testing**
  - [ ] Test on Chrome/Chromium
  - [ ] Test on Firefox
  - [ ] Test on WebKit (Safari)

- [ ] **5.5 Performance check**
  - [ ] Run Lighthouse audit
  - [ ] Verify Core Web Vitals
  - [ ] Check bundle size

---

### Phase 6: Documentation & Handoff (Day 5)

- [ ] **6.1 Code documentation**
  - [ ] Add JSDoc comments to components
  - [ ] Document API hooks
  - [ ] Add README to `components/` directories

- [ ] **6.2 Update project documentation**
  - [ ] Update `docs/frontend-architecture.md`
  - [ ] Mark DD-F001 as completed
  - [ ] Create handoff notes for Module 2

- [ ] **6.3 CI/CD setup**
  - [ ] Add GitHub Actions workflow (lint, type check, build)
  - [ ] Add Playwright tests to CI
  - [ ] Configure Vercel deployment (if applicable)

---

## Acceptance Criteria

### Functional Requirements
- ✅ User can register with email/password
- ✅ User can log in with credentials
- ✅ User can request password reset
- ✅ Unauthenticated users redirected to login when accessing protected routes
- ✅ Authenticated users can access dashboard
- ✅ JWT tokens stored securely (httpOnly cookies)
- ✅ Theme toggle works (light/dark mode)
- ✅ Theme preference persisted

### Quality Requirements
- ✅ 100% Playwright test coverage for auth flows
- ✅ All form validations working (email, password strength)
- ✅ Error messages display correctly
- ✅ Loading states during async operations
- ✅ No TypeScript errors
- ✅ No ESLint warnings

### Accessibility Requirements
- ✅ WCAG 2.1 AA compliant
- ✅ Keyboard navigation works
- ✅ Form labels and error messages screen reader accessible
- ✅ Focus indicators visible
- ✅ Color contrast ratios meet standards (4.5:1 text, 3:1 UI)

### Performance Requirements
- ✅ First Contentful Paint < 1.5s
- ✅ Time to Interactive < 3s
- ✅ No Cumulative Layout Shift
- ✅ Bundle size < 200KB (initial load)

### Mobile Requirements
- ✅ Responsive design works on all breakpoints
- ✅ Touch targets meet minimum size (44x44px)
- ✅ Forms usable on mobile devices
- ✅ Virtual keyboard doesn't break layout

---

## Security Considerations

### Authentication Security
- **JWT Storage**: httpOnly cookies (not localStorage - XSS protection)
- **CSRF Protection**: Backend should validate CSRF tokens
- **Password Requirements**: Min 8 chars, uppercase, number, special char
- **Rate Limiting**: Backend should implement rate limiting for auth endpoints

### Input Validation
- **Client-side**: Zod validation for UX feedback
- **Server-side**: Backend must validate all inputs (never trust client)
- **XSS Prevention**: React escapes strings by default, but be cautious with `dangerouslySetInnerHTML`

### Secrets Management
- **.env.local**: Never commit to git (add to `.gitignore`)
- **API keys**: Use environment variables only
- **Sensitive data**: Never log passwords or tokens

---

## Rollback Plan

### If Module 1 Implementation Fails

**Scenario**: Critical bugs found after deployment, need to rollback

**Steps**:
1. **Revert Git Commit**:
   ```bash
   git revert <commit-hash>
   git push origin main
   ```

2. **Rollback Deployment**:
   - Vercel: Use "Rollback to Production" in dashboard
   - Self-hosted: Redeploy previous Docker image

3. **Database Rollback**:
   - No database changes in Module 1 (auth handled by backend)
   - No data loss risk

4. **Communication**:
   - Notify users of temporary authentication issues
   - Provide ETA for fix

### Mitigation Strategies

**To minimize rollback risk**:
- ✅ Thorough Playwright testing before deployment
- ✅ Staged rollout (deploy to staging first)
- ✅ Monitor error logs (Sentry, LogRocket)
- ✅ Feature flags for new functionality (can disable remotely)

---

## Success Metrics

### Developer Metrics
- Time to complete: ≤ 5 days
- Test coverage: 100% (Playwright E2E)
- Code review approval: Required
- Zero critical bugs in first week post-launch

### User Metrics
- Registration success rate: > 95%
- Login success rate: > 98%
- Password reset completion rate: > 80%
- Bounce rate on auth pages: < 30%

### Technical Metrics
- Lighthouse score: > 90
- Accessibility score: 100
- Performance score: > 85
- SEO score: > 90 (landing page)

---

## Dependencies for Next Modules

**Module 2 (Landing Page) requires**:
- ✅ Theme system from Module 1
- ✅ shadcn/ui components from Module 1
- ✅ API client infrastructure from Module 1

**Module 3 (Dashboard) requires**:
- ✅ Authentication system from Module 1
- ✅ Protected route HOC from Module 1
- ✅ API hooks pattern from Module 1

---

## Appendix: Command Reference

### Development Commands
```bash
# Start dev server
npm run dev

# Run Playwright tests
npx playwright test

# Run Playwright in UI mode (interactive)
npx playwright test --ui

# Run specific test file
npx playwright test tests/e2e/auth-registration.spec.ts

# Type check
npm run type-check

# Lint
npm run lint

# Build production
npm run build

# Start production server
npm run start
```

### Playwright Commands
```bash
# Generate tests (codegen)
npx playwright codegen http://localhost:3000

# Show test report
npx playwright show-report

# Debug tests
npx playwright test --debug

# Run tests in specific browser
npx playwright test --project=chromium
```

---

**Document Version**: 1.0
**Last Updated**: 2025-10-31
**Author**: AI Development Team
**Status**: Draft - Ready for Implementation
**Next Module**: DD-F002 (Landing Page & Public Library)
