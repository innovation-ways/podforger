# DD-F001 Code Review Prompt: Foundation & Authentication Module

## Role & Context

**Elite Code Review Agent** reviewing **Foundation & Authentication Module** for PodForger frontend. Ensure authentication security, TDD compliance, accessibility, mobile responsiveness, and code quality meet PodForger standards.

## Required Reading

1. `docs/design/DD-F001-Foundation-Authentication.md` - Complete specification (1340 lines)
2. `docs/frontend-architecture.md` - Tech stack, structure, design system (530 lines)
3. `docs/prompts/DD-F001-Implementation-Prompt.md` - Implementation guidance
4. `CLAUDE.md` - Quality standards, TDD requirements, frontend guidelines
5. `frontent_mockup_images/` - Design mockups for visual reference

## Review Checklist

### 1. Project Setup & Configuration (15 min)

**Next.js 15 Configuration**:
- [ ] `package.json`: Next.js 15+, React 19+, TypeScript 5.3+ installed
- [ ] `package.json`: Dependencies installed (react-query, react-hook-form, zod, next-themes, lucide-react)
- [ ] `package.json`: Dev dependencies (@playwright/test) installed
- [ ] `next.config.js`: Proper configuration
- [ ] `tsconfig.json`: Strict mode enabled, path aliases configured (@/*)
- [ ] `tailwind.config.ts`: Dark mode: ['class'], extended colors for primary/secondary
- [ ] `.env.example`: NEXT_PUBLIC_API_URL documented
- [ ] `.gitignore`: .env*.local included

**shadcn/ui Setup**:
- [ ] `components/ui/button.tsx`: Installed from shadcn/ui
- [ ] `components/ui/input.tsx`: Installed from shadcn/ui
- [ ] `components/ui/label.tsx`: Installed from shadcn/ui
- [ ] `components/ui/card.tsx`: Installed from shadcn/ui
- [ ] `components/ui/toast.tsx`: Installed from shadcn/ui (if used)
- [ ] Components use Tailwind CSS classes, support dark mode

**Playwright Configuration**:
- [ ] `playwright.config.ts`: Test directory set to `./tests/e2e`
- [ ] Projects configured: chromium, Mobile Chrome (minimum)
- [ ] webServer configured (npm run dev, http://localhost:3000)
- [ ] `tests/e2e/` directory exists

**Verification**:
```bash
# Check dependencies
cat package.json | grep -E "(next|react|typescript|@tanstack/react-query|playwright)"

# Expected: All required packages present

# Check TypeScript config
cat tsconfig.json | grep strict

# Expected: "strict": true
```

---

### 2. Theme System (20 min)

**ThemeProvider** (`lib/providers/ThemeProvider.tsx`):
- [ ] Uses next-themes/ThemeProvider
- [ ] Client component ('use client')
- [ ] Accepts ThemeProviderProps

**ThemeToggle Component** (`components/shared/ThemeToggle.tsx`):
- [ ] Client component ('use client')
- [ ] Uses useTheme from next-themes
- [ ] Has data-testid="theme-toggle"
- [ ] Has aria-label="Toggle theme"
- [ ] Uses lucide-react icons (Sun, Moon)
- [ ] Icons animate on theme change (rotate, scale transitions)
- [ ] Button variant="ghost" size="icon"

**Root Layout** (`app/layout.tsx`):
- [ ] Wraps children with ThemeProvider
- [ ] ThemeProvider attribute="class"
- [ ] ThemeProvider defaultTheme="system" enableSystem
- [ ] suppressHydrationWarning on <html> tag
- [ ] Inter font from next/font
- [ ] ThemeToggle visible somewhere (temporary placement OK)

**Tests**:
- [ ] `tests/e2e/theme-toggle.spec.ts`: 3 tests (toggle, persist, system preference)
- [ ] All theme tests passing

**Verification**:
```bash
npx playwright test tests/e2e/theme-toggle.spec.ts

# Expected: 3 tests passing ✅
```

---

### 3. API Client Infrastructure (15 min)

**API Client** (`lib/api/client.ts`):
- [ ] ApiError class extends Error with status, statusText, message
- [ ] apiClient<T> function with generic type support
- [ ] API_BASE_URL from process.env.NEXT_PUBLIC_API_URL
- [ ] credentials: 'include' (sends cookies)
- [ ] Content-Type: 'application/json' header
- [ ] Error handling: Throws ApiError on !response.ok
- [ ] Parses error response: errorData.detail or errorData.message

**API Endpoints** (`lib/api/endpoints.ts`):
- [ ] AUTH_ENDPOINTS object with constants:
  - REGISTER: '/auth/register'
  - LOGIN: '/auth/login'
  - LOGOUT: '/auth/logout'
  - ME: '/auth/me'
  - RESET_PASSWORD: '/auth/reset-password'
- [ ] Uses `as const` for type safety

**API Types** (`lib/api/types.ts`):
- [ ] RegisterRequest: { email, password }
- [ ] LoginRequest: { email, password }
- [ ] ResetPasswordRequest: { email }
- [ ] AuthResponse: { access_token, token_type, user }
- [ ] User: { id, email, full_name, is_active, is_superuser, created_at }
- [ ] All types properly exported

**Verification**:
```typescript
// Test API client compiles
import { apiClient, ApiError } from '@/lib/api/client';
import { AUTH_ENDPOINTS } from '@/lib/api/endpoints';
import type { User } from '@/lib/api/types';

// Expected: No TypeScript errors
```

---

### 4. TanStack Query Setup (10 min)

**QueryProvider** (`lib/providers/QueryProvider.tsx`):
- [ ] Client component ('use client')
- [ ] Creates QueryClient with useState
- [ ] Default options configured (staleTime: 5 * 60 * 1000, retry: 1)
- [ ] Wraps children with QueryClientProvider

**Root Layout Integration**:
- [ ] QueryProvider wraps application content
- [ ] Nested inside ThemeProvider

**Verification**:
```bash
# Check QueryProvider in layout
grep -r "QueryProvider" app/layout.tsx

# Expected: QueryProvider present
```

---

### 5. Validation Schemas (15 min)

**Validation Schemas** (`lib/utils/validation.ts`):
- [ ] registerSchema: email, password, confirmPassword fields
- [ ] Email validation: min 1, valid email format
- [ ] Password validation:
  - Min 8 characters
  - At least one uppercase letter (/[A-Z]/)
  - At least one number (/[0-9]/)
  - At least one special character (/[^A-Za-z0-9]/)
- [ ] Password confirmation validation: refine() checks match
- [ ] loginSchema: email (required, valid format), password (required)
- [ ] resetPasswordSchema: email (required, valid format)

**Verification**:
```typescript
import { registerSchema, loginSchema, resetPasswordSchema } from '@/lib/utils/validation';

// Test password validation
const result = registerSchema.safeParse({
  email: 'test@example.com',
  password: 'weak',
  confirmPassword: 'weak'
});

// Expected: result.success === false, error about password strength
```

---

### 6. Authentication Hooks (20 min)

**File**: `lib/hooks/useAuth.ts`

**useAuth Hook**:
- [ ] Uses useQuery with queryKey: ['auth', 'me']
- [ ] Fetches from AUTH_ENDPOINTS.ME
- [ ] Returns: { user, isAuthenticated, isLoading, error }
- [ ] retry: false (don't retry auth failures)
- [ ] staleTime: 5 * 60 * 1000 (5 minutes)

**useRegister Hook**:
- [ ] Uses useMutation
- [ ] mutationFn: POST to AUTH_ENDPOINTS.REGISTER
- [ ] onSuccess: Sets user in query cache, redirects to /dashboard
- [ ] Uses useRouter from next/navigation

**useLogin Hook**:
- [ ] Uses useMutation
- [ ] mutationFn: POST to AUTH_ENDPOINTS.LOGIN
- [ ] onSuccess: Sets user in query cache, redirects to /dashboard

**useLogout Hook**:
- [ ] Uses useMutation
- [ ] mutationFn: POST to AUTH_ENDPOINTS.LOGOUT
- [ ] onSuccess: Clears query cache, redirects to /login

**useResetPassword Hook**:
- [ ] Uses useMutation
- [ ] mutationFn: POST to AUTH_ENDPOINTS.RESET_PASSWORD
- [ ] No redirect (handled in component)

**Error Handling**:
- [ ] All mutations throw errors on API failure
- [ ] Errors caught in component onError callbacks

**Verification**:
```typescript
// Type check hooks
import { useAuth, useRegister, useLogin, useLogout, useResetPassword } from '@/lib/hooks/useAuth';

// Expected: No TypeScript errors
```

---

### 7. RegisterForm Component (25 min)

**File**: `components/auth/RegisterForm.tsx`

**Component Structure**:
- [ ] Client component ('use client')
- [ ] Uses react-hook-form with zodResolver(registerSchema)
- [ ] Uses useRegister hook
- [ ] TypeScript interface: RegisterFormProps { onSuccess?, onError? }
- [ ] TypeScript interface: RegisterFormData { email, password, confirmPassword }

**Form Fields**:
- [ ] Email input: id="email", data-testid="email-input", type="email"
- [ ] Password input: id="password", data-testid="password-input", type="password"
- [ ] Confirm password input: id="confirmPassword", data-testid="confirm-password-input", type="password"
- [ ] All inputs use {...register('fieldName')}
- [ ] All fields have <Label> with htmlFor

**Validation Display**:
- [ ] Email errors displayed: errors.email?.message
- [ ] Password errors displayed: errors.password?.message
- [ ] Confirm password errors displayed: errors.confirmPassword?.message
- [ ] Errors styled with text-red-500

**Submit Button**:
- [ ] data-testid="register-button"
- [ ] type="submit"
- [ ] w-full className
- [ ] Disabled when registerMutation.isPending
- [ ] Loading text: "Creating account..."
- [ ] Normal text: "Sign Up"

**Error Handling**:
- [ ] onSubmit: try/catch with onSuccess and onError callbacks
- [ ] API errors caught and passed to onError prop

**shadcn/ui Components Used**:
- [ ] Button, Input, Label from @/components/ui

**Verification**:
```bash
npx playwright test tests/e2e/auth-registration.spec.ts

# Expected: 8 tests passing ✅
```

---

### 8. LoginForm Component (20 min)

**File**: `components/auth/LoginForm.tsx`

**Component Structure**:
- [ ] Client component ('use client')
- [ ] Uses react-hook-form with zodResolver(loginSchema)
- [ ] Uses useLogin hook
- [ ] TypeScript interfaces: LoginFormProps, LoginFormData

**Form Fields**:
- [ ] Email input: id="email", data-testid="email-input"
- [ ] Password input: id="password", data-testid="password-input"
- [ ] All inputs have <Label>

**Additional Links**:
- [ ] "Forgot password?" link to /reset-password
- [ ] "Sign up" link to /register

**Submit Button**:
- [ ] data-testid="login-button"
- [ ] Loading text: "Logging in..."
- [ ] Normal text: "Log In"

**Verification**:
```bash
npx playwright test tests/e2e/auth-login.spec.ts

# Expected: 7 tests passing ✅
```

---

### 9. ResetPasswordForm Component (15 min)

**File**: `components/auth/ResetPasswordForm.tsx`

**Component Structure**:
- [ ] Client component ('use client')
- [ ] Uses react-hook-form with zodResolver(resetPasswordSchema)
- [ ] Uses useResetPassword hook
- [ ] useState for submitted state

**Form Fields**:
- [ ] Email input: id="email", data-testid="email-input"

**Submit Button**:
- [ ] data-testid="reset-button"
- [ ] Loading text: "Sending..."
- [ ] Normal text: "Send Reset Link"

**Success State**:
- [ ] After successful submission, shows success message (data-testid="success-message")
- [ ] "Send another email" button to reset form

**Verification**:
```bash
npx playwright test tests/e2e/auth-password-reset.spec.ts

# Expected: 4 tests passing ✅
```

---

### 10. ProtectedRoute Component (15 min)

**File**: `components/auth/ProtectedRoute.tsx`

**Component Structure**:
- [ ] Client component ('use client')
- [ ] Uses useAuth hook
- [ ] Uses useRouter from next/navigation
- [ ] TypeScript interface: ProtectedRouteProps { children }

**Authentication Logic**:
- [ ] useEffect: Redirects to /login if !isAuthenticated and !isLoading
- [ ] Shows LoadingSpinner while isLoading
- [ ] Returns null if !isAuthenticated (will redirect)
- [ ] Renders children if isAuthenticated

**LoadingSpinner**:
- [ ] Shows centered spinner during auth check
- [ ] Full height (h-screen)

**Verification**:
```bash
npx playwright test tests/e2e/protected-routes.spec.ts

# Expected: 3 tests passing ✅
```

---

### 11. Authentication Pages (20 min)

**Auth Layout** (`app/(auth)/layout.tsx`):
- [ ] Route group: (auth) directory
- [ ] Centered layout: flex min-h-screen items-center justify-center
- [ ] Max width container: max-w-md
- [ ] Light/dark background: bg-gray-50 dark:bg-gray-900

**Register Page** (`app/(auth)/register/page.tsx`):
- [ ] Title: "Sign Up" (h1, text-3xl font-bold)
- [ ] Description: "Create your PodForger account"
- [ ] RegisterForm component
- [ ] Link to /login: "Already have an account? Log in"

**Login Page** (`app/(auth)/login/page.tsx`):
- [ ] Title: "Log In" (h1, text-3xl font-bold)
- [ ] Description: "Welcome back to PodForger"
- [ ] LoginForm component

**Reset Password Page** (`app/(auth)/reset-password/page.tsx`):
- [ ] Title: "Reset Password" (h1, text-3xl font-bold)
- [ ] Description: "Enter your email to receive a reset link"
- [ ] ResetPasswordForm component
- [ ] Link to /login: "Remember your password? Log in"

**Verification**:
```bash
# Start dev server
npm run dev

# Manually verify:
# - http://localhost:3000/register
# - http://localhost:3000/login
# - http://localhost:3000/reset-password
```

---

### 12. Dashboard Layout & Page (15 min)

**Dashboard Layout** (`app/(dashboard)/layout.tsx`):
- [ ] Route group: (dashboard) directory
- [ ] Wraps children with <ProtectedRoute>

**Dashboard Page** (`app/(dashboard)/dashboard/page.tsx`):
- [ ] Client component ('use client')
- [ ] Uses useAuth to get user
- [ ] Uses useLogout for logout button
- [ ] Heading: "Hello, {user email}" (h1, text-3xl font-bold)
- [ ] Welcome message: "Welcome to your PodForger dashboard!"
- [ ] Logout button with onClick handler

**Verification**:
```bash
# Visit dashboard (should redirect to login if not authenticated)
# After login, should show dashboard with user greeting
```

---

### 13. Design System Compliance (20 min)

**Color Palette** (matches mockups):
- [ ] Primary color: #6366F1 (indigo/purple) in light mode
- [ ] Primary dark: #818CF8 in dark mode
- [ ] Secondary: #3B82F6 (blue)
- [ ] Background light: #F9FAFB (gray-50)
- [ ] Background dark: #111827 (gray-900)

**Typography**:
- [ ] Font family: Inter (from next/font)
- [ ] Headings: Bold (font-bold), large sizes (text-3xl)
- [ ] Body: Regular weight, readable size

**Component Styling** (matches mockups):
- [ ] Buttons: Purple/indigo primary, rounded, proper padding
- [ ] Inputs: Border, rounded, focus ring, dark mode compatible
- [ ] Cards: White/dark background, shadow, rounded corners
- [ ] Forms: Proper spacing, clear labels

**Responsive Design**:
- [ ] Mobile-first approach (default styles for mobile)
- [ ] Breakpoints: sm:, md:, lg:, xl:
- [ ] Touch targets: Buttons min 44x44px on mobile

**Verification**:
```bash
# Compare with mockups
open frontent_mockup_images/draft_light_landing_Page.png
open frontent_mockup_images/draft_dark_landing_page.png

# Visual check:
# - Colors match
# - Layout similar
# - Components styled consistently
```

---

### 14. Accessibility (WCAG 2.1 AA) (25 min)

**Keyboard Navigation**:
- [ ] All interactive elements focusable with Tab
- [ ] Forms submittable with Enter
- [ ] Focus indicators visible (outline or ring)
- [ ] Tab order logical (top to bottom, left to right)

**ARIA Labels & Roles**:
- [ ] ThemeToggle: aria-label="Toggle theme"
- [ ] LoadingSpinner: role="status", aria-label="Loading"
- [ ] Form inputs: Associated with <Label> (htmlFor matches id)
- [ ] Error messages: aria-describedby linking to errors
- [ ] Buttons: Descriptive text or aria-label

**Color Contrast**:
- [ ] Text: 4.5:1 ratio (WCAG AA)
- [ ] UI elements: 3:1 ratio
- [ ] Error text: Red with sufficient contrast
- [ ] Links: Distinguishable from body text

**Screen Reader Support**:
- [ ] Form labels read correctly
- [ ] Error messages announced
- [ ] Loading states announced
- [ ] Success messages announced

**Manual Testing**:
```bash
# Keyboard navigation test:
# 1. Tab through all forms
# 2. Submit with Enter
# 3. Verify focus indicators

# Screen reader test (optional):
# Use NVDA (Windows), JAWS, or VoiceOver (Mac)
# Navigate through forms and verify labels
```

**Playwright Accessibility Tests**:
- [ ] Run: `npx playwright test --grep accessibility`
- [ ] Or add axe-core integration (optional)

**Verification**:
```bash
# Install axe-playwright (optional)
npm install -D @axe-core/playwright

# Run accessibility tests in Playwright
npx playwright test --grep @a11y
```

---

### 15. Mobile Responsiveness (20 min)

**Viewport Testing**:
- [ ] Mobile: 375px (iPhone SE)
- [ ] Mobile: 414px (iPhone Pro Max)
- [ ] Tablet: 768px (iPad)
- [ ] Desktop: 1024px+

**Mobile-Specific Checks**:
- [ ] Forms usable on mobile (inputs large enough)
- [ ] Buttons touchable (min 44x44px)
- [ ] Text readable without zoom (min 16px font size)
- [ ] No horizontal scrolling
- [ ] Virtual keyboard doesn't break layout

**Playwright Mobile Tests**:
- [ ] Configured project: "Mobile Chrome" with Pixel 5 device
- [ ] Tests run on mobile viewport
- [ ] Registration test passes on mobile

**Manual Testing**:
```bash
# Test on actual device or Chrome DevTools
# 1. Toggle device toolbar in DevTools
# 2. Select iPhone SE (375x667)
# 3. Test all forms:
#    - Register
#    - Login
#    - Password reset
# 4. Verify:
#    - Inputs tappable
#    - Buttons large enough
#    - Text readable
#    - Layout doesn't break
```

**Verification**:
```bash
npx playwright test --project="Mobile Chrome"

# Expected: All tests passing on mobile viewport ✅
```

---

### 16. Cross-Browser Testing (15 min)

**Browsers to Test**:
- [ ] Chromium (primary)
- [ ] Firefox
- [ ] WebKit (Safari)

**Playwright Configuration**:
- [ ] playwright.config.ts has projects for each browser
- [ ] All tests passing on Chromium
- [ ] All tests passing on Firefox (optional but recommended)
- [ ] All tests passing on WebKit (optional but recommended)

**Browser-Specific Issues to Check**:
- [ ] Date/time inputs render correctly
- [ ] CSS animations work
- [ ] Form validation displays properly
- [ ] Cookies/JWT storage works

**Verification**:
```bash
# Test all browsers
npx playwright test --project=chromium
npx playwright test --project=firefox
npx playwright test --project=webkit

# Expected: All tests passing on all browsers ✅
```

---

### 17. Performance (20 min)

**Build & Production**:
- [ ] `npm run build` succeeds with no errors
- [ ] `npm start` runs production server
- [ ] No console errors in production

**Lighthouse Audit**:
- [ ] Performance score > 85
- [ ] Accessibility score: 100
- [ ] Best Practices score > 90
- [ ] SEO score > 85 (landing page)

**Core Web Vitals**:
- [ ] Largest Contentful Paint (LCP) < 2.5s
- [ ] First Input Delay (FID) < 100ms
- [ ] Cumulative Layout Shift (CLS) < 0.1

**Bundle Size**:
- [ ] Initial page load < 200KB (gzipped)
- [ ] No unnecessary dependencies

**Optimization Checks**:
- [ ] Images optimized with next/image (none in Module 1 yet)
- [ ] Fonts optimized with next/font (Inter loaded)
- [ ] Code splitting via Next.js App Router
- [ ] No blocking resources

**Verification**:
```bash
# Build production
npm run build

# Check build output
# Expected: No warnings, reasonable bundle sizes

# Start production server
npm start

# Run Lighthouse
npx lighthouse http://localhost:3000 --view

# Check Core Web Vitals:
# - LCP < 2.5s ✅
# - FID < 100ms ✅
# - CLS < 0.1 ✅
```

---

### 18. Security (20 min)

**Authentication Security**:
- [ ] JWT tokens stored in httpOnly cookies (not localStorage)
- [ ] credentials: 'include' in API calls (sends cookies)
- [ ] CSRF protection handled by backend
- [ ] No sensitive data in client-side code

**Input Validation**:
- [ ] Zod schemas validate all inputs client-side
- [ ] Backend must also validate (never trust client)
- [ ] Password strength enforced (min 8, uppercase, number, special)
- [ ] Email format validated

**XSS Prevention**:
- [ ] React escapes strings by default
- [ ] No dangerouslySetInnerHTML used (OK if justified)
- [ ] User input sanitized before display

**Secrets Management**:
- [ ] `.env.local` not committed to git (.gitignore)
- [ ] `.env.example` documents required variables
- [ ] API_URL only in NEXT_PUBLIC_API_URL (safe to expose)
- [ ] No API keys or secrets in client code

**Common Vulnerabilities Check**:
- [ ] No `eval()` or `Function()` constructor
- [ ] No inline event handlers (onClick in JSX is safe)
- [ ] No third-party scripts without integrity checks

**Verification**:
```bash
# Check .gitignore
cat .gitignore | grep "\.env.*\.local"

# Expected: .env*.local present

# Check for secrets
grep -r "API_KEY\|SECRET\|PASSWORD" --exclude-dir=node_modules .

# Expected: No hardcoded secrets
```

---

### 19. Code Quality (25 min)

**TypeScript**:
- [ ] All functions have return types
- [ ] All parameters have types
- [ ] No `any` types (except justified with comment)
- [ ] Interfaces/types for all props
- [ ] No TypeScript errors

**Component Quality**:
- [ ] Client components marked with 'use client'
- [ ] Server components by default (no directive)
- [ ] Proper prop destructuring
- [ ] Consistent naming (camelCase)

**Code Organization**:
- [ ] Components in appropriate directories (auth/, shared/, ui/)
- [ ] Hooks in lib/hooks/
- [ ] API client in lib/api/
- [ ] Utils in lib/utils/
- [ ] No duplicate code (DRY principle)

**Comments & Documentation**:
- [ ] Complex logic has explanatory comments
- [ ] No TODO comments (or tracked in issues)
- [ ] No commented-out code
- [ ] TypeScript interfaces serve as documentation

**Linting & Formatting**:
- [ ] `npm run lint`: No errors
- [ ] `npx prettier --check .`: All files formatted
- [ ] Consistent code style throughout

**Verification**:
```bash
# TypeScript check
npx tsc --noEmit

# Expected: No errors

# ESLint
npm run lint

# Expected: No errors

# Prettier check
npx prettier --check .

# Expected: All files formatted
```

---

### 20. Testing Coverage (30 min)

**Playwright E2E Tests**:
- [ ] `tests/e2e/theme-toggle.spec.ts`: 3 tests
- [ ] `tests/e2e/auth-registration.spec.ts`: 8 tests
- [ ] `tests/e2e/auth-login.spec.ts`: 7 tests
- [ ] `tests/e2e/auth-password-reset.spec.ts`: 4 tests
- [ ] `tests/e2e/protected-routes.spec.ts`: 3 tests
- [ ] **Total: 25 tests**

**Test Quality**:
- [ ] All tests use data-testid for selectors (not brittle CSS selectors)
- [ ] Tests cover happy paths
- [ ] Tests cover error scenarios (validation errors, API errors)
- [ ] Tests cover edge cases (keyboard navigation, mobile viewport)
- [ ] No skipped tests (@skip, test.only)
- [ ] No flaky tests (tests consistently pass)

**Test Execution**:
- [ ] All tests passing on Chromium
- [ ] All tests passing on Mobile Chrome
- [ ] Tests run in CI/CD (optional for Module 1)

**Coverage Analysis**:
- [ ] All user flows tested (register, login, reset password)
- [ ] All form validations tested
- [ ] Protected routes tested
- [ ] Theme toggle tested
- [ ] Keyboard navigation tested
- [ ] Mobile responsiveness tested

**Verification**:
```bash
# Run all tests
npx playwright test

# Expected output:
# ✅ theme-toggle.spec.ts: 3 passed
# ✅ auth-registration.spec.ts: 8 passed
# ✅ auth-login.spec.ts: 7 passed
# ✅ auth-password-reset.spec.ts: 4 passed
# ✅ protected-routes.spec.ts: 3 passed
# Total: 25 tests, 25 passed ✅

# Show test report
npx playwright show-report
```

---

### 21. Documentation (15 min)

**README.md** (in frontend/ directory):
- [ ] Project description
- [ ] Setup instructions (Node.js version, npm install)
- [ ] Environment variables documented
- [ ] Development commands (npm run dev, build, start)
- [ ] Testing commands (npx playwright test)
- [ ] Project structure explained

**Environment Variables**:
- [ ] `.env.example`: Documents NEXT_PUBLIC_API_URL
- [ ] Comments explain what each variable is for

**Code Comments**:
- [ ] Complex logic has explanatory comments
- [ ] Component purposes documented (JSDoc or inline)
- [ ] No misleading or outdated comments

**Verification**:
```bash
# Check README exists
ls frontend/README.md

# Check .env.example exists
ls frontend/.env.example

# Expected: Both files present
```

---

## Review Process

### Automated Checks

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies (if not already done)
npm install

# Run TypeScript check
npx tsc --noEmit
# Expected: No errors ✅

# Run ESLint
npm run lint
# Expected: No errors ✅

# Run Prettier check
npx prettier --check .
# Expected: All files formatted ✅

# Run all Playwright tests
npx playwright test
# Expected: 25 tests passing ✅

# Build production
npm run build
# Expected: Build succeeds ✅
```

### Functional Testing

```bash
# Start development server
npm run dev

# Test 1: Registration Flow
# 1. Visit http://localhost:3000/register
# 2. Fill form: email, password, confirm password
# 3. Submit
# Expected: Redirect to /dashboard ✅

# Test 2: Login Flow
# 1. Visit http://localhost:3000/login
# 2. Fill form: email, password
# 3. Submit
# Expected: Redirect to /dashboard ✅

# Test 3: Password Reset Flow
# 1. Visit http://localhost:3000/reset-password
# 2. Fill form: email
# 3. Submit
# Expected: Success message displayed ✅

# Test 4: Protected Routes
# 1. Visit http://localhost:3000/dashboard (without login)
# Expected: Redirect to /login ✅

# Test 5: Theme Toggle
# 1. Visit any page
# 2. Click theme toggle button
# Expected: Theme switches between light/dark ✅
```

### Manual Testing

**Accessibility**:
- [ ] Keyboard navigation: Tab through all forms, submit with Enter
- [ ] Focus indicators: Visible on all interactive elements
- [ ] Screen reader: Test with NVDA/VoiceOver (optional)

**Mobile**:
- [ ] Test on iPhone SE (375px) in DevTools
- [ ] Test on iPad (768px) in DevTools
- [ ] Verify forms usable, buttons tappable

**Cross-Browser**:
- [ ] Test in Chrome/Chromium
- [ ] Test in Firefox (optional)
- [ ] Test in Safari (optional via Playwright WebKit)

---

## Success Criteria

**All checks must pass**:

1. ✅ Project setup complete (Next.js 15, TypeScript, Tailwind, shadcn/ui, Playwright)
2. ✅ Theme system working (toggle, persist, system preference)
3. ✅ API client infrastructure in place
4. ✅ TanStack Query configured
5. ✅ Validation schemas implemented (Zod)
6. ✅ Authentication hooks implemented (useAuth, useRegister, useLogin, useLogout, useResetPassword)
7. ✅ RegisterForm component working
8. ✅ LoginForm component working
9. ✅ ResetPasswordForm component working
10. ✅ ProtectedRoute HOC working
11. ✅ Auth pages created (register, login, reset-password)
12. ✅ Dashboard page created (temporary)
13. ✅ 25 Playwright tests passing
14. ✅ Design matches mockups (colors, layout, styling)
15. ✅ WCAG 2.1 AA accessibility compliant
16. ✅ Mobile responsive (375px, 768px, 1024px+)
17. ✅ Cross-browser compatible (Chromium, Firefox, WebKit)
18. ✅ Performance targets met (Lighthouse > 85)
19. ✅ Security requirements met (JWT in httpOnly cookies, input validation)
20. ✅ Code quality standards met (TypeScript, ESLint, Prettier)
21. ✅ Documentation complete (README.md, .env.example)

---

## Common Issues to Check

### Critical Issues (Must Fix)

- [ ] Missing authentication checks in API calls
- [ ] JWT tokens in localStorage (should be httpOnly cookies)
- [ ] Missing input validation (Zod schemas)
- [ ] Tests not passing
- [ ] TypeScript errors
- [ ] Missing data-testid attributes (breaks Playwright tests)
- [ ] Accessibility violations (missing labels, aria-labels)
- [ ] Mobile layout broken (horizontal scrolling, tiny buttons)

### Important Issues (Should Fix)

- [ ] Design doesn't match mockups (colors, layout)
- [ ] Missing error handling in forms
- [ ] Missing loading states
- [ ] Inconsistent naming conventions
- [ ] Missing dark mode support in components
- [ ] Poor mobile experience (small touch targets)
- [ ] Slow performance (Lighthouse < 85)

### Nice-to-Have Improvements

- [ ] Could add password strength indicator
- [ ] Could add "Remember me" option
- [ ] Could improve error messages
- [ ] Could add animations/transitions
- [ ] Could optimize bundle size further

---

## Report Generation

**CRITICAL**: Write a comprehensive code review report to:

`docs/reports/DD-F001-CODE-REVIEW-REPORT.md`

### Report Structure

```markdown
# DD-F001 Code Review Report: Foundation & Authentication Module

**Review Date**: [Date]
**Reviewer**: [Your Name/AI Agent]
**Status**: [PASS / PASS WITH MINOR ISSUES / FAIL]

## Executive Summary

[Brief overview of review findings]

## Automated Checks

### TypeScript
- Status: [PASS/FAIL]
- Issues: [List any errors]

### ESLint
- Status: [PASS/FAIL]
- Warnings: [List any warnings]

### Prettier
- Status: [PASS/FAIL]

### Playwright Tests
- Total Tests: 25
- Passed: [N]
- Failed: [N]
- Status: [PASS/FAIL]

## Component Review

[For each component, list:]
- Component: [Name]
- Status: [PASS/FAIL]
- Issues Found: [List]
- Recommendations: [List]

## Quality Assessment

### Functional Requirements
- [x] User registration: PASS
- [x] User login: PASS
- [x] Password reset: PASS
- [x] Protected routes: PASS
- [x] Theme toggle: PASS

### Non-Functional Requirements
- [x] Accessibility (WCAG 2.1 AA): PASS
- [x] Mobile responsiveness: PASS
- [x] Cross-browser compatibility: PASS
- [x] Performance (Lighthouse > 85): PASS
- [x] Security: PASS

## Issues Found

### Critical (Must Fix Before Approval)
1. [Issue description]
   - Location: [file:line]
   - Impact: [Description]
   - Fix: [Recommendation]

### Important (Should Fix)
1. [Issue description]
   - Location: [file:line]
   - Recommendation: [Suggestion]

### Minor (Nice to Have)
1. [Issue description]
   - Suggestion: [Optional improvement]

## Recommendations

1. [Overall recommendation 1]
2. [Overall recommendation 2]
3. [Overall recommendation 3]

## Approval Decision

- [ ] **APPROVED**: Ready for merge
- [ ] **APPROVED WITH MINOR FIXES**: Can merge after addressing minor issues
- [ ] **REJECTED**: Must fix critical issues before re-review

**Reviewer Signature**: [Name/Agent]
**Date**: [Date]
```

---

## Review Timeline

**Total Time**: 6-8 hours

| Section | Time |
|---------|------|
| Project Setup Review | 15 min |
| Theme System | 20 min |
| API Client | 15 min |
| TanStack Query | 10 min |
| Validation Schemas | 15 min |
| Authentication Hooks | 20 min |
| RegisterForm | 25 min |
| LoginForm | 20 min |
| ResetPasswordForm | 15 min |
| ProtectedRoute | 15 min |
| Auth Pages | 20 min |
| Dashboard | 15 min |
| Design System Compliance | 20 min |
| Accessibility | 25 min |
| Mobile Responsiveness | 20 min |
| Cross-Browser Testing | 15 min |
| Performance | 20 min |
| Security | 20 min |
| Code Quality | 25 min |
| Testing Coverage | 30 min |
| Documentation | 15 min |
| Report Writing | 30 min |

---

## References

- **Design Document**: `docs/design/DD-F001-Foundation-Authentication.md`
- **Implementation Prompt**: `docs/prompts/DD-F001-Implementation-Prompt.md`
- **Frontend Architecture**: `docs/frontend-architecture.md`
- **Quality Standards**: `CLAUDE.md`
- **Design Mockups**: `frontent_mockup_images/`

---

**Review Mindset**: Look for quality, security, accessibility, and correctness. Flag issues clearly but constructively. The goal is production-ready code that meets all acceptance criteria with 100% test coverage.

**Remember**: Module 1 is the FOUNDATION for all future modules. Any issues here will compound in later modules. Be thorough!
