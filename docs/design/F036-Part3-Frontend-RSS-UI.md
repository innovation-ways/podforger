# Design Document: F036-Part3 - Frontend RSS Feed Management UI

**Feature ID**: F036-Part3
**Feature Name**: RSS Feed Generation per Podcast - Part 3: Frontend RSS Feed Management UI
**Priority**: HIGH
**Effort Estimate**: Medium (2-3 days)
**Dependencies**: F036-Part2 (RSS Generation Service & API Endpoints)
**Phase**: 2 Completion
**Created**: 2025-11-09
**Status**: Planning

---

## 1. Overview

### 1.1 Purpose

Implement user-facing RSS feed configuration and discovery UI, enabling podcast creators to configure iTunes metadata, view their RSS feed URL, validate feeds, and provide subscription options for podcast listeners.

### 1.2 Problem Statement

**Current State** (after Part 2):
- RSS feed generation service works (backend)
- API endpoints serve RSS feeds and manage config
- No frontend UI for RSS configuration
- Users cannot discover their feed URL
- No QR code for mobile app scanning
- No "Add to Podcast App" buttons

**Consequences Without Frontend UI**:
1. **Configuration Barrier**: Users can't configure iTunes metadata without API calls
2. **Feed Discovery**: Users don't know their RSS feed URL
3. **No Mobile Scanning**: Can't scan QR code to add to mobile apps
4. **Poor UX**: No visual feed preview or validation feedback
5. **Low Adoption**: Users won't submit to Apple Podcasts without UI
6. **No Testing UI**: Can't validate feed before submission

### 1.3 Goals

**Primary Goals**:
- Create RSS Settings page for iTunes metadata configuration
- Display RSS feed URL with copy-to-clipboard functionality
- Generate QR code for mobile podcast app scanning
- Add "Add to Podcast App" buttons (Apple Podcasts, Pocket Casts, Overcast)
- Implement feed preview widget
- Implement feed validation UI with error/warning display
- Achieve 85%+ test coverage with Playwright E2E tests

**Secondary Goals**:
- Auto-save RSS config changes (debounced)
- Real-time feed validation
- Podcast directory submission guides
- Share feed URL via social media
- Feed analytics preview (future)

### 1.4 Non-Goals

- **Podcast directory submission automation** (manual process for now)
- **Feed analytics dashboard** (future feature)
- **Advanced iTunes settings** (seasons, episodes numbering - future)
- **Spotify-specific configuration** (future enhancement)
- **Google Podcasts metadata** (future enhancement)

### 1.5 Success Criteria

✅ RSS Settings page renders correctly
✅ iTunes metadata form saves to backend
✅ Feed URL displays with copy-to-clipboard
✅ QR code generates and displays correctly
✅ "Add to Podcast App" buttons work
✅ Feed validation shows errors/warnings
✅ Feed preview displays RSS XML
✅ 85%+ test coverage (Playwright E2E + Jest unit tests)
✅ All tests passing
✅ No accessibility errors (WCAG 2.1 AA)

---

## 2. Database Changes

### 2.1 New Tables

**No new tables required** for Part 3. Uses existing `podcast_rss_config` from Part 1.

---

### 2.2 Modified Tables

**No table modifications required** for Part 3.

---

### 2.3 Migration Details

**No migration required** for Part 3 (uses Part 1 schema).

---

## 3. API Changes

### API Changes Required
- [ ] **NO** - Part 3 uses existing API endpoints from Part 2

Part 3 is frontend-only. Uses these Part 2 endpoints:
- GET /api/v1/podcasts/{podcast_id}/rss-config
- PATCH /api/v1/podcasts/{podcast_id}/rss-config
- POST /api/v1/podcasts/{podcast_id}/rss-config/validate
- GET /api/v1/public/podcasts/{podcast_id}/feed

---

## 4. Seed Data Requirements

### Seed Data Required
- [ ] **NO** - No seed data required

RSS configuration is created per-podcast by users via UI.

---

## 5. Test Requirements

### 5.1 Test Coverage Target

**Target**: 85%+ test coverage for all new code.

---

### 5.2 Playwright E2E Tests

#### Test File: `frontend/tests/e2e/rss-settings.spec.ts`

**Test Cases** (15+ tests):

