# Avatar Upload and Display Fix - Verification Guide

## Issue Summary
User avatar upload succeeded but profile picture didn't update. Next.js Image component was trying to load avatar from `/users/me/avatar` as a Next.js route instead of the backend API, resulting in 400 Bad Request errors.

## Root Cause
1. **Frontend**: Avatar URL was relative path `/users/me/avatar` instead of full backend URL
2. **Next.js**: Image component tried to optimize the path as a Next.js route
3. **Cache**: No cache busting after upload, browser cached old images

## Changes Made

### 1. Frontend API Client (`frontend/lib/api/userProfile.ts`)
- **Line 77-82**: Updated `getAvatarUrl()` to return full backend URL with cache busting
- **Before**: `${USER_ENDPOINTS.AVATAR}?t=${Date.now()}`
- **After**: `${baseUrl}${USER_ENDPOINTS.AVATAR}?t=${Date.now()}`

### 2. Settings Page (`frontend/app/(dashboard)/dashboard/settings/page.tsx`)
- **Line 55**: Added `avatarTimestamp` state for cache busting
- **Line 179**: Update timestamp after successful upload to force reload
- **Line 192**: Update timestamp after avatar deletion
- **Line 224-228**: Construct full backend URL with timestamp for avatar
- **Line 252**: Added `unoptimized={true}` to Image component to bypass Next.js optimization
- **Line 253-256**: Added error handler to hide broken images

### 3. Next.js Configuration (`frontend/next.config.ts`)
- **Lines 13-18**: Added remote pattern to allow backend avatar images
  - Protocol: http
  - Hostname: localhost
  - Port: 8000
  - Pathname: /users/me/avatar

## Backend (No Changes Required)
Backend endpoints were already correctly implemented:
- ✅ GET `/users/me/avatar` - Returns image with correct Content-Type
- ✅ POST `/users/me/avatar` - Accepts file upload and saves to database
- ✅ DELETE `/users/me/avatar` - Deletes avatar
- ✅ GET `/users/me/avatar/info` - Returns avatar metadata

## Testing Instructions

### Prerequisites
1. Backend running at `http://localhost:8000`
2. Frontend running at `http://localhost:3000`
3. User logged in

### Test 1: Avatar Upload
1. Navigate to Settings page (`/dashboard/settings`)
2. Click "Choose Photo" button
3. Select an image file (JPEG, PNG, or WebP, < 5MB)
4. Preview should appear immediately
5. Click "Upload" button
6. Success message should appear: "Avatar uploaded successfully"
7. **VERIFY**: Profile picture updates immediately (no page refresh needed)
8. **VERIFY**: No console errors in browser DevTools

### Test 2: Browser Network Inspection
1. Open DevTools → Network tab
2. Upload an avatar
3. **VERIFY**: POST request to `http://localhost:8000/users/me/avatar` returns 200
4. **VERIFY**: GET request to `http://localhost:8000/users/me/avatar?t=<timestamp>` returns 200
5. **VERIFY**: Response Content-Type is `image/jpeg`, `image/png`, or `image/webp`
6. **VERIFY**: No requests to `/_next/image?url=%2Fusers%2Fme%2Favatar`

### Test 3: Cache Busting
1. Upload an avatar
2. Upload a different avatar
3. **VERIFY**: Second avatar displays immediately (not cached old one)
4. Check Network tab
5. **VERIFY**: Each request has different `?t=<timestamp>` query parameter

### Test 4: Avatar Deletion
1. Upload an avatar
2. Click "Remove" button
3. Success message should appear: "Avatar deleted successfully"
4. **VERIFY**: Profile picture changes to default user icon
5. **VERIFY**: No console errors

### Test 5: Page Refresh Persistence
1. Upload an avatar
2. Refresh the page (F5)
3. **VERIFY**: Avatar persists after refresh
4. **VERIFY**: Avatar loads correctly from backend

### Test 6: Error Handling
1. Upload a file > 5MB
2. **VERIFY**: Error message: "Image must be less than 5MB"
3. Upload a non-image file (e.g., .txt)
4. **VERIFY**: Error message: "Please select an image file"

## Expected Results

### ✅ Success Criteria
- [ ] Avatar upload shows success message
- [ ] Profile picture updates immediately after upload
- [ ] No 400 Bad Request errors in console
- [ ] Image loads from `http://localhost:8000/users/me/avatar?t=<timestamp>`
- [ ] Cache busting works (timestamp changes on each upload)
- [ ] Avatar deletion works correctly
- [ ] Avatar persists after page refresh
- [ ] File validation works (size and type)

### ❌ Known Limitations
- **Production URLs**: In production, update `NEXT_PUBLIC_AUTH_URL` environment variable
- **HTTPS**: For production, update Next.js config to use `https` protocol
- **CDN**: For CDN deployment, configure appropriate remote patterns

## Troubleshooting

### Issue: Still seeing 400 Bad Request
**Solution**: Restart Next.js dev server to pick up `next.config.ts` changes
```bash
cd frontend
npm run dev
```

### Issue: Image not updating after upload
**Solution**: Check browser console for errors, verify backend is running

### Issue: CORS errors
**Solution**: Verify backend CORS settings allow `http://localhost:3000`

### Issue: Image optimization errors
**Solution**: Verify `unoptimized={true}` prop is set on Image component

## Database Verification

```sql
-- Check if avatar data is stored
SELECT
  user_id,
  email,
  avatar_mime_type,
  LENGTH(avatar_data) as avatar_size_bytes,
  avatar_updated_date
FROM users
WHERE email = 'test@example.com';
```

Expected:
- `avatar_mime_type`: 'image/jpeg', 'image/png', or 'image/webp'
- `avatar_size_bytes`: > 0 (actual image size)
- `avatar_updated_date`: Recent timestamp

## Summary

This fix ensures:
1. ✅ Avatar images load from backend API, not Next.js routes
2. ✅ Cache busting prevents stale images
3. ✅ Image component bypasses optimization for backend images
4. ✅ Full backend URL construction in frontend
5. ✅ Proper Next.js configuration for external images

**No backend changes required** - all fixes are frontend-only.
