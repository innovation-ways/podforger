# Implementation Prompt: F029-Part3 - Direct Share Links (Frontend Share UI & Embedded Player)

**Feature ID**: F029-Part3
**Design Document**: `docs/design/F029-Part3-Share-UI-Player.md`
**Target Agent**: AI Developer Agent
**Created**: 2025-11-09

---

## Mission

You are an **AI Developer Agent** tasked with implementing the following feature for PodForger:

**Feature**: Direct Share Links for Episodes - Part 3: Frontend Share UI & Embedded Player
**Design Document**: `docs/design/F029-Part3-Share-UI-Player.md`

Your mission is to implement this feature following **strict Test-Driven Development (TDD)** and PodForger coding guidelines.

---

## Instructions

### 1. Read and Understand

**FIRST**: Read the complete design document at `docs/design/F029-Part3-Share-UI-Player.md`

**Required Reading**:
- [ ] Design document (every section)
- [ ] `CLAUDE.md` (PodForger coding guidelines)
- [ ] `docs/AI_DEVELOPMENT_GUIDELINE.md` (quality standards)
- [ ] `docs/design/F029-Part1-Share-Links-Database.md` (Part 1 dependency)
- [ ] `docs/design/F029-Part2-Public-API-Metadata.md` (Part 2 dependency)

**Verify Understanding**:
- What is Part 3 trying to achieve?
  - Create ShareModal component for authenticated users
  - Create public episode page with SSR for SEO
  - Create embedded player for iframe embedding
  - Add QR code generation and social share buttons
- What modules are affected?
  - Frontend (React, Next.js 15, TypeScript)
- What are the acceptance criteria?
  - Users can generate/revoke share links via modal
  - Public can view episodes without authentication
  - SEO meta tags injected server-side
  - Audio player works with full controls
  - 80%+ test coverage
- What are the critical verification points?
  - Parts 1 & 2 MUST be complete
  - SSR works correctly (no client-side hydration errors)
  - Meta tags present in HTML source
  - Clipboard API works
  - E2E tests pass

---

### 2. Test-Driven Development (TDD) - MANDATORY

You **MUST** follow the RED-GREEN-REFACTOR cycle for all code:

#### 🔴 RED Phase: Write Failing Tests First
```typescript
// ShareModal.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ShareModal } from '../ShareModal';

describe('ShareModal', () => {
  it('should display share link after generation', async () => {
    const mockEpisode = { id: 123, title: 'Test Episode', status: 'completed', share_token: null };
    const mockOnClose = jest.fn();

    render(<ShareModal episode={mockEpisode} isOpen={true} onClose={mockOnClose} />);

    // Click "Generate Share Link"
    fireEvent.click(screen.getByText('Generate Share Link'));

    // Wait for API call and UI update
    await waitFor(() => {
      expect(screen.getByText(/https:\/\/podforger\.com\/share\//)).toBeInTheDocument();
    });
  });
});
```

**Rules**:
- Write tests FIRST, implementation AFTER
- Test should FAIL initially (component doesn't exist yet)
- Run test: `npm test ShareModal.test.tsx`
- Verify test fails with expected error (e.g., "Cannot find module")

---

#### 🟢 GREEN Phase: Write Minimal Code to Pass
```typescript
// ShareModal.tsx
'use client';

import { useState } from 'react';
import { api } from '@/lib/api';

interface ShareModalProps {
  episode: Episode;
  isOpen: boolean;
  onClose: () => void;
}

export function ShareModal({ episode, isOpen, onClose }: ShareModalProps) {
  const [shareLink, setShareLink] = useState<string | null>(
    episode.share_token ? `https://podforger.com/share/${episode.share_token}` : null
  );

  const handleGenerate = async () => {
    const response = await api.post(`/episodes/${episode.id}/share`);
    setShareLink(response.share_url);
  };

  if (!isOpen) return null;

  return (
    <div className="modal">
      <button onClick={handleGenerate}>Generate Share Link</button>
      {shareLink && <div>{shareLink}</div>}
      <button onClick={onClose}>Close</button>
    </div>
  );
}
```

**Rules**:
- Write ONLY enough code to make tests pass
- No extra features, no premature optimization
- Run test: `npm test ShareModal.test.tsx`
- Verify test passes

---

#### 🔵 REFACTOR Phase: Improve Code Quality
```typescript
// ShareModal.tsx (refactored)
'use client';