**1. Page Navigation**:
```typescript
test('RSS Settings page accessible from podcast dashboard', async ({ page }) => {
  await page.goto('/dashboard/podcasts');
  await page.click(`[data-testid="podcast-1-menu"]`);
  await page.click(`[data-testid="rss-settings-link"]`);

  await expect(page).toHaveURL('/dashboard/podcasts/1/rss-settings');
  await expect(page.locator('h1')).toContainText('RSS Feed Settings');
});

test('RSS Settings page requires authentication', async ({ page }) => {
  await page.goto('/dashboard/podcasts/1/rss-settings');

  // Should redirect to login
  await expect(page).toHaveURL(/.*\/login/);
});

test('RSS Settings page requires podcast ownership', async ({ page }) => {
  await loginAsUser(page, 'user2@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings'); // Owned by user1

  // Should show 403 error or redirect
  await expect(page.locator('[data-testid="error-message"]')).toContainText('Not authorized');
});
```

**2. iTunes Metadata Form**:
```typescript
test('iTunes metadata form displays current config', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const authorInput = page.locator('[data-testid="itunes-author-input"]');
  await expect(authorInput).toHaveValue('John Doe');

  const categorySelect = page.locator('[data-testid="itunes-category-select"]');
  await expect(categorySelect).toHaveValue('Technology');
});

test('iTunes metadata form saves changes', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  // Update author
  await page.fill('[data-testid="itunes-author-input"]', 'Jane Smith');

  // Update category
  await page.selectOption('[data-testid="itunes-category-select"]', 'News');

  // Save
  await page.click('[data-testid="save-button"]');

  // Wait for success message
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();
  await expect(page.locator('[data-testid="success-message"]')).toContainText('RSS configuration saved');

  // Reload page and verify changes persisted
  await page.reload();
  await expect(page.locator('[data-testid="itunes-author-input"]')).toHaveValue('Jane Smith');
  await expect(page.locator('[data-testid="itunes-category-select"]')).toHaveValue('News');
});

test('iTunes metadata form validates email format', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  // Enter invalid email
  await page.fill('[data-testid="owner-email-input"]', 'not-an-email');
  await page.click('[data-testid="save-button"]');

  // Should show validation error
  await expect(page.locator('[data-testid="email-error"]')).toBeVisible();
  await expect(page.locator('[data-testid="email-error"]')).toContainText('valid email');
});

test('iTunes explicit content toggle works', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const explicitToggle = page.locator('[data-testid="explicit-toggle"]');

  // Toggle explicit content
  await explicitToggle.click();

  // Save
  await page.click('[data-testid="save-button"]');
  await expect(page.locator('[data-testid="success-message"]')).toBeVisible();

  // Reload and verify
  await page.reload();
  await expect(explicitToggle).toBeChecked();
});
```

**3. Feed URL Display**:
```typescript
test('Feed URL displays correctly', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const feedUrlDisplay = page.locator('[data-testid="feed-url-display"]');
  await expect(feedUrlDisplay).toHaveText('https://podforger.com/api/v1/public/podcasts/1/feed');
});

test('Copy feed URL to clipboard works', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);

  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  // Click copy button
  await page.click('[data-testid="copy-feed-url-button"]');

  // Check clipboard
  const clipboardText = await page.evaluate(() => navigator.clipboard.readText());
  expect(clipboardText).toBe('https://podforger.com/api/v1/public/podcasts/1/feed');

  // Check success message
  await expect(page.locator('[data-testid="copy-success"]')).toBeVisible();
  await expect(page.locator('[data-testid="copy-success"]')).toContainText('Copied');
});
```

**4. QR Code**:
```typescript
test('QR code displays for feed URL', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const qrCode = page.locator('[data-testid="feed-qr-code"]');
  await expect(qrCode).toBeVisible();

  // Check QR code is an image
  const src = await qrCode.getAttribute('src');
  expect(src).toContain('data:image');
});

test('QR code can be downloaded', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.click('[data-testid="download-qr-button"]')
  ]);

  expect(download.suggestedFilename()).toContain('qr-code');
  expect(download.suggestedFilename()).toContain('.png');
});
```

