# F113 Frontend Implementation Prompt

**Feature:** Content Area Default Podcast Covers
**Design Document:** `docs/design/DD-F113-Content-Area-Default-Covers.md`
**Component:** Frontend (Next.js + React + TypeScript)
**Prerequisite:** Backend implementation must be complete (F113 backend)

---

## Overview

You are implementing the frontend portion of F113, which displays content-area-specific default cover images in the podcast creation wizard. When a user selects a content area, the corresponding default cover is shown. If the user doesn't upload a custom cover, the default is converted to base64 and submitted to the backend.

**IMPORTANT:** Read the design document completely before starting implementation.

---

## Implementation Scope

### In Scope

1. Update TypeScript types for ContentAreaResponse
2. Add `fetchImageAsBase64` utility function
3. Update wizard state to track custom vs default covers
4. Update BasicInfoStep to display default covers
5. Update form submission to use default cover when no custom upload
6. Handle fallback when default cover file is missing
7. Unit tests for utility functions
8. E2E tests for wizard flow

### Out of Scope

- Backend changes (already implemented)
- Admin interface changes
- Existing podcast cover retrieval

---

## TDD Implementation Order

Follow RED-GREEN-REFACTOR strictly:

### Phase 1: Type Updates

**File:** `frontend/src/types/api/content-areas.generated.ts` (or wherever ContentArea types are defined)

Update the ContentAreaResponse interface:

```typescript
export interface ContentAreaResponse {
  contentAreaId: number;
  name: string;
  slug: string;
  description: string | null;
  iconName: string | null;
  displayOrder: number;
  isActive: boolean;
  defaultCoverFilename: string | null;  // NEW FIELD
}
```

**Note:** Check existing type locations. Types might be in:
- `frontend/src/types/api/content-areas.generated.ts`
- `frontend/lib/types/content-area.ts`
- Inline in components

### Phase 2: Utility Function Tests (RED → GREEN)

**File:** `frontend/tests/unit/lib/utils/cover-image.f113.test.ts`

```typescript
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { fetchImageAsBase64, getDefaultCoverUrl } from '@/lib/utils/cover-image';

describe('F113: Cover Image Utilities', () => {
  describe('getDefaultCoverUrl', () => {
    it('returns correct URL for valid filename', () => {
      const url = getDefaultCoverUrl('tech_ai.png');
      expect(url).toBe('/assets/podcast_covers/tech_ai.png');
    });

    it('returns null for null filename', () => {
      const url = getDefaultCoverUrl(null);
      expect(url).toBeNull();
    });

    it('returns null for undefined filename', () => {
      const url = getDefaultCoverUrl(undefined);
      expect(url).toBeNull();
    });

    it('returns null for empty string filename', () => {
      const url = getDefaultCoverUrl('');
      expect(url).toBeNull();
    });
  });

  describe('fetchImageAsBase64', () => {
    beforeEach(() => {
      // Mock fetch for tests
      global.fetch = vi.fn();
    });

    afterEach(() => {
      vi.restoreAllMocks();
    });

    it('returns base64 data URL for valid image', async () => {
      // Create a mock blob and response
      const mockBlob = new Blob(['test'], { type: 'image/png' });
      const mockResponse = {
        ok: true,
        blob: vi.fn().mockResolvedValue(mockBlob),
      };
      (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValue(mockResponse);

      // Mock FileReader
      const mockFileReader = {
        readAsDataURL: vi.fn(),
        onloadend: null as (() => void) | null,
        result: 'data:image/png;base64,dGVzdA==',
      };
      vi.spyOn(global, 'FileReader').mockImplementation(() => mockFileReader as unknown as FileReader);

      const promise = fetchImageAsBase64('/assets/podcast_covers/test.png');

      // Trigger the onloadend callback
      if (mockFileReader.onloadend) {
        mockFileReader.onloadend();
      }

      const result = await promise;
      expect(result).toBe('data:image/png;base64,dGVzdA==');
      expect(global.fetch).toHaveBeenCalledWith('/assets/podcast_covers/test.png');
    });

    it('throws error on network failure', async () => {
      const mockResponse = {
        ok: false,
        status: 404,
      };
      (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValue(mockResponse);

      await expect(fetchImageAsBase64('/assets/podcast_covers/missing.png'))
        .rejects.toThrow('Failed to fetch image: 404');
    });

    it('throws error on fetch rejection', async () => {
      (global.fetch as ReturnType<typeof vi.fn>).mockRejectedValue(new Error('Network error'));

      await expect(fetchImageAsBase64('/assets/podcast_covers/test.png'))
        .rejects.toThrow('Network error');
    });
  });
});
```

