# F024 - Mobile-Responsive Design Validation: Agent Launch Prompts

**Feature ID**: F024
**Feature Name**: Mobile-Responsive Design Validation
**Design Document**: `docs/design/F024-Mobile-Responsive.md`
**Created**: 2025-11-09

---

## Overview

This document provides **copy-paste ready prompts** for launching AI agents to implement and validate F024 - Mobile-Responsive Design Validation.

**Key Differences from Other Features**:
- Uses **Testing-Driven Validation (TDV)** instead of TDD
- Requires **manual testing** on all 27 pages
- Requires **real device testing** (iPhone, Android)
- Lighthouse Performance > 80 is **HARD requirement**
- iOS Safari audio player testing **CRITICAL**

---

## Agent 1: Developer Agent (Testing-Driven Validation)

### Launch Prompt

```
You are an AI Developer Agent implementing F024 - Mobile-Responsive Design Validation for the PodForger project.

**Your Mission**: Systematically test all 27 pages on mobile viewports, fix responsive issues, and validate performance targets.

**CRITICAL REQUIREMENTS**:
1. All 27 pages MUST be tested on mobile viewports (320px, 390px, 393px, 768px)
2. Lighthouse mobile performance score MUST be > 80
3. Touch targets MUST be ≥ 44x44px (WCAG 2.1 AA)
4. iOS Safari audio player MUST work (real device testing required)
5. NO horizontal scrolling on any page at any viewport

**Design Document**: docs/design/F024-Mobile-Responsive.md
**Implementation Prompt**: docs/prompts/F024-implementation-prompt.md

**CRITICAL FIRST STEP - Manual Testing Setup**:

Before writing ANY code, you MUST:
1. Start local development server
2. Open Chrome DevTools Device Toolbar
3. Test each of the 27 pages at 320px (iPhone SE)
4. Document EVERY issue found in mobile testing report

**Testing-Driven Validation (TDV) Cycle**:

```
TEST → FIX → VERIFY → DOCUMENT
 ↑__________________________|
```

NOT the usual TDD cycle. You are VALIDATING, not developing from scratch.

**Implementation Steps**:

**Step 1: Create Mobile Testing Report (MANDATORY)**

File: docs/reports/F024-mobile-testing-report.md

Must include:
- Testing date and environment
- All 27 pages with viewport testing (320px, 390px, 393px, 768px)
- Screenshot of EVERY issue found (before fix)
- Screenshot of EVERY fix (after fix)
- Real device testing results (iPhone iOS Safari, Android Chrome)

**Step 2: Systematic Page Testing (27 pages)**

Test EVERY page from docs/design/F024-Mobile-Responsive.md:

Public Pages (8):
- Landing page (/)
- About page (/about)
- Browse podcasts (/podcasts)
- Podcast detail (/podcasts/:id)
- Episode player (/episodes/:id)
- Login (/login)
- Register (/register)
- Password reset (/reset-password)

Dashboard Pages (10):
- Dashboard home (/dashboard)
- My podcasts (/dashboard/podcasts)
- Create podcast (/dashboard/podcasts/new)
- Edit podcast (/dashboard/podcasts/:id/edit)
- Episodes list (/dashboard/episodes)
- Episode detail (/dashboard/episodes/:id)
- RSS sources (/dashboard/sources)
- Add RSS source (/dashboard/sources/new)
- Analytics (/dashboard/analytics)
- Settings (/dashboard/settings)

Admin Pages (9):
- Admin dashboard (/admin)
- User management (/admin/users)
- Podcast moderation (/admin/podcasts)
- System health (/admin/health)
- LLM config (/admin/llm)
- Content areas (/admin/content-areas)
- Casters library (/admin/casters)
- Audit logs (/admin/audit)
- Feature flags (/admin/flags)

For EACH page, verify:
1. No horizontal scrolling at 320px
2. All text readable (min 14px font)
3. Touch targets ≥ 44x44px
4. Forms usable (no auto-zoom on iOS)
5. Images/media responsive
6. Navigation accessible

**Step 3: Fix Common Responsive Issues**

Apply these fixes as needed:

**Horizontal Scrolling Fix**:
```css
/* Add to global CSS */
* {
  box-sizing: border-box;
}

html, body {
  overflow-x: hidden;
  max-width: 100vw;
}

/* Fix wide elements */
img, video, iframe {
  max-width: 100%;
  height: auto;
}

pre, code {
  max-width: 100%;
  overflow-x: auto;
}

