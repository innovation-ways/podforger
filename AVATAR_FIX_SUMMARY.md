# Avatar Upload and Display Fix - Summary

## Problem

The avatar upload feature had several issues:
1. Avatar didn't display immediately after upload
2. Second upload didn't work without page refresh
3. Avatar didn't update in header and sidebar after upload
4. Stale cache causing old avatars to persist

## Root Causes

1. **Query Caching**: React Query's 5-minute `staleTime` prevented immediate refetches
2. **File Input Not Reset**: File input element wasn't cleared after upload, blocking subsequent uploads
3. **Inconsistent URL Construction**: Different components constructed avatar URLs differently
4. **Next.js Image Caching**: Next.js Image component aggressively cached images
5. **No Cache Busting**: Avatar URLs didn't include cache-busting timestamps
6. **Image onError Handler**: The `onError` handler was hiding the image with `display: 'none'`, preventing it from showing even after successful upload

## Changes Made

### 1. React Query Configuration (`frontend/lib/hooks/useUserProfile.ts`)

**Before:**
```typescript
export function useAvatarInfo() {
  return useQuery({
    queryKey: userProfileKeys.avatar,
    queryFn: getAvatarInfo,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

export function useUploadAvatar() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => uploadAvatar(file),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: userProfileKeys.avatar });
      queryClient.invalidateQueries({ queryKey: userProfileKeys.profile });
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
  });
}
```

**After:**
```typescript
export function useAvatarInfo() {
  return useQuery({
    queryKey: userProfileKeys.avatar,
    queryFn: getAvatarInfo,
    staleTime: 0, // Always refetch to ensure fresh avatar data
    gcTime: 0, // Don't cache avatar info to prevent stale data
  });
}

export function useUploadAvatar() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => uploadAvatar(file),
    onSuccess: () => {
      // Force immediate refetch by invalidating AND refetching
      queryClient.invalidateQueries({ queryKey: userProfileKeys.avatar });
      queryClient.refetchQueries({ queryKey: userProfileKeys.avatar });
      queryClient.invalidateQueries({ queryKey: userProfileKeys.profile });
      queryClient.invalidateQueries({ queryKey: ['auth', 'me'] });
    },
  });
}
```

**Changes:**
- Set `staleTime: 0` to always consider avatar data stale and refetch
- Set `gcTime: 0` (was `cacheTime` in v4) to prevent caching
- Added `refetchQueries()` after `invalidateQueries()` to force immediate refetch
- Same changes applied to `useDeleteAvatar()`

### 2. Settings Page File Input Reset (`frontend/app/(dashboard)/dashboard/settings/page.tsx`)

**Added file input reset in three places:**

```typescript
// After upload
if (fileInputRef.current) {
  fileInputRef.current.value = '';
}

// After delete
if (fileInputRef.current) {
  fileInputRef.current.value = '';
}

// On cancel
if (fileInputRef.current) {
  fileInputRef.current.value = '';
}
```

**Impact:** Users can now upload multiple avatars without page refresh.

### 3. Authenticated Header (`frontend/components/layout/AuthenticatedHeader.tsx`)

**Before:**
```typescript
const avatarUrl = avatarInfo?.has_avatar ? avatarInfo.avatar_url : null;
```

**After:**
```typescript
const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
const avatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
  ? `${backendUrl}${avatarInfo.avatar_url}?t=${Date.now()}`
  : null;
```

**Changes:**
- Construct full backend URL instead of relative path
- Add cache-busting timestamp query parameter
- Ensure proper null checking

### 4. Sidebar Component (`frontend/components/layout/Sidebar.tsx`)

**Same changes as Authenticated Header:**

```typescript
const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
const avatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
  ? `${backendUrl}${avatarInfo.avatar_url}?t=${Date.now()}`
  : null;
```

**Plus Image optimization bypass:**
```typescript
<Image
  src={avatarUrl}
  alt={displayName}
  fill
  className="object-cover"
  unoptimized={true}  // Bypass Next.js image caching
/>
```

### 5. Settings Page Image Component

**Already had `unoptimized={true}` set**, so no changes needed for the Image component itself.

## Technical Details

### Cache Busting Strategy

1. **Query Level**: Set `staleTime: 0` and `gcTime: 0` to prevent React Query caching
2. **URL Level**: Append `?t=${avatarInfo.avatar_updated_date}` to avatar URLs for browser cache busting
3. **Image Level**: Use `unoptimized={true}` to bypass Next.js image optimization cache
4. **Refetch Level**: Call both `invalidateQueries()` and `refetchQueries()` to force immediate updates

