# DD-F108: Podcast Creation Wizard Redesign

**Version**: 1.0
**Status**: Draft
**Created**: 2026-01-12
**Author**: AI Designer Agent
**Feature ID**: F108

---

## 1. Overview

### 1.1 Problem Statement

The current podcast creation wizard has several UX and technical issues:

1. **Incorrect Step Order**: Content Areas (Step 4) should be selected BEFORE Casters (Step 3), as casters are filtered by content area. Users need to know podcast categories before naming their podcast.

2. **Missing Content Area Descriptions**: The `content_areas.description` field exists but is not displayed, leaving users without context about each category.

3. **Caster Photos Not Loading**: Backend returns a redirect to `/assets/caster_pics/{filename}` which doesn't resolve because the backend doesn't serve frontend static files. Frontend should use `profilePic` directly.

4. **Voice Samples Not Playing**: Voice sample files need proper `VOICES_DIR` configuration to point to `backend/voices/` for local development.

5. **Seed Data Mismatch**: The `003_casters_reference.sql` seed file has outdated `voice_filename` values that don't match actual files.

### 1.2 Proposed Solution

Redesign the wizard with:
- **New step order**: Content Area → Basic Info → Episode Config → Casters → Review
- **Enhanced Content Area step**: Show descriptions, improve visual design
- **Fixed Caster step**: Proper photo/voice loading, filtered by selected content areas
- **Configuration updates**: Add `VOICES_DIR` to environment configuration
- **Seed data update**: Align voice_filename values with actual files

### 1.3 Scope

| In Scope | Out of Scope |
|----------|--------------|
| Wizard step reordering | New content areas |
| Content area description display | Caster management UI |
| Caster photo bug fix | Voice file generation |
| Voice sample configuration | Admin wizard configuration |
| Seed data synchronization | Mobile-specific optimizations |
| Unit and E2E tests | Backend API changes (minimal) |

---

## 2. User Stories

### US-1: Content Area First Selection
**As a** podcast creator
**I want to** select my podcast's content area before naming it
**So that** I understand available categories and can choose an appropriate name

**Acceptance Criteria**:
- Content Area selection is Step 1 of the wizard
- Each content area displays name, icon, AND description
- User can select 1-3 content areas
- Selection persists when navigating between steps

### US-2: Informed Content Area Choice
**As a** podcast creator
**I want to** see descriptions for each content area
**So that** I understand what topics each category covers

**Acceptance Criteria**:
- Description is visible on content area cards
- Descriptions are readable (not truncated excessively)
- Visual hierarchy: Name > Icon > Description

### US-3: Relevant Caster Selection
**As a** podcast creator
**I want to** see only casters relevant to my chosen content areas
**So that** I can select appropriate voices for my podcast topic

**Acceptance Criteria**:
- Casters are filtered by ALL selected content areas
- If 3 areas selected (5 casters each), show up to 15 casters
- Caster photos load correctly
- Voice samples play when clicked

### US-4: Voice Preview
**As a** podcast creator
**I want to** preview caster voices before selecting
**So that** I can choose voices that match my podcast style

**Acceptance Criteria**:
- Play button appears on caster avatar hover
- Voice sample plays when clicked
- Visual feedback shows playback state
- Graceful handling if voice unavailable

---

## 3. Technical Design

### 3.1 New Wizard Step Order

```
BEFORE (Current):
Step 1: BasicInfoStep      → Title, description, cover
Step 2: EpisodeConfigStep  → Segments, duration, schedule
Step 3: CastersStep        → Host + guests (no filtering)
Step 4: ContentAreasStep   → Select 1-3 areas
Step 5: ReviewStep         → Confirmation

AFTER (F108):
Step 1: ContentAreasStep   → Select 1-3 areas (SHOWS DESCRIPTIONS)
Step 2: BasicInfoStep      → Title, description, cover
Step 3: EpisodeConfigStep  → Segments, duration, schedule
Step 4: CastersStep        → Host + guests (FILTERED by Step 1)
Step 5: ReviewStep         → Confirmation
```

### 3.2 Component Changes

#### 3.2.1 Main Wizard Page
**File**: `frontend/app/(dashboard)/podcasts/new/page.tsx`

