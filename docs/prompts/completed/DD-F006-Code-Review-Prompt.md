# DD-F006 Code Review Prompt: Admin Interface Module

**Module**: Frontend Module 6 - Admin Interface (React-Admin)
**Review Type**: Configuration & Integration Review
**Standards**: React-Admin Best Practices, TypeScript 5.3+, Next.js 15, Minimal TDD (8 E2E tests)

---

## Overview

You are conducting a comprehensive code review of **Module 6: Admin Interface** for PodForger. This review verifies React-Admin configuration quality, integration correctness, custom component implementation, and test coverage.

**CRITICAL**: At the end of this review, you MUST generate a comprehensive report in:

`docs/reports/DD-F006-CODE-REVIEW-REPORT.md`

---

## Required Reading

1. **`CLAUDE.md`** - PodForger quality standards
2. **`docs/frontend-architecture.md`** - Frontend architecture
3. **`docs/design/DD-F006-Admin-Interface.md`** - Specification being reviewed
4. **`docs/prompts/DD-F006-Implementation-Prompt.md`** - Implementation guide

---

## Review Checklist

### 1. Automated Checks

#### 1.1 TypeScript Compilation
```bash
npm run type-check
```
**Expected**: ✅ No errors

**Verification**:
- [ ] TypeScript compilation succeeds
- [ ] All React-Admin provider interfaces properly typed
- [ ] No `any` types in custom components
- [ ] No `@ts-ignore` directives

---

#### 1.2 ESLint
```bash
npm run lint
```
**Expected**: ✅ No errors

**Verification**:
- [ ] ESLint passes
- [ ] No unused variables
- [ ] No accessibility warnings
- [ ] React-Admin conventions followed

---

#### 1.3 Playwright E2E Tests
```bash
npx playwright test tests/e2e/admin-*.spec.ts
```
**Expected**: ✅ 8/8 tests passing

**Test Breakdown**:
- [ ] `admin-auth.spec.ts` (2 tests) - PASS
  - Admin login success
  - Non-admin login rejection
- [ ] `admin-rss-sources.spec.ts` (2 tests) - PASS
  - Create RSS source
  - Edit RSS source
- [ ] `admin-casters.spec.ts` (2 tests) - PASS
  - Create caster
  - Voice preview functionality
- [ ] `admin-llm-configs.spec.ts` (2 tests) - PASS
  - Create LLM config
  - Test LLM connection

---

### 2. Infrastructure Review

#### 2.1 Dependencies Installation

**Checklist**:
- [ ] `package.json` includes all React-Admin dependencies:
  - `react-admin@^4.16.0`
  - `ra-data-simple-rest@^4.16.0`
  - `@mui/material@^5.15.0`
  - `@mui/icons-material@^5.15.0`
  - `@emotion/react@^11.11.0`
  - `@emotion/styled@^11.11.0`
- [ ] No dependency version conflicts
- [ ] All peer dependencies satisfied

---

#### 2.2 Next.js Integration (`app/admin/[[...params]]/page.tsx`)

**Checklist**:
- [ ] File exists at correct location
- [ ] Uses Next.js 15 catch-all route pattern `[[...params]]`
- [ ] 'use client' directive present
- [ ] Imports AdminApp component correctly
- [ ] No server-side rendering issues

**Expected Structure**:
```typescript
'use client';

import { AdminApp } from '@/admin/App';

export default function AdminPage() {
  return <AdminApp />;
}
```

---

### 3. Core Configuration Review

#### 3.1 Auth Provider (`frontend/src/admin/authProvider.ts`)

**Checklist**:
- [ ] File exists with correct TypeScript types
- [ ] Implements all required AuthProvider methods:
  - [ ] `login` - Validates credentials, stores JWT token
  - [ ] `logout` - Clears localStorage and redirects
  - [ ] `checkAuth` - Validates token presence
  - [ ] `checkError` - Handles 401/403 errors
  - [ ] `getIdentity` - Returns user info
  - [ ] `getPermissions` - Returns admin role