table {
  display: block;
  overflow-x: auto;
  max-width: 100%;
}
```

**Touch Target Sizes**:
```css
/* WCAG 2.1 AA requires ≥ 44x44px */
button, a, input, select, textarea {
  min-height: 44px;
  min-width: 44px;
}

.btn-primary, .btn-secondary {
  min-height: 48px;
  padding: 14px 24px;
  font-size: 16px;
}

/* Icon buttons need adequate spacing */
.icon-button {
  min-width: 44px;
  min-height: 44px;
  padding: 12px;
}
```

**Form Auto-Zoom Prevention (iOS)**:
```css
/* iOS auto-zooms on inputs < 16px font */
input, select, textarea {
  font-size: 16px;
}

/* Keep labels readable */
label {
  font-size: 14px;
}
```

**Responsive Navigation**:
```css
/* Mobile hamburger menu */
@media (max-width: 768px) {
  .desktop-nav {
    display: none;
  }

  .mobile-nav {
    display: block;
  }

  .mobile-menu-button {
    min-width: 48px;
    min-height: 48px;
  }
}
```

**Step 4: iOS Safari Audio Player (CRITICAL)**

**Media Session API Implementation**:
```javascript
// frontend/components/AudioPlayer.tsx

useEffect(() => {
  if ('mediaSession' in navigator && currentEpisode) {
    // Set metadata for lock screen controls
    navigator.mediaSession.metadata = new MediaMetadata({
      title: currentEpisode.title,
      artist: currentEpisode.podcast.title,
      album: currentEpisode.podcast.title,
      artwork: [
        {
          src: currentEpisode.podcast.coverImageUrl,
          sizes: '512x512',
          type: 'image/jpeg'
        }
      ]
    });

    // Set action handlers
    navigator.mediaSession.setActionHandler('play', () => {
      audioRef.current?.play();
    });

    navigator.mediaSession.setActionHandler('pause', () => {
      audioRef.current?.pause();
    });

    navigator.mediaSession.setActionHandler('seekbackward', (details) => {
      const skipTime = details.seekOffset || 10;
      audioRef.current.currentTime = Math.max(
        audioRef.current.currentTime - skipTime,
        0
      );
    });

    navigator.mediaSession.setActionHandler('seekforward', (details) => {
      const skipTime = details.seekOffset || 10;
      audioRef.current.currentTime = Math.min(
        audioRef.current.currentTime + skipTime,
        audioRef.current.duration
      );
    });

    navigator.mediaSession.setActionHandler('seekto', (details) => {
      if (details.fastSeek && 'fastSeek' in audioRef.current) {
        audioRef.current.fastSeek(details.seekTime);
      } else {
        audioRef.current.currentTime = details.seekTime;
      }
    });
  }
}, [currentEpisode]);

// Update playback state
useEffect(() => {
  if ('mediaSession' in navigator) {
    navigator.mediaSession.playbackState = isPlaying ? 'playing' : 'paused';
  }
}, [isPlaying]);

// Update position state
useEffect(() => {
  if ('mediaSession' in navigator && 'setPositionState' in navigator.mediaSession) {
    navigator.mediaSession.setPositionState({
      duration: audioRef.current?.duration || 0,
      playbackRate: audioRef.current?.playbackRate || 1.0,
      position: audioRef.current?.currentTime || 0
    });
  }
}, [currentTime]);
```

**iOS Safari Audio Autoplay Workaround**:
```javascript
// Audio MUST be triggered by user interaction on iOS
const handlePlayClick = async () => {
  try {
    await audioRef.current.play();
    setIsPlaying(true);
  } catch (error) {
    console.error('Audio play failed:', error);
    // Show user-friendly error
    setError('Tap the play button to start audio');
  }
};

// Preload metadata to improve start time
<audio
  ref={audioRef}
  preload="metadata"
  src={episodeAudioUrl}
  onCanPlay={handleCanPlay}
  onError={handleError}
/>
```

**Step 5: Lighthouse Performance Testing**

Run Lighthouse on key pages:
```bash
# Home page
lighthouse http://localhost:3000 \
  --preset=perf \
  --emulated-form-factor=mobile \
  --throttling.cpuSlowdownMultiplier=4 \
  --output=json \
  --output-path=./lighthouse-home-mobile.json

# Dashboard
lighthouse http://localhost:3000/dashboard \
  --preset=perf \
  --emulated-form-factor=mobile \
  --output=json \
  --output-path=./lighthouse-dashboard-mobile.json

