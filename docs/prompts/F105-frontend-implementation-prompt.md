# F105 Frontend Implementation Prompt

**Feature**: Caster Profile Picture Refactor - Frontend Implementation
**Design Document**: `docs/design/DD-F105-Caster-Profile-Picture-Refactor.md`
**Workflow**: Workflow A - Full Pipeline

---

## Context

You are implementing the frontend changes for F105 - Caster Profile Picture Refactor. This feature:
1. Updates frontend components to work with the new `profilePic` field
2. Creates a utility function for caster image URL handling
3. Updates admin panel to allow viewing/editing profile_pic field
4. Creates the caster_pics directory for static file storage

**Prerequisites**: Backend implementation must be completed first.

**Read the design document completely before starting implementation.**

---

## TDD Requirements

**CRITICAL**: Write tests before implementation where applicable.

Test coverage must be maintained at existing levels for all modified components.

---

## Implementation Steps

### Step 1: Create Caster Pics Directory

**Location**: `frontend/public/assets/caster_pics/`

```bash
mkdir -p frontend/public/assets/caster_pics
touch frontend/public/assets/caster_pics/.gitkeep
```

This directory will hold all caster profile picture files.

---

### Step 2: Create Caster Image Utility

**File**: `frontend/lib/utils/caster-image.ts`

```typescript
/**
 * Caster image utility functions for F105.
 *
 * Handles caster profile picture URLs with fallback logic.
 */

/**
 * Default caster avatar fallback path.
 */
export const DEFAULT_CASTER_AVATAR = '/assets/default_caster_logo.png';

/**
 * Directory where caster profile pictures are stored.
 */
export const CASTER_PICS_DIR = '/assets/caster_pics';

/**
 * Get the URL for a caster's profile picture.
 *
 * @param profilePic - The profile picture filename (or null/undefined)
 * @returns Full URL path to the image
 *
 * @example
 * getCasterImageUrl('john_smith.png') // '/assets/caster_pics/john_smith.png'
 * getCasterImageUrl(null) // '/assets/default_caster_logo.png'
 */
export function getCasterImageUrl(profilePic: string | null | undefined): string {
  if (profilePic && profilePic.trim().length > 0) {
    return `${CASTER_PICS_DIR}/${profilePic}`;
  }
  return DEFAULT_CASTER_AVATAR;
}

/**
 * Validate a caster profile pic filename.
 *
 * @param filename - The filename to validate
 * @returns True if valid, false otherwise
 */
export function isValidCasterImageFilename(filename: string | null | undefined): boolean {
  if (!filename) return false;

  // Pattern: alphanumeric, underscore, hyphen, dot only
  // Must end with image extension
  const pattern = /^[a-zA-Z0-9_\-]+\.(png|jpg|jpeg|webp|gif)$/;
  return pattern.test(filename) && filename.length <= 255;
}
```

---

### Step 3: Update TypeScript Types

**File**: `frontend/src/types/api/casters.generated.ts` (or appropriate types file)

Ensure the following types include `profilePic`:

```typescript
export interface CasterReference {
  casterRefId: number;
  contentAreaSlug: string;
  casterName: string;
  casterBio: string;
  personalityTraits: string | null;
  expertiseAreas: string[] | null;
  voiceFilename: string;
  languageCode: string;
  isActive: boolean;
  hasAvatar: boolean;
  hasVoiceSample: boolean;
  avatarUrl: string | null;
  voiceSampleUrl: string | null;
  profilePic: string | null;  // F105: Added
}

export interface Caster {
  casterId: number;
  casterName: string;
  casterBio: string;
  role: string;
  voiceProvider: string | null;
  voiceFilename: string | null;
  voiceSpeed: number;
  voicePitch: number;
  languageCode: string;
  personalityTraits: Record<string, unknown> | string | null;
  expertiseAreas: string[] | null;
  isActive: boolean;
  createdDate: string;
  profilePic: string | null;  // F105: Added
}
```

---

### Step 4: Update CasterDisplayCard Component

**File**: `frontend/components/podcasts/CasterDisplayCard.tsx`

Changes:
1. Import the new utility function
2. Update image source logic to use `profilePic` when available
3. Keep existing API fallback for backwards compatibility during transition