- [ ] Admin-only access enforced (rejects non-admin users)
- [ ] JWT token stored in localStorage
- [ ] User info stored in localStorage
- [ ] API endpoint correct: `/api/v1/auth/login`
- [ ] Error handling for network failures
- [ ] No security vulnerabilities (XSS, CSRF)

**Test Auth Provider**:
1. Login with admin credentials
2. Verify token in localStorage
3. Verify user info in localStorage
4. Login with non-admin credentials
5. Verify rejection with error message
6. Logout and verify localStorage cleared

---

#### 3.2 Data Provider (`frontend/src/admin/dataProvider.ts`)

**Checklist**:
- [ ] File exists with correct TypeScript types
- [ ] Implements all required DataProvider methods:
  - [ ] `getList` - Fetches paginated list with filters/sorting
  - [ ] `getOne` - Fetches single record by ID
  - [ ] `getMany` - Fetches multiple records by IDs
  - [ ] `getManyReference` - Fetches related records
  - [ ] `create` - Creates new record
  - [ ] `update` - Updates existing record
  - [ ] `updateMany` - Bulk updates
  - [ ] `delete` - Deletes record
  - [ ] `deleteMany` - Bulk deletes
- [ ] JWT token attached to all requests via `Authorization` header
- [ ] API base URL configurable via environment variable
- [ ] Pagination parameters mapped correctly:
  - `page` from React-Admin → `page` to backend
  - `perPage` from React-Admin → `limit` to backend
- [ ] Sort parameters mapped correctly:
  - `field` from React-Admin → `sort_field` to backend
  - `order` from React-Admin → `sort_order` to backend
- [ ] Filter parameters passed correctly
- [ ] Response transformation for pagination:
  - `json.items` or `json` → `data`
  - `json.total` or `json.length` → `total`
- [ ] Multipart form data handling for image uploads
- [ ] Error handling for network failures
- [ ] 401/403 errors trigger auth logout

**Test Data Provider**:
1. Fetch list with pagination (page=2, perPage=10)
2. Verify API call: `?page=2&limit=10`
3. Fetch list with sorting (field=name, order=DESC)
4. Verify API call: `?sort_field=name&sort_order=DESC`
5. Fetch list with filter (category=Technology)
6. Verify API call: `?category=Technology`
7. Create record with image upload
8. Verify multipart form data sent

---

#### 3.3 Theme Configuration (`frontend/src/admin/theme.ts`)

**Checklist**:
- [ ] File exists
- [ ] Material-UI theme customization
- [ ] Primary color matches PodForger brand
- [ ] Dark mode support (optional)
- [ ] Typography customization
- [ ] Component overrides for React-Admin components

---

#### 3.4 Main Admin App (`frontend/src/admin/App.tsx`)

**Checklist**:
- [ ] File exists
- [ ] `<Admin>` component configured with:
  - `dataProvider` prop
  - `authProvider` prop
  - `theme` prop
  - `requireAuth` prop
- [ ] All 6 resources registered:
  - [ ] `rss-sources` with icon `RssIcon`
  - [ ] `casters` with icon `PeopleIcon`
  - [ ] `llm-configs` with icon `SettingsIcon`
  - [ ] `users` with icon `PersonIcon`
  - [ ] `podcasts` with icon `PodcastsIcon` (read-only)
  - [ ] `episodes` with icon `MicIcon` (read-only)
- [ ] Each resource has correct CRUD components:
  - Full CRUD: `list`, `create`, `edit`, `show`
  - Read-only: `list`, `show` only
- [ ] No TypeScript errors
- [ ] No console errors on load

---

### 4. Resource Implementation Review

#### 4.1 RSS Sources Resource

**File Checklist**:
- [ ] `frontend/src/admin/resources/rssSources/RSSSourceList.tsx` exists
- [ ] `frontend/src/admin/resources/rssSources/RSSSourceCreate.tsx` exists
- [ ] `frontend/src/admin/resources/rssSources/RSSSourceEdit.tsx` exists
- [ ] `frontend/src/admin/resources/rssSources/RSSSourceShow.tsx` exists