**5. Add to Podcast App Buttons**:
```typescript
test('Add to Apple Podcasts button generates correct URL', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const applePodcastsButton = page.locator('[data-testid="add-to-apple-podcasts"]');
  const href = await applePodcastsButton.getAttribute('href');

  expect(href).toContain('podcasts.apple.com/podcast');
  expect(href).toContain(encodeURIComponent('https://podforger.com/api/v1/public/podcasts/1/feed'));
});

test('Add to Pocket Casts button generates correct URL', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const pocketCastsButton = page.locator('[data-testid="add-to-pocket-casts"]');
  const href = await pocketCastsButton.getAttribute('href');

  expect(href).toContain('pca.st/subscribe');
  expect(href).toContain(encodeURIComponent('https://podforger.com/api/v1/public/podcasts/1/feed'));
});

test('Add to Overcast button generates correct URL', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  const overcastButton = page.locator('[data-testid="add-to-overcast"]');
  const href = await overcastButton.getAttribute('href');

  expect(href).toContain('overcast.fm/itunes');
  expect(href).toContain(encodeURIComponent('https://podforger.com/api/v1/public/podcasts/1/feed'));
});
```

**6. Feed Validation**:
```typescript
test('Feed validation button triggers validation', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  await page.click('[data-testid="validate-feed-button"]');

  // Wait for validation results
  await expect(page.locator('[data-testid="validation-results"]')).toBeVisible();
});

test('Feed validation displays errors for incomplete config', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/2/rss-settings'); // Podcast with incomplete config

  await page.click('[data-testid="validate-feed-button"]');

  // Check for error messages
  await expect(page.locator('[data-testid="validation-errors"]')).toBeVisible();
  await expect(page.locator('[data-testid="validation-errors"]')).toContainText('itunes:author');
});

test('Feed validation displays warnings for recommended fields', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  await page.click('[data-testid="validate-feed-button"]');

  // Check for warning messages
  const warnings = page.locator('[data-testid="validation-warnings"]');
  if (await warnings.isVisible()) {
    await expect(warnings).toContainText('recommended');
  }
});
```

**7. Feed Preview**:
```typescript
test('Feed preview displays RSS XML', async ({ page }) => {
  await loginAsUser(page, 'user1@example.com');
  await page.goto('/dashboard/podcasts/1/rss-settings');

  await page.click('[data-testid="preview-feed-button"]');

  // Check XML preview
  const preview = page.locator('[data-testid="feed-preview"]');
  await expect(preview).toBeVisible();
  await expect(preview).toContainText('<?xml version="1.0"');
  await expect(preview).toContainText('<rss version="2.0"');
  await expect(preview).toContainText('xmlns:itunes');
});
```

---

### 5.3 Jest Component Tests

#### Test File: `frontend/tests/components/RSSSettings.test.tsx`

**Test Cases** (20+ tests):

**1. Component Rendering**:
```typescript
describe('RSSSettingsPage', () => {
  it('renders RSS settings form', () => {
    render(<RSSSettingsPage podcastId={1} />);

    expect(screen.getByText('RSS Feed Settings')).toBeInTheDocument();
    expect(screen.getByLabelText('iTunes Author')).toBeInTheDocument();
    expect(screen.getByLabelText('iTunes Category')).toBeInTheDocument();
  });

  it('loads current RSS config on mount', async () => {
    const mockConfig = {
      itunesAuthor: 'John Doe',
      itunesCategory: 'Technology'
    };

    mockApiGet('/api/v1/podcasts/1/rss-config', mockConfig);

    render(<RSSSettingsPage podcastId={1} />);

    await waitFor(() => {
      expect(screen.getByDisplayValue('John Doe')).toBeInTheDocument();
      expect(screen.getByDisplayValue('Technology')).toBeInTheDocument();
    });
  });

  it('shows loading state while fetching config', () => {
    mockApiGet('/api/v1/podcasts/1/rss-config', {}, { delay: 1000 });

    render(<RSSSettingsPage podcastId={1} />);

    expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
  });
});
```