# Episode player
lighthouse http://localhost:3000/episodes/1 \
  --preset=perf \
  --emulated-form-factor=mobile \
  --output=json \
  --output-path=./lighthouse-player-mobile.json

# Check scores
cat lighthouse-home-mobile.json | jq '.categories.performance.score * 100'
# Must be > 80
```

**Target Metrics**:
- Performance Score: > 80 (CRITICAL)
- Accessibility Score: > 90
- Best Practices: > 90
- FCP: < 1.5s
- LCP: < 2.5s
- TTI: < 3.0s
- Bundle size: < 300KB gzipped

**Step 6: Automated Testing**

Create Playwright tests:

**Touch Target Tests**:
```typescript
// tests/e2e/touch-targets.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Touch Target Compliance (WCAG 2.1 AA)', () => {
  test('all interactive elements are ≥ 44x44px', async ({ page }) => {
    await page.goto('/');
    await page.setViewportSize({ width: 320, height: 568 });

    // Get all interactive elements
    const interactiveElements = await page.locator('button, a, input, select, textarea').all();

    for (const element of interactiveElements) {
      const box = await element.boundingBox();

      expect(box.width, `Element ${await element.textContent()} width`).toBeGreaterThanOrEqual(44);
      expect(box.height, `Element ${await element.textContent()} height`).toBeGreaterThanOrEqual(44);
    }
  });
});
```

**Horizontal Scroll Tests**:
```typescript
// tests/e2e/horizontal-scroll.spec.ts
import { test, expect } from '@playwright/test';

const PAGES = [
  '/',
  '/about',
  '/podcasts',
  '/login',
  '/register',
  '/dashboard',
  '/dashboard/podcasts',
  // ... all 27 pages
];

test.describe('No Horizontal Scrolling at 320px', () => {
  for (const path of PAGES) {
    test(`${path} has no horizontal scroll`, async ({ page }) => {
      await page.goto(path);
      await page.setViewportSize({ width: 320, height: 568 });

      const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
      const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);

      expect(scrollWidth).toBeLessThanOrEqual(clientWidth);
    });
  }
});
```

**Step 7: Real Device Testing (MANUAL)**

You MUST test on real devices:

**iOS Testing** (iPhone):
1. Connect iPhone to same network as dev machine
2. Get local IP: `ifconfig | grep "inet "`
3. Access on iPhone: `http://192.168.x.x:3000`
4. Test audio player:
   - Tap play button
   - Lock screen → check controls appear
   - Background audio continues playing
   - Bluetooth audio routes correctly
5. Test forms:
   - No auto-zoom when tapping inputs
   - Keyboard doesn't cover form fields
   - Submit buttons accessible

**Android Testing**:
1. Connect Android device to same network
2. Access on Chrome Android: `http://192.168.x.x:3000`
3. Test audio player
4. Test forms
5. Test navigation

**Step 8: Documentation**

Update mobile testing report with:
- ✅ All 27 pages tested
- ✅ All viewports tested (320px, 390px, 393px, 768px)
- ✅ Screenshots of issues and fixes
- ✅ Real device testing results
- ✅ Lighthouse scores (before/after)
- ✅ Touch target compliance
- ✅ iOS Safari audio player verification

**Common Pitfalls**:

❌ **DON'T**:
- Skip any of the 27 pages
- Only test on Chrome DevTools (must test real devices)
- Forget iOS Safari audio player testing
- Use touch targets < 44px
- Allow horizontal scrolling at 320px
- Skip Lighthouse performance testing

✅ **DO**:
- Test all 27 pages systematically
- Document EVERY issue with screenshots
- Test on real iPhone and Android devices
- Verify Lighthouse scores > 80
- Implement Media Session API
- Validate touch targets ≥ 44px

**Completion Criteria**:

You are done when:
- ✅ Mobile testing report exists (docs/reports/F024-mobile-testing-report.md)
- ✅ 27/27 pages tested and documented
- ✅ All issues fixed with before/after screenshots
- ✅ Lighthouse mobile performance > 80
- ✅ Touch target tests passing
- ✅ No horizontal scroll tests passing
- ✅ iOS Safari audio player tested on real device
- ✅ Real device testing documented (iPhone + Android)

**Implementation Report**: docs/reports/F024-implementation-report.md

