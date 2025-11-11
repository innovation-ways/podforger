# Avatar Upload Testing Guide

## Manual Testing Checklist

### Prerequisites
- Backend server running on `http://localhost:8000`
- Frontend development server running on `http://localhost:3000`
- Valid user account for testing
- Test images ready (JPG, PNG, WebP)

### Test Case 1: Initial Avatar Upload

**Steps:**
1. Log in to the application
2. Navigate to Settings page (`/dashboard/settings`)
3. Click "Choose Photo" button
4. Select an image file from file picker
5. Verify preview appears in the avatar circle
6. Click "Upload" button
7. Wait for success toast

**Expected Results:**
- ✅ Avatar preview displays immediately after file selection
- ✅ Upload button is enabled
- ✅ Success toast appears: "Avatar uploaded successfully"
- ✅ Avatar displays in settings page after upload
- ✅ File input is reset (can select another file)
- ✅ Upload and Cancel buttons disappear, showing Choose Photo again

**Verify Across Components:**
- Navigate to Dashboard → Avatar should appear in header dropdown
- Check sidebar → Avatar should appear in user section
- All avatars should match the uploaded image

### Test Case 2: Second Avatar Upload (Replace)

**Steps:**
1. From Settings page with existing avatar
2. Click "Choose Photo" button
3. Select a DIFFERENT image file
4. Verify new preview appears
5. Click "Upload" button
6. Wait for success toast

**Expected Results:**
- ✅ New avatar preview displays
- ✅ Upload completes successfully
- ✅ New avatar replaces old avatar everywhere
- ✅ File input is reset for next upload
- ✅ No page refresh required

### Test Case 3: Avatar Deletion

**Steps:**
1. From Settings page with existing avatar
2. Click "Remove" button next to Choose Photo
3. Wait for success toast

**Expected Results:**
- ✅ Success toast: "Avatar deleted successfully"
- ✅ Avatar placeholder (user icon) appears in settings
- ✅ Avatar placeholder appears in header
- ✅ Avatar placeholder appears in sidebar
- ✅ File input is reset
- ✅ "Remove" button disappears

### Test Case 4: Upload Cancellation

**Steps:**
1. Click "Choose Photo" and select an image
2. Verify preview appears
3. Click "Cancel" button (not Upload)

**Expected Results:**
- ✅ Preview is removed
- ✅ Selected file is cleared
- ✅ Upload and Cancel buttons disappear
- ✅ Original avatar (or placeholder) is restored
- ✅ File input is reset

### Test Case 5: File Validation - Size

**Steps:**
1. Prepare an image file > 5MB
2. Click "Choose Photo"
3. Select the large image file

**Expected Results:**
- ✅ Error toast appears: "Image must be less than 5MB"
- ✅ Preview does NOT appear
- ✅ Upload button remains disabled/hidden

### Test Case 6: File Validation - Type

**Steps:**
1. Prepare a non-image file (PDF, TXT, etc.)
2. Click "Choose Photo"
3. Select the non-image file

**Expected Results:**
- ✅ Error toast appears: "Please select an image file"
- ✅ Preview does NOT appear
- ✅ Upload button remains disabled/hidden

### Test Case 7: Cache Busting

**Steps:**
1. Upload an avatar
2. Open Browser DevTools → Network tab
3. Filter for avatar image requests
4. Upload a different avatar
5. Observe network requests

**Expected Results:**
- ✅ New request is made for avatar (not cached)
- ✅ Query string includes `?t=` parameter
- ✅ Timestamp in query string matches `avatar_updated_date`
- ✅ Browser doesn't serve stale cached image

### Test Case 8: Cross-Component Synchronization

**Steps:**
1. Open Settings page
2. Upload new avatar
3. Navigate to Dashboard (without refresh)
4. Check header avatar
5. Navigate to any page with sidebar
6. Check sidebar avatar