```typescript
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';
import { castersApi } from '@/lib/api/wizard-api';

// Inside the component:

// Determine image source with fallback chain
const getImageSrc = useCallback((caster: CasterReference | null): string => {
  if (!caster) return DEFAULT_CASTER_AVATAR;

  // F105: Use profilePic if available (new pattern)
  if (caster.profilePic) {
    return getCasterImageUrl(caster.profilePic);
  }

  // Fallback: Use API endpoint (handles redirect to profile_pic or default)
  return castersApi.getAvatarUrl(caster.casterRefId);
}, []);

const [imageSrc, setImageSrc] = useState<string>(() => getImageSrc(caster));

// Update imageSrc when caster changes
useEffect(() => {
  setImageSrc(getImageSrc(caster));
}, [caster, getImageSrc]);

// Handle image load errors
const handleImageError = useCallback(() => {
  setImageSrc(DEFAULT_CASTER_AVATAR);
}, []);
```

---

### Step 5: Update CasterSelectorDialog Component

**File**: `frontend/components/podcasts/CasterSelectorDialog.tsx`

Apply similar changes to use `profilePic` with fallback:

```typescript
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

// In the caster card rendering:
const casterImageUrl = caster.profilePic
  ? getCasterImageUrl(caster.profilePic)
  : castersApi.getAvatarUrl(caster.casterRefId);
```

---

### Step 6: Update CasterPopover Component

**File**: `frontend/components/episodes/CasterPopover.tsx`

Apply similar changes:

```typescript
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

// Use profilePic if available
const avatarUrl = caster.profilePic
  ? getCasterImageUrl(caster.profilePic)
  : DEFAULT_CASTER_AVATAR;
```

---

### Step 7: Update Admin Caster Components

#### CasterEdit.tsx

**File**: `frontend/src/admin/resources/casters/CasterEdit.tsx`

Add profile_pic field:

```typescript
import { Edit, SimpleForm, TextInput, SelectInput, BooleanInput, NumberInput, ArrayInput, SimpleFormIterator, required, maxLength } from 'react-admin';

export const CasterEdit = () => (
  <Edit>
    <SimpleForm>
      <TextInput source="casterName" validate={[required(), maxLength(200)]} fullWidth label="Name" />
      <TextInput source="casterBio" multiline rows={3} validate={required()} fullWidth label="Biography" />
      <SelectInput source="role" choices={[
        { id: 'host', name: 'Host' },
        { id: 'guest', name: 'Guest' },
      ]} validate={required()} />
      {/* F105: Add profile pic field */}
      <TextInput
        source="profilePic"
        label="Profile Picture Filename"
        fullWidth
        helperText="Filename in /assets/caster_pics/ (e.g., john_smith.png). Leave empty for default avatar."
      />
      <TextInput source="voiceProvider" validate={required()} fullWidth label="Voice Provider" defaultValue="VibeVoice" />
      <TextInput source="voiceFilename" validate={required()} fullWidth label="Voice Filename" />
      <NumberInput source="voiceSpeed" defaultValue={100} label="Voice Speed (%)" />
      <NumberInput source="voicePitch" defaultValue={100} label="Voice Pitch (%)" />
      <TextInput source="languageCode" defaultValue="en" label="Language Code" />
      <TextInput source="personalityTraits" label="Personality Traits" multiline rows={5} validate={maxLength(1000)} fullWidth />
      <ArrayInput source="expertiseAreas" label="Expertise Areas">
        <SimpleFormIterator>
          <TextInput source="" label="Expertise Area" />
        </SimpleFormIterator>
      </ArrayInput>
      <BooleanInput source="isActive" label="Active" defaultValue={true} />
    </SimpleForm>
  </Edit>
);
```

#### CasterShow.tsx

**File**: `frontend/src/admin/resources/casters/CasterShow.tsx`

Add profile pic display with image preview:

```typescript
import { Show, SimpleShowLayout, TextField, BooleanField, ArrayField, SingleFieldList, ChipField, ImageField } from 'react-admin';
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

// Custom component to show profile pic
const ProfilePicField = ({ record }: { record?: { profilePic?: string } }) => {
  if (!record) return null;
  const imageUrl = record.profilePic
    ? getCasterImageUrl(record.profilePic)
    : DEFAULT_CASTER_AVATAR;

  return (
    <div>
      <img
        src={imageUrl}
        alt="Profile"
        style={{ width: 100, height: 100, objectFit: 'cover', borderRadius: '50%' }}
      />
      <div style={{ marginTop: 8 }}>
        <TextField source="profilePic" label="Filename" />
      </div>
    </div>
  );
};

export const CasterShow = () => (
  <Show>
    <SimpleShowLayout>
      <TextField source="casterName" label="Name" />
      <TextField source="casterBio" label="Biography" />
      <TextField source="role" label="Role" />
      {/* F105: Profile pic with preview */}
      <ProfilePicField label="Profile Picture" />
      <TextField source="voiceProvider" label="Voice Provider" />
      <TextField source="voiceFilename" label="Voice Filename" />
      {/* ... other fields ... */}
    </SimpleShowLayout>
  </Show>
);
```