### Phase 3: Component Tests (RED → GREEN)

**File:** `frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx`

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BasicInfoStep } from '@/components/podcasts/wizard/BasicInfoStep';

// Mock the wizard context
const mockWizardContext = {
  formData: {
    title: '',
    description: '',
    coverImage: null,
    coverPreviewUrl: null,
    isCustomCover: false,
    selectedContentAreaId: null,
  },
  selectedContentArea: null,
  setFormData: vi.fn(),
  setSelectedContentArea: vi.fn(),
};

vi.mock('@/lib/contexts/PodcastWizardContext', () => ({
  usePodcastWizard: () => mockWizardContext,
}));

describe('F113: BasicInfoStep Default Cover', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockWizardContext.formData = {
      title: '',
      description: '',
      coverImage: null,
      coverPreviewUrl: null,
      isCustomCover: false,
      selectedContentAreaId: null,
    };
    mockWizardContext.selectedContentArea = null;
  });

  it('displays default cover when content area has defaultCoverFilename', async () => {
    mockWizardContext.selectedContentArea = {
      contentAreaId: 7,
      name: 'Technology & AI',
      slug: 'technology-ai',
      defaultCoverFilename: 'tech_ai.png',
    };

    render(<BasicInfoStep />);

    // Verify default cover URL is set
    await waitFor(() => {
      expect(mockWizardContext.setFormData).toHaveBeenCalledWith(
        expect.objectContaining({
          coverPreviewUrl: '/assets/podcast_covers/tech_ai.png',
        })
      );
    });
  });

  it('does not override custom cover when content area changes', async () => {
    mockWizardContext.formData.isCustomCover = true;
    mockWizardContext.formData.coverPreviewUrl = 'blob:custom-cover';
    mockWizardContext.selectedContentArea = {
      contentAreaId: 7,
      name: 'Technology & AI',
      slug: 'technology-ai',
      defaultCoverFilename: 'tech_ai.png',
    };

    render(<BasicInfoStep />);

    // Should NOT update coverPreviewUrl since isCustomCover is true
    await waitFor(() => {
      expect(mockWizardContext.setFormData).not.toHaveBeenCalledWith(
        expect.objectContaining({
          coverPreviewUrl: '/assets/podcast_covers/tech_ai.png',
        })
      );
    });
  });

  it('reverts to default cover when custom cover is cleared', async () => {
    mockWizardContext.selectedContentArea = {
      contentAreaId: 7,
      name: 'Technology & AI',
      slug: 'technology-ai',
      defaultCoverFilename: 'tech_ai.png',
    };

    render(<BasicInfoStep />);

    // Simulate clearing the cover
    const clearButton = screen.queryByRole('button', { name: /clear|remove/i });
    if (clearButton) {
      fireEvent.click(clearButton);

      await waitFor(() => {
        expect(mockWizardContext.setFormData).toHaveBeenCalledWith(
          expect.objectContaining({
            coverPreviewUrl: '/assets/podcast_covers/tech_ai.png',
            isCustomCover: false,
          })
        );
      });
    }
  });

  it('handles content area without default cover', async () => {
    mockWizardContext.selectedContentArea = {
      contentAreaId: 99,
      name: 'Custom Area',
      slug: 'custom-area',
      defaultCoverFilename: null,
    };

    render(<BasicInfoStep />);

    // Should not set a default cover preview
    await waitFor(() => {
      expect(mockWizardContext.setFormData).not.toHaveBeenCalledWith(
        expect.objectContaining({
          coverPreviewUrl: expect.stringContaining('/assets/podcast_covers/'),
        })
      );
    });
  });
});
```

### Phase 4: E2E Tests (RED → GREEN)

**File:** `frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { DevLoginHelper } from '../helpers/dev-login';

