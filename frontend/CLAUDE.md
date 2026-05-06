# Frontend CLAUDE.md

Next.js 16 frontend for PodForger - React 19 with TanStack Query.

## Quick Navigation

| Task | Location |
|------|----------|
| Add page/route | `app/(dashboard)/` or `app/(auth)/` |
| Add component | `components/<feature>/` |
| Add API hook | `lib/hooks/` |
| Add API call | `lib/api/` |
| Add UI primitive | `components/ui/` (shadcn/ui) |
| Add unit test | `tests/unit/components/<feature>/` |
| Add E2E test | `tests/e2e/specs/` |

---

## Critical Rules

- **MUST** use `'use client'` for components with hooks/interactivity
- **MUST** fetch data via TanStack Query hooks (not direct fetch)
- **MUST** use shadcn/ui primitives from `components/ui/`
- **NEVER** access JWT tokens directly (use NextAuth session)
- **NEVER** put secrets in client code

---

## Directory Structure

```
frontend/
├── app/
│   ├── (auth)/           # Auth routes (no sidebar)
│   ├── (dashboard)/      # Protected routes (sidebar layout)
│   ├── admin/            # React Admin panel
│   ├── api/              # API routes (proxy to backend)
│   └── layout.tsx        # Root layout with providers
├── components/
│   ├── ui/               # shadcn/ui primitives
│   ├── episodes/         # Episode components
│   ├── podcasts/         # Podcast components
│   └── ...               # Feature-based organization
├── lib/
│   ├── api/              # API client & endpoints
│   ├── hooks/            # Custom React hooks
│   ├── utils/            # Helper functions
│   └── auth-config.ts    # NextAuth.js configuration
├── src/admin/            # React Admin (separate from App Router)
└── tests/
    ├── unit/             # Vitest + RTL
    └── e2e/              # Playwright
```

---

## Commands

```bash
npm run dev              # Dev server (localhost:3000)
npm run build            # Production build
npm run test             # Unit tests (Vitest)
npm run test:e2e         # E2E tests (Playwright)
npm run lint             # ESLint
npm run type-check       # TypeScript check
```

---

## Key Files

| File | Purpose |
|------|---------|
| `app/layout.tsx` | Root layout, providers, metadata |
| `app/(dashboard)/layout.tsx` | Dashboard layout, sidebar, modals |
| `lib/api/client.ts` | API client with auth injection |
| `lib/auth-config.ts` | NextAuth.js configuration |
| `middleware.ts` | NextAuth + security headers |

---

## Patterns (References)

| Pattern | Reference |
|---------|-----------|
| Data fetching hook | `lib/hooks/useEpisodes.ts` |
| API client usage | `lib/api/episodes.ts` |
| Form with Zod | `components/podcasts/PodcastEditForm.tsx` |
| Protected route | `app/(dashboard)/layout.tsx` |

---

## State Management

| State Type | Solution |
|------------|----------|
| Server state | TanStack Query |
| Form state | React Hook Form + Zod |
| UI state | useState, Zustand stores |
| Auth state | NextAuth.js session |

---

## Gotchas

- **API proxy required** - Browser requests go through `/api/v1/` for CORS
- **httpOnly cookies** - Can't access tokens in client code (by design)
- **Route groups** - `(auth)` and `(dashboard)` don't affect URL paths
- **Admin separate** - React Admin in `/src/admin/`, not App Router
- **Generated types** - API types in `src/types/api/*.generated.ts`

---

## More Info

| Topic | Location |
|-------|----------|
| Frontend architecture | `docs/frontend-architecture.md` |
| Component patterns | `docs/component-patterns.md` |
| Testing strategy | `docs/TESTING_STRATEGY.md` |