**RSSSourceList Component**:
- [ ] `<List>` component with filters
- [ ] Search input filter (source="q")
- [ ] Category select filter
- [ ] `<Datagrid>` with columns:
  - `id`, `name`, `feed_url`, `category`, `enabled`
- [ ] `<EditButton>` and `<DeleteButton>` present
- [ ] Sort default: `created_at` DESC
- [ ] Pagination enabled
- [ ] Bulk delete action available

**RSSSourceCreate Component**:
- [ ] `<Create>` component with `<SimpleForm>`
- [ ] Required fields marked with `required` prop:
  - `name` (TextInput)
  - `feed_url` (TextInput, URL validation)
  - `category` (SelectInput with choices)
- [ ] Optional fields:
  - `description` (TextInput, multiline)
  - `enabled` (BooleanInput, default true)
- [ ] Form validation:
  - `feed_url` must be valid URL
  - `name` max length 255
- [ ] Save redirects to list
- [ ] Cancel button works

**RSSSourceEdit Component**:
- [ ] `<Edit>` component with `<SimpleForm>`
- [ ] Same fields as Create
- [ ] Pre-filled with existing values
- [ ] Save redirects to show
- [ ] Delete button available

**RSSSourceShow Component**:
- [ ] `<Show>` component with `<SimpleShowLayout>`
- [ ] All fields displayed
- [ ] `enabled` shows as BooleanField
- [ ] Edit button available

---

#### 4.2 Casters Resource

**File Checklist**:
- [ ] `frontend/src/admin/resources/casters/CasterList.tsx` exists
- [ ] `frontend/src/admin/resources/casters/CasterCreate.tsx` exists
- [ ] `frontend/src/admin/resources/casters/CasterEdit.tsx` exists
- [ ] `frontend/src/admin/resources/casters/CasterShow.tsx` exists
- [ ] `frontend/src/admin/resources/casters/VoicePreviewField.tsx` exists

**CasterList Component**:
- [ ] `<List>` component with filters
- [ ] Search input filter (source="q")
- [ ] `<Datagrid>` with columns:
  - `id`, `name`, `voice_id`, `profile_picture` (ImageField)
- [ ] `<EditButton>` and `<DeleteButton>` present
- [ ] Bulk delete action available

**CasterCreate Component**:
- [ ] `<Create>` component with `<SimpleForm>`
- [ ] Required fields:
  - `name` (TextInput)
  - `voice_id` (TextInput)
- [ ] Optional fields:
  - `profile_picture` (ImageInput, FileInput)
  - `personality_traits` (ArrayInput with TextInput)
  - `speaking_style` (TextInput, multiline)
- [ ] Image upload via multipart form data
- [ ] Save redirects to list

**CasterEdit Component**:
- [ ] Same fields as Create
- [ ] Existing profile picture displayed
- [ ] Can replace profile picture
- [ ] VoicePreviewField shows "Preview Voice" button

**VoicePreviewField Component**:
- [ ] Custom field component
- [ ] Button: "Preview Voice" or "Playing..."
- [ ] Disabled while playing
- [ ] API call: `POST /api/v1/admin/casters/preview-voice`
- [ ] Sends `voice_id` and sample text
- [ ] Plays returned audio blob
- [ ] Error handling for API failures
- [ ] No memory leaks (URL.revokeObjectURL called)

**Test Voice Preview**:
1. Edit a caster
2. Click "Preview Voice" button
3. Verify audio plays
4. Verify button disabled during playback
5. Verify button re-enabled after playback

---

#### 4.3 LLM Configurations Resource

**File Checklist**:
- [ ] `frontend/src/admin/resources/llmConfigs/LLMConfigList.tsx` exists
- [ ] `frontend/src/admin/resources/llmConfigs/LLMConfigCreate.tsx` exists
- [ ] `frontend/src/admin/resources/llmConfigs/LLMConfigEdit.tsx` exists
- [ ] `frontend/src/admin/resources/llmConfigs/LLMConfigShow.tsx` exists
- [ ] `frontend/src/admin/resources/llmConfigs/LLMTestButton.tsx` exists

