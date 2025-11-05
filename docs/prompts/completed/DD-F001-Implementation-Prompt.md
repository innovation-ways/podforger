# DD-F001 Implementation Prompt: Foundation & Authentication Module

## Context

You are an AI developer implementing the **Foundation & Authentication Module** for PodForger's frontend. This is the FIRST and most CRITICAL module of the frontend, establishing the foundation for all subsequent modules including authentication, theme system, API client infrastructure, and reusable UI components.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards, AI-first development philosophy, frontend development guidelines

2. **Frontend Architecture**:
   - `docs/frontend-architecture.md` - Complete frontend architecture (530 lines)
     * Technology stack: Next.js 15, React 19, TypeScript, Tailwind CSS, shadcn/ui
     * Project structure and file organization
     * Design system (colors, typography, spacing)
     * API integration patterns with TanStack Query
     * Responsive design strategy (mobile-first)
     * Accessibility requirements (WCAG 2.1 AA)

3. **Design Document**:
   - `docs/design/DD-F001-Foundation-Authentication.md` - Complete specification (1340 lines)
     * 5 user stories with acceptance criteria
     * Complete component specifications with TypeScript interfaces
     * API integration layer
     * **COMPLETE Playwright test specifications (write these FIRST!)**
     * Phase-by-phase implementation checklist
     * Security considerations

4. **Backend API Design**:
   - `docs/api-design.md` - Authentication endpoints (lines 112-281)
     * `POST /api/v1/auth/register`
     * `POST /api/v1/auth/login`
     * `POST /api/v1/auth/logout`
     * `GET /api/v1/auth/me`
     * `POST /api/v1/auth/reset-password`

5. **Design Mockups** (VISUAL REFERENCE):
   - `frontent_mockup_images/draft_light_landing_Page.png` - Landing page header/navigation
   - `frontent_mockup_images/draft_dark_landing_page.png` - Dark mode landing page
   - `frontent_mockup_images/draft_light_used_dashboard.png` - Dashboard layout with sidebar
   - `frontent_mockup_images/Draft_dark_user_dashboard.png` - Dark mode dashboard
   - `frontent_mockup_images/draft_light_settings.png` - Settings page layout

**IMPORTANT**: The general layout, navigation structure, color scheme, and component styling should match these mockups. Use them as visual reference throughout implementation.

## Your Task

Implement the Foundation & Authentication Module including:

1. **Project Setup** (Next.js 15 + TypeScript + Tailwind + shadcn/ui)
2. **Theme System** (Dark/light mode toggle with persistence)
3. **API Client Infrastructure** (Fetch wrapper with error handling + TanStack Query setup)
4. **Authentication Components** (RegisterForm, LoginForm, ResetPasswordForm)
5. **Protected Route Pattern** (HOC for route protection)
6. **Authentication Pages** (Register, Login, Reset Password with auth layout)

**Time Estimate**: 32-40 hours (Week 1)

---

## Implementation Order

### Phase 1: Project Setup (Day 1 - 4-6 hours)

#### 1.1 Initialize Next.js 15 Project

```bash
# Create Next.js project with TypeScript, Tailwind, App Router
npx create-next-app@latest frontend --typescript --tailwind --app --eslint

# Project configuration prompts:
# - TypeScript: Yes
# - ESLint: Yes
# - Tailwind CSS: Yes
# - src/ directory: No
# - App Router: Yes
# - Import alias: Yes (@/*)

cd frontend
```

#### 1.2 Install Core Dependencies

```bash
# State management and data fetching
npm install @tanstack/react-query

# Form handling and validation
npm install react-hook-form @hookform/resolvers zod

# Theme management
npm install next-themes

# Icons
npm install lucide-react

# Testing
npm install -D @playwright/test
```

#### 1.3 Install shadcn/ui CLI and Components

```bash
# Initialize shadcn/ui (interactive setup)
npx shadcn-ui@latest init

# Configuration prompts:
# - Style: Default
# - Base color: Slate
# - CSS variables: Yes

# Install required components
npx shadcn-ui@latest add button input label card toast
```

**Expected Output**: Components added to `components/ui/` directory

#### 1.4 Configure Environment Variables

Create `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Create `.env.example` (for documentation):
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Add to `.gitignore` (should already be there):
```
.env*.local
```

#### 1.5 Configure Playwright

```bash
# Install Playwright browsers
npx playwright install
```

Create `playwright.config.ts`:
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

Create directory structure:
```bash
mkdir -p tests/e2e
mkdir -p tests/fixtures
```

#### 1.6 Configure Tailwind Dark Mode

Update `tailwind.config.ts`:
```typescript
import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: ['class'],
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#6366F1',
          dark: '#818CF8',
        },
        secondary: {
          DEFAULT: '#3B82F6',
          dark: '#60A5FA',
        },
      },
    },
  },
  plugins: [],
}

