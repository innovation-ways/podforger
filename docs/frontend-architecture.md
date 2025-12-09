# Frontend Architecture

## Overview

PodForger's frontend is a modern, mobile-first web application built with **Next.js 16**, **React 19**, and **TypeScript**. The architecture emphasizes developer experience, maintainability, and accessibility while providing a seamless user experience for AI-powered podcast creation.

**Status**: Phase 2 - 90% Complete, Backend Integration Functional
**Design Document References**: DD-F001 through DD-F007, DD-F080 through DD-F085
**Last Updated**: 2025-12-09

### Implementation Summary

**Total Progress**:
- ✅ **88 UI Components** implemented
- ✅ **27 Page Files** with full routing
- ✅ **112 Frontend Test Files** (47 E2E + unit tests)
- ✅ All core modules (DD-F001 through DD-F007) complete
- ✅ Recent features (F080-F085) implemented:
  - F080: Feedback system UI
  - F082: Annual subscription billing toggle
  - F083: Public library and subscriptions
  - F084: Minute packages purchase flow
- ✅ Backend API integration working
- ✅ Authentication: NextAuth.js with httpOnly cookies (F070 migration complete)

### Module Implementation Status

**✅ Module 1 (DD-F001)**: Foundation & Authentication
- Status: COMPLETE (F070 migration)
- Components: Authentication UI, protected routes, NextAuth.js integration
- Tests: E2E authentication flows
- Features: Credentials provider, Google OAuth, httpOnly cookie sessions

**✅ Module 2 (DD-F002)**: Landing Page & Navigation
- Status: COMPLETE
- Components: Landing page, navigation, layout components
- Tests: Comprehensive E2E coverage

**✅ Module 3 (DD-F003)**: User Dashboard
- Status: COMPLETE
- Components: Dashboard, podcast list, episode management
- Connected to backend APIs

**✅ Module 4 (DD-F004)**: Podcast Creation Wizard
- Status: COMPLETE
- Components: 5-step wizard, cover image upload, caster selection
- Full backend integration

**✅ Module 5 (DD-F005)**: Admin Dashboard
- Status: COMPLETE
- Components: React Admin with 12+ resources
- Full CRUD operations via API

**✅ Module 6 (DD-F006)**: Episode Detail & Audio Player
- Status: COMPLETE
- Components: Episode detail page, unified audio player
- Real audio URLs from backend

**✅ Module 7 (DD-F007)**: Settings & Profile
- Status: COMPLETE
- Components: Settings page (~1000 lines), user preferences
- Backend integration complete

**✅ Recent Additions (F080-F085)**:
- F080: Feedback button, form, modal components
- F082: Billing interval toggle (monthly/annual)
- F083: Library tabs, subscribe button, podcast cards
- F084: Package selector, package cards
- F085: TTS provider selection

---

## Technology Stack

### Core Framework
- **Next.js 16** (App Router) ✅ IMPLEMENTED
  - Server-side rendering (SSR) for SEO
  - Static site generation (SSG) for marketing pages
  - API routes for Backend-for-Frontend (BFF) pattern
  - Built-in optimization (images, fonts, code splitting)

- **React 19** ✅ IMPLEMENTED
  - Latest features: Server Components, Actions
  - Concurrent rendering for smooth UX
  - Suspense boundaries for loading states

- **TypeScript 5.6+** ✅ IMPLEMENTED
  - Strict mode enabled
  - Type-safe API contracts
  - IntelliSense for better DX

### UI & Styling
- **Tailwind CSS 4.0** ✅ IMPLEMENTED
  - Utility-first CSS framework
  - Mobile-first responsive design
  - Custom design system tokens
  - Built-in dark mode support

- **shadcn/ui**
  - Accessible component library (Radix UI primitives)
  - Copy-paste components (not npm package)
  - Customizable with Tailwind
  - Consistent with mockup designs

### State Management
- **TanStack Query v5** (React Query)
  - Server state management
  - Automatic caching and invalidation
  - Optimistic updates
  - Polling for async operations
  - Request deduplication

- **Zustand** (if needed for complex client state)
  - Simple global state management
  - TypeScript-first
  - Minimal boilerplate