**Changes**:
1. Reorder step titles array:
```typescript
// BEFORE
const STEP_TITLES = ['Basic Info', 'Episode Config', 'Casters', 'Content Areas', 'Review'];

// AFTER
const STEP_TITLES = ['Content Area', 'Basic Info', 'Episode Config', 'Casters', 'Review'];
```

2. Update step rendering switch statement to match new order

3. Initialize `contentAreaIds` as empty array (no default selection)

#### 3.2.2 Content Areas Step Enhancement
**File**: `frontend/components/podcasts/wizard/ContentAreasStep.tsx`

**Changes**:
1. Display `description` field in content area cards
2. Improve card layout for readability
3. Add visual feedback for selection state

**New Card Layout**:
```
┌─────────────────────────────────────────────┐
│  [Icon]  Technology & AI           [✓]     │
│                                             │
│  Tech trends, artificial intelligence,      │
│  software, gadgets, and the digital future  │
│                                             │
└─────────────────────────────────────────────┘
```

#### 3.2.3 Caster Card Photo Fix
**File**: `frontend/components/podcasts/wizard/CasterCard.tsx`

**Current Code (Bug)**:
```typescript
// Line 66-69: Uses backend redirect URL
const avatarUrl = imageError
  ? DEFAULT_CASTER_AVATAR
  : (caster.avatarUrl || castersApi.getAvatarUrl(casterId) || DEFAULT_CASTER_AVATAR);
```

**Fixed Code**:
```typescript
// Use profilePic directly for static file access
const getAvatarUrl = () => {
  if (imageError) return DEFAULT_CASTER_AVATAR;

  // F108: Use profilePic for direct static file access
  if (caster.profilePic) {
    return `/assets/caster_pics/${caster.profilePic}`;
  }

  // Fallback to avatarUrl if profilePic not available
  if (caster.avatarUrl) {
    return caster.avatarUrl;
  }

  return DEFAULT_CASTER_AVATAR;
};

const avatarUrl = getAvatarUrl();
```

#### 3.2.4 Casters Step - No Structural Changes Required
**File**: `frontend/components/podcasts/wizard/CastersStep.tsx`

The filtering logic already exists (lines 50-72). Since Content Area is now Step 1, `data.contentAreaIds` will be populated when Casters Step (now Step 4) renders.

**Verification Needed**: Ensure the caster query depends on `data.contentAreaIds` correctly.

### 3.3 Configuration Changes

#### 3.3.1 Backend Environment Configuration
**File**: `backend/.env.example`

**Add**:
```env
# Voice Samples Directory
# Path to directory containing voice sample WAV files
# Docker: /voices (default)
# Local development: ./voices
VOICES_DIR=./voices
```

**File**: `backend/app/core/config.py`

The setting already exists:
```python
VOICES_DIR: str = "/voices"  # Line 99
```

No code change needed - just environment variable configuration.

### 3.4 Seed Data Update

**File**: `database/seed/003_casters_reference.sql`

**Issue**: Current seed has generic voice filenames (`en-Alice_woman`) but actual files use caster-specific names (`society-culture_nadia_hollister.wav`).

**Database State**: Already updated with correct values (verified via query).

**Action**: Update seed file to match database and actual files for consistency.

**Example Change**:
```sql
-- BEFORE
... 'en-Alice_woman', 'en', 'society-culture_dr_nadia_hollister.jpeg' ...

-- AFTER
... 'society-culture_nadia_hollister.wav', 'en', 'society-culture_dr_nadia_hollister.jpeg' ...
```

### 3.5 Type Definitions

**File**: `frontend/lib/types/wizard.ts`

Ensure `CasterReference` type includes `profilePic`:
```typescript
interface CasterReference {
  casterRefId: number;
  contentAreaSlug: string;
  casterName: string;
  casterBio: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  voiceFilename: string;
  languageCode: string;
  isActive: boolean;
  hasAvatar: boolean;
  hasVoiceSample: boolean;
  avatarUrl?: string;
  voiceSampleUrl?: string;
  profilePic?: string | null;  // F105 - verify exists
}
```

---

## 4. UI/UX Design

### 4.1 Content Area Step (New Step 1)

