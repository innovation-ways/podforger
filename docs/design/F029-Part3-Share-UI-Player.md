# F029-Part3 - Direct Share Links (Frontend Share UI & Embedded Player)

**Feature ID**: F029-Part3
**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Design
**Author**: AI Designer Agent
**Reviewer**: Development Team

---

## Table of Contents

1. [Overview](#1-overview)
2. [Database Changes](#2-database-changes)
3. [API Changes](#3-api-changes)
4. [Frontend Changes](#4-frontend-changes)
5. [Test Requirements](#5-test-requirements)
6. [Security Considerations](#6-security-considerations)
7. [Performance Requirements](#7-performance-requirements)
8. [Implementation Details](#8-implementation-details)
9. [Rollback Plan](#9-rollback-plan)
10. [Acceptance Criteria](#10-acceptance-criteria)
11. [Definition of Done](#11-definition-of-done)

---

## 1. Overview

### Feature Summary

Part 3 implements the complete frontend user interface for episode sharing with a Share Modal component, Public Episode Page with SSR for SEO, and an Embedded Player component for iframe embedding. This includes social media integration, QR code generation, clipboard copy functionality, and comprehensive E2E testing.

This builds on **Part 1** (Database Schema) and **Part 2** (Public API) and provides the user-facing interface for the share links feature.

### Feature ID
- **ID**: F029-Part3
- **Phase**: Phase 2 - Frontend & Admin UI
- **Priority**: HIGH
- **Effort Estimate**: Large (4-5 days)

### Dependencies
- **Depends On**:
  - F029-Part1: Direct Share Links (Database Schema & Backend Core) - REQUIRED
  - F029-Part2: Public Episode API & Player Metadata - REQUIRED
    - Needs GET /api/v1/public/episodes/share/{token}
    - Needs GET /api/v1/public/episodes/share/{token}/metadata
    - Needs GET /api/v1/public/episodes/share/{token}/audio
- **Blocks**:
  - None (this is the final part of F029)

### Affected Modules
Check all that apply:
- [ ] Backend (Python/FastAPI)
- [x] Frontend (Next.js/React)
- [ ] Database (PostgreSQL)
- [ ] TTS Service
- [ ] Task Queue / Worker
- [ ] Documentation Only

### Related Documents
- **Functional Requirements**: `docs/design/Future_Enhancements_Phase2_overview.md`
- **Part 1 Design**: `docs/design/F029-Part1-Share-Links-Database.md`
- **Part 2 Design**: `docs/design/F029-Part2-Public-API-Metadata.md`

---

## 2. Database Changes

### Schema Changes Required
- [ ] **NO** - No database changes (uses schema from Part 1)

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - No new API endpoints (uses endpoints from Part 2)

Part 3 consumes existing public API endpoints created in Part 2:
- GET `/api/v1/public/episodes/share/{share_token}`
- GET `/api/v1/public/episodes/share/{share_token}/metadata`
- GET `/api/v1/public/episodes/share/{share_token}/audio`

---

## 4. Frontend Changes

### 4.1 Frontend Changes Required
- [x] **YES** - Frontend components will be added (complete sections below)

---

### 4.2 Components Added/Modified

#### **Component 1**: ShareModal

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/components/episodes/ShareModal.tsx` |
| **Component Type** | React Modal Component |
| **Parent Component** | Episode Details Page, Episode List Item |
| **State Management** | React useState (local state) |

**Purpose**: Modal dialog for generating and sharing episode links

**Features**:
- Generate share link button (calls POST /api/v1/episodes/{id}/share)
- Copy link to clipboard button
- QR code generation (using qrcode.react library)
- Social media share buttons:
  - Twitter (with pre-filled text)
  - LinkedIn
  - Facebook
  - Email (mailto link)
- Revoke share link button (calls DELETE /api/v1/episodes/{id}/share)
- Share analytics display (view count)

**Props**:
```typescript
interface ShareModalProps {
  episode: Episode;
  isOpen: boolean;
  onClose: () => void;
}
```

**State**:
```typescript
interface ShareModalState {
  shareLink: string | null;
  isGenerating: boolean;
  isRevoking: boolean;
  copySuccess: boolean;
  error: string | null;
}
```

**UI Mockup**:
```
┌─────────────────────────────────────────────┐
│ Share Episode: "Episode 15: AI Breakthroughs"│
│                                        [X]   │
├─────────────────────────────────────────────┤
│                                             │
│ Share Link:                                 │
│ https://podforger.com/share/a1b2c3d4... [📋]│
│                                             │
│ ┌───────────┐                               │
│ │ QR CODE   │                               │
│ │           │                               │
│ └───────────┘                               │
│                                             │
│ Share on:                                   │
│ [Twitter] [LinkedIn] [Facebook] [Email]     │
│                                             │
│ Views: 142                                  │
│                                             │
│ [Revoke Share Link]                         │
│                                             │
└─────────────────────────────────────────────┘
```

**API Calls**:
1. On mount (if share already exists): GET /api/v1/episodes/{id}/share
2. On "Generate Share Link": POST /api/v1/episodes/{id}/share
3. On "Revoke Share Link": DELETE /api/v1/episodes/{id}/share

**Error Handling**:
- Network errors: Show "Failed to generate share link" toast
- 400 (episode not completed): Show "Episode must be completed to share"
- 403 (not authorized): Show "You don't have permission to share this episode"

---

#### **Component 2**: PublicEpisodePage

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/app/share/[token]/page.tsx` |
| **Component Type** | Next.js 15 Page Component (App Router) |
| **Rendering** | Server-Side Rendered (SSR) for SEO |
| **Route** | `/share/[token]` |

**Purpose**: Public page for viewing shared episodes with SEO optimization

**Features**:
- Server-side data fetching (calls GET /api/v1/public/episodes/share/{token})
- Server-side meta tag injection (Open Graph, Twitter Card)
- Audio player component (play/pause, seek, volume)
- Episode details display (title, description, publish date)
- Podcast information (title, cover image)
- Casters list (names, avatars)
- View count display
- Link to podcast homepage
- Embedded player iframe code snippet (copy to clipboard)

**Server-Side Data Fetching**:
```typescript
export async function generateMetadata({ params }: { params: { token: string } }): Promise<Metadata> {
  const metadataRes = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1/public/episodes/share/${params.token}/metadata`);
  const metadata = await metadataRes.json();

  return {
    title: metadata.open_graph['og:title'],
    description: metadata.open_graph['og:description'],
    openGraph: {
      type: 'music.song',
      title: metadata.open_graph['og:title'],
      description: metadata.open_graph['og:description'],
      url: metadata.open_graph['og:url'],
      images: [metadata.open_graph['og:image']],
      audio: metadata.open_graph['og:audio'],
    },
    twitter: {
      card: 'player',
      title: metadata.twitter_card['twitter:title'],
      description: metadata.twitter_card['twitter:description'],
      images: [metadata.twitter_card['twitter:image']],
      players: {
        playerUrl: metadata.twitter_card['twitter:player'],
        streamUrl: metadata.open_graph['og:audio'],
        width: 480,
        height: 320,
      },
    },
  };
}
```

**Page Structure**:
```tsx
export default async function PublicEpisodePage({ params }: { params: { token: string } }) {
  const episode = await fetchEpisode(params.token);

  return (
    <div className="public-episode-container">
      <header>
        <img src={episode.podcast.cover_image_url} alt="Podcast cover" />
        <h1>{episode.title}</h1>
        <p>{episode.podcast.title}</p>
      </header>

      <AudioPlayer audioUrl={episode.audio_file_url} />

      <section>
        <h2>About this episode</h2>
        <p>{episode.description}</p>
      </section>

      <section>
        <h3>Hosted by</h3>
        <CastersList casters={episode.casters} />
      </section>

      <footer>
        <p>Views: {episode.share_view_count}</p>
        <p>Published: {formatDate(episode.published_at)}</p>
      </footer>

      <EmbedCodeSnippet token={params.token} />
    </div>
  );
}
```

**Error Handling (404 Page)**:
```tsx
export default function NotFound() {
  return (
    <div className="not-found">
      <h1>Episode Not Found</h1>
      <p>This shared episode link is invalid or has been disabled.</p>
      <a href="/">Return to homepage</a>
    </div>
  );
}
```

---

#### **Component 3**: AudioPlayer

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/components/player/AudioPlayer.tsx` |
| **Component Type** | React Component (HTML5 Audio) |
| **State Management** | React useState (local state) |

**Purpose**: Audio player for public episode page

**Features**:
- Play/pause button
- Seek bar (clickable, draggable)
- Current time / duration display
- Volume control slider
- Playback speed control (1x, 1.25x, 1.5x, 2x)
- 15 second skip forward/backward buttons
- Keyboard shortcuts (space = play/pause, left/right = seek)

**Props**:
```typescript
interface AudioPlayerProps {
  audioUrl: string;
  episodeTitle: string;
}
```

**State**:
```typescript
interface AudioPlayerState {
  isPlaying: boolean;
  currentTime: number;
  duration: number;
  volume: number;
  playbackRate: number;
  isLoading: boolean;
}
```

**UI Mockup**:
```
┌─────────────────────────────────────────────────┐
│ [▶️] Episode 15: AI Breakthroughs                │
│                                                 │
│ ●━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━○   │
│ 12:34                                    30:00  │
│                                                 │
│ [⏪15s] [⏩15s]  [🔊 ▬▬▬▬▬○▬▬] [1x ▼]         │
└─────────────────────────────────────────────────┘
```

**Event Tracking**:
- Track play events (analytics)
- Track pause events
- Track seek events
- Track completion (listened to 90%+)

---

#### **Component 4**: EmbeddedPlayer

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/app/share/[token]/embed/page.tsx` |
| **Component Type** | Next.js Page Component (Minimal Layout) |
| **Rendering** | Server-Side Rendered |
| **Route** | `/share/[token]/embed` |

**Purpose**: Minimal iframe-friendly player for embedding on other websites

**Features**:
- Minimal UI (no header/footer)
- Audio player only (play/pause, seek, volume)
- Episode title display
- "Listen on PodForger" link (opens full page)
- Transparent background option (query param: ?transparent=true)

**Page Structure**:
```tsx
export default async function EmbeddedPlayerPage({ params, searchParams }: {
  params: { token: string },
  searchParams: { transparent?: string }
}) {
  const episode = await fetchEpisode(params.token);
  const isTransparent = searchParams.transparent === 'true';

  return (
    <div className={`embedded-player ${isTransparent ? 'transparent' : ''}`}>
      <AudioPlayer audioUrl={episode.audio_file_url} episodeTitle={episode.title} />
      <a href={`/share/${params.token}`} target="_blank" rel="noopener">
        Listen on PodForger ↗
      </a>
    </div>
  );
}
```

**Iframe Embed Code** (provided by ShareModal and PublicEpisodePage):
```html
<iframe
  src="https://podforger.com/share/a1b2c3d4-e5f6-4789-a012-3456789abcde/embed"
  width="100%"
  height="200"
  frameborder="0"
  allow="autoplay"
  title="PodForger Embedded Player"
></iframe>
```

---

#### **Component 5**: QRCodeGenerator

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/components/sharing/QRCodeGenerator.tsx` |
| **Component Type** | React Component |
| **Library** | qrcode.react (https://github.com/zpao/qrcode.react) |

**Purpose**: Generate QR code for share link

**Props**:
```typescript
interface QRCodeGeneratorProps {
  shareUrl: string;
  size?: number; // Default: 200
}
```

**Implementation**:
```tsx
import { QRCodeSVG } from 'qrcode.react';

export function QRCodeGenerator({ shareUrl, size = 200 }: QRCodeGeneratorProps) {
  return (
    <div className="qr-code-container">
      <QRCodeSVG
        value={shareUrl}
        size={size}
        level="H" // High error correction
        includeMargin={true}
      />
      <p>Scan to listen</p>
    </div>
  );
}
```

---

#### **Component 6**: SocialShareButtons

| Attribute | Value |
|-----------|-------|
| **File Path** | `frontend/src/components/sharing/SocialShareButtons.tsx` |
| **Component Type** | React Component |
| **Integration** | Web Share API + Fallback Links |

**Purpose**: Social media share buttons with native share dialog fallback

**Props**:
```typescript
interface SocialShareButtonsProps {
  shareUrl: string;
  title: string;
  description: string;
}
```

**Share Targets**:
1. **Twitter**:
   - URL: `https://twitter.com/intent/tweet?text=${title}&url=${shareUrl}`
   - Pre-filled text: "Just listened to {title} on @podforger"

2. **LinkedIn**:
   - URL: `https://www.linkedin.com/sharing/share-offsite/?url=${shareUrl}`

3. **Facebook**:
   - URL: `https://www.facebook.com/sharer/sharer.php?u=${shareUrl}`

4. **Email**:
   - URL: `mailto:?subject=${title}&body=Check out this podcast episode: ${shareUrl}`

5. **Native Share** (if available):
   - Use Web Share API (`navigator.share()`) on mobile devices

**Implementation**:
```tsx
export function SocialShareButtons({ shareUrl, title, description }: SocialShareButtonsProps) {
  const handleNativeShare = async () => {
    if (navigator.share) {
      await navigator.share({ title, text: description, url: shareUrl });
    }
  };

  return (
    <div className="social-share-buttons">
      {navigator.share && (
        <button onClick={handleNativeShare}>
          Share
        </button>
      )}
      <a href={`https://twitter.com/intent/tweet?text=${encodeURIComponent(title)}&url=${encodeURIComponent(shareUrl)}`} target="_blank">
        Twitter
      </a>
      <a href={`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(shareUrl)}`} target="_blank">
        LinkedIn
      </a>
      <a href={`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}`} target="_blank">
        Facebook
      </a>
      <a href={`mailto:?subject=${encodeURIComponent(title)}&body=${encodeURIComponent(`Check out this episode: ${shareUrl}`)}`}>
        Email
      </a>
    </div>
  );
}
```

---

### 4.3 Routing Changes

**New Routes**:
1. `/share/[token]` - Public episode page (SSR)
2. `/share/[token]/embed` - Embedded player (SSR)

**Existing Routes (Modified)**:
- Episode details page: Add "Share" button that opens ShareModal

---

### 4.4 State Management

**No Global State Required** - All components use local React state

**API Client**:
- Use existing `api.ts` utility for authenticated endpoints (POST/DELETE /episodes/{id}/share)
- Create new `publicApi.ts` utility for public endpoints (no authentication)

---

## 5. Test Requirements

### Test Coverage Target
- **Minimum Coverage**: 80% (frontend)
- **Target Coverage**: 85%+

---

### 5.1 Unit Tests

**Test File**: `frontend/src/components/episodes/__tests__/ShareModal.test.tsx`

**Test Cases Required** (12+ tests):

1. **test_share_modal_renders_when_open**
   - isOpen=true → Modal visible
   - isOpen=false → Modal hidden

2. **test_share_modal_displays_existing_share_link**
   - Episode has share_token
   - Modal shows share URL
   - Shows "Copy Link" button

3. **test_share_modal_generate_button_calls_api**
   - Click "Generate Share Link"
   - POST /api/v1/episodes/{id}/share called
   - Share link displayed after success

4. **test_share_modal_copy_link_to_clipboard**
   - Click "Copy Link" button
   - navigator.clipboard.writeText() called with share URL
   - Success message displayed

5. **test_share_modal_qr_code_generated**
   - Share link exists
   - QR code component rendered with correct URL

6. **test_share_modal_social_buttons_render**
   - Share link exists
   - Twitter, LinkedIn, Facebook, Email buttons visible

7. **test_share_modal_revoke_link_calls_api**
   - Click "Revoke Share Link"
   - DELETE /api/v1/episodes/{id}/share called
   - Share link cleared after success

8. **test_share_modal_handles_generate_error**
   - POST /episodes/{id}/share returns 400
   - Error message displayed
   - Share link not shown

9. **test_share_modal_displays_view_count**
   - Episode has share_view_count=142
   - Modal shows "Views: 142"

10. **test_share_modal_closes_on_x_button**
    - Click X button
    - onClose() called
    - Modal hidden

11. **test_share_modal_social_links_correct_format**
    - Twitter link includes encoded title and URL
    - Email link includes subject and body

12. **test_share_modal_disabled_if_episode_not_completed**
    - Episode status != "completed"
    - "Generate Share Link" button disabled
    - Tooltip shows "Episode must be completed to share"

---

**Test File**: `frontend/src/components/player/__tests__/AudioPlayer.test.tsx`

**Test Cases Required** (10+ tests):

1. **test_audio_player_renders_with_controls**
   - Play/pause button visible
   - Seek bar visible
   - Volume control visible

2. **test_audio_player_plays_on_play_button_click**
   - Click play button
   - HTMLAudioElement.play() called
   - Button changes to pause icon

3. **test_audio_player_pauses_on_pause_button_click**
   - Audio playing
   - Click pause button
   - HTMLAudioElement.pause() called

4. **test_audio_player_seek_updates_current_time**
   - Click seek bar at 50%
   - currentTime updated to duration * 0.5

5. **test_audio_player_volume_control_updates_volume**
   - Drag volume slider to 50%
   - volume updated to 0.5

6. **test_audio_player_playback_speed_changes**
   - Click playback speed (1x → 1.25x)
   - playbackRate updated to 1.25

7. **test_audio_player_skip_forward_15_seconds**
   - currentTime = 10s
   - Click skip forward
   - currentTime = 25s

8. **test_audio_player_skip_backward_15_seconds**
   - currentTime = 30s
   - Click skip backward
   - currentTime = 15s

9. **test_audio_player_keyboard_shortcuts**
   - Press Space → play/pause
   - Press ArrowRight → seek +5s
   - Press ArrowLeft → seek -5s

10. **test_audio_player_displays_duration**
    - Audio loaded
    - Duration displayed as "MM:SS"

---

### 5.2 Integration Tests (Frontend)

**Test File**: `frontend/src/app/share/__tests__/PublicEpisodePage.test.tsx`

**Test Cases Required** (8+ tests):

1. **test_public_episode_page_fetches_data_server_side**
   - GET /api/v1/public/episodes/share/{token} called server-side
   - Page rendered with episode data

2. **test_public_episode_page_displays_episode_details**
   - Episode title, description, publish date displayed
   - Podcast title and cover image displayed

3. **test_public_episode_page_renders_audio_player**
   - AudioPlayer component rendered
   - audioUrl prop set correctly

4. **test_public_episode_page_displays_casters**
   - Casters list rendered
   - Caster names and avatars displayed

5. **test_public_episode_page_displays_view_count**
   - share_view_count displayed

6. **test_public_episode_page_404_for_invalid_token**
   - GET /share/invalid-token
   - 404 Not Found page rendered

7. **test_public_episode_page_injects_open_graph_meta_tags**
   - Meta tags present in <head>
   - og:title, og:description, og:image, og:audio set

8. **test_public_episode_page_injects_twitter_card_meta_tags**
   - twitter:card, twitter:title, twitter:player set

---

### 5.3 E2E Tests

**Test File**: `frontend/e2e/share-episode.spec.ts`

**Test Cases Required** (15+ tests):

1. **test_e2e_user_generates_share_link**
   - Log in
   - Navigate to episode
   - Click "Share" button
   - Click "Generate Share Link"
   - Share link displayed

2. **test_e2e_user_copies_share_link_to_clipboard**
   - Generate share link
   - Click "Copy Link"
   - Clipboard contains share URL
   - Success message displayed

3. **test_e2e_user_opens_public_episode_page**
   - Generate share link
   - Open share URL in new tab
   - Episode page loads
   - Episode details visible

4. **test_e2e_public_user_plays_episode**
   - Open share URL (unauthenticated)
   - Click play button
   - Audio starts playing
   - Seek bar updates

5. **test_e2e_user_revokes_share_link**
   - Generate share link
   - Click "Revoke Share Link"
   - Confirmation modal appears
   - Confirm revocation
   - Share link cleared

6. **test_e2e_revoked_share_link_returns_404**
   - Revoke share link
   - Open share URL
   - 404 Not Found page displayed

7. **test_e2e_qr_code_generated**
   - Generate share link
   - QR code visible in modal
   - QR code scannable (use test library)

8. **test_e2e_social_share_buttons_work**
   - Generate share link
   - Click Twitter button
   - Twitter share dialog opens (or new tab with correct URL)

9. **test_e2e_embedded_player_loads**
   - Open /share/{token}/embed
   - Minimal player rendered
   - Audio playable

10. **test_e2e_embed_code_snippet_copyable**
    - Open public episode page
    - Click "Get Embed Code"
    - Iframe code displayed
    - Click "Copy Code"
    - Clipboard contains iframe HTML

11. **test_e2e_view_count_increments**
    - Generate share link
    - Note view count
    - Open share URL in new tab
    - Return to share modal
    - View count incremented by 1

12. **test_e2e_meta_tags_visible_in_page_source**
    - Open share URL
    - View page source
    - og:title, og:description, og:image tags present

13. **test_e2e_cannot_share_non_completed_episode**
    - Navigate to pending episode
    - Click "Share" button
    - "Generate Share Link" button disabled
    - Tooltip shows error

14. **test_e2e_cannot_share_other_user_episode**
    - Log in as User A
    - Try to open share modal for User B's episode
    - 403 error or button not visible

15. **test_e2e_audio_player_keyboard_shortcuts**
    - Open public episode page
    - Press Space → audio plays/pauses
    - Press ArrowRight → seek forward
    - Press ArrowLeft → seek backward

---

## 6. Security Considerations

### Security Requirements
- [x] **Authentication Required**: Yes (for ShareModal authenticated endpoints)
- [ ] **Authorization Required**: Episode ownership validated (for ShareModal)
- [x] **Input Validation**: Share token format validation on client
- [x] **Output Sanitization**: Episode titles/descriptions sanitized (prevent XSS)

---

### 6.1 Input Validation

**Fields to Validate**:
| Field | Validation Rules |
|-------|------------------|
| share_token (URL param) | Must be valid UUID4 format (36 chars) |
| Clipboard content | Validate before copying (must be valid URL) |

**Validation Implementation**:
```typescript
const UUID4_PATTERN = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;

function validateShareToken(token: string): boolean {
  return UUID4_PATTERN.test(token);
}
```

---

### 6.2 Security Checklist

- [x] **XSS Prevention**: Episode titles/descriptions sanitized before rendering
- [x] **CSRF Prevention**: API requests use CSRF tokens (if applicable)
- [x] **Iframe Sandboxing**: Embedded player uses restrictive iframe sandbox (if needed)
- [x] **Authentication**: ShareModal API calls use JWT tokens
- [x] **Authorization**: Episode ownership validated before showing "Share" button
- [ ] **Secrets Management**: N/A (no secrets in frontend)
- [x] **HTTPS Only**: Enforced in production
- [x] **Content Security Policy**: CSP headers allow iframe embedding

**Additional Security Measures**:
- Episode content sanitized with DOMPurify before rendering
- Share URLs validated before copying to clipboard
- Embedded player sandboxed (allow-scripts, allow-same-origin)
- No inline scripts in public episode page (CSP compliant)

---

### 6.3 Security Scanning

**Tools to Run**:
- [ ] `npm audit` (check for vulnerable dependencies)
- [ ] Manual XSS testing (inject <script> tags in episode titles)
- [ ] Manual review of embedded player iframe security

**Expected Result**: No HIGH or CRITICAL severity issues

---

## 7. Performance Requirements

### Performance Targets

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Public Episode Page Load (p95) | < 1.5s | Lighthouse, WebPageTest |
| Time to Interactive (TTI) | < 3s | Lighthouse |
| First Contentful Paint (FCP) | < 1s | Lighthouse |
| Largest Contentful Paint (LCP) | < 2.5s | Lighthouse (Core Web Vitals) |
| Cumulative Layout Shift (CLS) | < 0.1 | Lighthouse (Core Web Vitals) |
| Audio Player Load Time | < 500ms | Custom analytics |

---

### 7.1 Frontend Performance

**Optimization Strategies**:
- [x] Server-Side Rendering (SSR) for public episode page (SEO + performance)
- [x] Image optimization (Next.js Image component for podcast covers)
- [x] Code splitting (lazy load ShareModal, AudioPlayer)
- [x] Bundle size optimization (tree-shaking, minification)
- [x] Audio streaming (don't download entire file upfront)
- [x] Meta tag generation server-side (no client-side fetch)

**Bundle Size Targets**:
- ShareModal component: < 50 KB
- AudioPlayer component: < 30 KB
- PublicEpisodePage: < 100 KB (initial bundle)

---

### 7.2 Caching Strategy

**Caching Needed**: [x] Yes

**Cache Implementation**:
| Resource | Cache Strategy | TTL | Headers |
|----------|----------------|-----|---------|
| Public episode page HTML | CDN edge cache | 5 minutes | Cache-Control: public, s-maxage=300, stale-while-revalidate=3600 |
| Audio files | CDN cache | 1 day | Cache-Control: public, max-age=86400, immutable |
| Podcast cover images | CDN cache | 1 week | Cache-Control: public, max-age=604800, immutable |
| Meta tag API responses | No cache (dynamic) | 0 | Cache-Control: no-cache |

**ISR (Incremental Static Regeneration)**:
```typescript
// Public episode page with revalidation
export const revalidate = 300; // Revalidate every 5 minutes
```

---

## 8. Implementation Details

### 8.1 Frontend Implementation

**Files to Create/Modify**:
- `frontend/src/components/episodes/ShareModal.tsx` - NEW (Share modal component)
- `frontend/src/components/player/AudioPlayer.tsx` - NEW (Audio player UI)
- `frontend/src/components/sharing/QRCodeGenerator.tsx` - NEW (QR code generation)
- `frontend/src/components/sharing/SocialShareButtons.tsx` - NEW (Social share buttons)
- `frontend/src/app/share/[token]/page.tsx` - NEW (Public episode page - SSR)
- `frontend/src/app/share/[token]/embed/page.tsx` - NEW (Embedded player page)
- `frontend/src/app/share/[token]/not-found.tsx` - NEW (404 page for invalid tokens)
- `frontend/src/lib/publicApi.ts` - NEW (Public API client - no auth)
- `frontend/src/app/episodes/[id]/page.tsx` - MODIFIED (Add "Share" button)

**Key Technologies**:
- Next.js 15 (App Router, SSR)
- React 19
- TypeScript
- TailwindCSS (styling)
- qrcode.react (QR code generation)
- DOMPurify (XSS sanitization)

---

### 8.2 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle:

**Step 1: RED (Write Failing Test)**
```typescript
// ShareModal.test.tsx
it('should display share link after generation', async () => {
  const mockEpisode = { id: 123, title: 'Test', status: 'completed', share_token: null };
  const mockApi = { post: jest.fn().mockResolvedValue({ share_token: 'abc-123', share_url: 'https://...' }) };

  render(<ShareModal episode={mockEpisode} isOpen={true} onClose={jest.fn()} />);

  fireEvent.click(screen.getByText('Generate Share Link'));
  await waitFor(() => {
    expect(screen.getByText(/https:\/\//)).toBeInTheDocument();
  });
});
```

**Step 2: GREEN (Minimal Code to Pass)**
```typescript
// ShareModal.tsx
export function ShareModal({ episode, isOpen, onClose }: ShareModalProps) {
  const [shareLink, setShareLink] = useState<string | null>(episode.share_token ? `https://podforger.com/share/${episode.share_token}` : null);

  const handleGenerate = async () => {
    const response = await api.post(`/episodes/${episode.id}/share`);
    setShareLink(response.share_url);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose}>
      <button onClick={handleGenerate}>Generate Share Link</button>
      {shareLink && <div>{shareLink}</div>}
    </Modal>
  );
}
```

**Step 3: REFACTOR (Improve Code)**
- Add loading state
- Add error handling
- Add copy to clipboard
- Add QR code
- Add social share buttons
- Tests still pass

---

## 9. Rollback Plan

### Rollback Triggers
Rollback should be initiated if:
- [ ] Deployment causes production errors
- [ ] Performance degrades significantly (LCP > 4s)
- [ ] Security vulnerability discovered
- [ ] Public episode pages not loading

---

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Verify Application**
```bash
# Check application health
curl https://podforger.com/health

# Test public episode page
curl https://podforger.com/share/<test-token>

# Run smoke tests
npm run test:e2e:smoke
```

**Step 3: Clear CDN Cache**
```bash
# Clear Cloudflare cache for /share/* routes
curl -X POST "https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache" \
  -H "Authorization: Bearer <token>" \
  -d '{"prefixes": ["/share/"]}'
```

**No database migration to rollback** (Part 3 doesn't modify database).

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] Team notified of rollback procedure

---

## 10. Acceptance Criteria

All criteria must be met for feature to be considered complete:

### Functional Criteria
- [ ] Users can generate share links for completed episodes
- [ ] Share modal displays share URL, QR code, social buttons
- [ ] Users can copy share link to clipboard
- [ ] Users can revoke share links
- [ ] Public episode page loads without authentication
- [ ] Public episode page displays episode details and audio player
- [ ] Audio player supports play/pause, seek, volume, speed control
- [ ] Embedded player loads in iframe
- [ ] Social share buttons open correct platforms with pre-filled content
- [ ] QR code is scannable and links to public episode page
- [ ] View count increments on public episode page access
- [ ] Revoked shares return 404 on public page

### SEO Criteria
- [ ] Open Graph meta tags present in <head>
- [ ] Twitter Card meta tags present in <head>
- [ ] Canonical URL set correctly
- [ ] Structured data (JSON-LD) for podcast episode
- [ ] Server-side rendering works (no JS required for content)
- [ ] Lighthouse SEO score > 90

### Performance Criteria
- [ ] LCP < 2.5s (Core Web Vitals)
- [ ] CLS < 0.1 (Core Web Vitals)
- [ ] FCP < 1s
- [ ] TTI < 3s
- [ ] Bundle size optimized (< 100 KB initial bundle)

### Testing Criteria
- [ ] All unit tests pass (30+ tests)
- [ ] All E2E tests pass (15+ tests)
- [ ] Test coverage ≥ 80%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before feature is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 80% (verified with coverage report)
- [ ] No linting errors (`npm run lint` passes)
- [ ] No type errors (`npm run type-check` passes)
- [ ] No security vulnerabilities (`npm audit` clean)

### Documentation ✅
- [ ] This design document complete
- [ ] Component documentation added (JSDoc comments)
- [ ] README updated with share feature documentation

### Frontend Alignment ✅
- [ ] All components styled with TailwindCSS
- [ ] Responsive design works (mobile, tablet, desktop)
- [ ] Accessibility (WCAG 2.1 AA compliant)
- [ ] Dark mode support (if applicable)

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in staging
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] SEO requirements met
- [ ] Lighthouse score > 90

---

## Cross-References

### Related Documents
- **Part 1 Design**: `docs/design/F029-Part1-Share-Links-Database.md`
- **Part 2 Design**: `docs/design/F029-Part2-Public-API-Metadata.md`
- **Implementation Prompt**: `docs/prompts/F029-Part3-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F029-Part3-review-prompt.md`
- **Agent Launch**: `docs/prompts/F029-Part3-agent-launch.md`
- **Implementation Report**: `docs/reports/F029-Part3-implementation-report.md` (generated)
- **Code Review Report**: `docs/reports/F029-Part3-code-review-report.md` (generated)

### Related Features
- **Depends On**: F029-Part1 (REQUIRED), F029-Part2 (REQUIRED)
- **Blocks**: None (final part)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F029-Part3-share-ui-player`
- **Git Commits**: TBD

---

**Document End**