export default config
```

#### Verify Phase 1

```bash
# Start dev server
npm run dev

# Visit http://localhost:3000
# Expected: Default Next.js welcome page

# Run Playwright (no tests yet, should run webServer)
npx playwright test
# Expected: No tests found
```

---

### Phase 2: Foundation Components (Day 1-2 - 8-10 hours)

**CRITICAL**: Follow TDD - Write tests FIRST, then implementation!

#### 2.1 Theme System (TDD)

##### 🔴 RED: Write Theme Tests FIRST

**File**: `tests/e2e/theme-toggle.spec.ts`

Copy complete test specification from DD-F001, lines 1013-1058:
```typescript
import { test, expect } from '@playwright/test';

test.describe('Theme Toggle', () => {
  test('should toggle between light and dark theme', async ({ page }) => {
    await page.goto('/');
    const themeToggle = page.getByTestId('theme-toggle');
    await expect(themeToggle).toBeVisible();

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

**Run tests** (should FAIL - EXPECTED):
```bash
npx playwright test tests/e2e/theme-toggle.spec.ts
# Expected: All tests fail (no theme toggle exists yet)
```

##### 🟢 GREEN: Implement Theme System

**File**: `lib/providers/ThemeProvider.tsx`

```typescript
'use client';

import { ThemeProvider as NextThemesProvider } from 'next-themes';
import { type ThemeProviderProps } from 'next-themes/dist/types';

export function ThemeProvider({ children, ...props }: ThemeProviderProps) {
  return <NextThemesProvider {...props}>{children}</NextThemesProvider>;
}
```

**File**: `components/shared/ThemeToggle.tsx`

Copy complete implementation from DD-F001, lines 580-601:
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

Update `app/layout.tsx`:
```typescript
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { ThemeProvider } from '@/lib/providers/ThemeProvider';
import { ThemeToggle } from '@/components/shared/ThemeToggle';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'PodForger - AI-Powered Podcast Studio',
  description: 'Create personalized podcasts effortlessly with AI',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          <div className="fixed top-4 right-4 z-50">
            <ThemeToggle />
          </div>
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}
```

**Run tests** (should PASS now):
```bash
npx playwright test tests/e2e/theme-toggle.spec.ts
# Expected: All 3 tests passing ✅
```

##### 🔵 REFACTOR: Improve theme toggle positioning (will move to header in Module 2)

---

#### 2.2 API Client Infrastructure

##### 🟢 GREEN: Implement API Client (No Playwright tests - integration tested via auth tests)

**File**: `lib/api/client.ts`

Copy complete implementation from DD-F001, lines 720-750:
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

**File**: `lib/api/endpoints.ts`

Copy from DD-F001, lines 752-760:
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

**File**: `lib/api/types.ts`

Copy from DD-F001, lines 762-789:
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

#### 2.3 TanStack Query Provider

**File**: `lib/providers/QueryProvider.tsx`

```typescript
'use client';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState } from 'react';

export function QueryProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 5 * 60 * 1000, // 5 minutes
            retry: 1,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}
```

Update `app/layout.tsx` to include QueryProvider:
```typescript
<ThemeProvider ...>
  <QueryProvider>
    <div className="fixed top-4 right-4 z-50">
      <ThemeToggle />
    </div>
    {children}
  </QueryProvider>
</ThemeProvider>
```

#### 2.4 Shared Components

**File**: `components/shared/LoadingSpinner.tsx`

```typescript
export function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center">
      <div
        className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent"
        role="status"
        aria-label="Loading"
      >
        <span className="sr-only">Loading...</span>
      </div>
    </div>
  );
}
```

---

### Phase 3: Authentication Implementation (Day 2-4 - 16-20 hours)

**CRITICAL**: TDD - Write ALL Playwright tests FIRST, then implement components!

#### 3.1 Validation Schemas

**File**: `lib/utils/validation.ts`

Copy complete schemas from DD-F001, lines 275-308:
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

export const loginSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
  password: z
    .string()
    .min(1, 'Password is required'),
});

export const resetPasswordSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
});
```

#### 3.2 Authentication Hooks

**File**: `lib/hooks/useAuth.ts`

Copy complete implementation from DD-F001, lines 791-873 (all hooks: useAuth, useRegister, useLogin, useLogout, useResetPassword)

#### 3.3 Registration Flow (TDD)

##### 🔴 RED: Write Registration Tests FIRST

**File**: `tests/e2e/auth-registration.spec.ts`

Copy COMPLETE test file from DD-F001, lines 877-987 (8 test scenarios)

**Run tests** (should FAIL):
```bash
npx playwright test tests/e2e/auth-registration.spec.ts
# Expected: All tests fail (components don't exist yet)
```

##### 🟢 GREEN: Implement Registration Components

**File**: `components/auth/RegisterForm.tsx`

Copy complete implementation from DD-F001, lines 310-378

**File**: `app/(auth)/layout.tsx`

```typescript
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 dark:bg-gray-900">
      <div className="w-full max-w-md space-y-8 px-4">
        {children}
      </div>
    </div>
  );
}
```

**File**: `app/(auth)/register/page.tsx`

```typescript
import { RegisterForm } from '@/components/auth/RegisterForm';
import Link from 'next/link';