**2. Form Interactions**:
```typescript
describe('iTunes Metadata Form', () => {
  it('updates author field on input', () => {
    render(<RSSSettingsForm />);

    const authorInput = screen.getByLabelText('iTunes Author');
    fireEvent.change(authorInput, { target: { value: 'Jane Smith' } });

    expect(authorInput).toHaveValue('Jane Smith');
  });

  it('calls PATCH API on save', async () => {
    const mockPatch = mockApiPatch('/api/v1/podcasts/1/rss-config');

    render(<RSSSettingsForm podcastId={1} />);

    fireEvent.change(screen.getByLabelText('iTunes Author'), { target: { value: 'New Author' } });
    fireEvent.click(screen.getByText('Save'));

    await waitFor(() => {
      expect(mockPatch).toHaveBeenCalledWith({
        itunesAuthor: 'New Author'
      });
    });
  });

  it('validates email format before save', async () => {
    render(<RSSSettingsForm />);

    fireEvent.change(screen.getByLabelText('Owner Email'), { target: { value: 'invalid-email' } });
    fireEvent.click(screen.getByText('Save'));

    await waitFor(() => {
      expect(screen.getByText(/valid email/i)).toBeInTheDocument();
    });
  });
});
```

**3. Feed URL Component**:
```typescript
describe('FeedURLDisplay', () => {
  it('displays feed URL', () => {
    render(<FeedURLDisplay podcastId={1} />);

    expect(screen.getByText('https://podforger.com/api/v1/public/podcasts/1/feed')).toBeInTheDocument();
  });

  it('copies feed URL to clipboard on button click', async () => {
    Object.assign(navigator, {
      clipboard: {
        writeText: jest.fn().mockResolvedValue(undefined)
      }
    });

    render(<FeedURLDisplay podcastId={1} />);

    fireEvent.click(screen.getByTestId('copy-button'));

    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
        'https://podforger.com/api/v1/public/podcasts/1/feed'
      );
    });
  });

  it('shows success message after copy', async () => {
    Object.assign(navigator, {
      clipboard: {
        writeText: jest.fn().mockResolvedValue(undefined)
      }
    });

    render(<FeedURLDisplay podcastId={1} />);

    fireEvent.click(screen.getByTestId('copy-button'));

    await waitFor(() => {
      expect(screen.getByText('Copied!')).toBeInTheDocument();
    });
  });
});
```

**4. QR Code Component**:
```typescript
describe('FeedQRCode', () => {
  it('generates QR code for feed URL', () => {
    render(<FeedQRCode podcastId={1} />);

    const qrCode = screen.getByTestId('qr-code-image');
    expect(qrCode).toHaveAttribute('src');
    expect(qrCode.getAttribute('src')).toContain('data:image');
  });

  it('downloads QR code on button click', () => {
    render(<FeedQRCode podcastId={1} />);

    fireEvent.click(screen.getByText('Download QR Code'));

    // Check download triggered
    // Implementation depends on download mechanism
  });
});
```

**5. Validation Component**:
```typescript
describe('FeedValidation', () => {
  it('calls validation API on button click', async () => {
    const mockPost = mockApiPost('/api/v1/podcasts/1/rss-config/validate', {
      valid: true,
      errors: [],
      warnings: []
    });

    render(<FeedValidation podcastId={1} />);

    fireEvent.click(screen.getByText('Validate Feed'));

    await waitFor(() => {
      expect(mockPost).toHaveBeenCalled();
    });
  });

  it('displays validation errors', async () => {
    mockApiPost('/api/v1/podcasts/1/rss-config/validate', {
      valid: false,
      errors: ['Required field missing: itunes:author'],
      warnings: []
    });

    render(<FeedValidation podcastId={1} />);

    fireEvent.click(screen.getByText('Validate Feed'));

    await waitFor(() => {
      expect(screen.getByText(/itunes:author/)).toBeInTheDocument();
    });
  });

  it('displays validation warnings', async () => {
    mockApiPost('/api/v1/podcasts/1/rss-config/validate', {
      valid: true,
      errors: [],
      warnings: ['itunes:subtitle is recommended']
    });

    render(<FeedValidation podcastId={1} />);

    fireEvent.click(screen.getByText('Validate Feed'));

    await waitFor(() => {
      expect(screen.getByText(/itunes:subtitle/)).toBeInTheDocument();
    });
  });
});
```

---

### 5.4 Accessibility Tests

**Test Cases** (10+ tests):