### Forms & Validation
- **React Hook Form**
  - Performant (uncontrolled inputs)
  - Easy validation integration
  - Great TypeScript support

- **Zod**
  - Type-safe schema validation
  - Runtime type checking
  - Matches backend validation rules

### Authentication
- **NextAuth.js v5** (F070 Migration Complete)
  - JWT tokens stored in httpOnly cookies (XSS-safe)
  - Credentials provider for email/password (via FastAPI backend)
  - Google OAuth provider support
  - 30-day session expiration
  - Protected routes via NextAuth middleware
  - `getServerSession` for server components
  - `useSession` hook for client components

### Testing
- **Playwright**
  - End-to-end browser testing
  - Visual regression testing
  - Accessibility testing
  - Cross-browser support (Chromium, Firefox, WebKit)

- **Testing Library** (unit/integration)
  - Component testing
  - User-centric queries
  - Async utilities

### Development Tools
- **ESLint + Prettier**
  - Code linting and formatting
  - Consistent code style
  - Pre-commit hooks with Husky

- **TypeScript ESLint**
  - Type-aware linting rules

---

## Project Structure

```
frontend/
├── app/                          # Next.js App Router (routes)
│   ├── (auth)/                   # Auth group (shared layout)
│   │   ├── login/
│   │   ├── register/
│   │   └── reset-password/
│   ├── (dashboard)/              # Authenticated group (shared layout)
│   │   ├── dashboard/            # User dashboard home
│   │   ├── podcasts/             # My Podcasts list
│   │   │   ├── [id]/            # Podcast detail
│   │   │   └── new/             # Create podcast wizard
│   │   ├── episodes/
│   │   │   └── [id]/            # Episode detail
│   │   └── settings/             # User settings
│   ├── (marketing)/              # Public group (marketing layout)
│   │   ├── page.tsx             # Landing page (/)
│   │   ├── library/             # Public podcast discovery
│   │   ├── pricing/
│   │   └── features/
│   ├── api/                      # API routes (BFF pattern)
│   │   └── auth/                # NextAuth handlers
│   ├── layout.tsx               # Root layout
│   └── globals.css              # Global styles
│
├── components/                   # Reusable UI components
│   ├── ui/                      # shadcn/ui components
│   │   ├── button.tsx
│   │   ├── input.tsx
│   │   ├── card.tsx
│   │   ├── dialog.tsx
│   │   └── ...
│   ├── auth/                    # Auth-specific components
│   │   ├── LoginForm.tsx
│   │   ├── RegisterForm.tsx
│   │   └── ProtectedRoute.tsx
│   ├── podcasts/                # Podcast-specific components
│   │   ├── PodcastCard.tsx
│   │   ├── PodcastWizard.tsx
│   │   └── PodcastList.tsx
│   ├── episodes/                # Episode-specific components
│   │   ├── AudioPlayer.tsx
│   │   ├── EpisodeCard.tsx
│   │   └── SegmentList.tsx
│   ├── layout/                  # Layout components
│   │   ├── Header.tsx
│   │   ├── Sidebar.tsx
│   │   └── Footer.tsx
│   └── shared/                  # Shared utility components
│       ├── LoadingSpinner.tsx
│       ├── ErrorBoundary.tsx
│       └── ThemeToggle.tsx
│
├── lib/                         # Utility libraries
│   ├── api/                     # API client
│   │   ├── client.ts            # Fetch wrapper with auth
│   │   ├── endpoints.ts         # API endpoint definitions
│   │   └── types.ts             # API request/response types
│   ├── hooks/                   # Custom React hooks
│   │   ├── useAuth.ts           # Authentication hooks
│   │   ├── usePodcasts.ts       # Podcast CRUD hooks
│   │   └── useEpisodes.ts       # Episode hooks
│   ├── utils/                   # Helper functions
│   │   ├── format.ts            # Date, duration formatting
│   │   ├── validation.ts        # Zod schemas
│   │   └── constants.ts         # App constants
│   └── providers/               # Context providers
│       ├── QueryProvider.tsx    # TanStack Query setup
│       └── ThemeProvider.tsx    # Theme context
│
├── public/                      # Static assets
│   ├── images/
│   ├── icons/
│   └── fonts/
│
├── tests/                       # Test files
│   ├── e2e/                     # Playwright E2E tests
│   │   ├── auth.spec.ts
│   │   ├── podcasts.spec.ts
│   │   └── episodes.spec.ts
│   ├── integration/             # Component integration tests
│   └── fixtures/                # Test data
│
├── .env.local                   # Environment variables (gitignored)
├── .env.example                 # Example env file
├── next.config.js               # Next.js configuration
├── tailwind.config.ts           # Tailwind configuration
├── tsconfig.json                # TypeScript configuration
├── playwright.config.ts         # Playwright configuration
└── package.json                 # Dependencies

```