**LLMConfigList Component**:
- [ ] `<List>` component with filters
- [ ] Provider filter (SelectInput: ollama, openai, anthropic)
- [ ] Usage context filter (SelectInput)
- [ ] `<Datagrid>` with columns:
  - `id`, `provider`, `model_name`, `usage_context`, `enabled`
- [ ] `<EditButton>` and `<DeleteButton>` present

**LLMConfigCreate Component**:
- [ ] `<Create>` component with `<SimpleForm>`
- [ ] Required fields:
  - `provider` (SelectInput: ollama, openai, anthropic)
  - `model_name` (TextInput)
  - `usage_context` (SelectInput: topic_generation, classification, script_generation, etc.)
- [ ] Optional fields:
  - `temperature` (NumberInput, 0-2, step 0.1)
  - `max_tokens` (NumberInput)
  - `enabled` (BooleanInput, default true)
  - `priority` (NumberInput)
- [ ] Form validation:
  - `temperature` between 0 and 2
  - `max_tokens` > 0
  - `priority` >= 0
- [ ] Save redirects to list

**LLMConfigEdit Component**:
- [ ] Same fields as Create
- [ ] LLMTestButton component displayed
- [ ] Can test configuration before saving

**LLMTestButton Component**:
- [ ] Custom action button
- [ ] Button: "Test LLM" or "Testing..."
- [ ] Disabled while testing
- [ ] API call: `POST /api/v1/admin/llm-configs/test`
- [ ] Sends current form values
- [ ] Shows success notification with response preview
- [ ] Shows error notification on failure
- [ ] Error handling for timeout, network failures

**Test LLM Test Button**:
1. Edit an LLM config
2. Click "Test LLM" button
3. Verify API call sent with form values
4. Verify success notification shows LLM response preview
5. Test with invalid API key
6. Verify error notification shows

---

#### 4.4 Users Resource

**File Checklist**:
- [ ] `frontend/src/admin/resources/users/UserList.tsx` exists
- [ ] `frontend/src/admin/resources/users/UserCreate.tsx` exists
- [ ] `frontend/src/admin/resources/users/UserEdit.tsx` exists
- [ ] `frontend/src/admin/resources/users/UserShow.tsx` exists

**UserList Component**:
- [ ] `<List>` component with filters
- [ ] Search input filter (source="q")
- [ ] Role filter (SelectInput: admin, user)
- [ ] `<Datagrid>` with columns:
  - `id`, `email`, `name`, `role`, `enabled`
- [ ] `<EditButton>` and `<DeleteButton>` present
- [ ] Bulk actions:
  - Bulk delete
  - Bulk enable/disable

**UserCreate Component**:
- [ ] `<Create>` component with `<SimpleForm>`
- [ ] Required fields:
  - `email` (TextInput, email validation)
  - `name` (TextInput)
  - `password` (PasswordInput)
  - `role` (SelectInput: admin, user)
- [ ] Optional fields:
  - `enabled` (BooleanInput, default true)
- [ ] Form validation:
  - `email` valid email format
  - `password` min length 8
- [ ] Save redirects to list

**UserEdit Component**:
- [ ] Same fields as Create except password
- [ ] Password field optional (only if changing password)
- [ ] Cannot demote yourself from admin role
- [ ] Cannot disable yourself

**UserShow Component**:
- [ ] All fields displayed
- [ ] Password not shown
- [ ] Edit button available

---

#### 4.5 Podcasts Resource (Read-Only)

**File Checklist**:
- [ ] `frontend/src/admin/resources/podcasts/PodcastList.tsx` exists
- [ ] `frontend/src/admin/resources/podcasts/PodcastShow.tsx` exists