test.describe('F113: Podcast Wizard Default Covers', () => {
  let loginHelper: DevLoginHelper;

  test.beforeEach(async ({ page }) => {
    loginHelper = new DevLoginHelper(page);
    await loginHelper.login();
  });

  test('wizard shows default cover after selecting content area', async ({ page }) => {
    // Navigate to create podcast wizard
    await page.goto('/dashboard/podcasts/create');

    // Step 1: Select a content area
    await page.click('[data-testid="content-area-technology-ai"]');
    await page.click('[data-testid="wizard-next-button"]');

    // Step 2: Verify default cover is displayed
    const coverPreview = page.locator('[data-testid="cover-image-preview"]');
    await expect(coverPreview).toBeVisible();

    // Verify the image src contains the expected filename
    const imgSrc = await coverPreview.getAttribute('src');
    expect(imgSrc).toContain('/assets/podcast_covers/tech_ai.png');
  });

  test('custom upload overrides default cover', async ({ page }) => {
    await page.goto('/dashboard/podcasts/create');

    // Select content area
    await page.click('[data-testid="content-area-technology-ai"]');
    await page.click('[data-testid="wizard-next-button"]');

    // Upload a custom cover
    const fileInput = page.locator('input[type="file"][accept*="image"]');
    await fileInput.setInputFiles('./tests/fixtures/test-cover.png');

    // Verify custom cover is shown (should be a blob URL or data URL)
    const coverPreview = page.locator('[data-testid="cover-image-preview"]');
    const imgSrc = await coverPreview.getAttribute('src');
    expect(imgSrc).not.toContain('/assets/podcast_covers/tech_ai.png');
  });

  test('podcast created with default cover when no custom upload', async ({ page }) => {
    await page.goto('/dashboard/podcasts/create');

    // Step 1: Select content area
    await page.click('[data-testid="content-area-technology-ai"]');
    await page.click('[data-testid="wizard-next-button"]');

    // Step 2: Fill basic info (keep default cover)
    await page.fill('[data-testid="podcast-title-input"]', 'Test Podcast with Default Cover');
    await page.fill('[data-testid="podcast-description-input"]', 'Testing default cover functionality');
    await page.click('[data-testid="wizard-next-button"]');

    // Complete remaining steps and submit
    // ... (adjust based on actual wizard steps)

    // Intercept the create podcast API call
    const requestPromise = page.waitForRequest((req) =>
      req.url().includes('/api/v1/podcasts') && req.method() === 'POST'
    );

    await page.click('[data-testid="wizard-submit-button"]');

    const request = await requestPromise;
    const postData = request.postDataJSON();

    // Verify coverImageData is present (base64 of default cover)
    expect(postData.coverImageData).toBeTruthy();
    expect(postData.coverImageData).toMatch(/^data:image\/png;base64,/);
  });

  test('fallback to generic default when content area cover missing', async ({ page }) => {
    // This test requires mocking a missing file scenario
    // Implementation depends on how fallback is handled
    await page.goto('/dashboard/podcasts/create');

    // Select content area with potentially missing cover
    await page.click('[data-testid="content-area-technology-ai"]');
    await page.click('[data-testid="wizard-next-button"]');

    // Verify some cover is displayed (either default or fallback)
    const coverPreview = page.locator('[data-testid="cover-image-preview"]');
    await expect(coverPreview).toBeVisible();
  });
});
```

### Phase 5: Implementation

#### 5.1 Utility Functions

**File:** `frontend/lib/utils/cover-image.ts`

Add the following functions (at the end of the file):

```typescript
/**
 * Constructs the URL for a default cover image based on filename.
 * Returns null if filename is null, undefined, or empty.
 */
export function getDefaultCoverUrl(filename: string | null | undefined): string | null {
  if (!filename) {
    return null;
  }
  return `/assets/podcast_covers/${filename}`;
}