export default function RegisterPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Sign Up</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Create your PodForger account
        </p>
      </div>

      <RegisterForm />

      <div className="text-center text-sm">
        Already have an account?{' '}
        <Link href="/login" className="text-primary hover:underline">
          Log in
        </Link>
      </div>
    </div>
  );
}
```

**Run tests** (should PASS now):
```bash
npx playwright test tests/e2e/auth-registration.spec.ts
# Expected: All tests passing ✅
```

#### 3.4 Login Flow (TDD)

##### 🔴 RED: Write Login Tests FIRST

**File**: `tests/e2e/auth-login.spec.ts`

Copy COMPLETE test file from DD-F001, lines 989-1055 (7 test scenarios)

**Run tests** (should FAIL):
```bash
npx playwright test tests/e2e/auth-login.spec.ts
```

##### 🟢 GREEN: Implement Login Components

**File**: `components/auth/LoginForm.tsx`

Copy complete implementation from DD-F001, lines 424-498

**File**: `app/(auth)/login/page.tsx`

```typescript
import { LoginForm } from '@/components/auth/LoginForm';

export default function LoginPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Log In</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Welcome back to PodForger
        </p>
      </div>

      <LoginForm />
    </div>
  );
}
```

**Run tests** (should PASS now):
```bash
npx playwright test tests/e2e/auth-login.spec.ts
# Expected: All tests passing ✅
```

#### 3.5 Password Reset Flow (TDD)

##### 🔴 RED: Write Password Reset Tests FIRST

**File**: `tests/e2e/auth-password-reset.spec.ts`

Copy COMPLETE test file from DD-F001, lines 1057-1096 (4 test scenarios)

**Run tests** (should FAIL):
```bash
npx playwright test tests/e2e/auth-password-reset.spec.ts
```

##### 🟢 GREEN: Implement Password Reset Components

**File**: `components/auth/ResetPasswordForm.tsx`

Copy complete implementation from DD-F001, lines 546-578

**File**: `app/(auth)/reset-password/page.tsx`

```typescript
import { ResetPasswordForm } from '@/components/auth/ResetPasswordForm';
import Link from 'next/link';

export default function ResetPasswordPage() {
  return (
    <div className="space-y-6">
      <div className="text-center">
        <h1 className="text-3xl font-bold">Reset Password</h1>
        <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
          Enter your email to receive a reset link
        </p>
      </div>

      <ResetPasswordForm />

      <div className="text-center text-sm">
        Remember your password?{' '}
        <Link href="/login" className="text-primary hover:underline">
          Log in
        </Link>
      </div>
    </div>
  );
}
```

**Run tests** (should PASS now):
```bash
npx playwright test tests/e2e/auth-password-reset.spec.ts
# Expected: All tests passing ✅
```

---

### Phase 4: Protected Routes (Day 3-4 - 4-6 hours)

#### 4.1 Protected Route HOC (TDD)

##### 🔴 RED: Write Protected Route Tests FIRST

**File**: `tests/e2e/protected-routes.spec.ts`

Copy COMPLETE test file from DD-F001, lines 1098-1129 (3 test scenarios)

**Run tests** (should FAIL):
```bash
npx playwright test tests/e2e/protected-routes.spec.ts
```

##### 🟢 GREEN: Implement Protected Route HOC

**File**: `components/auth/ProtectedRoute.tsx`

Copy complete implementation from DD-F001, lines 604-639

#### 4.2 Temporary Dashboard Page

**File**: `app/(dashboard)/layout.tsx`

```typescript
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <ProtectedRoute>{children}</ProtectedRoute>;
}
```

**File**: `app/(dashboard)/dashboard/page.tsx`

```typescript
'use client';

import { useAuth } from '@/lib/hooks/useAuth';
import { useLogout } from '@/lib/hooks/useAuth';
import { Button } from '@/components/ui/button';