**PodcastList Component**:
- [ ] `<List>` component with filters
- [ ] Search input filter
- [ ] `<Datagrid>` with columns:
  - `id`, `title`, `description`, `language`, `episode_count`
- [ ] NO `<EditButton>` or `<DeleteButton>` (read-only)
- [ ] `<ShowButton>` only

**PodcastShow Component**:
- [ ] All fields displayed
- [ ] Related episodes shown (ReferenceArrayField)
- [ ] No edit functionality

---

#### 4.6 Episodes Resource (Read-Only)

**File Checklist**:
- [ ] `frontend/src/admin/resources/episodes/EpisodeList.tsx` exists
- [ ] `frontend/src/admin/resources/episodes/EpisodeShow.tsx` exists

**EpisodeList Component**:
- [ ] `<List>` component with filters
- [ ] Status filter (SelectInput)
- [ ] Date range filter
- [ ] `<Datagrid>` with columns:
  - `id`, `title`, `episode_number`, `status`, `publish_date`
- [ ] NO `<EditButton>` or `<DeleteButton>` (read-only)
- [ ] `<ShowButton>` only

**EpisodeShow Component**:
- [ ] All fields displayed
- [ ] Related segments shown (ReferenceArrayField)
- [ ] Audio file download link (if available)
- [ ] No edit functionality

---

### 5. Responsive Design Testing

#### 5.1 Mobile (375px)

**Manual Verification**:
1. Resize to 375px width
2. Verify:
   - [ ] Admin panel layout responsive
   - [ ] Forms usable on mobile
   - [ ] Datagrids scroll horizontally
   - [ ] Touch targets ≥44x44px
   - [ ] No horizontal overflow

---

#### 5.2 Desktop (1024px+)

**Manual Verification**:
1. Resize to 1280px width
2. Verify:
   - [ ] Sidebar visible
   - [ ] Forms use available space
   - [ ] Datagrids readable
   - [ ] No layout breaks

---

### 6. Accessibility Compliance

#### 6.1 Keyboard Navigation

**Test Steps**:
1. Tab through all interactive elements
2. Verify:
   - [ ] Can Tab to all buttons, inputs, links
   - [ ] Focus indicators visible
   - [ ] Can activate with Enter/Space
   - [ ] No keyboard traps
   - [ ] Escape closes modals

---

#### 6.2 ARIA Labels

**Verification**:
- [ ] Form inputs have labels
- [ ] Icon-only buttons have `aria-label`
- [ ] Tables have proper headers
- [ ] Screen reader tested (optional)

---

#### 6.3 Color Contrast

**Verification**:
- [ ] Text contrast ≥4.5:1
- [ ] Button contrast ≥3:1
- [ ] Material-UI default theme compliant

---

### 7. Security Review

#### 7.1 Authentication

**Checklist**:
- [ ] Admin-only access enforced
- [ ] Non-admin users rejected on login
- [ ] Token expiration handled
- [ ] Logout clears all credentials
- [ ] No sensitive data in localStorage (except token)

---

#### 7.2 Authorization

**Checklist**:
- [ ] All API calls include Authorization header
- [ ] 401 errors trigger logout
- [ ] 403 errors show permission denied
- [ ] No client-side role bypass possible

---

#### 7.3 XSS Protection

**Checklist**:
- [ ] React-Admin sanitizes inputs by default
- [ ] No `dangerouslySetInnerHTML` usage
- [ ] No inline event handlers (onClick strings)
- [ ] User-generated content escaped

---

#### 7.4 CSRF Protection

**Checklist**:
- [ ] JWT token in Authorization header (not cookies)
- [ ] No CSRF vulnerability via localStorage approach
- [ ] Backend validates token on all requests

---

### 8. Performance Review

#### 8.1 Initial Load

**Test Steps**:
1. Clear browser cache
2. Load `/admin` page
3. Measure performance:
   - [ ] Initial load < 3 seconds
   - [ ] No unnecessary API calls
   - [ ] React-Admin bundle size acceptable (~300KB)

---

#### 8.2 Navigation