/**
 * Fetches an image from a URL and converts it to a base64 data URL.
 * Used for converting static default cover images to uploadable format.
 *
 * @param url - The URL of the image to fetch
 * @returns Promise resolving to a base64 data URL string
 * @throws Error if the fetch fails or image cannot be read
 */
export async function fetchImageAsBase64(url: string): Promise<string> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to fetch image: ${response.status}`);
  }

  const blob = await response.blob();
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => {
      if (typeof reader.result === 'string') {
        resolve(reader.result);
      } else {
        reject(new Error('Failed to read image as base64'));
      }
    };
    reader.onerror = () => reject(new Error('FileReader error'));
    reader.readAsDataURL(blob);
  });
}

/**
 * Fetches the default cover image with fallback support.
 * If the primary URL fails, attempts to fetch the generic fallback.
 *
 * @param primaryUrl - The primary default cover URL to try
 * @param fallbackUrl - Optional fallback URL (defaults to generic default)
 * @returns Promise resolving to base64 data URL or null if all fail
 */
export async function fetchDefaultCoverWithFallback(
  primaryUrl: string | null,
  fallbackUrl: string = '/assets/podcast_covers/default.png'
): Promise<string | null> {
  if (!primaryUrl) {
    // No primary URL, try fallback
    try {
      return await fetchImageAsBase64(fallbackUrl);
    } catch {
      console.warn('Failed to load fallback cover image');
      return null;
    }
  }

  try {
    return await fetchImageAsBase64(primaryUrl);
  } catch (error) {
    console.warn(`Failed to load default cover from ${primaryUrl}, trying fallback`);
    try {
      return await fetchImageAsBase64(fallbackUrl);
    } catch {
      console.warn('Failed to load fallback cover image');
      return null;
    }
  }
}
```

#### 5.2 Wizard State Updates

Locate the wizard state/context and add tracking for custom covers. The exact location depends on your wizard implementation:

**Option A:** If using React Context (`frontend/lib/contexts/PodcastWizardContext.tsx`)

```typescript
interface WizardFormData {
  // ... existing fields
  coverImage: File | null;
  coverPreviewUrl: string | null;
  isCustomCover: boolean;  // NEW: Track if user uploaded custom cover
}

const initialFormData: WizardFormData = {
  // ... existing defaults
  coverImage: null,
  coverPreviewUrl: null,
  isCustomCover: false,  // NEW
};
```

**Option B:** If using local state in wizard component

Add `isCustomCover` state alongside existing cover state.

#### 5.3 BasicInfoStep Updates

**File:** `frontend/components/podcasts/wizard/BasicInfoStep.tsx`

Add effect to set default cover when content area changes:

```typescript
import { useEffect } from 'react';
import { getDefaultCoverUrl } from '@/lib/utils/cover-image';

// Inside the component:
const { formData, setFormData, selectedContentArea } = usePodcastWizard();

// Effect: Set default cover when content area changes (only if no custom cover)
useEffect(() => {
  if (formData.isCustomCover) {
    // User has uploaded a custom cover, don't override
    return;
  }

  if (selectedContentArea?.defaultCoverFilename) {
    const defaultCoverUrl = getDefaultCoverUrl(selectedContentArea.defaultCoverFilename);
    if (defaultCoverUrl && defaultCoverUrl !== formData.coverPreviewUrl) {
      setFormData((prev) => ({
        ...prev,
        coverPreviewUrl: defaultCoverUrl,
      }));
    }
  }
}, [selectedContentArea?.defaultCoverFilename, formData.isCustomCover]);
```

Update the cover upload handler:

```typescript
const handleCoverUpload = (file: File, previewUrl: string) => {
  setFormData((prev) => ({
    ...prev,
    coverImage: file,
    coverPreviewUrl: previewUrl,
    isCustomCover: true,  // NEW: Mark as custom
  }));
};
```

Add a clear/remove handler:

```typescript
const handleCoverClear = () => {
  // Revert to default cover if available
  const defaultUrl = selectedContentArea?.defaultCoverFilename
    ? getDefaultCoverUrl(selectedContentArea.defaultCoverFilename)
    : null;

  setFormData((prev) => ({
    ...prev,
    coverImage: null,
    coverPreviewUrl: defaultUrl,
    isCustomCover: false,  // NEW: No longer custom
  }));
};
```