---

## Application Pages & Routes

### Public Pages (Unauthenticated)

| Route | Page | Description | DD Reference |
|-------|------|-------------|--------------|
| `/` | Landing Page | Marketing homepage with features, pricing, sample podcasts | DD-F002 |
| `/library` | Public Library | Browse public podcasts with search/filter | DD-F002 |
| `/pricing` | Pricing | Subscription plans and pricing details | DD-F002 |
| `/features` | Features | Detailed feature explanations | DD-F002 |
| `/login` | Login | User authentication | DD-F001 |
| `/register` | Register | New user signup | DD-F001 |
| `/reset-password` | Reset Password | Password recovery flow | DD-F001 |

### Authenticated Pages (User Dashboard)

| Route | Page | Description | DD Reference |
|-------|------|-------------|--------------|
| `/dashboard` | User Dashboard | Overview with next scheduled podcast, usage metrics, recent episodes | DD-F003 |
| `/podcasts` | My Podcasts | List of user's podcasts with search/filter/sort | DD-F004 |
| `/podcasts/new` | Create Podcast | 3-step wizard (Details → Customization → Scheduling) | DD-F004 |
| `/podcasts/[id]` | Podcast Detail | View/edit podcast configuration | DD-F004 |
| `/episodes/[id]` | Episode Detail | Episode segments, audio player, script viewer | DD-F005 |
| `/settings` | Settings | Profile, preferences, subscription management | DD-F006 |

### Admin Pages (Separate Application)

| Route | Page | Description | DD Reference |
|-------|------|-------------|--------------|
| `/admin` | Admin Dashboard | React-Admin dashboard for system monitoring | DD-F007 |
| `/admin/jobs` | Job Management | Launch jobs, view status, handle errors | DD-F007 |
| `/admin/users` | User Management | User administration | DD-F007 |
| `/admin/config` | Configuration | System configuration management | DD-F007 |

---

## Design System

**IMPORTANT**: All frontend development should reference the mockup images in `frontent_mockup_images/` for visual design guidance. The general layout, navigation structure, color scheme, and component styling should match these mockups.

### Color Palette

Based on mockups, PodForger uses a purple/blue accent color scheme:

**Light Mode:**
- Primary: `#6366F1` (Indigo/Purple)
- Secondary: `#3B82F6` (Blue)
- Background: `#F9FAFB` (Light gray)
- Surface: `#FFFFFF` (White)
- Text Primary: `#111827` (Dark gray)
- Text Secondary: `#6B7280` (Medium gray)

**Dark Mode:**
- Primary: `#818CF8` (Lighter indigo)
- Secondary: `#60A5FA` (Lighter blue)
- Background: `#111827` (Dark gray)
- Surface: `#1F2937` (Medium dark)
- Text Primary: `#F9FAFB` (Light gray)
- Text Secondary: `#9CA3AF` (Medium light)

**Status Colors:**
- Success: `#10B981` (Green)
- Warning: `#F59E0B` (Orange/Yellow)
- Error: `#EF4444` (Red)
- Info: `#3B82F6` (Blue)

### Typography

- **Font Family**: Inter (via next/font)
- **Headings**: Bold (700), tracking tight
- **Body**: Regular (400), line-height 1.5
- **Captions**: Medium (500), smaller size

### Spacing Scale

Following Tailwind's default spacing scale (4px base):
- xs: 0.5rem (8px)
- sm: 0.75rem (12px)
- md: 1rem (16px)
- lg: 1.5rem (24px)
- xl: 2rem (32px)
- 2xl: 3rem (48px)

### Component Patterns