**Test Steps**:
1. Navigate between resources
2. Verify:
   - [ ] Navigation instant (client-side routing)
   - [ ] No full page reloads
   - [ ] API calls only when needed

---

#### 8.3 List Performance

**Test Steps**:
1. Load list with 100+ items
2. Verify:
   - [ ] Pagination limits items per page
   - [ ] Sorting triggers API call with correct params
   - [ ] Filtering triggers API call with correct params
   - [ ] No performance degradation

---

### 9. E2E Test Review

#### 9.1 Admin Auth Tests (`tests/e2e/admin-auth.spec.ts`)

**Test 1: Admin Login Success**
```typescript
test('admin can login', async ({ page }) => {
  await page.goto('/admin');
  await page.fill('input[name="username"]', 'admin@podforger.com');
  await page.fill('input[name="password"]', 'admin123');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=Dashboard')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Waits for dashboard to load
- [ ] No race conditions

**Test 2: Non-Admin Login Rejection**
```typescript
test('non-admin cannot login', async ({ page }) => {
  await page.goto('/admin');
  await page.fill('input[name="username"]', 'user@podforger.com');
  await page.fill('input[name="password"]', 'user123');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=Access denied')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Error message displayed
- [ ] Does not redirect to dashboard

---

#### 9.2 RSS Sources Tests (`tests/e2e/admin-rss-sources.spec.ts`)

**Test 1: Create RSS Source**
```typescript
test('admin can create RSS source', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=RSS Sources');
  await page.click('a[href*="/create"]');
  await page.fill('input[name="name"]', 'Test RSS Source');
  await page.fill('input[name="feed_url"]', 'https://example.com/rss.xml');
  await page.selectOption('select[name="category"]', 'Technology');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=Test RSS Source')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Creates RSS source successfully
- [ ] Redirects to list
- [ ] New item visible in list

**Test 2: Edit RSS Source**
```typescript
test('admin can edit RSS source', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=RSS Sources');
  await page.click('tbody tr:first-child button[aria-label="Edit"]');
  await page.fill('input[name="name"]', 'Updated RSS Source');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=Updated RSS Source')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Updates RSS source successfully
- [ ] Changes visible after save

---

#### 9.3 Casters Tests (`tests/e2e/admin-casters.spec.ts`)

**Test 1: Create Caster**
```typescript
test('admin can create caster', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=Casters');
  await page.click('a[href*="/create"]');
  await page.fill('input[name="name"]', 'Test Caster');
  await page.fill('input[name="voice_id"]', 'voice_123');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=Test Caster')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Creates caster successfully
- [ ] Redirects to list

**Test 2: Voice Preview**
```typescript
test('admin can preview caster voice', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=Casters');
  await page.click('tbody tr:first-child button[aria-label="Edit"]');

  // Mock API response for voice preview
  await page.route('**/admin/casters/preview-voice', route => {
    route.fulfill({
      status: 200,
      body: Buffer.from('fake audio data'),
      headers: { 'Content-Type': 'audio/mpeg' },
    });
  });

  await page.click('button:has-text("Preview Voice")');
  await expect(page.locator('button:has-text("Playing...")')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Mocks audio API response
- [ ] Button state changes to "Playing..."
- [ ] No errors in console

---

#### 9.4 LLM Configs Tests (`tests/e2e/admin-llm-configs.spec.ts`)

**Test 1: Create LLM Config**
```typescript
test('admin can create LLM config', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=LLM Configurations');
  await page.click('a[href*="/create"]');
  await page.selectOption('select[name="provider"]', 'ollama');
  await page.fill('input[name="model_name"]', 'llama3.1');
  await page.selectOption('select[name="usage_context"]', 'topic_generation');
  await page.click('button[type="submit"]');
  await expect(page.locator('text=llama3.1')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Creates LLM config successfully
- [ ] Redirects to list

**Test 2: Test LLM Connection**
```typescript
test('admin can test LLM config', async ({ page }) => {
  await adminLogin(page);
  await page.click('text=LLM Configurations');
  await page.click('tbody tr:first-child button[aria-label="Edit"]');

  // Mock API response for LLM test
  await page.route('**/admin/llm-configs/test', route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        response: 'Test response from LLM',
      }),
    });
  });

  await page.click('button:has-text("Test LLM")');
  await expect(page.locator('text=LLM test successful')).toBeVisible();
});
```

**Checklist**:
- [ ] Test exists
- [ ] Test passes
- [ ] Mocks LLM test API response
- [ ] Shows success notification
- [ ] No errors in console

---

### 10. Error Handling Review

#### 10.1 Network Errors

**Test Steps**:
1. Disconnect network
2. Try to fetch list
3. Verify:
   - [ ] Error notification shown
   - [ ] User-friendly error message
   - [ ] No app crash
   - [ ] Can retry after reconnecting

---

#### 10.2 Validation Errors

**Test Steps**:
1. Try to create RSS source with invalid URL
2. Verify:
   - [ ] Validation error shown inline
   - [ ] Form not submitted
   - [ ] Error message descriptive

---

#### 10.3 Authorization Errors

**Test Steps**:
1. Token expires during session
2. Try to fetch list
3. Verify:
   - [ ] Redirected to login page
   - [ ] Error message shown
   - [ ] Can login again

---

### 11. Configuration Quality

#### 11.1 Environment Variables

**Checklist**:
- [ ] `.env.example` includes:
  - `NEXT_PUBLIC_API_URL`
- [ ] `.env.local` configured locally
- [ ] API URL not hardcoded in code
- [ ] Environment variables used via `process.env`

---

#### 11.2 TypeScript Configuration

**Checklist**:
- [ ] `tsconfig.json` includes admin directory
- [ ] No TypeScript errors in admin code
- [ ] Strict mode enabled
- [ ] React-Admin types imported correctly

---

### 12. Code Quality Review

#### 12.1 DRY Principle

**Checklist**:
- [ ] No duplicated form configurations
- [ ] Shared filters extracted
- [ ] Common components reused
- [ ] API client logic centralized

---

#### 12.2 Component Structure

**Checklist**:
- [ ] Each resource in separate directory
- [ ] List, Create, Edit, Show components separated
- [ ] Custom components in dedicated files
- [ ] No components >200 lines

---

#### 12.3 Naming Conventions

**Checklist**:
- [ ] Components use PascalCase
- [ ] Files use PascalCase
- [ ] Functions use camelCase
- [ ] Constants use UPPER_SNAKE_CASE

---

## Final Approval Checklist

### Critical Requirements (Must Pass)
- [ ] All 8 E2E tests passing
- [ ] TypeScript compilation: 0 errors
- [ ] ESLint: 0 errors
- [ ] All 6 resources configured correctly
- [ ] Auth provider enforces admin-only access
- [ ] Data provider maps to PodForger API correctly
- [ ] VoicePreviewField functional
- [ ] LLMTestButton functional
- [ ] No security vulnerabilities (XSS, CSRF, auth bypass)

### Important Requirements (Should Pass)
- [ ] Responsive design works (375px-1920px)
- [ ] Accessibility compliance (keyboard nav, ARIA labels)
- [ ] Error handling comprehensive
- [ ] Performance acceptable (<3s initial load)
- [ ] No console errors

### Nice-to-Have (Optional)
- [ ] Dark mode support
- [ ] Advanced bulk actions
- [ ] Export functionality
- [ ] Dashboard with analytics

---

## Approval Decision

- [ ] **APPROVED**: All critical requirements met
- [ ] **APPROVED WITH MINOR FIXES**: Critical requirements met, minor issues documented
- [ ] **REJECTED**: Critical issues found, must fix before approval

---

## Code Review Report Generation

**CRITICAL**: Generate comprehensive report in:

`docs/reports/DD-F006-CODE-REVIEW-REPORT.md`

### Report Structure

```markdown
# DD-F006 Code Review Report: Admin Interface Module