1. `test_keyboard_navigation_works_throughout_form`
2. `test_screen_reader_labels_present_on_all_inputs`
3. `test_error_messages_announced_to_screen_readers`
4. `test_focus_management_on_modal_open_close`
5. `test_color_contrast_meets_wcag_aa_standards`
6. `test_form_validation_errors_keyboard_accessible`
7. `test_buttons_have_descriptive_aria_labels`
8. `test_form_fields_have_associated_labels`
9. `test_success_messages_announced_to_screen_readers`
10. `test_tab_order_logical_throughout_page`

---

## 6. Security Considerations

### 6.1 Input Validation

**Frontend Validation**:
- Email format validation (RFC 5322 compliant)
- URL validation (feed URL, website URL)
- String length limits (match backend constraints)
- Special character filtering (prevent XSS)

**Implementation**:
```typescript
const itunesMetadataSchema = z.object({
  itunesAuthor: z.string().max(255).optional(),
  itunesOwnerEmail: z.string().email().max(255).optional(),
  itunesCategory: z.string().max(100).optional(),
  itunesExplicit: z.enum(['yes', 'no', 'clean']),
  itunesKeywords: z.string().max(255).refine(
    (val) => !val || !/[<>"']/.test(val),
    { message: 'Keywords cannot contain special characters' }
  ).optional()
});
```

---

### 6.2 Authorization

**Frontend Authorization Checks**:
- Verify user owns podcast before displaying settings
- Redirect to 403 page if unauthorized
- Hide "RSS Settings" link for podcasts user doesn't own

**Implementation**:
```typescript
async function RSSSettingsPage({ params }: { params: { id: string } }) {
  const session = await getServerSession();
  const podcast = await getPodcast(params.id);

  if (podcast.userId !== session.user.id) {
    redirect('/403');
  }

  return <RSSSettingsContent podcast={podcast} />;
}
```

---

### 6.3 Security Checklist

- [ ] **XSS Prevention**: All user input sanitized before display
- [ ] **CSRF Protection**: API calls include CSRF token
- [ ] **Authorization**: Podcast ownership verified server-side
- [ ] **Rate Limiting**: Feed validation rate-limited (frontend debouncing)
- [ ] **Clipboard Access**: User consent for clipboard operations
- [ ] **URL Validation**: Feed URL validated before QR code generation
- [ ] **No Secret Leakage**: No API keys or tokens exposed in frontend

---

## 7. Performance Considerations

### 7.1 Performance Requirements

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Page Load Time | < 2s | Lighthouse |
| Form Save Time | < 500ms | Network tab |
| Feed Validation Time | < 3s | API response time |
| QR Code Generation | < 200ms | Component render time |

---

### 7.2 Optimization Strategies

**Code Splitting**:
```typescript
// Lazy load QR code library
const QRCode = dynamic(() => import('qrcode.react'), {
  loading: () => <Skeleton className="w-48 h-48" />
});
```

**Debouncing**:
```typescript
// Debounce form save
const debouncedSave = useDebouncedCallback(
  async (values) => {
    await saveRSSConfig(podcastId, values);
  },
  1000
);
```

**Memoization**:
```typescript
// Memoize feed URL computation
const feedUrl = useMemo(
  () => `${process.env.NEXT_PUBLIC_BASE_URL}/api/v1/public/podcasts/${podcastId}/feed`,
  [podcastId]
);
```

---

## 8. Implementation Details

### 8.1 Frontend Implementation

**Files to Create**:
- `frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx` - Main page
- `frontend/components/rss/RSSSettingsForm.tsx` - iTunes metadata form
- `frontend/components/rss/FeedURLDisplay.tsx` - Feed URL display + copy
- `frontend/components/rss/FeedQRCode.tsx` - QR code component
- `frontend/components/rss/AddToPodcastAppButtons.tsx` - Subscription buttons
- `frontend/components/rss/FeedValidation.tsx` - Validation UI
- `frontend/components/rss/FeedPreview.tsx` - XML preview
- `frontend/lib/api/rss.ts` - API client functions

---

#### Page: RSS Settings

**File**: `frontend/app/dashboard/podcasts/[id]/rss-settings/page.tsx`