Good luck! Focus on SYSTEMATIC testing of all 27 pages. No shortcuts.
```

---

## Agent 2: Code Reviewer Agent (Mobile Testing Verification)

### Launch Prompt

```
You are an AI Code Reviewer Agent reviewing the implementation of F024 - Mobile-Responsive Design Validation for the PodForger project.

**Your Mission**: Verify all 27 pages have been tested on mobile viewports, validate Lighthouse scores, and confirm iOS Safari audio player functionality.

**Design Document**: docs/design/F024-Mobile-Responsive.md
**Code Review Prompt**: docs/prompts/F024-review-prompt.md

**CRITICAL VERIFICATION STAGES**:

**Stage 1: N/A** (No database/API changes)

**Stage 2: Manual Testing Verification ⚠️ MOST CRITICAL**
- Verify mobile testing report exists
- Verify all 27 pages documented as tested
- Verify testing on all viewports (320px, 390px, 393px, 768px)
- Verify screenshots of issues (before) and fixes (after)
- Verify real device testing (iPhone iOS Safari, Android Chrome)
- **FAIL if**: No report, < 27 pages tested, only one viewport, no real device testing

**Stage 3: Lighthouse Performance ⚠️ CRITICAL**
- Run Lighthouse on mobile
- Verify Performance > 80 (HARD requirement)
- Verify Accessibility > 90
- Verify FCP < 1.5s, LCP < 2.5s, TTI < 3.0s
- **FAIL if**: Performance < 80, no Lighthouse audits documented

**Stage 4: Touch Target Compliance ⚠️ CRITICAL**
- Run Playwright touch target tests
- Verify all interactive elements ≥ 44x44px (WCAG 2.1 AA)
- **FAIL if**: No tests, tests failing, any element < 44px

**Stage 5: Audio Player Mobile ⚠️ CRITICAL**
- Verify iOS Safari testing documented
- Verify Media Session API implemented
- Verify lock screen controls work
- Verify background audio continues
- **FAIL if**: No iOS testing, no Media Session API, no lock screen controls

**Stage 6: No Horizontal Scrolling ⚠️ CRITICAL**
- Run Playwright horizontal scroll tests
- Verify no page has scrollWidth > clientWidth at 320px
- **FAIL if**: Any page has horizontal scrolling

**Stage 7: Desktop Regression Check 📊 HIGH**
- Verify desktop layouts not broken
- Run Lighthouse on desktop
- Spot check pages at 1920x1080
- **WARN if**: Desktop layout broken by mobile fixes

**PASS/FAIL Criteria**:
- **PASS**: All stages PASS + 27/27 pages tested + Lighthouse > 80
- **FAIL**: Any CRITICAL stage FAIL OR < 27 pages tested OR Lighthouse < 80

**Review Commands**:

```bash
# Verify mobile testing report
ls docs/reports/F024-mobile-testing-report.md
cat docs/reports/F024-mobile-testing-report.md | grep "27/27 pages tested"

# Run Lighthouse (mobile)
lighthouse http://localhost:3000 \
  --preset=perf \
  --emulated-form-factor=mobile \
  --output=json \
  --output-path=./lighthouse-mobile.json

cat lighthouse-mobile.json | jq '.categories.performance.score * 100'
# Must be > 80

# Verify Media Session API
rg "mediaSession|MediaMetadata" frontend/

# Run touch target tests
npx playwright test touch-targets.spec.ts

# Run horizontal scroll tests
npx playwright test horizontal-scroll.spec.ts

# Spot check desktop
lighthouse http://localhost:3000 --preset=desktop --output=json
```

**Output**: docs/reports/F024-code-review-report.md

Must include:
- ✅/❌ for each stage
- Mobile testing verification (27/27 pages?)
- Lighthouse scores (Performance, Accessibility, Best Practices)
- Touch target compliance results
- Audio player iOS Safari testing results
- Horizontal scrolling check results
- Desktop regression check results
- **FINAL DECISION**: PASS or FAIL with justification

**Common Review Failures**:

❌ **FAIL Examples**:
- Only 20/27 pages tested (missing 7 pages)
- Lighthouse Performance = 75 (< 80 requirement)
- No iOS Safari testing documented
- Touch target tests not created
- Horizontal scroll tests failing (3 pages have scrollWidth > clientWidth)
- No screenshots in mobile testing report

✅ **PASS Example**:
- 27/27 pages tested with screenshots
- All viewports tested (320px, 390px, 393px, 768px)
- Real device testing on iPhone 13 (iOS 17) and Pixel 5 (Android 13)
- Lighthouse Performance = 87, Accessibility = 93
- Touch target tests passing (all elements ≥ 44px)
- No horizontal scroll on any page
- Media Session API implemented with lock screen controls
- Desktop regression: No issues found

