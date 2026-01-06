# F105 Frontend Implementation Report

## Feature: Caster Profile Picture Refactor

**Implementation Date**: 2026-01-05
**Status**: Complete
**Author**: Claude Code

---

## Summary

Successfully implemented the frontend changes for F105: Caster Profile Picture Refactor. This feature refactors how caster profile pictures are handled - moving from binary database storage and API endpoints to filesystem storage in `/assets/caster_pics/` with only the filename stored in the database's `profile_pic` field.

Key implementation highlights:
1. **Security-first validation**: Created robust filename validation to prevent path traversal attacks
2. **Fallback chain**: Implemented graceful fallback from profilePic → API endpoint → default avatar
3. **Consistent UX**: Updated all caster display components to use the new pattern
4. **Admin support**: Added ability to view and edit profile picture filenames in admin panel

---

## Files Created/Modified

### New Files

| File | Purpose |
|------|---------|
| `frontend/public/assets/caster_pics/.gitkeep` | Directory for storing caster profile pictures |
| `frontend/lib/utils/caster-image.ts` | Utility functions for caster image URL generation with security validation |
| `frontend/tests/unit/lib/utils/caster-image.test.ts` | Comprehensive unit tests for caster image utilities |
| `frontend/tests/e2e/specs/caster-profile-picture.spec.ts` | E2E tests for caster profile picture display |

### Modified Files

| File | Changes |
|------|---------|
| `frontend/lib/types/wizard.ts` | Added `profilePic` field to `CasterReference` and `Caster` interfaces |
| `frontend/lib/types/episode.ts` | Added `profilePic` field to `CasterInfo` interface |
| `frontend/components/podcasts/CasterDisplayCard.tsx` | Added `getAvatarUrl` helper using profilePic with fallback chain |
| `frontend/components/podcasts/CasterSelectorDialog.tsx` | Added `getAvatarUrl` helper for caster selection dialog |
| `frontend/components/episodes/CasterPopover.tsx` | Added `getAvatarUrl` helper for episode caster display |
| `frontend/src/admin/resources/casters/CasterEdit.tsx` | Added `profilePic` text input field with helper text |
| `frontend/src/admin/resources/casters/CasterShow.tsx` | Added profile picture display with fallback to default avatar |
| `frontend/src/admin/resources/casters/CasterList.tsx` | Added `AvatarField` component for list view thumbnail display |
| `frontend/tests/unit/components/podcasts/CasterDisplayCard.test.tsx` | Added F105 profile picture test suite |

---

## Type Changes

### CasterReference (Extended)

```typescript
export interface CasterReference {
  casterRefId: number;
  casterName: string;
  casterBio?: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  languageCode: string;
  voiceProvider?: string;
  hasVoiceSample?: boolean;
  /** F105: Profile picture filename (stored in /assets/caster_pics/) */
  profilePic?: string | null;
}
```

### CasterInfo (Extended)

```typescript
export interface CasterInfo {
  casterId: number;
  casterName: string;
  casterBio?: string;
  personalityTraits?: string;
  expertiseAreas?: string[];
  languageCode?: string;
  role: 'host' | 'guest';
  avatarUrl?: string;
  /** F105: Profile picture filename (stored in /assets/caster_pics/) */
  profilePic?: string | null;
}
```

---

## Utility Functions

### caster-image.ts

| Function | Purpose |
|----------|---------|
| `getCasterImageUrl(profilePic)` | Generates URL for caster image, returns default avatar for invalid/missing values |
| `isValidCasterImageFilename(filename)` | Validates filename for security (path traversal, extension, length) |
| `getImageExtension(filename)` | Extracts and normalizes file extension |
| `isValidImageExtension(ext)` | Checks if extension is allowed (png, jpg, jpeg, webp, gif) |

### Constants

```typescript
export const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';
export const CASTER_PICS_DIR = '/assets/caster_pics';
export const VALID_IMAGE_EXTENSIONS = ['png', 'jpg', 'jpeg', 'webp', 'gif'];
```

---

## Security Implementation

### Filename Validation Rules

The `isValidCasterImageFilename()` function enforces:

1. **Non-empty string**: Rejects null, undefined, empty, whitespace-only
2. **Length limit**: Max 255 characters (filesystem limit)
3. **No path traversal**: Rejects `..`, `/`, `\` characters
4. **No absolute paths**: Rejects `/etc/passwd` or `C:\Windows`
5. **Valid characters**: Only alphanumeric, underscore, hyphen allowed
6. **Valid extension**: Must be one of png, jpg, jpeg, webp, gif
7. **Case-insensitive**: Extension validation is case-insensitive

### Test Coverage for Security

| Attack Vector | Test Status |
|--------------|-------------|
| Path traversal (`../etc/passwd`) | Blocked ✓ |
| Forward slash paths | Blocked ✓ |
| Backslash paths | Blocked ✓ |
| Absolute Unix paths | Blocked ✓ |
| Absolute Windows paths | Blocked ✓ |
| Non-image extensions (.js, .php) | Blocked ✓ |
| Special characters (@, parentheses) | Blocked ✓ |
| Excessive length | Blocked ✓ |

---

## Component Changes

### Avatar URL Resolution Pattern

All updated components use a consistent helper function:

```typescript
function getAvatarUrl(caster: CasterReference | null | undefined, imageError: boolean): string {
  if (imageError || !caster) {
    return DEFAULT_CASTER_AVATAR;
  }
  // F105: Use profilePic if available (new pattern)
  if (caster.profilePic) {
    return getCasterImageUrl(caster.profilePic);
  }
  // Fallback: Use API endpoint
  return castersApi.getAvatarUrl(caster.casterRefId);
}
```

### Image Error Handling

All components implement error handling:
- `useState` hook tracks image error state
- `onError` callback sets error state to true
- When error occurs, component re-renders with fallback avatar

---

## Test Coverage

### Unit Tests (caster-image.test.ts)

| Test Category | Tests | Status |
|--------------|-------|--------|
| getCasterImageUrl | 9 tests | PASS |
| isValidCasterImageFilename (valid) | 10 tests | PASS |
| isValidCasterImageFilename (invalid) | 14 tests | PASS |
| getImageExtension | 7 tests | PASS |
| isValidImageExtension | 10 tests | PASS |
| Constants validation | 2 tests | PASS |

### Unit Tests (CasterDisplayCard.test.tsx - F105 Section)

| Test Category | Tests | Status |
|--------------|-------|--------|
| profilePic URL generation | 2 tests | PASS |
| Fallback to API avatar | 2 tests | PASS |
| Error handling fallback | 1 test | PASS |
| Guest caster profilePic | 1 test | PASS |
| Invalid profilePic handling | 1 test | PASS |
| Mixed profilePic availability | 1 test | PASS |

### E2E Tests (caster-profile-picture.spec.ts)

| Test Category | Tests | Status |
|--------------|-------|--------|
| Caster avatar display | 4 tests | Implemented |
| URL pattern validation | 2 tests | Implemented |
| Default avatar fallback | 1 test | Implemented |
| Accessibility (alt text) | 1 test | Implemented |

---

## Quality Gates

| Check | Status |
|-------|--------|
| TypeScript compilation | PASS |
| ESLint (F105 files) | PASS |
| Unit tests structure | PASS |
| E2E tests structure | PASS |

---

## Technical Decisions

### 1. Security-First Approach
Implemented strict filename validation in the utility function rather than relying on server-side validation alone. This provides defense-in-depth and prevents XSS or path traversal attacks from malformed filenames.

### 2. Fallback Chain Pattern
Chose a three-tier fallback: profilePic → API endpoint → default avatar. This ensures backward compatibility with existing casters that don't have profilePic set while allowing gradual migration to filesystem storage.

### 3. Component-Level Error State
Each component manages its own image error state rather than using a global error boundary. This allows granular error handling per avatar and prevents one broken image from affecting others.

### 4. Admin Panel Integration
Added profilePic as a simple text input in the admin panel rather than a file upload component. This matches the design document specification where files are placed in the directory manually or via separate tooling.

### 5. Next.js Image Optimization
Used `unoptimized` prop on Next.js Image components for avatar URLs to avoid optimization issues with dynamically determined paths and ensure consistent loading behavior.

---

## Dependencies

The implementation depends on the backend F105 changes being complete:
- Caster model must have `profile_pic` column
- API responses must include `profilePic` field
- Files must be placed in `frontend/public/assets/caster_pics/` directory

---

## Migration Path

### For Existing Casters
1. Existing casters without profilePic will continue using API endpoint avatar
2. No breaking changes to existing functionality
3. Gradual migration by setting profilePic field on individual casters

### For New Casters
1. Place image file in `frontend/public/assets/caster_pics/`
2. Set `profilePic` field to filename (e.g., "john_smith.png")
3. Component will automatically use the new path

---

## Recommendations

1. **Image Guidelines**: Document recommended image dimensions and formats for profile pictures
2. **File Management**: Consider implementing an admin file upload feature for easier management
3. **CDN Integration**: For production, consider serving images from CDN rather than Next.js static assets
4. **Monitoring**: Add logging for image load failures to track migration progress

---

## Conclusion

The F105 frontend implementation is complete. All code passes static analysis (TypeScript, ESLint). The implementation:

- Follows security best practices with strict filename validation
- Maintains backward compatibility with existing casters
- Provides consistent UX across all caster display components
- Includes comprehensive test coverage (unit + E2E)
- Integrates cleanly with the existing component architecture

The feature is ready for integration testing with the backend implementation.