export default function DashboardPage() {
  const { user } = useAuth();
  const logoutMutation = useLogout();

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-3xl font-bold">
        Hello, {user?.email?.split('@')[0] || 'User'}
      </h1>
      <p className="mt-4 text-gray-600 dark:text-gray-400">
        Welcome to your PodForger dashboard!
      </p>

      <Button
        onClick={() => logoutMutation.mutate()}
        className="mt-8"
        variant="outline"
      >
        Log out
      </Button>
    </div>
  );
}
```

**Run tests** (should PASS now):
```bash
npx playwright test tests/e2e/protected-routes.spec.ts
# Expected: All tests passing ✅
```

---

### Phase 5: Testing & Quality Assurance (Day 4-5 - 6-8 hours)

#### 5.1 Run Complete Test Suite

```bash
# Run all Playwright tests
npx playwright test

# Expected output:
# ✅ theme-toggle.spec.ts: 3 passed
# ✅ auth-registration.spec.ts: 8 passed
# ✅ auth-login.spec.ts: 7 passed
# ✅ auth-password-reset.spec.ts: 4 passed
# ✅ auth-protected-routes.spec.ts: 3 passed
# Total: 25 tests, 25 passed ✅
```

#### 5.2 Cross-Browser Testing

```bash
# Test on all configured browsers
npx playwright test --project=chromium
npx playwright test --project=firefox
npx playwright test --project=webkit
npx playwright test --project="Mobile Chrome"

# Expected: All tests passing on all browsers
```

#### 5.3 Accessibility Testing

```bash
# Run Playwright with accessibility checks
npx playwright test --grep accessibility

# Manual accessibility checks:
# - Keyboard navigation works (Tab, Enter, Escape)
# - Screen reader labels present (aria-label, sr-only)
# - Color contrast ratios meet WCAG AA (4.5:1 text, 3:1 UI)
# - Form labels associated with inputs
# - Error messages announced
```

#### 5.4 Mobile Responsiveness

Test manually on different viewports:
- Mobile: 375px (iPhone SE)
- Mobile: 414px (iPhone Pro Max)
- Tablet: 768px (iPad)
- Desktop: 1024px+

Verify:
- Forms usable on mobile
- Buttons large enough (min 44x44px)
- Text readable without zoom
- No horizontal scrolling

#### 5.5 Performance Check

```bash
# Build production version
npm run build

# Start production server
npm start

# Run Lighthouse audit
npx lighthouse http://localhost:3000 --view

# Verify Core Web Vitals:
# - LCP < 2.5s
# - FID < 100ms
# - CLS < 0.1
# - Performance score > 85
```

---

### Phase 6: Code Quality & Documentation (Day 5 - 2-3 hours)

#### 6.1 Type Checking

```bash
# Run TypeScript compiler
npx tsc --noEmit

# Expected: No errors
```

#### 6.2 Linting

```bash
# Run ESLint
npm run lint

# Fix auto-fixable issues
npm run lint:fix

# Expected: No errors
```

#### 6.3 Code Formatting

```bash
# Check formatting (add to package.json scripts)
npx prettier --check .