**Expected Results:**
- ✅ Header avatar updates immediately (no page refresh)
- ✅ Sidebar avatar updates immediately
- ✅ All avatars show the same image
- ✅ No flickering or layout shift

### Test Case 9: Page Refresh After Upload

**Steps:**
1. Upload an avatar
2. Hard refresh the page (Ctrl+F5 or Cmd+Shift+R)
3. Navigate to different pages

**Expected Results:**
- ✅ Avatar persists after page refresh
- ✅ Avatar displays correctly on all pages
- ✅ Avatar URL includes correct timestamp

### Test Case 10: Multiple Upload Attempts

**Steps:**
1. Upload avatar A
2. Immediately upload avatar B
3. Immediately upload avatar C
4. Check final result

**Expected Results:**
- ✅ Each upload completes successfully
- ✅ Final avatar is avatar C
- ✅ No race conditions or stuck states
- ✅ File input resets after each upload

### Test Case 11: Network Error Handling

**Steps:**
1. Stop backend server
2. Try to upload an avatar
3. Observe error handling

**Expected Results:**
- ✅ Error toast appears with meaningful message
- ✅ Upload button re-enables for retry
- ✅ Preview remains visible
- ✅ User can retry or cancel

### Test Case 12: Browser Compatibility

**Test across browsers:**
- Chrome/Edge
- Firefox
- Safari

**Expected Results:**
- ✅ Upload works in all browsers
- ✅ Preview displays correctly
- ✅ Cache busting works consistently
- ✅ No browser-specific errors

## Automated Testing Approach

### Unit Tests (Vitest)

**File:** `frontend/tests/unit/hooks/useUserProfile.test.ts`

```typescript
import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useUploadAvatar, useAvatarInfo } from '@/lib/hooks/useUserProfile';

describe('Avatar Hooks', () => {
  it('should refetch avatar info after upload', async () => {
    const queryClient = new QueryClient();
    const wrapper = ({ children }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );

    const { result: uploadResult } = renderHook(() => useUploadAvatar(), { wrapper });
    const { result: infoResult } = renderHook(() => useAvatarInfo(), { wrapper });

    const mockFile = new File(['avatar'], 'avatar.jpg', { type: 'image/jpeg' });

    await uploadResult.current.mutateAsync(mockFile);

    await waitFor(() => {
      expect(infoResult.current.isRefetching).toBe(true);
    });
  });

  it('should set staleTime to 0 for avatar info', () => {
    // Test that useAvatarInfo always refetches
  });
});
```

### Integration Tests (Playwright)

**File:** `frontend/tests/e2e/specs/avatar-upload.spec.ts`

```typescript
import { test, expect } from '@playwright/test';

test.describe('Avatar Upload', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/dashboard/settings');
  });

  test('should upload and display avatar', async ({ page }) => {
    await page.click('[data-testid="choose-photo-btn"]');
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/avatar.jpg');

    await expect(page.locator('[data-testid="avatar-preview"]')).toBeVisible();

    await page.click('[data-testid="upload-avatar-btn"]');

    await expect(page.getByText('Avatar uploaded successfully')).toBeVisible();
    await expect(page.locator('[data-testid="current-avatar"]')).toBeVisible();
  });

  test('should update header avatar after upload', async ({ page }) => {
    // Upload avatar in settings
    await page.click('[data-testid="choose-photo-btn"]');
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/avatar.jpg');
    await page.click('[data-testid="upload-avatar-btn"]');

    // Navigate to dashboard
    await page.goto('/dashboard');

    // Verify header avatar updated
    await expect(page.locator('[data-testid="header-avatar"]')).toHaveAttribute(
      'src',
      /\?t=.+/
    );
  });

  test('should allow multiple uploads', async ({ page }) => {
    // First upload
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/avatar1.jpg');
    await page.click('[data-testid="upload-avatar-btn"]');
    await expect(page.getByText('Avatar uploaded successfully')).toBeVisible();

    // Second upload
    await page.click('[data-testid="choose-photo-btn"]');
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/avatar2.jpg');
    await page.click('[data-testid="upload-avatar-btn"]');
    await expect(page.getByText('Avatar uploaded successfully')).toBeVisible();
  });

  test('should validate file size', async ({ page }) => {
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/large-avatar.jpg');
    await expect(page.getByText('Image must be less than 5MB')).toBeVisible();
  });

  test('should validate file type', async ({ page }) => {
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/document.pdf');
    await expect(page.getByText('Please select an image file')).toBeVisible();
  });
});
```