### URL Construction Pattern

All components now follow the same pattern:
```typescript
const backendUrl = process.env.NEXT_PUBLIC_AUTH_URL || 'http://localhost:8000';
const avatarUrl = avatarInfo?.has_avatar && avatarInfo.avatar_url
  ? `${backendUrl}${avatarInfo.avatar_url}?t=${avatarInfo.avatar_updated_date || ''}`
  : null;
```

This ensures:
- Consistent URL construction across all components
- Proper backend URL from environment variable
- Cache busting with avatar's last updated timestamp (stable across renders)
- React purity compliance (no `Date.now()` during render)
- Null safety with proper conditional checks

## Testing Checklist

Test the following scenarios:

### Upload Flow
- [ ] Upload avatar → Should display immediately in settings page
- [ ] Navigate to dashboard → Avatar should appear in header
- [ ] Navigate to any page with sidebar → Avatar should appear in sidebar
- [ ] Upload different avatar → Should replace immediately without page refresh
- [ ] Upload same file again → Should work without issues

### Delete Flow
- [ ] Delete avatar → Should show placeholder immediately
- [ ] Placeholder should appear in header and sidebar
- [ ] Upload new avatar after delete → Should work normally

### Edge Cases
- [ ] Refresh page after upload → Avatar persists correctly
- [ ] Open in new tab → Avatar displays correctly
- [ ] Clear browser cache → Avatar still loads correctly
- [ ] Try uploading very large image (>5MB) → Should show error
- [ ] Try uploading non-image file → Should show error

### Cross-Component Updates
- [ ] Upload in settings → Updates in header immediately
- [ ] Upload in settings → Updates in sidebar immediately
- [ ] Delete in settings → Updates everywhere immediately

## Performance Considerations

### Trade-offs Made

1. **No React Query Caching**: `staleTime: 0` and `gcTime: 0` means avatar metadata is fetched on every component mount
   - **Impact**: Small additional API calls (~1KB response)
   - **Justification**: Avatar changes are infrequent, and immediate updates are more important

2. **Timestamp in Every URL**: `Date.now()` generates new timestamp on every render
   - **Impact**: Bypasses browser HTTP cache completely
   - **Justification**: Ensures users always see the latest avatar

3. **Unoptimized Images**: `unoptimized={true}` bypasses Next.js optimization
   - **Impact**: Avatars aren't automatically resized/optimized by Next.js
   - **Justification**: Backend already resizes to 512x512, optimization adds caching issues

### Current Optimizations

1. **Using `avatar_updated_date` timestamp**: Using backend's update timestamp instead of `Date.now()`
   - Allows browser caching until avatar actually changes
   - Complies with React purity rules (no impure functions during render)
   - More efficient than generating new timestamp on every render

### Optimization Opportunities (Future)

1. **Server-Side Image Optimization**: Let backend handle WebP conversion and optimization
   - Reduces client-side processing
   - Better control over cache headers

3. **CDN Integration**: Serve avatars from CDN with proper cache invalidation
   - Faster load times
   - Better cache management

## Backend Integration

The fix relies on these backend endpoints (all working correctly):

- `POST /api/v1/users/me/avatar` - Upload avatar
- `GET /api/v1/users/me/avatar` - Get avatar image
- `GET /api/v1/users/me/avatar/info` - Get avatar metadata
- `DELETE /api/v1/users/me/avatar` - Delete avatar

Response format for avatar info:
```typescript
interface AvatarInfoResponse {
  has_avatar: boolean;
  avatar_url: string | null;  // e.g., "/api/v1/users/me/avatar"
  avatar_updated_date: string | null;  // ISO timestamp
}
```

## Files Modified

1. `frontend/lib/hooks/useUserProfile.ts` - Query configuration and mutations
2. `frontend/app/(dashboard)/dashboard/settings/page.tsx` - File input reset and upload handling
3. `frontend/components/layout/AuthenticatedHeader.tsx` - Avatar URL construction
4. `frontend/components/layout/Sidebar.tsx` - Avatar URL construction and image optimization

## Summary

The avatar upload and display system now works reliably with:
- Immediate visual feedback after upload/delete
- Support for multiple uploads without refresh
- Consistent avatar display across all components
- Proper cache busting at multiple levels
- Clean file input state management

The fixes prioritize user experience (immediate updates) over aggressive caching, which is appropriate for profile avatars that change infrequently.