**Cards:**
- White background (dark mode: dark gray)
- Subtle shadow
- Rounded corners (8px)
- Padding: 1.5rem

**Buttons:**
- Primary: Purple/indigo fill
- Secondary: Outlined
- Ghost: Transparent with hover
- Sizes: sm, md, lg
- Full rounded corners

**Status Badges:**
- Pill-shaped (fully rounded)
- Colored backgrounds with matching text
- Small padding (0.25rem x 0.75rem)

---

## API Integration Strategy

⚠️ **CURRENT STATUS**: NOT IMPLEMENTED - Frontend uses mock data
⏸️ **PENDING**: Backend integration work (1-2 weeks estimated)
✅ **AVAILABLE**: 197 backend API endpoints ready for integration

### Backend API Communication

**Base URL:** Configured via environment variable
- Development: `http://localhost:8000/api/v1` (backend running, not connected)
- Production: `https://api.podforger.com/api/v1`

**Backend Implementation Status**:
- ✅ 197 API endpoints implemented and tested
- ✅ Authentication system complete (FastAPI-Users, JWT, RBAC)
- ✅ 38 service classes covering all business logic
- ✅ OpenAPI documentation available at `http://localhost:8000/docs`
- ⏸️ Frontend NOT connected - still using mock data

**Authentication:**
- JWT tokens stored in httpOnly cookies (managed by NextAuth.js) - **NOT CONNECTED**
- Token refresh handled automatically - **NOT IMPLEMENTED**
- Authorization header: `Bearer {token}` - **NOT IMPLEMENTED**