**Review Date**: [Date]
**Reviewer**: [Your Name/AI Agent]
**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

## Executive Summary

[Brief overview - 2-3 paragraphs]

- **Overall Assessment**: [PASS / CONDITIONAL PASS / FAIL]
- **Critical Issues**: [Count]
- **Important Issues**: [Count]
- **Minor Issues**: [Count]

---

## Automated Checks

### TypeScript Compilation
**Status**: ✅ PASS / ❌ FAIL
**Details**: [Results]

### ESLint
**Status**: ✅ PASS / ❌ FAIL
**Details**: [Results]

### E2E Tests
**Status**: ✅ 8/8 PASS / ❌ X/8 PASS
**Details**:
- Admin Auth Tests (2): [PASS/FAIL]
- RSS Sources Tests (2): [PASS/FAIL]
- Casters Tests (2): [PASS/FAIL]
- LLM Configs Tests (2): [PASS/FAIL]

---

## Infrastructure Review

### Dependencies
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Next.js Integration
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

---

## Core Configuration Review

### Auth Provider
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Data Provider
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Theme Configuration
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Main Admin App
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

---

## Resource Implementation Review

### RSS Sources
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Casters
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### VoicePreviewField
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### LLM Configurations
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### LLMTestButton
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Users
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Podcasts (Read-Only)
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