```typescript
import { notFound, redirect } from 'next/navigation';
import { getServerSession } from 'next-auth';
import { getPodcast } from '@/lib/api/podcasts';
import { RSSSettingsContent } from '@/components/rss/RSSSettingsContent';

export default async function RSSSettingsPage({
  params
}: {
  params: { id: string }
}) {
  const session = await getServerSession();
  if (!session) {
    redirect('/login');
  }

  const podcast = await getPodcast(params.id);
  if (!podcast) {
    notFound();
  }

  // Check ownership
  if (podcast.userId !== session.user.id && !session.user.isAdmin) {
    redirect('/403');
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">RSS Feed Settings</h1>
      <RSSSettingsContent podcast={podcast} />
    </div>
  );
}
```

---

#### Component: iTunes Metadata Form

**File**: `frontend/components/rss/RSSSettingsForm.tsx`

```typescript
'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { useToast } from '@/hooks/use-toast';
import { updateRSSConfig } from '@/lib/api/rss';

const itunesCategories = [
  'Arts',
  'Business',
  'Comedy',
  'Education',
  'Fiction',
  'Government',
  'History',
  'Health & Fitness',
  'Kids & Family',
  'Leisure',
  'Music',
  'News',
  'Religion & Spirituality',
  'Science',
  'Society & Culture',
  'Sports',
  'Technology',
  'True Crime',
  'TV & Film'
];

const rssConfigSchema = z.object({
  itunesAuthor: z.string().max(255).optional(),
  itunesOwnerName: z.string().max(255).optional(),
  itunesOwnerEmail: z.string().email().max(255).optional(),
  itunesCategory: z.string().max(100).optional(),
  itunesSubcategory: z.string().max(100).optional(),
  itunesExplicit: z.enum(['yes', 'no', 'clean']),
  itunesType: z.enum(['episodic', 'serial']),
  itunesCopyright: z.string().max(255).optional(),
  itunesSubtitle: z.string().max(255).optional(),
  itunesSummary: z.string().optional(),
  itunesKeywords: z.string().max(255).optional(),
  languageCode: z.string().length(2).default('en')
});

type RSSConfigFormData = z.infer<typeof rssConfigSchema>;

export function RSSSettingsForm({
  podcastId,
  initialConfig
}: {
  podcastId: number;
  initialConfig?: Partial<RSSConfigFormData>;
}) {
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<RSSConfigFormData>({
    resolver: zodResolver(rssConfigSchema),
    defaultValues: initialConfig
  });

  const onSubmit = async (data: RSSConfigFormData) => {
    setLoading(true);
    try {
      await updateRSSConfig(podcastId, data);
      toast({
        title: 'Success',
        description: 'RSS configuration saved successfully',
        variant: 'default'
      });
    } catch (error) {
      toast({
        title: 'Error',
        description: 'Failed to save RSS configuration',
        variant: 'destructive'
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Author */}
        <div>
          <label htmlFor="itunesAuthor" className="block text-sm font-medium">
            iTunes Author <span className="text-red-500">*</span>
          </label>
          <Input
            id="itunesAuthor"
            data-testid="itunes-author-input"
            {...register('itunesAuthor')}
            placeholder="Your name or company"
          />
          {errors.itunesAuthor && (
            <p className="text-red-500 text-sm mt-1">{errors.itunesAuthor.message}</p>
          )}
        </div>

        {/* Category */}
        <div>
          <label htmlFor="itunesCategory" className="block text-sm font-medium">
            iTunes Category <span className="text-red-500">*</span>
          </label>
          <Select
            id="itunesCategory"
            data-testid="itunes-category-select"
            {...register('itunesCategory')}
          >
            <option value="">Select a category</option>
            {itunesCategories.map((cat) => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </Select>
        </div>

        {/* Owner Name */}
        <div>
          <label htmlFor="itunesOwnerName" className="block text-sm font-medium">
            Owner Name
          </label>
          <Input
            id="itunesOwnerName"
            {...register('itunesOwnerName')}
            placeholder="Contact name"
          />
        </div>

        {/* Owner Email */}
        <div>
          <label htmlFor="itunesOwnerEmail" className="block text-sm font-medium">
            Owner Email <span className="text-red-500">*</span>
          </label>
          <Input
            id="itunesOwnerEmail"
            data-testid="owner-email-input"
            type="email"
            {...register('itunesOwnerEmail')}
            placeholder="contact@example.com"
          />
          {errors.itunesOwnerEmail && (
            <p className="text-red-500 text-sm mt-1" data-testid="email-error">
              {errors.itunesOwnerEmail.message}
            </p>
          )}
        </div>

        {/* Explicit Content */}
        <div>
          <label htmlFor="itunesExplicit" className="block text-sm font-medium mb-2">
            Explicit Content
          </label>
          <Switch
            id="itunesExplicit"
            data-testid="explicit-toggle"
            {...register('itunesExplicit')}
          />
        </div>

        {/* Podcast Type */}
        <div>
          <label htmlFor="itunesType" className="block text-sm font-medium">
            Podcast Type
          </label>
          <Select id="itunesType" {...register('itunesType')}>
            <option value="episodic">Episodic</option>
            <option value="serial">Serial</option>
          </Select>
        </div>

        {/* Copyright */}
        <div className="md:col-span-2">
          <label htmlFor="itunesCopyright" className="block text-sm font-medium">
            Copyright
          </label>
          <Input
            id="itunesCopyright"
            {...register('itunesCopyright')}
            placeholder="© 2025 Your Name"
          />
        </div>

        {/* Subtitle */}
        <div className="md:col-span-2">
          <label htmlFor="itunesSubtitle" className="block text-sm font-medium">
            Subtitle
          </label>
          <Input
            id="itunesSubtitle"
            {...register('itunesSubtitle')}
            placeholder="Short description (max 255 characters)"
            maxLength={255}
          />
        </div>

        {/* Summary */}
        <div className="md:col-span-2">
          <label htmlFor="itunesSummary" className="block text-sm font-medium">
            Summary
          </label>
          <textarea
            id="itunesSummary"
            {...register('itunesSummary')}
            className="w-full border rounded-md p-2"
            rows={4}
            placeholder="Full podcast description"
          />
        </div>

        {/* Keywords */}
        <div className="md:col-span-2">
          <label htmlFor="itunesKeywords" className="block text-sm font-medium">
            Keywords
          </label>
          <Input
            id="itunesKeywords"
            {...register('itunesKeywords')}
            placeholder="Comma-separated keywords"
            maxLength={255}
          />
        </div>
      </div>

      <Button
        type="submit"
        data-testid="save-button"
        disabled={loading}
      >
        {loading ? 'Saving...' : 'Save RSS Configuration'}
      </Button>
    </form>
  );
}
```

