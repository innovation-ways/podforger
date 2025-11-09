# Code Review Prompt: F029-Part3 - Direct Share Links (Frontend Share UI & Embedded Player)

**Feature ID**: F029-Part3
**Design Document**: `docs/design/F029-Part3-Share-UI-Player.md`
**Implementation Report**: `docs/reports/F029-Part3-implementation-report.md`
**Target Agent**: AI Code Reviewer Agent
**Created**: 2025-11-09

---

## Mission

Review implementation of F029-Part3 (Frontend Share UI & Embedded Player) against design document and PodForger quality standards. Generate comprehensive code review report with PASS or FAIL decision.

---

## Review Stages

```
Stage 1: Parts 1 & 2 Dependency Verification ⚠️ CRITICAL
Stage 2: Frontend Components Verification ⚠️ CRITICAL
Stage 3: SSR & SEO Verification ⚠️ CRITICAL
Stage 4: TDD Compliance ⚠️ CRITICAL
Stage 5: Accessibility & UX Review ⚠️ HIGH
Stage 6: Code Quality Review 📊 MEDIUM
Stage 7: Performance Review 📊 MEDIUM
```

---

## Stage 1: Parts 1 & 2 Dependency Verification

**Verify Dependencies Complete**:
```bash
# Part 1: Check migration applied
cd backend && alembic current

# Part 2: Check public API endpoints
curl http://localhost:8000/api/v1/public/episodes/share/<test-token>
```

**Checklist**:
- [ ] Part 1 migration applied (share_token field exists)
- [ ] Part 2 public API endpoints working (GET /share/{token}, GET .../metadata, GET .../audio)
- [ ] ShareLinkService methods available (get_episode_by_share_token, track_share_view)

**CRITICAL**: ❌ Fail if Parts 1 or 2 incomplete

---

## Stage 2: Frontend Components Verification

**Commands**:
```bash
# Find all components
find frontend/src/components -name "*.tsx" | grep -E "ShareModal|AudioPlayer|QRCode|SocialShare"
find frontend/src/app/share -name "*.tsx"
```

**Checklist**:
- [ ] ShareModal exists: `frontend/src/components/episodes/ShareModal.tsx`
- [ ] AudioPlayer exists: `frontend/src/components/player/AudioPlayer.tsx`
- [ ] QRCodeGenerator exists: `frontend/src/components/sharing/QRCodeGenerator.tsx`
- [ ] SocialShareButtons exists: `frontend/src/components/sharing/SocialShareButtons.tsx`
- [ ] PublicEpisodePage exists: `frontend/src/app/share/[token]/page.tsx`
- [ ] EmbeddedPlayer exists: `frontend/src/app/share/[token]/embed/page.tsx`
- [ ] 404 page exists: `frontend/src/app/share/[token]/not-found.tsx`

**Features Check (ShareModal)**:
- [ ] Generate share link button
- [ ] Copy to clipboard functionality
- [ ] QR code display
- [ ] Social share buttons (Twitter, LinkedIn, Facebook, Email)
- [ ] Revoke share link button
- [ ] View count display

**Features Check (AudioPlayer)**:
- [ ] Play/pause button
- [ ] Seek bar (clickable)
- [ ] Volume control
- [ ] Playback speed control
- [ ] Skip forward/backward buttons

**CRITICAL**: ❌ Fail if any required component missing

---

## Stage 3: SSR & SEO Verification

**Commands**:
```bash
# Start dev server
npm run dev

# Fetch HTML source (check meta tags)
curl http://localhost:3000/share/<test-token> | grep -E "og:|twitter:"

# View page source in browser: Ctrl+U
```

**Checklist**:
- [ ] `generateMetadata` function exists in PublicEpisodePage
- [ ] Open Graph meta tags in HTML source:
  - og:type, og:title, og:description, og:url, og:image, og:audio
- [ ] Twitter Card meta tags in HTML source:
  - twitter:card, twitter:title, twitter:player
- [ ] Canonical URL set correctly
- [ ] SSR working (no client-side hydration errors)
- [ ] Content visible without JavaScript (curl returns episode details)

**Run Lighthouse**:
```bash
npm run lighthouse -- http://localhost:3000/share/<test-token>
```

**Lighthouse Targets**:
- [ ] SEO score > 90
- [ ] Performance score > 85
- [ ] Accessibility score > 90
- [ ] Best Practices score > 85

**CRITICAL**: ❌ Fail if meta tags missing or SEO < 90

---

## Stage 4: TDD Compliance

**Commands**:
```bash
# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run E2E tests
npm run test:e2e
```

**Checklist**:
- [ ] Unit tests exist: ShareModal (12+ tests)
- [ ] Unit tests exist: AudioPlayer (10+ tests)
- [ ] Integration tests exist: PublicEpisodePage (8+ tests)
- [ ] E2E tests exist: share-episode.spec.ts (15+ tests)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 80%
- [ ] No skipped tests

**Expected Tests**:
- ShareModal: Generate link, copy link, QR code, social share, revoke
- AudioPlayer: Play/pause, seek, volume, speed, keyboard shortcuts
- PublicEpisodePage: SSR, meta tags, episode display, 404
- E2E: Full share flow, public page access, embedded player

**CRITICAL**: ❌ Fail if coverage < 80% or tests failing

---

## Stage 5: Accessibility & UX Review

**Commands**:
```bash
# Run accessibility tests
npm run test:a11y

# Use axe-core
npm run axe
```

**Checklist**:
- [ ] All interactive elements keyboard accessible (Tab, Enter, Space)
- [ ] Modal has focus trap (focus stays in modal)
- [ ] Audio player has ARIA labels (play, seek, volume)
- [ ] Color contrast ≥ 4.5:1 (WCAG AA)
- [ ] Form inputs have labels
- [ ] No accessibility violations (axe-core clean)

**Manual Testing**:
- [ ] Navigate ShareModal with keyboard only
- [ ] Test with screen reader (NVDA/JAWS)
- [ ] Test audio player controls with keyboard

**HIGH**: 🟠 Fail if WCAG violations or keyboard navigation broken

---

## Stage 6: Code Quality Review

**Commands**:
```bash
# Linting
npm run lint

# Type checking
npm run type-check
```

**Checklist**:
- [ ] No linting errors
- [ ] No type errors
- [ ] JSDoc comments on components
- [ ] TypeScript strict mode
- [ ] No `any` types (use proper types)
- [ ] Error boundaries implemented

**MEDIUM**: 🟡 Can defer if minor style issues only

---

## Stage 7: Performance Review

**Lighthouse Core Web Vitals**:
- [ ] LCP (Largest Contentful Paint) < 2.5s
- [ ] CLS (Cumulative Layout Shift) < 0.1
- [ ] FCP (First Contentful Paint) < 1s
- [ ] TTI (Time to Interactive) < 3s

**Bundle Size**:
```bash
npm run build
npm run analyze
```

- [ ] ShareModal < 50 KB
- [ ] AudioPlayer < 30 KB
- [ ] PublicEpisodePage < 100 KB (initial bundle)

**MEDIUM**: 🟡 Can defer if performance acceptable (LCP < 4s)

---

## Final Review Decision

**PASS/FAIL Criteria**:
- **PASS**: Zero CRITICAL + Zero HIGH issues
- **FAIL**: Any CRITICAL or unresolved HIGH issues

**Generate Report**: `docs/reports/F029-Part3-code-review-report.md`

---

**Review Prompt End**