**Layout**: Grid of cards (2-3 columns on desktop, 1 on mobile)

**Card Design**:
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│   ┌──────┐    Technology & AI                     ┌───┐    │
│   │ Icon │                                        │ ✓ │    │
│   │ 48px │    Tech trends, artificial             └───┘    │
│   └──────┘    intelligence, software,                      │
│               gadgets, and the digital future              │
│                                                             │
└─────────────────────────────────────────────────────────────┘

States:
- Default: bg-secondary/40, border-border/50
- Hover: border-primary/30, shadow-lg
- Selected: border-primary, ring-2, bg-primary/5
- Disabled (3 selected): opacity-40
```

**Selection Indicator**:
- Checkbox in top-right corner
- Counter showing "X of 3 selected"
- Warning when approaching limit

### 4.2 Caster Card with Photos

**Photo Display**:
- 64x64px circular avatar
- Fallback to `/assets/default_caster_logo.png` on error
- Play button overlay on hover (if voice sample available)

**Voice Sample UX**:
- Click avatar to play/pause
- Loading spinner during buffering
- Error state with muted icon if unavailable

### 4.3 Step Navigation

**Progress Indicator**:
```
[1] Content Area  →  [2] Basic Info  →  [3] Episode  →  [4] Casters  →  [5] Review
     ●                    ○                 ○               ○              ○
```

---

## 5. Data Flow

### 5.1 Wizard State

```typescript
interface WizardFormData {
  // Step 1: Content Areas (F108 - now first)
  contentAreaIds: number[];  // 1-3 selections

  // Step 2: Basic Info
  title: string;
  description: string;
  descriptionLlm?: string;
  language: string;
  coverImageId?: string;

  // Step 3: Episode Config
  segments: SegmentConfig[];
  targetDuration: number;
  frequency: string;
  scheduleConfig?: ScheduleConfig;

  // Step 4: Casters
  hostCasterId: number;
  guestCasterIds: number[];  // 0-3 guests
}
```

### 5.2 Content Area → Caster Filtering

```
User selects: ["technology-ai", "science-discovery"]
           ↓
contentAreaIds: [7, 3]
           ↓
CastersStep extracts slugs via query
           ↓
API call: GET /api/v1/podcasts/casters/references?contentAreaSlugs=technology-ai&contentAreaSlugs=science-discovery
           ↓
Returns: 10 casters (5 from each area)
           ↓
Display filtered casters for selection
```

---

## 6. API Endpoints

### 6.1 Existing Endpoints (No Changes)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/podcasts/content-areas` | GET | List content areas |
| `/api/v1/podcasts/casters/references` | GET | List casters (with filtering) |
| `/api/v1/podcasts/casters/references/{id}/avatar` | GET | Get caster avatar |
| `/api/v1/podcasts/casters/references/{id}/voice-sample` | GET | Stream voice sample |

### 6.2 Query Parameters for Casters

```
GET /api/v1/podcasts/casters/references?contentAreaSlugs=tech-ai&contentAreaSlugs=science
```

**Response includes `profilePic` field** (F105 feature, already implemented).

---

## 7. File Changes Summary

### 7.1 Frontend Changes

| File | Change Type | Description |
|------|-------------|-------------|
| `app/(dashboard)/podcasts/new/page.tsx` | MODIFY | Reorder steps, update titles |
| `components/podcasts/wizard/ContentAreasStep.tsx` | MODIFY | Add description display, improve layout |
| `components/podcasts/wizard/CasterCard.tsx` | MODIFY | Fix photo URL to use profilePic |
| `lib/types/wizard.ts` | VERIFY | Ensure profilePic type exists |

### 7.2 Backend Changes

| File | Change Type | Description |
|------|-------------|-------------|
| `.env.example` | MODIFY | Add VOICES_DIR documentation |

### 7.3 Database/Seed Changes

| File | Change Type | Description |
|------|-------------|-------------|
| `database/seed/003_casters_reference.sql` | MODIFY | Update voice_filename values |

---

## 8. Testing Requirements

### 8.1 Unit Tests

**File**: `frontend/tests/unit/components/wizard/ContentAreasStep.test.tsx`