---

#### Component: Feed URL Display

**File**: `frontend/components/rss/FeedURLDisplay.tsx`

```typescript
'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Check, Copy } from 'lucide-react';

export function FeedURLDisplay({ podcastId }: { podcastId: number }) {
  const [copied, setCopied] = useState(false);

  const feedUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/api/v1/public/podcasts/${podcastId}/feed`;

  const copyToClipboard = async () => {
    try {
      await navigator.clipboard.writeText(feedUrl);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Failed to copy:', error);
    }
  };

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold">RSS Feed URL</h2>
      <div className="flex items-center gap-2">
        <code
          data-testid="feed-url-display"
          className="flex-1 bg-gray-100 dark:bg-gray-800 px-4 py-2 rounded-md text-sm font-mono"
        >
          {feedUrl}
        </code>
        <Button
          onClick={copyToClipboard}
          data-testid="copy-feed-url-button"
          variant="outline"
          size="icon"
        >
          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
        </Button>
      </div>
      {copied && (
        <p className="text-sm text-green-600" data-testid="copy-success">
          Copied to clipboard!
        </p>
      )}
    </div>
  );
}
```

---

#### Component: QR Code

**File**: `frontend/components/rss/FeedQRCode.tsx`

```typescript
'use client';

import dynamic from 'next/dynamic';
import { Button } from '@/components/ui/button';
import { Download } from 'lucide-react';

const QRCode = dynamic(() => import('qrcode.react'), { ssr: false });