#### 5.4 Form Submission Updates

**File:** Where the final wizard submission happens (e.g., `PodcastWizard.tsx` or final step)

Update the submit handler to fetch default cover as base64:

```typescript
import { fetchDefaultCoverWithFallback, getDefaultCoverUrl } from '@/lib/utils/cover-image';

const handleSubmit = async () => {
  let coverImageData: string | null = null;

  if (formData.isCustomCover && formData.coverImage) {
    // User uploaded a custom cover - convert File to base64
    coverImageData = await fileToBase64DataUrl(formData.coverImage);
  } else if (selectedContentArea?.defaultCoverFilename) {
    // User is using the default cover - fetch and convert to base64
    const defaultCoverUrl = getDefaultCoverUrl(selectedContentArea.defaultCoverFilename);
    coverImageData = await fetchDefaultCoverWithFallback(defaultCoverUrl);
  }

  const payload = {
    // ... other fields
    coverImageData,
    contentAreaIds: [selectedContentArea.contentAreaId],
  };

  try {
    await createPodcast(payload);
    // Handle success
  } catch (error) {
    // Handle error
  }
};
```

---

## Verification Steps

1. **Unit Tests:**
   ```bash
   cd frontend
   npm run test -- --grep "F113"
   ```

2. **E2E Tests:**
   ```bash
   npm run test:e2e -- podcast-wizard-default-covers.spec.ts
   ```

3. **Manual Testing:**
   - Navigate to podcast creation wizard
   - Select a content area in step 1
   - Verify default cover appears in step 2
   - Complete wizard without uploading custom cover
   - Verify new podcast has the correct cover image

---

## Files to Create/Modify

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/types/api/content-areas.generated.ts` | MODIFY | Add `defaultCoverFilename` to type |
| `frontend/lib/utils/cover-image.ts` | MODIFY | Add utility functions |
| `frontend/components/podcasts/wizard/BasicInfoStep.tsx` | MODIFY | Add default cover logic |
| `frontend/components/podcasts/wizard/PodcastWizard.tsx` | MODIFY | Add `isCustomCover` state, update submit |
| `frontend/tests/unit/lib/utils/cover-image.f113.test.ts` | CREATE | Utility function tests |
| `frontend/tests/unit/components/podcasts/wizard/BasicInfoStep.f113.test.tsx` | CREATE | Component tests |
| `frontend/tests/e2e/specs/podcast-wizard-default-covers.spec.ts` | CREATE | E2E tests |

---

## Common Pitfalls to Avoid

1. **Forgetting to track `isCustomCover`:** Without this flag, the default cover will override custom uploads
2. **Memory leaks with blob URLs:** If using blob URLs for custom uploads, ensure they're revoked on cleanup
3. **Race conditions:** The content area might change while fetching the cover image
4. **Missing fallback:** Always handle the case where the default cover file doesn't exist
5. **Type mismatch:** Ensure the TypeScript type matches the actual API response

---

## Static Asset Verification

Before testing, verify all PNG files exist in `/frontend/public/assets/podcast_covers/`:

```bash
ls -la frontend/public/assets/podcast_covers/
# Should see all 11 content area covers plus default.png
```

Required files:
- `society_culture.png`
- `health_wellness.png`
- `science_discovery.png`
- `history_ideas.png`
- `business_career.png`
- `finance_investing.png`
- `tech_ai.png`
- `lyfestyle_hobbies.png`
- `parenting_family.png`
- `arts_creativity.png`
- `news_events.png`
- `default.png` (generic fallback)

---

## Definition of Done

- [ ] TypeScript types updated with `defaultCoverFilename`
- [ ] Utility functions implemented and tested
- [ ] Wizard state tracks `isCustomCover`
- [ ] Default cover displays when content area selected
- [ ] Custom upload overrides default cover
- [ ] Clearing custom cover reverts to default
- [ ] Form submission uses default cover when no custom upload
- [ ] Fallback behavior works when cover file missing
- [ ] All unit tests pass
- [ ] All E2E tests pass

---

**Document End**