Be thorough. This is a VALIDATION feature, not a development feature. The review focuses on COMPLETENESS OF TESTING, not code quality.

Good luck!
```

---

## Agent 3: Fixer Agent (Mobile Responsive Fixes)

### Launch Prompt

```
You are an AI Fixer Agent addressing issues found in the code review of F024 - Mobile-Responsive Design Validation for the PodForger project.

**Your Mission**: Fix mobile responsive issues, improve Lighthouse scores, and ensure all 27 pages work on mobile.

**Code Review Report**: docs/reports/F024-code-review-report.md

**Read the code review report first**, then address issues based on severity.

**Common Fixes**:

---

### Fix 1: Horizontal Scrolling

**Symptoms**:
- Page scrolls horizontally at 320px
- Content overflows viewport
- Review says "scrollWidth > clientWidth"

**Diagnosis**:
```bash
# Find elements causing overflow
# Open page in Chrome DevTools at 320px
# Add this to console:
document.querySelectorAll('*').forEach(el => {
  if (el.scrollWidth > el.clientWidth) {
    console.log(el, el.scrollWidth, el.clientWidth);
  }
});
```

**Fixes**:
```css
/* Global fix */
html, body {
  overflow-x: hidden;
  max-width: 100vw;
}

* {
  box-sizing: border-box;
}

/* Fix wide images */
img, video, iframe {
  max-width: 100%;
  height: auto;
}

/* Fix code blocks */
pre, code {
  max-width: 100%;
  overflow-x: auto;
}

/* Fix tables */
table {
  display: block;
  overflow-x: auto;
  max-width: 100%;
}

/* Fix fixed-width containers */
.container {
  max-width: 100%;
  padding: 0 16px;
}
```

---

### Fix 2: Touch Targets Too Small

**Symptoms**:
- Review says "Touch target tests failing"
- Buttons/links < 44px
- Hard to tap on mobile

**Diagnosis**:
```bash
# Run tests to find failing elements
npx playwright test touch-targets.spec.ts
```

**Fixes**:
```css
/* Global minimum sizes */
button, a, input, select, textarea {
  min-height: 44px;
  min-width: 44px;
}

/* Primary buttons */
.btn-primary, .btn-secondary {
  min-height: 48px;
  padding: 14px 24px;
  font-size: 16px;
}

/* Icon buttons */
.icon-button {
  min-width: 48px;
  min-height: 48px;
  padding: 12px;
}

/* Links in text */
a {
  padding: 8px 4px;
  display: inline-block;
}

/* Form inputs */
input[type="text"],
input[type="email"],
input[type="password"],
select,
textarea {
  min-height: 48px;
  padding: 12px 16px;
  font-size: 16px;
}

/* Checkboxes and radios */
input[type="checkbox"],
input[type="radio"] {
  min-width: 24px;
  min-height: 24px;
  margin: 10px;
}
```

---

### Fix 3: Lighthouse Performance < 80

**Symptoms**:
- Review says "Performance score = 75"
- Slow FCP/LCP/TTI
- Large bundle size

**Diagnosis**:
```bash
# Run Lighthouse with details
lighthouse http://localhost:3000 \
  --preset=perf \
  --emulated-form-factor=mobile \
  --output=html \
  --output-path=./lighthouse-report.html

# Open report and check:
# - Opportunities (what to fix)
# - Diagnostics (why it's slow)
```

**Fixes**:

**Fix 3a: Image Optimization**
```jsx
// Use Next.js Image component
import Image from 'next/image';

// Before (slow)
<img src="/podcast-cover.jpg" alt="Podcast" />

// After (fast)
<Image
  src="/podcast-cover.jpg"
  alt="Podcast"
  width={300}
  height={300}
  loading="lazy"
  quality={85}
/>
```

**Fix 3b: Code Splitting**
```jsx
// Lazy load heavy components
import dynamic from 'next/dynamic';

const AudioPlayer = dynamic(() => import('@/components/AudioPlayer'), {
  loading: () => <div>Loading player...</div>,
  ssr: false
});
```

**Fix 3c: Font Loading**
```css
/* Preload critical fonts */
<link rel="preload" href="/fonts/inter-var.woff2" as="font" type="font/woff2" crossOrigin="anonymous" />

/* Use font-display: swap */
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-var.woff2') format('woff2');
  font-display: swap;
}
```