import { useState } from 'react';
import { Modal } from '@/components/ui/Modal';
import { api } from '@/lib/api';
import { QRCodeGenerator } from '@/components/sharing/QRCodeGenerator';
import { SocialShareButtons } from '@/components/sharing/SocialShareButtons';
import { toast } from '@/components/ui/Toast';

interface ShareModalProps {
  episode: Episode;
  isOpen: boolean;
  onClose: () => void;
}

export function ShareModal({ episode, isOpen, onClose }: ShareModalProps) {
  const [shareLink, setShareLink] = useState<string | null>(
    episode.share_token ? `https://podforger.com/share/${episode.share_token}` : null
  );
  const [isGenerating, setIsGenerating] = useState(false);
  const [copySuccess, setCopySuccess] = useState(false);

  const handleGenerate = async () => {
    try {
      setIsGenerating(true);
      const response = await api.post(`/episodes/${episode.id}/share`);
      setShareLink(response.share_url);
      toast.success('Share link generated successfully');
    } catch (error) {
      toast.error('Failed to generate share link');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleCopyLink = async () => {
    if (!shareLink) return;
    await navigator.clipboard.writeText(shareLink);
    setCopySuccess(true);
    toast.success('Link copied to clipboard');
    setTimeout(() => setCopySuccess(false), 2000);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={`Share: ${episode.title}`}>
      {!shareLink ? (
        <button onClick={handleGenerate} disabled={isGenerating}>
          {isGenerating ? 'Generating...' : 'Generate Share Link'}
        </button>
      ) : (
        <>
          <div className="share-link-display">
            <input type="text" value={shareLink} readOnly />
            <button onClick={handleCopyLink}>{copySuccess ? 'Copied!' : 'Copy'}</button>
          </div>

          <QRCodeGenerator shareUrl={shareLink} />
          <SocialShareButtons shareUrl={shareLink} title={episode.title} description={episode.description} />

          <p>Views: {episode.share_view_count}</p>
        </>
      )}
    </Modal>
  );
}
```

**Rules**:
- Improve structure, naming, error handling
- Tests must STILL pass after refactoring
- Add loading states, error handling, UI polish
- Add documentation (JSDoc comments)

---

### 3. Critical Requirements (AUTO-FAIL if missing)

#### 3.1 Frontend Components Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Create ShareModal component: `frontend/src/components/episodes/ShareModal.tsx`
  - Generate share link button
  - Copy to clipboard button
  - QR code display
  - Social share buttons
  - Revoke share link button
- [ ] Create AudioPlayer component: `frontend/src/components/player/AudioPlayer.tsx`
  - Play/pause button
  - Seek bar (clickable, draggable)
  - Volume control
  - Playback speed control
  - Skip forward/backward 15s buttons
- [ ] Create PublicEpisodePage: `frontend/src/app/share/[token]/page.tsx`
  - Server-side rendering
  - Meta tag injection (generateMetadata function)
  - Episode details display
  - AudioPlayer integration
- [ ] Create EmbeddedPlayer page: `frontend/src/app/share/[token]/embed/page.tsx`
  - Minimal UI for iframe embedding
  - Audio player only
- [ ] Create QRCodeGenerator component: `frontend/src/components/sharing/QRCodeGenerator.tsx`
  - Use qrcode.react library
- [ ] Create SocialShareButtons component: `frontend/src/components/sharing/SocialShareButtons.tsx`
  - Twitter, LinkedIn, Facebook, Email share links

**VERIFICATION**:
```bash
# Verify components exist
ls -la frontend/src/components/episodes/ShareModal.tsx
ls -la frontend/src/components/player/AudioPlayer.tsx
ls -la frontend/src/app/share/[token]/page.tsx
```

---

#### 3.2 SEO & Meta Tags Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Implement `generateMetadata` function in PublicEpisodePage
  - Fetch metadata from Part 2 API: GET /api/v1/public/episodes/share/{token}/metadata
  - Return Next.js Metadata object with Open Graph and Twitter Card tags
- [ ] Verify meta tags present in HTML source (view-source:https://...)
  - og:title, og:description, og:url, og:image, og:audio
  - twitter:card, twitter:title, twitter:player
- [ ] Set canonical URL correctly
- [ ] Add structured data (JSON-LD) for podcast episode

**VERIFICATION**:
```bash
# Start dev server
npm run dev

# Fetch public episode page HTML (check for meta tags)
curl http://localhost:3000/share/<test-token> | grep "og:title"
```

---

#### 3.3 Test Coverage Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] Achieve ≥ 80% test coverage
- [ ] Write 12+ unit tests for ShareModal
- [ ] Write 10+ unit tests for AudioPlayer
- [ ] Write 8+ integration tests for PublicEpisodePage
- [ ] Write 15+ E2E tests (Playwright or Cypress)
- [ ] Test happy path (share link generation, public page load)
- [ ] Test error cases (invalid token, 404, network errors)
- [ ] Test edge cases (revoke link, view count increment)
- [ ] No skipped tests

**VERIFICATION**:
```bash
# Run tests with coverage
npm test -- --coverage

# Check coverage percentage (must be ≥ 80%)
```

---

#### 3.4 Accessibility Checklist ⚠️

**REQUIRED ACTIONS**:
- [ ] All interactive elements keyboard accessible (Tab navigation)
- [ ] Audio player has ARIA labels (play button, seek bar, volume)
- [ ] Modal has proper focus management (trap focus, return on close)
- [ ] Color contrast meets WCAG 2.1 AA (4.5:1 for text)
- [ ] Screen reader compatible (test with NVDA/JAWS)
- [ ] Form inputs have labels

**VERIFICATION**:
```bash
# Run axe-core accessibility tests
npm run test:a11y
```

---

### 4. Implementation Workflow

Follow this workflow step-by-step:

#### Step 1: Verify Parts 1 & 2 Complete
```bash
# Check Part 1 migration applied (backend)
cd backend && alembic current

# Check Part 2 public API endpoints exist
curl http://localhost:8000/api/v1/public/episodes/share/<test-token>
```

#### Step 2: Create Feature Branch
```bash
git checkout main
git pull origin main
git checkout -b feature/F029-Part3-share-ui-player
```

#### Step 3: Install Dependencies
```bash
cd frontend
npm install qrcode.react
npm install @types/qrcode.react --save-dev
npm install dompurify
npm install @types/dompurify --save-dev
```

#### Step 4: Create API Client for Public Endpoints
```bash
# Create frontend/src/lib/publicApi.ts
# Public API client (no authentication headers)
```

#### Step 5: Write ShareModal Tests (RED Phase)
```bash
# Create frontend/src/components/episodes/__tests__/ShareModal.test.tsx
# Write 12+ test cases (see design doc Section 5.1)
# Run tests: npm test ShareModal.test.tsx
# Verify tests FAIL (component doesn't exist yet)
```

#### Step 6: Write ShareModal Component (GREEN Phase)
```bash
# Create frontend/src/components/episodes/ShareModal.tsx
# Implement minimal version to pass tests
# Run tests: npm test ShareModal.test.tsx
# Verify tests PASS
```

#### Step 7: Write AudioPlayer Tests (RED Phase)
```bash
# Create frontend/src/components/player/__tests__/AudioPlayer.test.tsx
# Write 10+ test cases
# Run tests: npm test AudioPlayer.test.tsx
# Verify tests FAIL
```

#### Step 8: Write AudioPlayer Component (GREEN Phase)
```bash
# Create frontend/src/components/player/AudioPlayer.tsx
# Implement audio controls
# Run tests: npm test AudioPlayer.test.tsx
# Verify tests PASS
```

#### Step 9: Write QRCodeGenerator Component
```bash
# Create frontend/src/components/sharing/QRCodeGenerator.tsx
# Use qrcode.react library
# Test manually (visual check)
```

#### Step 10: Write SocialShareButtons Component
```bash
# Create frontend/src/components/sharing/SocialShareButtons.tsx
# Implement Twitter, LinkedIn, Facebook, Email share links
# Test manually (click each button)
```

#### Step 11: Write PublicEpisodePage Tests (RED Phase)
```bash
# Create frontend/src/app/share/__tests__/PublicEpisodePage.test.tsx
# Write 8+ test cases
# Run tests: npm test PublicEpisodePage.test.tsx
# Verify tests FAIL
```

#### Step 12: Write PublicEpisodePage (GREEN Phase)
```bash
# Create frontend/src/app/share/[token]/page.tsx
# Implement SSR, generateMetadata, AudioPlayer integration
# Run tests: npm test PublicEpisodePage.test.tsx
# Verify tests PASS
```

#### Step 13: Write EmbeddedPlayer Page
```bash
# Create frontend/src/app/share/[token]/embed/page.tsx
# Minimal player for iframe
# Test manually (load in iframe)
```

#### Step 14: Write E2E Tests
```bash
# Create frontend/e2e/share-episode.spec.ts
# Write 15+ E2E test cases (see design doc Section 5.3)
# Run E2E tests: npm run test:e2e
# Verify all pass
```

#### Step 15: Refactor (BLUE Phase)
- Improve code structure
- Add error handling and loading states
- Add animations and UI polish
- Add JSDoc comments
- Run tests again: `npm test`
- Verify tests still PASS

#### Step 16: Verify Coverage
```bash
npm test -- --coverage
# Must show ≥ 80% coverage
```

#### Step 17: Run Linting & Type Checking
```bash
npm run lint
npm run type-check
```

#### Step 18: Run Accessibility Tests
```bash
npm run test:a11y
# Verify no WCAG violations
```

#### Step 19: Test SEO (Manual)
```bash
# Start dev server
npm run dev

# Open http://localhost:3000/share/<test-token>
# View page source: Ctrl+U
# Verify og:* and twitter:* meta tags present

# Run Lighthouse
npm run lighthouse
# Verify SEO score > 90
```

#### Step 20: Commit Code
```bash
git add .
git commit -m "Implement F029-Part3: Frontend Share UI & Embedded Player

- Create ShareModal component (generate/revoke share links)
- Create AudioPlayer component (play/pause, seek, volume, speed)
- Create PublicEpisodePage with SSR and meta tag injection
- Create EmbeddedPlayer page for iframe embedding
- Add QRCodeGenerator and SocialShareButtons components
- Add 12+ unit tests for ShareModal (85%+ coverage)
- Add 10+ unit tests for AudioPlayer (85%+ coverage)
- Add 8+ integration tests for PublicEpisodePage
- Add 15+ E2E tests (share flow, public page, embedded player)

Tests: 45+ tests, 85%+ coverage
SEO: Lighthouse score > 90, meta tags injected server-side
A11y: WCAG 2.1 AA compliant
Performance: LCP < 2.5s, CLS < 0.1"
```

---

### 5. Code Quality Standards

Follow PodForger coding guidelines from `CLAUDE.md`:

#### React/Next.js Standards
- **TypeScript required**: All components in TypeScript
- **Functional components**: Use function components, not class components
- **Hooks**: Use useState, useEffect, useMemo appropriately
- **Error boundaries**: Wrap error-prone components
- **JSDoc comments**: Document all public components
- **Accessibility**: ARIA labels, keyboard navigation
- **Performance**: React.memo, lazy loading, code splitting

**Example**:
```typescript
'use client';

import { useState, useCallback } from 'react';

/**
 * ShareModal component for generating and managing episode share links.
 *
 * @param episode - Episode to share
 * @param isOpen - Whether modal is visible
 * @param onClose - Callback when modal closes
 *
 * @example
 * ```tsx
 * <ShareModal
 *   episode={episode}
 *   isOpen={isModalOpen}
 *   onClose={() => setIsModalOpen(false)}
 * />
 * ```
 */
export function ShareModal({ episode, isOpen, onClose }: ShareModalProps) {
  const [shareLink, setShareLink] = useState<string | null>(null);

  const handleGenerate = useCallback(async () => {
    // Implementation
  }, [episode.id]);

  return (
    // JSX
  );
}
```

---

### 6. Forbidden Practices (DO NOT DO)

❌ **NEVER**:
- Skip writing tests
- Write implementation before tests
- Commit broken code (tests failing)
- Leave TODO comments in production code
- Use `any` type in TypeScript (use proper types)
- Client-side render public episode page (must use SSR for SEO)
- Skip HTML sanitization (XSS vulnerability)
- Skip ARIA labels (accessibility issue)
- Use `<a>` without `href` (use `<button>` instead)
- Skip error boundaries (unhandled errors crash app)

---

### 7. Implementation Report

When implementation is complete, create an implementation report:

**File**: `docs/reports/F029-Part3-implementation-report.md`
**Template**: Use `docs/reports/template/Implementation-Report-Template.md`

**Report Must Include**:
- What was implemented (summary)
- Files created/modified
- Components created (6 components)
- Routes added (2 routes)
- Test coverage achieved (should be 80%+)
- Lighthouse score (SEO, Performance, Accessibility)
- Any decisions made during implementation
- Any blockers or challenges encountered
- Deviations from design document (if any)

---

### 8. Output Deliverables

When you complete implementation, you must deliver:

1. **Working Code**:
   - `frontend/src/components/episodes/ShareModal.tsx` (NEW)
   - `frontend/src/components/player/AudioPlayer.tsx` (NEW)
   - `frontend/src/components/sharing/QRCodeGenerator.tsx` (NEW)
   - `frontend/src/components/sharing/SocialShareButtons.tsx` (NEW)
   - `frontend/src/app/share/[token]/page.tsx` (NEW)
   - `frontend/src/app/share/[token]/embed/page.tsx` (NEW)
   - `frontend/src/app/share/[token]/not-found.tsx` (NEW)
   - `frontend/src/lib/publicApi.ts` (NEW)
   - `frontend/src/components/episodes/__tests__/ShareModal.test.tsx` (NEW - 12+ tests)
   - `frontend/src/components/player/__tests__/AudioPlayer.test.tsx` (NEW - 10+ tests)
   - `frontend/src/app/share/__tests__/PublicEpisodePage.test.tsx` (NEW - 8+ tests)
   - `frontend/e2e/share-episode.spec.ts` (NEW - 15+ E2E tests)

2. **Implementation Report**:
   - File: `docs/reports/F029-Part3-implementation-report.md`
   - Documents what was built and decisions made

3. **Verification Results**:
   - Test results: `npm test -- --coverage` output (≥80% coverage)
   - Linting results: `npm run lint` output (no errors)
   - Type check: `npm run type-check` output (no errors)
   - E2E test results: `npm run test:e2e` output (all passing)
   - Lighthouse scores: SEO > 90, Performance > 85, Accessibility > 90

---

### 9. Success Criteria

Your implementation is successful if:

✅ **All tests pass** (100% pass rate, 45+ tests)
✅ **Test coverage ≥ 80%**
✅ **No linting errors** (eslint, typescript)
✅ **E2E tests pass** (15+ tests)
✅ **SSR works** (meta tags in HTML source)
✅ **Lighthouse scores** (SEO > 90, Performance > 85, Accessibility > 90)
✅ **Accessibility compliant** (WCAG 2.1 AA)
✅ **Implementation report complete**

---

### 10. If You Get Stuck

If you encounter blockers:

1. **Document the blocker** in implementation report
2. **Describe what you tried** to resolve it
3. **Ask specific questions** about the blocker
4. **Do not leave broken code** - ensure tests pass for what IS implemented
5. **Mark incomplete parts clearly** in the report

---

## Summary

**Your Task**: Implement F029-Part3 following TDD (RED-GREEN-REFACTOR)

**Critical Requirements**:
- ✅ Tests before code (TDD)
- ✅ 80%+ test coverage (45+ tests: 30 unit + 15 E2E)
- ✅ ShareModal component (generate/revoke links, QR code, social share)
- ✅ PublicEpisodePage with SSR (meta tags server-side)
- ✅ AudioPlayer component (full controls)
- ✅ EmbeddedPlayer page (iframe-friendly)
- ✅ SEO optimization (Lighthouse > 90)
- ✅ Accessibility (WCAG 2.1 AA)
- ✅ Implementation report

**Success = All tests pass + All checklists complete + Lighthouse scores met**

Good luck! 🚀

---

**Prompt End**