## Performance Testing

### Metrics to Monitor

1. **Upload Time**
   - Target: < 2 seconds for typical avatar (200-500KB)
   - Measure: Time from click Upload to success toast

2. **Query Refetch Time**
   - Target: < 500ms for avatar info refetch
   - Measure: Time from mutation success to UI update

3. **Image Load Time**
   - Target: < 1 second for avatar image display
   - Measure: Time to First Contentful Paint for avatar

4. **Memory Usage**
   - Monitor: No memory leaks after multiple uploads
   - Tool: Chrome DevTools Memory profiler

### Performance Test Script

```bash
# Use Lighthouse to test avatar upload page
npx lighthouse http://localhost:3000/dashboard/settings \
  --view \
  --preset=perf \
  --chrome-flags="--headless"
```

## API Testing

### Using curl

```bash
# Test avatar upload
curl -X POST http://localhost:8000/api/v1/users/me/avatar \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@avatar.jpg"

# Test avatar info
curl http://localhost:8000/api/v1/users/me/avatar/info \
  -H "Authorization: Bearer YOUR_TOKEN"

# Test avatar image
curl http://localhost:8000/api/v1/users/me/avatar \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -o downloaded-avatar.jpg

# Test avatar deletion
curl -X DELETE http://localhost:8000/api/v1/users/me/avatar \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Debugging Tips

### Check React Query DevTools

1. Install React Query DevTools in development
2. Open DevTools panel
3. Monitor `['user', 'avatar']` query
4. Verify:
   - Query invalidates after upload
   - Query refetches immediately
   - New data appears in cache

### Check Network Tab

1. Open Browser DevTools → Network
2. Filter for avatar requests
3. Verify:
   - Upload request succeeds (200 status)
   - Avatar info refetch happens
   - Avatar image request has correct timestamp
   - No cached responses after upload

### Check Console Logs

Add temporary logging to debug:

```typescript
console.log('Avatar info:', avatarInfo);
console.log('Avatar URL:', avatarUrl);
console.log('Upload mutation status:', uploadAvatar.status);
```

## Common Issues and Solutions

### Issue: Avatar doesn't update after upload

**Check:**
1. React Query DevTools - is query refetching?
2. Network tab - is new avatar info fetched?
3. Console - any errors?

**Solution:**
- Ensure `refetchQueries()` is called in mutation
- Verify `staleTime: 0` in `useAvatarInfo()`

### Issue: Second upload doesn't work

**Check:**
1. Is file input reset after first upload?
2. Console errors about file input?

**Solution:**
- Add `fileInputRef.current.value = ''` after upload

### Issue: Avatar shows old cached image

**Check:**
1. Is timestamp in URL?
2. Is timestamp updating after upload?

**Solution:**
- Verify `avatar_updated_date` is returned from backend
- Check URL construction includes timestamp

### Issue: Avatar not showing in header/sidebar

**Check:**
1. Is `useAvatarInfo()` called in those components?
2. Is query invalidation reaching those components?

**Solution:**
- Ensure `gcTime: 0` to prevent stale cache
- Verify components use same query key

## Test Coverage Goals

- **Unit Tests**: 90%+ coverage for avatar hooks
- **Integration Tests**: Cover all critical user flows
- **E2E Tests**: Cover happy path and error scenarios
- **Visual Tests**: Screenshot comparison for avatar display
- **Performance Tests**: Verify load times meet targets