**API Client Pattern:**
```typescript
// lib/api/client.ts
export async function apiClient<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const baseURL = process.env.NEXT_PUBLIC_API_URL;
  const response = await fetch(`${baseURL}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    credentials: 'include', // Send cookies
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }

  return response.json();
}
```

### TanStack Query Integration

**Query Keys Convention:**
```typescript
// lib/hooks/queryKeys.ts
export const queryKeys = {
  podcasts: {
    all: ['podcasts'] as const,
    lists: () => [...queryKeys.podcasts.all, 'list'] as const,
    detail: (id: number) => [...queryKeys.podcasts.all, 'detail', id] as const,
  },
  episodes: {
    all: ['episodes'] as const,
    lists: () => [...queryKeys.episodes.all, 'list'] as const,
    detail: (id: number) => [...queryKeys.episodes.all, 'detail', id] as const,
  },
};
```

**Hook Pattern:**
```typescript
// lib/hooks/usePodcasts.ts
export function usePodcasts() {
  return useQuery({
    queryKey: queryKeys.podcasts.lists(),
    queryFn: () => apiClient<Podcast[]>('/podcasts'),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useCreatePodcast() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreatePodcastRequest) =>
      apiClient<Podcast>('/podcasts', {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    onSuccess: () => {
      // Invalidate podcasts list to refetch
      queryClient.invalidateQueries({ queryKey: queryKeys.podcasts.lists() });
    },
  });
}
```

### Polling for Async Operations

For episode generation and TTS jobs, use polling:

```typescript
export function useEpisodeStatus(episodeId: number) {
  return useQuery({
    queryKey: queryKeys.episodes.detail(episodeId),
    queryFn: () => apiClient<Episode>(`/episodes/${episodeId}`),
    refetchInterval: (data) => {
      // Poll every 5 seconds while generating
      const isGenerating = ['generating_content', 'generating_topics',
                            'writing_script', 'generating_audio'].includes(data?.status);
      return isGenerating ? 5000 : false;
    },
  });
}
```

---

## Responsive Design Strategy

### Mobile-First Approach

**Breakpoints** (Tailwind defaults):
- `sm`: 640px (mobile landscape, small tablets)
- `md`: 768px (tablets)
- `lg`: 1024px (laptops, small desktops)
- `xl`: 1280px (desktops)
- `2xl`: 1536px (large desktops)

**Design Priority:**
1. Mobile (320px - 640px): Primary focus
2. Tablet (640px - 1024px): Optimize layout
3. Desktop (1024px+): Full features

**Layout Patterns:**
- **Mobile**: Single column, collapsible sidebar (hamburger menu)
- **Tablet**: Two columns where appropriate, persistent sidebar
- **Desktop**: Multi-column, full sidebar navigation

### Accessibility (WCAG 2.1 AA Compliance)

**Requirements:**
- ✅ Semantic HTML5 elements
- ✅ ARIA labels and roles
- ✅ Keyboard navigation support
- ✅ Focus indicators visible
- ✅ Color contrast ratios: 4.5:1 (text), 3:1 (UI elements)
- ✅ Screen reader compatible
- ✅ Form labels and error messages
- ✅ Alt text for images

**Testing:**
- Playwright accessibility audits (axe-core)
- Manual keyboard navigation testing
- Screen reader testing (NVDA/JAWS/VoiceOver)

---

## Performance Optimization

### Core Web Vitals Targets

- **LCP** (Largest Contentful Paint): < 2.5s
- **FID** (First Input Delay): < 100ms
- **CLS** (Cumulative Layout Shift): < 0.1

### Optimization Strategies

**1. Next.js Built-in:**
- Image optimization with `next/image`
- Font optimization with `next/font`
- Automatic code splitting
- Route prefetching

**2. React Optimization:**
- Server Components for static content
- Client Components only when needed (interactivity)
- Suspense boundaries for lazy loading
- Memoization (React.memo, useMemo, useCallback)

**3. Bundle Optimization:**
- Tree shaking (remove unused code)
- Dynamic imports for large components
- Lazy load below-the-fold content

**4. Caching Strategy:**
- TanStack Query caching (5-15 min stale time)
- CDN caching for static assets
- Browser caching headers

---

## Security Considerations

### Authentication & Authorization
- JWT tokens in httpOnly cookies (XSS protection)
- CSRF tokens for state-changing operations
- Protected API routes with middleware
- Role-based access control (RBAC)

### Data Validation
- Client-side validation (UX feedback)
- Server-side validation (security)
- Zod schemas matching backend
- Sanitize user inputs

### Content Security Policy (CSP)
- Restrict script sources
- No inline scripts in production
- Whitelist trusted domains

### Secrets Management
- Environment variables via `.env.local`
- Never commit secrets to git
- Use separate keys per environment

---

## Error Handling & Monitoring

### Error Boundaries
- React Error Boundaries for component crashes
- Fallback UI for graceful degradation
- Error logging to monitoring service

### API Error Handling
```typescript
// lib/api/errorHandler.ts
export function handleApiError(error: unknown): string {
  if (error instanceof Response) {
    if (error.status === 401) return 'Please log in again';
    if (error.status === 403) return 'You do not have permission';
    if (error.status === 404) return 'Resource not found';
    if (error.status >= 500) return 'Server error. Please try again';
  }
  return 'An unexpected error occurred';
}
```

### User Feedback
- Toast notifications for success/error
- Loading states during async operations
- Empty states with helpful messaging
- Retry mechanisms for failed requests

---

## Deployment Strategy

### Development Environment
- Local Next.js dev server (`npm run dev`)
- Hot module replacement (HMR)
- Backend pointing to local API or staging

### Staging Environment
- Preview deployments on Vercel/Netlify
- Test against staging backend API
- Automated Playwright tests in CI/CD

### Production Environment
- **Hosting**: Vercel (recommended) or self-hosted
- **CDN**: Vercel Edge Network or Cloudflare
- **SSL**: Automatic HTTPS
- **Domain**: podforger.com (main), admin.podforger.com (admin)

### CI/CD Pipeline
1. **Lint & Type Check**: ESLint + TypeScript
2. **Unit Tests**: Testing Library
3. **E2E Tests**: Playwright (critical paths)
4. **Build**: Next.js production build
5. **Deploy**: Vercel (automatic on push to main)

---

## Development Workflow

### TDD with Playwright

**Red-Green-Refactor Cycle:**

1. **🔴 RED**: Write Playwright test that fails
   - Define user journey
   - Specify expected behavior
   - Run test → FAIL

2. **🟢 GREEN**: Implement minimal code to pass
   - Create components
   - Wire up API calls
   - Run test → PASS

3. **🔵 REFACTOR**: Improve code quality
   - Extract reusable components
   - Optimize performance
   - Improve accessibility
   - Run test → STILL PASS

### Git Workflow
- Feature branches: `feature/DD-F001-authentication`
- Commit messages: `feat(auth): implement login form with validation`
- Pull requests require:
  - ✅ Tests passing
  - ✅ No TypeScript errors
  - ✅ Playwright tests green
  - ✅ Code review approval

### Code Quality Gates
- Pre-commit: ESLint + Prettier (Husky hooks)
- Pre-push: TypeScript type check
- CI: Full test suite + build verification

---

## Module Implementation Sequence

### Phase 2 Module Breakdown

| Module | Duration | Priority | DD Reference | Status |
|--------|----------|----------|--------------|--------|
| **Module 1**: Foundation & Authentication | Week 1 | CRITICAL | DD-F001 | ✅ COMPLETE |
| **Module 2**: Landing Page & Navigation | Week 1 | HIGH | DD-F002 | ✅ COMPLETE |
| **Module 3**: User Dashboard | Week 2 | HIGH | DD-F003 | 🔄 NEXT |
| **Module 4**: Podcast Management | Weeks 2-3 | HIGH | DD-F004 | PENDING |
| **Module 5**: Episode Details & Playback | Weeks 3-4 | MEDIUM | DD-F005 | PENDING |
| **Module 6**: Settings & Preferences | Week 4 | MEDIUM | DD-F006 | PENDING |
| **Module 7**: Admin Panel (React-Admin) | 2-3 days | LOW | DD-F007 | PENDING |

**Total Estimated Duration**: 4-5 weeks
**Completed**: 2/7 modules (28.6%)
**Time Spent**: ~14 hours

---

## Design Document References

Each module has a detailed Design Document (DD) with:
- User stories and requirements
- Playwright test specifications (TDD)
- Component architecture
- API integration details
- Acceptance criteria
- Implementation checklist

| Document | Title | Status |
|----------|-------|--------|
| DD-F001 | Foundation & Authentication | ✅ UI COMPLETE (mock auth, needs backend integration) |
| DD-F002 | Landing Page & Navigation | ✅ COMPLETE |
| DD-F003 | User Dashboard | ✅ UI COMPLETE (mock data, needs API connection) |
| DD-F004 | Podcast Management & CRUD | ✅ UI COMPLETE (5-step wizard, 13 backend endpoints available) |
| DD-F005 | Admin Panel Setup (React-Admin) | ✅ UI COMPLETE (7 resources, mock data provider) |
| DD-F006 | Episode Details & Audio Playback | ✅ UI COMPLETE (mock audio, needs real URLs) |
| DD-F007 | Settings & User Preferences | ⚠️ UI PARTIAL (settings page incomplete) |

**Note**: All modules have UI implementation complete, but backend integration is pending (estimated 1-2 weeks).

---

## Migration Notes

### From Backend to Frontend
- Frontend consumes REST API from `backend/`
- Backend must implement CORS for development
- API types should be shared or generated

### Future Considerations
- **SSG for Public Podcasts**: Pre-render popular podcasts at build time
- **Incremental Static Regeneration (ISR)**: Update static pages periodically
- **Edge Functions**: Move some API logic to edge for lower latency
- **Progressive Web App (PWA)**: Offline support, install prompt
- **Real-time Updates**: Consider WebSocket/SSE for live episode generation status (future enhancement)

---

## Open Questions

1. **Admin Panel Subdomain**: Should admin run on `admin.podforger.com` or `/admin` route?
2. **Audio Storage**: CDN strategy for serving episode MP3 files?
3. **Analytics**: Which analytics provider (Google Analytics, Plausible, etc.)?
4. **Monitoring**: Frontend error tracking (Sentry, LogRocket)?
5. **Internationalization (i18n)**: Support multiple languages in future?

---

## References

- **Backend API Design**: `docs/api-design.md`
- **Database Schema**: `docs/db_datamodel.md`
- **Backend Architecture**: `docs/architecture.md`
- **Project Roadmap**: `docs/project_roadmap.md`
- **Mockups**: `frontent_mockup_images/`

---

**Document Version**: 1.1
**Last Updated**: 2025-11-07
**Author**: AI Development Team
**Status**: Active Implementation (Phase 2 - UI Complete, Backend Integration Pending)