export function FeedQRCode({ podcastId }: { podcastId: number }) {
  const feedUrl = `${process.env.NEXT_PUBLIC_BASE_URL}/api/v1/public/podcasts/${podcastId}/feed`;

  const downloadQRCode = () => {
    const canvas = document.querySelector('[data-testid="qr-code-canvas"]') as HTMLCanvasElement;
    if (canvas) {
      const url = canvas.toDataURL('image/png');
      const link = document.createElement('a');
      link.href = url;
      link.download = `podcast-${podcastId}-qr-code.png`;
      link.click();
    }
  };

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold">QR Code</h2>
      <p className="text-sm text-gray-600 dark:text-gray-400">
        Scan this QR code with a mobile device to subscribe in a podcast app
      </p>
      <div className="flex flex-col items-center gap-4">
        <QRCode
          value={feedUrl}
          size={192}
          level="H"
          data-testid="feed-qr-code"
          data-testid-canvas="qr-code-canvas"
        />
        <Button
          onClick={downloadQRCode}
          data-testid="download-qr-button"
          variant="outline"
        >
          <Download className="h-4 w-4 mr-2" />
          Download QR Code
        </Button>
      </div>
    </div>
  );
}
```

---

### 8.2 TDD Implementation Workflow

Follow strict **RED-GREEN-REFACTOR** cycle (see Part 1 implementation prompt for details).

---

## 9. Rollback Plan

### 9.1 Rollback Steps

**Step 1: Revert Code**
```bash
git revert <commit-sha>
git push origin main
```

**Step 2: Verify Application**
```bash
# Check application health
curl http://localhost:3000/health

# Run smoke tests
npm run test:e2e
```

**Note**: No database changes to rollback (Part 3 uses Part 1-2 schema).

---

### 9.2 Rollback Testing

- [ ] Rollback procedure documented above
- [ ] Rollback tested in staging environment
- [ ] No database changes to revert
- [ ] Frontend pages removed cleanly

---

## 10. Acceptance Criteria

All criteria must be met for Part 3 to be considered complete:

### Functional Criteria
- [ ] RSS Settings page renders correctly
- [ ] iTunes metadata form loads current config
- [ ] Form saves changes to backend
- [ ] Feed URL displays and copies to clipboard
- [ ] QR code generates correctly
- [ ] "Add to Podcast App" buttons have correct URLs
- [ ] Feed validation shows errors/warnings
- [ ] Feed preview displays RSS XML

### Technical Criteria
- [ ] Authorization checks prevent unauthorized access
- [ ] Form validation prevents invalid data
- [ ] Clipboard API works correctly
- [ ] Page load time < 2s

### Testing Criteria
- [ ] All E2E tests pass (15+ Playwright tests)
- [ ] All component tests pass (20+ Jest tests)
- [ ] All accessibility tests pass (10+ tests)
- [ ] Test coverage ≥ 85%
- [ ] Manual testing completed

---

## 11. Definition of Done

All items must be checked before Part 3 is considered DONE:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85% (verified with coverage report)
- [ ] No linting errors (`npm run lint` passes)
- [ ] No type errors (`npm run type-check` passes)
- [ ] No accessibility errors (axe scan clean)

### Documentation ✅
- [ ] This design document complete
- [ ] Component documentation added
- [ ] Code comments added for complex logic
- [ ] Storybook stories added for components

### UI/UX ✅
- [ ] RSS Settings page implemented
- [ ] All components styled correctly
- [ ] Responsive design works on mobile/tablet/desktop
- [ ] Dark mode supported
- [ ] Loading states implemented
- [ ] Error states implemented

### Code Review ✅
- [ ] Implementation report generated
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH issues)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met
- [ ] Accessibility requirements met

---

## Cross-References

### Related Documents
- **Implementation Prompt**: `docs/prompts/F036-Part3-implementation-prompt.md`
- **Review Prompt**: `docs/prompts/F036-Part3-review-prompt.md`
- **Agent Launch**: `docs/prompts/F036-Part3-agent-launch.md`
- **Implementation Report**: `docs/reports/F036-Part3-implementation-report.md` (created after implementation)
- **Code Review Report**: `docs/reports/F036-Part3-code-review-report.md` (created after review)

### Related Features
- **Depends On**: F036-Part2 (RSS Generation Service & API Endpoints)
- **Completes**: F036 (RSS Feed Generation per Podcast)
- **Related**: F004 (Podcast Creation Wizard)

### Pull Request
- **PR Number**: TBD
- **Git Branch**: `feature/F036-part3-frontend-rss-ui`
- **Git Commits**: TBD

---

**Document End**