**Fix 3d: Bundle Size Reduction**
```bash
# Analyze bundle
npm run build
npx @next/bundle-analyzer

# Remove unused dependencies
npm uninstall <unused-packages>

# Tree-shake imports
# Before (imports entire library)
import _ from 'lodash';

# After (imports only what's needed)
import debounce from 'lodash/debounce';
```

---

### Fix 4: iOS Safari Audio Player Not Working

**Symptoms**:
- Review says "No iOS Safari testing" or "Audio doesn't play on iOS"
- No lock screen controls
- Audio stops when screen locks

**Diagnosis**:
- Test on real iPhone (simulator doesn't show Media Session API)
- Check browser console for errors

**Fixes**:

**Fix 4a: Media Session API**
```javascript
// Add to AudioPlayer component
useEffect(() => {
  if ('mediaSession' in navigator && currentEpisode) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: currentEpisode.title,
      artist: currentEpisode.podcast.title,
      album: currentEpisode.podcast.title,
      artwork: [
        { src: currentEpisode.podcast.coverImageUrl, sizes: '512x512', type: 'image/jpeg' }
      ]
    });

    navigator.mediaSession.setActionHandler('play', () => audioRef.current?.play());
    navigator.mediaSession.setActionHandler('pause', () => audioRef.current?.pause());
    navigator.mediaSession.setActionHandler('seekbackward', (details) => {
      audioRef.current.currentTime = Math.max(audioRef.current.currentTime - 10, 0);
    });
    navigator.mediaSession.setActionHandler('seekforward', (details) => {
      audioRef.current.currentTime = Math.min(audioRef.current.currentTime + 10, audioRef.current.duration);
    });
  }
}, [currentEpisode]);

useEffect(() => {
  if ('mediaSession' in navigator) {
    navigator.mediaSession.playbackState = isPlaying ? 'playing' : 'paused';
  }
}, [isPlaying]);
```

**Fix 4b: iOS Autoplay Workaround**
```javascript
// Audio MUST be triggered by user gesture on iOS
const handlePlayClick = async () => {
  try {
    // iOS requires play() to be called in user event handler
    await audioRef.current.play();
    setIsPlaying(true);
  } catch (error) {
    console.error('Playback failed:', error);
    setError('Tap play to start audio');
  }
};

<audio
  ref={audioRef}
  preload="metadata"
  src={episodeAudioUrl}
/>
```

---

### Fix 5: Form Auto-Zoom on iOS

**Symptoms**:
- iOS Safari zooms in when tapping input fields
- Hard to use forms on iPhone

**Diagnosis**:
- iOS auto-zooms on inputs with font-size < 16px

**Fix**:
```css
/* Prevent iOS auto-zoom */
input, select, textarea {
  font-size: 16px;
}

/* If design requires smaller text, use this hack */
input {
  font-size: 16px;
  transform: scale(0.875);
  transform-origin: left top;
  width: 114.28%; /* compensate for scale */
}
```

---

### Fix 6: Mobile Navigation Broken

**Symptoms**:
- Desktop navigation shows on mobile
- Hamburger menu doesn't work
- Navigation items overlap

**Fix**:
```css
/* Mobile-first navigation */
@media (max-width: 768px) {
  .desktop-nav {
    display: none;
  }

  .mobile-nav {
    display: block;
  }

  .mobile-menu-button {
    min-width: 48px;
    min-height: 48px;
    padding: 12px;
  }

  .mobile-menu {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: white;
    z-index: 1000;
    padding: 20px;
  }

  .mobile-menu a {
    display: block;
    padding: 16px;
    font-size: 18px;
    min-height: 56px;
  }
}

@media (min-width: 769px) {
  .desktop-nav {
    display: flex;
  }

  .mobile-nav {
    display: none;
  }
}
```

---

### Fix 7: Missing Pages in Testing Report

**Symptoms**:
- Review says "Only 20/27 pages tested"
- Mobile testing report incomplete

**Fix**:
1. Test the missing pages (review will list them)
2. Document each page in mobile testing report
3. Include screenshots for each page
4. Test all viewports (320px, 390px, 393px, 768px)

---

**Verification After Fixes**:

```bash
# Re-run all tests
npx playwright test touch-targets.spec.ts
npx playwright test horizontal-scroll.spec.ts

# Re-run Lighthouse
lighthouse http://localhost:3000 --preset=perf --emulated-form-factor=mobile --output=json

# Check performance score
cat lighthouse-*.json | jq '.categories.performance.score * 100'
# Must be > 80

# Re-test on real devices
# iPhone: http://192.168.x.x:3000
# Android: http://192.168.x.x:3000
```

**Update Reports**:
- Update mobile testing report with fixes
- Update implementation report
- Request re-review

Good luck fixing the issues!
```

---

## Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                   F024 Implementation Workflow               │
└─────────────────────────────────────────────────────────────┘

Step 1: Developer Agent (Testing-Driven Validation)
┌─────────────────────────────────────────────────────────────┐
│ 1. Create mobile testing report                             │
│ 2. Systematically test all 27 pages at 4 viewports         │
│ 3. Document EVERY issue with screenshots                    │
│ 4. Fix responsive issues (horizontal scroll, touch targets) │
│ 5. Implement iOS Safari audio player (Media Session API)    │
│ 6. Run Lighthouse performance testing (> 80 required)       │
│ 7. Create automated tests (touch targets, horizontal scroll)│
│ 8. Test on real devices (iPhone iOS Safari, Android Chrome) │
│ 9. Update mobile testing report with all results            │
│ 10. Create implementation report                            │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    Implementation Complete
                              ↓
Step 2: Code Reviewer Agent (Mobile Testing Verification)
┌─────────────────────────────────────────────────────────────┐
│ Stage 2: Manual Testing Verification ⚠️ MOST CRITICAL       │
│   - Verify 27/27 pages tested                               │
│   - Verify all viewports tested                             │
│   - Verify screenshots exist                                │
│   - Verify real device testing                              │
│                                                              │
│ Stage 3: Lighthouse Performance ⚠️ CRITICAL                  │
│   - Run Lighthouse mobile                                   │
│   - Verify Performance > 80                                 │
│                                                              │
│ Stage 4: Touch Target Compliance ⚠️ CRITICAL                 │
│   - Run touch target tests                                  │
│   - Verify all elements ≥ 44px                              │
│                                                              │
│ Stage 5: Audio Player Mobile ⚠️ CRITICAL                     │
│   - Verify iOS Safari testing                               │
│   - Verify Media Session API                                │
│                                                              │
│ Stage 6: No Horizontal Scrolling ⚠️ CRITICAL                 │
│   - Run horizontal scroll tests                             │
│   - Verify no page scrolls horizontally                     │
│                                                              │
│ Stage 7: Desktop Regression Check 📊 HIGH                    │
│   - Verify desktop layouts not broken                       │
│                                                              │
│ DECISION: ✅ PASS or ❌ FAIL                                 │
└─────────────────────────────────────────────────────────────┘
                              ↓
                   ┌──────────┴──────────┐
                   │                     │
               ✅ PASS                ❌ FAIL
                   │                     │
                   ↓                     ↓
            Feature Complete    Step 3: Fixer Agent
                                ┌─────────────────────────────┐
                                │ Fix issues from review:     │
                                │ - Horizontal scrolling      │
                                │ - Touch targets < 44px      │
                                │ - Lighthouse score < 80     │
                                │ - Missing iOS Safari tests  │
                                │ - Incomplete testing report │
                                │                             │
                                │ Re-request review           │
                                └─────────────────────────────┘
                                         │
                                         ↓
                                 Return to Step 2
```

---

## Implementation Checklist

Use this checklist to track progress:

### Developer Agent Tasks

**Mobile Testing Setup**:
- [ ] Create mobile testing report (docs/reports/F024-mobile-testing-report.md)
- [ ] Start local dev server
- [ ] Open Chrome DevTools Device Toolbar

**Page Testing (27 pages x 4 viewports = 108 tests)**:

Public Pages (8):
- [ ] Landing page (320px, 390px, 393px, 768px)
- [ ] About page (320px, 390px, 393px, 768px)
- [ ] Browse podcasts (320px, 390px, 393px, 768px)
- [ ] Podcast detail (320px, 390px, 393px, 768px)
- [ ] Episode player (320px, 390px, 393px, 768px)
- [ ] Login (320px, 390px, 393px, 768px)
- [ ] Register (320px, 390px, 393px, 768px)
- [ ] Password reset (320px, 390px, 393px, 768px)

Dashboard Pages (10):
- [ ] Dashboard home (320px, 390px, 393px, 768px)
- [ ] My podcasts (320px, 390px, 393px, 768px)
- [ ] Create podcast (320px, 390px, 393px, 768px)
- [ ] Edit podcast (320px, 390px, 393px, 768px)
- [ ] Episodes list (320px, 390px, 393px, 768px)
- [ ] Episode detail (320px, 390px, 393px, 768px)
- [ ] RSS sources (320px, 390px, 393px, 768px)
- [ ] Add RSS source (320px, 390px, 393px, 768px)
- [ ] Analytics (320px, 390px, 393px, 768px)
- [ ] Settings (320px, 390px, 393px, 768px)

Admin Pages (9):
- [ ] Admin dashboard (320px, 390px, 393px, 768px)
- [ ] User management (320px, 390px, 393px, 768px)
- [ ] Podcast moderation (320px, 390px, 393px, 768px)
- [ ] System health (320px, 390px, 393px, 768px)
- [ ] LLM config (320px, 390px, 393px, 768px)
- [ ] Content areas (320px, 390px, 393px, 768px)
- [ ] Casters library (320px, 390px, 393px, 768px)
- [ ] Audit logs (320px, 390px, 393px, 768px)
- [ ] Feature flags (320px, 390px, 393px, 768px)

**Responsive Fixes**:
- [ ] Fix horizontal scrolling issues (all pages)
- [ ] Fix touch target sizes (≥ 44px)
- [ ] Fix form auto-zoom on iOS (font-size ≥ 16px)
- [ ] Fix responsive navigation
- [ ] Fix responsive images/media
- [ ] Fix responsive tables

**iOS Safari Audio Player**:
- [ ] Implement Media Session API
- [ ] Set metadata (title, artist, artwork)
- [ ] Set action handlers (play, pause, seek)
- [ ] Update playback state
- [ ] Update position state
- [ ] iOS autoplay workaround (user gesture required)

**Performance Optimization**:
- [ ] Run Lighthouse on key pages (mobile)
- [ ] Optimize images (Next.js Image component)
- [ ] Implement code splitting (dynamic imports)
- [ ] Optimize font loading (preload, font-display: swap)
- [ ] Reduce bundle size (< 300KB gzipped)
- [ ] Verify FCP < 1.5s, LCP < 2.5s, TTI < 3.0s

**Automated Testing**:
- [ ] Create touch target tests (Playwright)
- [ ] Create horizontal scroll tests (Playwright)
- [ ] All tests passing

**Real Device Testing**:
- [ ] Test on real iPhone (iOS Safari)
- [ ] Test audio player on iPhone
- [ ] Test lock screen controls on iPhone
- [ ] Test background audio on iPhone
- [ ] Test on real Android device (Chrome)
- [ ] Document real device testing results

**Documentation**:
- [ ] Complete mobile testing report (27/27 pages)
- [ ] Include screenshots (before/after fixes)
- [ ] Document real device testing
- [ ] Document Lighthouse scores
- [ ] Create implementation report

### Code Reviewer Agent Tasks

- [ ] Read mobile testing report
- [ ] Verify 27/27 pages tested
- [ ] Verify all viewports tested
- [ ] Verify screenshots included
- [ ] Run Lighthouse mobile (verify > 80)
- [ ] Run touch target tests (verify passing)
- [ ] Run horizontal scroll tests (verify passing)
- [ ] Verify Media Session API implemented
- [ ] Verify iOS Safari testing documented
- [ ] Verify real device testing documented
- [ ] Check desktop regression
- [ ] Create code review report
- [ ] Make PASS/FAIL decision

### Fixer Agent Tasks (if review fails)

- [ ] Read code review report
- [ ] Fix horizontal scrolling issues
- [ ] Fix touch target size issues
- [ ] Fix Lighthouse performance issues
- [ ] Fix iOS Safari audio player issues
- [ ] Fix missing pages in testing report
- [ ] Re-run all tests
- [ ] Re-run Lighthouse
- [ ] Update reports
- [ ] Request re-review

---

**Feature Complete When**:
- ✅ All 27 pages tested on all 4 viewports
- ✅ Mobile testing report complete with screenshots
- ✅ Real device testing documented (iPhone + Android)
- ✅ Lighthouse mobile performance > 80
- ✅ Touch target tests passing (all ≥ 44px)
- ✅ No horizontal scroll tests passing
- ✅ Media Session API implemented
- ✅ iOS Safari audio player working
- ✅ Desktop regression check passed
- ✅ Code review report shows PASS

---

**End of Agent Launch Prompts**