| Test Case | Description |
|-----------|-------------|
| `renders content area descriptions` | Verify description text displays |
| `limits selection to 3 areas` | Cannot select more than 3 |
| `shows selection count` | "2 of 3 selected" displays correctly |
| `handles empty content areas` | Graceful error state |

**File**: `frontend/tests/unit/components/wizard/CasterCard.test.tsx`

| Test Case | Description |
|-----------|-------------|
| `displays photo from profilePic` | Uses `/assets/caster_pics/{profilePic}` |
| `falls back to default on error` | Shows default_caster_logo.png |
| `plays voice sample on click` | Audio element plays |
| `shows no preview state` | When hasVoiceSample=false |

**File**: `frontend/tests/unit/components/wizard/WizardSteps.test.tsx` (NEW)

| Test Case | Description |
|-----------|-------------|
| `renders steps in correct order` | Content Area first |
| `persists contentAreaIds` | Data flows to Casters step |
| `filters casters by content area` | Only relevant casters shown |

### 8.2 E2E Tests

**File**: `frontend/tests/e2e/specs/podcast-wizard-redesign.spec.ts` (NEW)

| Test Case | Description |
|-----------|-------------|
| `complete wizard flow` | All 5 steps in new order |
| `content area selection first` | Step 1 is content area |
| `caster filtering works` | Select Tech, see only Tech casters |
| `caster photo loads` | Avatar displays correctly |
| `voice sample plays` | Click avatar, audio plays |
| `content area description visible` | Can read descriptions |

### 8.3 Integration Tests (Backend)

| Test Case | Description |
|-----------|-------------|
| `voice sample streams correctly` | File reads from VOICES_DIR |
| `caster avatar redirect works` | Returns profilePic path |

---

## 9. Rollback Plan

### 9.1 Feature Flag (Optional)

If needed, add feature flag to enable/disable new wizard:
```typescript
const useNewWizardOrder = process.env.NEXT_PUBLIC_WIZARD_V2 === 'true';
```

### 9.2 Rollback Steps

1. Revert `page.tsx` step order changes
2. Revert `ContentAreasStep.tsx` description changes
3. Keep `CasterCard.tsx` fix (bug fix, not breaking)
4. Keep `.env.example` update (documentation only)

---

## 10. Security Considerations

| Risk | Mitigation |
|------|------------|
| Path traversal via profilePic | Frontend uses static path, no user input in URL |
| Voice file access | Files served via authenticated backend endpoint |
| XSS via description | Content from database, sanitized by React |

---

## 11. Performance Considerations

| Concern | Solution |
|---------|----------|
| Multiple API calls | Content areas cached via TanStack Query |
| Large caster list | Show first 6, "Show More" for rest |
| Voice file size | Preload="none", stream on demand |
| Image loading | Next.js Image optimization |

---

## 12. Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| React | 19.x | UI framework |
| Next.js | 16.x | App framework |
| TanStack Query | 5.x | Data fetching |
| Framer Motion | 11.x | Animations |
| Lucide React | 0.x | Icons |

---

## 13. Acceptance Criteria Summary

- [ ] Content Area is Step 1 of wizard
- [ ] Content area descriptions are visible
- [ ] User can select 1-3 content areas
- [ ] Basic Info is Step 2
- [ ] Episode Config is Step 3
- [ ] Casters is Step 4, filtered by content areas
- [ ] Caster photos load from profilePic
- [ ] Voice samples play correctly
- [ ] All unit tests pass
- [ ] E2E wizard flow test passes
- [ ] Seed data matches actual files

---

## 14. Open Questions

1. **Q**: Should we add a "Popular" or "Recommended" badge to certain content areas?
   **A**: Out of scope for F108, consider for future enhancement.

2. **Q**: What if user changes content area after selecting casters?
   **A**: Current behavior clears incompatible caster selections. Keep this behavior.

---

## 15. References

- [F105 Code Review Report](../reports/F105-code-review-report.md) - Caster profile pic refactor
- [Content Areas Seed](../../database/seed/002_content_areas.sql) - Area definitions
- [Casters Seed](../../database/seed/003_casters_reference.sql) - Caster definitions
- [AI Development Guideline](../AI_DEVELOPMENT_GUIDELINE.md) - Development workflow

---

**Document End**