#### CasterList.tsx

**File**: `frontend/src/admin/resources/casters/CasterList.tsx`

Add avatar thumbnail to list:

```typescript
import { List, Datagrid, TextField, BooleanField } from 'react-admin';
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

// Custom avatar field for list
const AvatarField = ({ record }: { record?: { profilePic?: string; casterName?: string } }) => {
  if (!record) return null;
  const imageUrl = record.profilePic
    ? getCasterImageUrl(record.profilePic)
    : DEFAULT_CASTER_AVATAR;

  return (
    <img
      src={imageUrl}
      alt={record.casterName || 'Caster'}
      style={{ width: 40, height: 40, objectFit: 'cover', borderRadius: '50%' }}
    />
  );
};

export const CasterList = () => (
  <List>
    <Datagrid>
      {/* F105: Avatar thumbnail */}
      <AvatarField label="Avatar" />
      <TextField source="casterName" label="Name" />
      <TextField source="role" label="Role" />
      <TextField source="languageCode" label="Language" />
      <BooleanField source="isActive" label="Active" />
    </Datagrid>
  </List>
);
```

---

### Step 8: Update wizard-api.ts

**File**: `frontend/lib/api/wizard-api.ts`

The existing `castersApi.getAvatarUrl()` function should continue to work as it calls the backend API which now redirects to the appropriate file. No changes needed if it's already returning the API endpoint URL.

Verify the implementation:
```typescript
export const castersApi = {
  // This should remain the same - backend handles redirect logic
  getAvatarUrl: (casterRefId: number) =>
    `/api/v1/podcasts/casters/references/${casterRefId}/avatar`,

  getVoiceSampleUrl: (casterRefId: number) =>
    `/api/casters/${casterRefId}/voice-sample`,
};
```

---

### Step 9: Update Tests

#### Unit Tests

**File**: `frontend/tests/unit/components/podcasts/CasterDisplayCard.test.tsx`

Add/update tests:

```typescript
import { getCasterImageUrl, DEFAULT_CASTER_AVATAR } from '@/lib/utils/caster-image';

describe('CasterDisplayCard with profilePic', () => {
  test('should use direct profile pic URL when profilePic is available', () => {
    const casterWithPic = {
      ...mockHostCaster,
      profilePic: 'alex_sterling.png'
    };

    render(
      <CasterDisplayCard
        mode="host"
        caster={casterWithPic}
        onEdit={mockOnEdit}
      />
    );

    const avatar = screen.getByAltText('Alex Sterling');
    expect(avatar).toHaveAttribute('src', '/assets/caster_pics/alex_sterling.png');
  });

  test('should use API URL when profilePic is null', () => {
    const casterNoPic = {
      ...mockHostCaster,
      profilePic: null
    };

    render(
      <CasterDisplayCard
        mode="host"
        caster={casterNoPic}
        onEdit={mockOnEdit}
      />
    );

    const avatar = screen.getByAltText('Alex Sterling');
    // Should use API endpoint which handles redirect
    expect(avatar).toHaveAttribute('src', '/api/v1/podcasts/casters/references/1/avatar');
  });

  test('should fallback to default avatar on image error', async () => {
    const casterWithBadPic = {
      ...mockHostCaster,
      profilePic: 'nonexistent.png'
    };

    render(
      <CasterDisplayCard
        mode="host"
        caster={casterWithBadPic}
        onEdit={mockOnEdit}
      />
    );

    const avatar = screen.getByAltText('Alex Sterling');
    fireEvent.error(avatar);

    await waitFor(() => {
      expect(avatar).toHaveAttribute('src', DEFAULT_CASTER_AVATAR);
    });
  });
});
```

#### New Utility Tests

**File**: `frontend/tests/unit/lib/utils/caster-image.test.ts`