### Episodes (Read-Only)
**Status**: ✅ PASS / ⚠️ ISSUES / ❌ FAIL
**Issues Found**: [List or "None"]

---

## Quality Assessment

### Functional Requirements
- [ ] Admin login with role enforcement
- [ ] Data provider CRUD operations
- [ ] RSS sources full CRUD
- [ ] Casters full CRUD with voice preview
- [ ] LLM configs full CRUD with test button
- [ ] Users full CRUD
- [ ] Podcasts read-only view
- [ ] Episodes read-only view

**Status**: [X/8 requirements met]

### Non-Functional Requirements

#### Responsive Design
- [ ] Mobile (375px): Usable forms and lists
- [ ] Desktop (1024px+): Optimal layout
- [ ] Touch targets ≥44x44px

**Status**: [X/3 requirements met]

#### Accessibility
- [ ] Keyboard navigation
- [ ] ARIA labels
- [ ] Color contrast
- [ ] Focus indicators

**Status**: [X/4 requirements met]

#### Security
- [ ] Admin-only access enforced
- [ ] JWT token authentication
- [ ] No XSS vulnerabilities
- [ ] No CSRF vulnerabilities

**Status**: [X/4 requirements met]

#### Performance
- [ ] Initial load <3s
- [ ] Navigation instant
- [ ] No unnecessary API calls

**Status**: [X/3 requirements met]

#### Code Quality
- [ ] TypeScript types
- [ ] No duplication (DRY)
- [ ] Components follow SRP
- [ ] No console errors

**Status**: [X/4 requirements met]

---

## Issues Found

### Critical Issues
[List with location, description, fix]

### Important Issues
[List]

### Minor Issues
[List]

---

## Recommendations

### Immediate Actions Required
[Must-do items for APPROVED status]

### Suggested Improvements
[Nice-to-have improvements]

### Future Module Considerations
[Notes for Module 7+]

---

## Approval Decision

**Status**: [APPROVED / APPROVED WITH MINOR FIXES / REJECTED]

**Justification**: [Explain decision]

---

## Reviewer Signature

**Reviewed By**: [Your Name/AI Agent]
**Date**: [Date]

---

**END OF CODE REVIEW REPORT**
```

---

## Next Steps

1. **If APPROVED**: Proceed to Module 7 (Integration Testing)
2. **If APPROVED WITH MINOR FIXES**: Document fixes, address before Module 7
3. **If REJECTED**: Fix critical issues, request re-review

---

**IMPORTANT**: This review ensures Module 6 meets PodForger quality standards while acknowledging the configuration-based nature of React-Admin (minimal custom code, mostly testing integration points and custom components).