# Fix formatting
npx prettier --write .
```

#### 6.4 Self-Review Checklist

**Code Quality**:
- [ ] All components have TypeScript interfaces
- [ ] No `any` types used
- [ ] All functions have return types
- [ ] No TODO comments
- [ ] No console.log statements (except intentional debugging)
- [ ] Consistent naming (camelCase for JS/TS)

**Testing**:
- [ ] 25 Playwright tests passing
- [ ] All user flows tested (register, login, password reset)
- [ ] Edge cases covered (validation errors, API errors)
- [ ] Keyboard navigation tested
- [ ] Mobile viewport tested

**Security**:
- [ ] JWT tokens in httpOnly cookies
- [ ] No sensitive data in localStorage
- [ ] CSRF protection via backend
- [ ] Input validation with Zod
- [ ] No XSS vulnerabilities (React escapes by default)

**Accessibility**:
- [ ] All form inputs have labels
- [ ] Error messages associated with inputs
- [ ] Focus indicators visible
- [ ] Keyboard navigation works
- [ ] Screen reader compatible (aria-labels)

**Performance**:
- [ ] Images optimized (none yet in Module 1)
- [ ] Code splitting via Next.js
- [ ] No unnecessary re-renders
- [ ] Bundle size reasonable (<200KB)

---

## Success Criteria

You are DONE when ALL of the following are true:

**Functional**:
- ✅ Users can register with email/password
- ✅ Users can log in with credentials
- ✅ Users can request password reset
- ✅ Protected routes redirect unauthenticated users
- ✅ Authenticated users can access dashboard
- ✅ Theme toggle works (light/dark mode)
- ✅ Theme preference persists

**Testing**:
- ✅ 25 Playwright tests passing
- ✅ Tests pass on Chromium, Firefox, WebKit
- ✅ Tests pass on mobile viewport
- ✅ No skipped or disabled tests

**Quality**:
- ✅ TypeScript: No errors (`tsc --noEmit`)
- ✅ ESLint: No errors (`npm run lint`)
- ✅ Prettier: Code formatted consistently
- ✅ No TODO comments in implementation code
- ✅ All components have proper TypeScript types

**Security**:
- ✅ JWT tokens stored in httpOnly cookies
- ✅ Password validation enforced (min 8 chars, uppercase, number, special)
- ✅ Input validation with Zod schemas
- ✅ No sensitive data logged

**Accessibility**:
- ✅ WCAG 2.1 AA compliant
- ✅ Keyboard navigation works
- ✅ Screen reader accessible
- ✅ Color contrast ratios meet standards

**Performance**:
- ✅ Lighthouse performance score > 85
- ✅ First Contentful Paint < 1.5s
- ✅ Time to Interactive < 3s

**Documentation**:
- ✅ README.md in frontend/ with setup instructions
- ✅ Environment variables documented (.env.example)
- ✅ Component usage examples (JSDoc comments)

---

## Common Pitfalls to Avoid

1. **Don't skip TDD**: Write Playwright tests FIRST, then implement components to pass tests
2. **Don't ignore mockup designs**: Match the color scheme, layout, and styling from `frontent_mockup_images/`
3. **Don't use any types**: All TypeScript interfaces must be properly typed
4. **Don't store JWT in localStorage**: Use httpOnly cookies only (handled by backend)
5. **Don't skip accessibility**: Add aria-labels, ensure keyboard navigation, test with screen reader
6. **Don't forget mobile**: Test on mobile viewports throughout development
7. **Don't commit .env.local**: This file contains sensitive data and should never be committed

---

## Time Breakdown

| Phase | Description | Time |
|-------|-------------|------|
| 1 | Project Setup | 4-6h |
| 2 | Foundation Components (Theme, API Client) | 8-10h |
| 3.1-3.3 | Registration Flow (TDD) | 4-5h |
| 3.4 | Login Flow (TDD) | 3-4h |
| 3.5 | Password Reset Flow (TDD) | 2-3h |
| 4 | Protected Routes (TDD) | 4-6h |
| 5 | Testing & QA | 6-8h |
| 6 | Code Quality & Documentation | 2-3h |
| **Total** | | **32-40h** |

---

## References

- **Design Document**: `docs/design/DD-F001-Foundation-Authentication.md` (complete specification, 1340 lines)
- **Frontend Architecture**: `docs/frontend-architecture.md` (tech stack, structure, patterns, 530 lines)
- **Backend API Design**: `docs/api-design.md` (authentication endpoints, lines 112-281)
- **Design Mockups**: `frontent_mockup_images/` (visual reference for layout and styling)
- **TDD Methodology**: `CLAUDE.md` (quality standards, development philosophy)

---

## Deliverables Checklist

Before marking this module as complete, ensure:

- [ ] Next.js 15 project created and configured
- [ ] All dependencies installed (TanStack Query, React Hook Form, Zod, next-themes, Playwright)
- [ ] shadcn/ui initialized with required components
- [ ] Theme toggle implemented and working
- [ ] API client infrastructure in place
- [ ] TanStack Query provider configured
- [ ] RegisterForm component implemented
- [ ] LoginForm component implemented
- [ ] ResetPasswordForm component implemented
- [ ] ProtectedRoute HOC implemented
- [ ] Auth pages created (register, login, reset-password)
- [ ] Dashboard page created (temporary)
- [ ] 25 Playwright tests written and passing
- [ ] Accessibility requirements met (WCAG 2.1 AA)
- [ ] Mobile responsiveness verified
- [ ] Cross-browser testing completed
- [ ] Performance targets met (Lighthouse > 85)
- [ ] TypeScript: No errors
- [ ] ESLint: No warnings
- [ ] Code formatted with Prettier
- [ ] Documentation updated (README.md)

---

**Remember**:
- **TDD is mandatory**: Write tests FIRST, then implementation
- **Match the mockups**: Use `frontent_mockup_images/` as visual reference
- **Quality over speed**: A well-tested, properly implemented module is worth more than a rushed, broken one
- **Mobile-first**: Test responsiveness throughout development
- **Accessibility matters**: Make it usable for everyone

Good luck! 🚀