```typescript
import {
  getCasterImageUrl,
  DEFAULT_CASTER_AVATAR,
  CASTER_PICS_DIR,
  isValidCasterImageFilename
} from '@/lib/utils/caster-image';

describe('caster-image utility', () => {
  describe('getCasterImageUrl', () => {
    test('returns correct URL for valid filename', () => {
      expect(getCasterImageUrl('john_smith.png')).toBe('/assets/caster_pics/john_smith.png');
    });

    test('returns default avatar for null', () => {
      expect(getCasterImageUrl(null)).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for undefined', () => {
      expect(getCasterImageUrl(undefined)).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for empty string', () => {
      expect(getCasterImageUrl('')).toBe(DEFAULT_CASTER_AVATAR);
    });

    test('returns default avatar for whitespace only', () => {
      expect(getCasterImageUrl('   ')).toBe(DEFAULT_CASTER_AVATAR);
    });
  });

  describe('isValidCasterImageFilename', () => {
    test('accepts valid png filename', () => {
      expect(isValidCasterImageFilename('john_smith.png')).toBe(true);
    });

    test('accepts valid jpg filename', () => {
      expect(isValidCasterImageFilename('jane-doe.jpg')).toBe(true);
    });

    test('accepts valid webp filename', () => {
      expect(isValidCasterImageFilename('caster123.webp')).toBe(true);
    });

    test('rejects null', () => {
      expect(isValidCasterImageFilename(null)).toBe(false);
    });

    test('rejects undefined', () => {
      expect(isValidCasterImageFilename(undefined)).toBe(false);
    });

    test('rejects path traversal attempt', () => {
      expect(isValidCasterImageFilename('../etc/passwd')).toBe(false);
    });

    test('rejects filename with spaces', () => {
      expect(isValidCasterImageFilename('john smith.png')).toBe(false);
    });

    test('rejects filename without extension', () => {
      expect(isValidCasterImageFilename('filename')).toBe(false);
    });

    test('rejects non-image extension', () => {
      expect(isValidCasterImageFilename('script.js')).toBe(false);
    });
  });

  describe('constants', () => {
    test('DEFAULT_CASTER_AVATAR is correct', () => {
      expect(DEFAULT_CASTER_AVATAR).toBe('/assets/default_caster_logo.png');
    });

    test('CASTER_PICS_DIR is correct', () => {
      expect(CASTER_PICS_DIR).toBe('/assets/caster_pics');
    });
  });
});
```

---

### Step 10: Update E2E Tests

**File**: `frontend/tests/e2e/specs/podcast-settings-casters.spec.ts`

Ensure existing tests pass with the new implementation. Add any necessary updates:

```typescript
test('caster avatar displays correctly', async ({ page }) => {
  // Navigate to podcast settings
  await page.goto('/dashboard/library/podcasts/1/settings');

  // Wait for caster section
  await page.waitForSelector('[data-testid="caster-display-card"]');

  // Verify avatar is visible and loaded
  const avatar = page.locator('[data-testid="caster-display-card"] img').first();
  await expect(avatar).toBeVisible();

  // Avatar should have a valid src (either profile pic or default)
  const src = await avatar.getAttribute('src');
  expect(src).toMatch(/\/(assets\/caster_pics\/|assets\/default_caster_logo\.png|api\/v1\/)/);
});
```

---

## Files Summary

### Files to Create
- `frontend/public/assets/caster_pics/.gitkeep`
- `frontend/lib/utils/caster-image.ts`
- `frontend/tests/unit/lib/utils/caster-image.test.ts`

### Files to Modify
- `frontend/src/types/api/casters.generated.ts` (or equivalent)
- `frontend/components/podcasts/CasterDisplayCard.tsx`
- `frontend/components/podcasts/CasterSelectorDialog.tsx`
- `frontend/components/episodes/CasterPopover.tsx`
- `frontend/src/admin/resources/casters/CasterEdit.tsx`
- `frontend/src/admin/resources/casters/CasterShow.tsx`
- `frontend/src/admin/resources/casters/CasterList.tsx`
- `frontend/tests/unit/components/podcasts/CasterDisplayCard.test.tsx`

---

## Quality Checks

Before completing, ensure:

1. **Unit Tests**:
   ```bash
   npm run test -- --testPathPattern="caster"
   ```

2. **Type Checking**:
   ```bash
   npm run type-check
   ```

3. **Linting**:
   ```bash
   npm run lint
   ```

4. **E2E Tests** (with backend running):
   ```bash
   npm run test:e2e -- --grep "caster"
   ```

5. **Manual Verification**:
   - Podcast wizard caster selection shows avatars
   - Podcast settings shows caster avatars
   - Admin panel shows caster avatars in list
   - Admin panel can edit profile_pic field
   - Default avatar shows when no profile_pic set

---

## Output Requirements

Generate an implementation report at `docs/reports/F105-frontend-implementation-report.md` containing:
1. List of files created/modified
2. Summary of changes made
3. Test results
4. Any issues encountered and resolutions
5. Screenshots of key functionality (optional)

---

**Document End**
