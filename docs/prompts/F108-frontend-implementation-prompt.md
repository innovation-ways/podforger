# F108 Frontend Implementation Prompt

**Feature**: Podcast Creation Wizard Redesign
**Design Document**: `docs/design/DD-F108-Podcast-Wizard-Redesign.md`
**Type**: Frontend Implementation

---

## Instructions for AI Developer Agent

You are implementing F108: Podcast Creation Wizard Redesign. This is a **frontend-only** feature with minimal backend changes.

### CRITICAL REQUIREMENTS

1. **Follow TDD (RED-GREEN-REFACTOR)**:
   - Write/update tests FIRST
   - Run tests to see them FAIL (RED)
   - Implement code to make tests PASS (GREEN)
   - Refactor while keeping tests green

2. **Read the Design Document COMPLETELY** before starting:
   - `docs/design/DD-F108-Podcast-Wizard-Redesign.md`

3. **Follow PodForger Coding Standards**:
   - Read `frontend/CLAUDE.md` for conventions
   - Use TypeScript strictly
   - Use existing UI components from `components/ui/`

4. **NO partial implementations** - Complete all acceptance criteria

---

## Implementation Tasks

### Task 1: Update Wizard Step Order

**File**: `frontend/app/(dashboard)/podcasts/new/page.tsx`

**Changes**:

1. Update `STEP_TITLES` constant (around line 28-32):
```typescript
// BEFORE
const STEP_TITLES = ['Basic Info', 'Episode Config', 'Casters', 'Content Areas', 'Review'];

// AFTER
const STEP_TITLES = ['Content Area', 'Basic Info', 'Episode Config', 'Casters', 'Review'];
```

2. Update the step rendering switch statement (around line 166-174):
```typescript
// Reorder the switch cases to match new step order
switch (currentStep) {
  case 0:
    return <ContentAreasStep data={formData} updateData={updateData} />;
  case 1:
    return <BasicInfoStep data={formData} updateData={updateData} />;
  case 2:
    return <EpisodeConfigStep data={formData} updateData={updateData} />;
  case 3:
    return <CastersStep data={formData} updateData={updateData} />;
  case 4:
    return <ReviewStep data={formData} updateData={updateData} onSubmit={handleSubmit} />;
  default:
    return null;
}
```

3. Update step validation logic to match new order:
```typescript
const canProceed = () => {
  switch (currentStep) {
    case 0: // Content Areas (now first)
      return formData.contentAreaIds.length >= 1 && formData.contentAreaIds.length <= 3;
    case 1: // Basic Info
      return formData.title.trim().length > 0 && formData.description.trim().length > 0;
    case 2: // Episode Config
      return formData.segments.length > 0;
    case 3: // Casters
      return formData.hostCasterId > 0;
    case 4: // Review
      return true;
    default:
      return false;
  }
};
```

---

### Task 2: Enhance Content Areas Step

**File**: `frontend/components/podcasts/wizard/ContentAreasStep.tsx`

**Changes**:

1. Update the card rendering to show descriptions:

```typescript
{contentAreas.map((area) => {
  const isSelected = data.contentAreaIds.includes(area.contentAreaId);
  const isDisabled = !isSelected && data.contentAreaIds.length >= 3;
  const IconComponent = getIconComponent(area.iconName);

  return (
    <motion.div
      key={area.contentAreaId}
      whileHover={{ scale: isDisabled ? 1 : 1.02 }}
      whileTap={{ scale: isDisabled ? 1 : 0.98 }}
      className={cn(
        'relative p-5 rounded-xl border-2 cursor-pointer transition-all duration-200',
        'bg-gradient-to-br from-secondary/40 to-secondary/20',
        isSelected && 'border-primary ring-2 ring-primary/30 bg-primary/5',
        !isSelected && !isDisabled && 'border-border/50 hover:border-primary/30 hover:shadow-lg',
        isDisabled && 'opacity-40 cursor-not-allowed border-border/30'
      )}
      onClick={() => !isDisabled && handleToggle(area.contentAreaId)}
      data-testid={`content-area-${area.slug}`}
    >
      {/* Selection checkbox */}
      <div className="absolute top-3 right-3">
        <div className={cn(
          'w-6 h-6 rounded-md border-2 flex items-center justify-center transition-colors',
          isSelected ? 'bg-primary border-primary' : 'border-muted-foreground/30'
        )}>
          {isSelected && <Check className="w-4 h-4 text-primary-foreground" />}
        </div>
      </div>

      {/* Icon and Name */}
      <div className="flex items-start gap-4 pr-8">
        <div className={cn(
          'flex-shrink-0 w-12 h-12 rounded-lg flex items-center justify-center',
          isSelected ? 'bg-primary/20 text-primary' : 'bg-secondary text-muted-foreground'
        )}>
          {IconComponent && <IconComponent className="w-6 h-6" />}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className={cn(
            'font-semibold text-lg',
            isSelected ? 'text-primary' : 'text-foreground'
          )}>
            {area.name}
          </h3>
          {/* F108: Show description */}
          {area.description && (
            <p className="mt-1 text-sm text-muted-foreground line-clamp-2">
              {area.description}
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
})}
```

2. Add selection counter:
```typescript
{/* Selection counter */}
<div className="flex items-center justify-between mb-4">
  <p className="text-sm text-muted-foreground">
    Select 1-3 content areas for your podcast
  </p>
  <Badge variant={data.contentAreaIds.length >= 3 ? 'default' : 'secondary'}>
    {data.contentAreaIds.length} of 3 selected
  </Badge>
</div>
```

3. Update imports if needed:
```typescript
import { Badge } from '@/components/ui/badge';
import { Check } from 'lucide-react';
```

---

### Task 3: Fix Caster Photo URL

**File**: `frontend/components/podcasts/wizard/CasterCard.tsx`

**Find and replace** the avatar URL logic (around line 66-69):

```typescript
// BEFORE (current buggy code)
const avatarUrl = imageError
  ? DEFAULT_CASTER_AVATAR
  : (caster.avatarUrl || castersApi.getAvatarUrl(casterId) || DEFAULT_CASTER_AVATAR);

// AFTER (F108 fix)
const getAvatarUrl = (): string => {
  if (imageError) {
    return DEFAULT_CASTER_AVATAR;
  }

  // F108: Use profilePic for direct static file access
  // This avoids backend redirect issues
  if ('profilePic' in caster && caster.profilePic) {
    return `/assets/caster_pics/${caster.profilePic}`;
  }

  // Fallback: try avatarUrl from API response
  if (caster.avatarUrl) {
    return caster.avatarUrl;
  }

  // Final fallback: default avatar
  return DEFAULT_CASTER_AVATAR;
};

const avatarUrl = getAvatarUrl();
```

**Also update the interface** to ensure `profilePic` is typed:

```typescript
interface CasterCardProps {
  caster: {
    casterId?: number;
    casterRefId?: number;
    casterName?: string;
    name?: string;
    casterBio?: string;
    personalityTraits?: string;
    expertiseAreas?: string[];
    voiceFilename?: string;
    voiceProvider?: string;
    languageCode?: string;
    avatarUrl?: string;
    voiceSampleUrl?: string;
    hasVoiceSample?: boolean;
    profilePic?: string | null;  // F108: Add this
  };
  mode: 'host' | 'guest';
  selected: boolean;
  disabled?: boolean;
  onSelect: () => void;
}
```

---

### Task 4: Verify Type Definitions

**File**: `frontend/lib/types/wizard.ts`

Verify `CasterReference` interface includes `profilePic`:

```typescript
export interface CasterReference {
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
  profilePic?: string | null;  // F108: Ensure this exists
}
```

---

### Task 5: Update Backend Environment Configuration

**File**: `backend/.env.example`

Add after the `UPLOAD_DIR` line (around line 94):

```env
# Voice Samples Directory
# Path to directory containing voice sample WAV files
# Docker: /voices (default, mounted volume)
# Local development: ./voices (relative to backend directory)
VOICES_DIR=./voices
```

---

### Task 6: Write Unit Tests

**File**: `frontend/tests/unit/components/wizard/ContentAreasStep.test.tsx`

Add or update tests:

```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { ContentAreasStep } from '@/components/podcasts/wizard/ContentAreasStep';
import { QueryClientProvider, QueryClient } from '@tanstack/react-query';

const mockContentAreas = [
  {
    contentAreaId: 1,
    name: 'Technology & AI',
    slug: 'technology-ai',
    description: 'Tech trends, artificial intelligence, software, gadgets',
    iconName: 'cpu',
    isActive: true,
  },
  {
    contentAreaId: 2,
    name: 'Science & Discovery',
    slug: 'science-discovery',
    description: 'Scientific breakthroughs, nature, space exploration',
    iconName: 'flask',
    isActive: true,
  },
];

// Mock the API
jest.mock('@/lib/api/wizard-api', () => ({
  contentAreasApi: {
    list: jest.fn().mockResolvedValue({ contentAreas: mockContentAreas, total: 2 }),
  },
}));

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
);

describe('ContentAreasStep - F108 Enhancements', () => {
  const mockData = { contentAreaIds: [] };
  const mockUpdateData = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders content area descriptions', async () => {
    render(
      <ContentAreasStep data={mockData} updateData={mockUpdateData} />,
      { wrapper }
    );

    // Wait for content areas to load
    expect(await screen.findByText('Technology & AI')).toBeInTheDocument();

    // F108: Verify description is displayed
    expect(screen.getByText(/Tech trends, artificial intelligence/)).toBeInTheDocument();
    expect(screen.getByText(/Scientific breakthroughs/)).toBeInTheDocument();
  });

  it('shows selection counter', async () => {
    render(
      <ContentAreasStep data={{ contentAreaIds: [1] }} updateData={mockUpdateData} />,
      { wrapper }
    );

    expect(await screen.findByText('1 of 3 selected')).toBeInTheDocument();
  });

  it('limits selection to 3 areas', async () => {
    const dataWith3 = { contentAreaIds: [1, 2, 3] };
    render(
      <ContentAreasStep data={dataWith3} updateData={mockUpdateData} />,
      { wrapper }
    );

    expect(await screen.findByText('3 of 3 selected')).toBeInTheDocument();
    // Additional areas should be disabled (opacity-40)
  });
});
```

**File**: `frontend/tests/unit/components/wizard/CasterCard.test.tsx`

Add tests for photo fix:

```typescript
describe('CasterCard - F108 Photo Fix', () => {
  it('uses profilePic for avatar URL when available', () => {
    const casterWithProfilePic = {
      casterRefId: 1,
      casterName: 'Test Caster',
      profilePic: 'technology-ai_test_caster.jpeg',
      hasVoiceSample: false,
    };

    render(
      <CasterCard
        caster={casterWithProfilePic}
        mode="host"
        selected={false}
        onSelect={jest.fn()}
      />
    );

    const avatar = screen.getByRole('img', { name: /Test Caster/i });
    expect(avatar).toHaveAttribute('src', expect.stringContaining('/assets/caster_pics/technology-ai_test_caster.jpeg'));
  });

  it('falls back to default avatar when profilePic is null', () => {
    const casterWithoutPic = {
      casterRefId: 2,
      casterName: 'No Pic Caster',
      profilePic: null,
      hasVoiceSample: false,
    };

    render(
      <CasterCard
        caster={casterWithoutPic}
        mode="host"
        selected={false}
        onSelect={jest.fn()}
      />
    );

    const avatar = screen.getByRole('img', { name: /No Pic Caster/i });
    expect(avatar).toHaveAttribute('src', expect.stringContaining('default_caster_logo'));
  });
});
```

---

### Task 7: Write E2E Test

**File**: `frontend/tests/e2e/specs/podcast-wizard-redesign.spec.ts`

```typescript
import { test, expect } from '@playwright/test';
import { devLogin } from '../helpers/dev-login';

test.describe('F108: Podcast Wizard Redesign', () => {
  test.beforeEach(async ({ page }) => {
    await devLogin(page);
  });

  test('wizard starts with Content Area step', async ({ page }) => {
    await page.goto('/dashboard/podcasts/new');

    // Step 1 should be Content Area
    await expect(page.getByText('Content Area')).toBeVisible();
    await expect(page.getByText('Select 1-3 content areas')).toBeVisible();

    // Content areas should show descriptions
    await expect(page.getByText(/Tech trends, artificial intelligence/i)).toBeVisible();
  });

  test('can select content area and proceed to Basic Info', async ({ page }) => {
    await page.goto('/dashboard/podcasts/new');

    // Select a content area
    await page.getByTestId('content-area-technology-ai').click();

    // Selection counter should update
    await expect(page.getByText('1 of 3 selected')).toBeVisible();

    // Click Next
    await page.getByRole('button', { name: /next/i }).click();

    // Should be on Basic Info step
    await expect(page.getByText('Basic Info')).toBeVisible();
    await expect(page.getByLabel(/title/i)).toBeVisible();
  });

  test('casters are filtered by selected content area', async ({ page }) => {
    await page.goto('/dashboard/podcasts/new');

    // Step 1: Select Technology & AI
    await page.getByTestId('content-area-technology-ai').click();
    await page.getByRole('button', { name: /next/i }).click();

    // Step 2: Basic Info
    await page.getByLabel(/title/i).fill('Tech Podcast');
    await page.getByLabel(/description/i).fill('A podcast about technology');
    await page.getByRole('button', { name: /next/i }).click();

    // Step 3: Episode Config - skip with defaults
    await page.getByRole('button', { name: /next/i }).click();

    // Step 4: Casters - should only show tech casters
    await expect(page.getByText(/select.*host/i)).toBeVisible();

    // Should see tech casters (e.g., Dr. Sophia Lindqvist)
    await expect(page.getByText('Dr. Sophia Lindqvist')).toBeVisible();

    // Should NOT see non-tech casters (e.g., Dr. Nadia Hollister from Society)
    await expect(page.getByText('Dr. Nadia Hollister')).not.toBeVisible();
  });

  test('caster photos load correctly', async ({ page }) => {
    await page.goto('/dashboard/podcasts/new');

    // Navigate to Casters step
    await page.getByTestId('content-area-technology-ai').click();
    await page.getByRole('button', { name: /next/i }).click();
    await page.getByLabel(/title/i).fill('Test');
    await page.getByLabel(/description/i).fill('Test description');
    await page.getByRole('button', { name: /next/i }).click();
    await page.getByRole('button', { name: /next/i }).click();

    // Wait for casters to load
    await page.waitForSelector('[data-testid^="caster-card-"]');

    // Check that images are loaded (not showing error state)
    const casterCards = page.locator('[data-testid^="caster-card-"]');
    const firstCard = casterCards.first();

    // Avatar image should be present
    const avatar = firstCard.locator('img').first();
    await expect(avatar).toBeVisible();

    // Should not be the error fallback (no VolumeX icon visible by default)
    await expect(firstCard.locator('[data-testid="avatar-error"]')).not.toBeVisible();
  });

  test('complete wizard flow with new step order', async ({ page }) => {
    await page.goto('/dashboard/podcasts/new');

    // Step 1: Content Area
    await page.getByTestId('content-area-technology-ai').click();
    await page.getByRole('button', { name: /next/i }).click();

    // Step 2: Basic Info
    await page.getByLabel(/title/i).fill('F108 Test Podcast');
    await page.getByLabel(/description/i).fill('Testing the new wizard flow');
    await page.getByRole('button', { name: /next/i }).click();

    // Step 3: Episode Config
    await page.getByRole('button', { name: /next/i }).click();

    // Step 4: Casters
    await page.waitForSelector('[data-testid^="caster-card-"]');
    await page.locator('[data-testid^="caster-card-"]').first().click();
    await page.getByRole('button', { name: /next/i }).click();

    // Step 5: Review
    await expect(page.getByText(/review/i)).toBeVisible();
    await expect(page.getByText('F108 Test Podcast')).toBeVisible();
    await expect(page.getByText('Technology & AI')).toBeVisible();
  });
});
```

---

## Validation Checklist

Before marking implementation complete, verify:

- [ ] `npm run type-check` passes (no TypeScript errors)
- [ ] `npm run lint` passes (no ESLint errors)
- [ ] `npm run test` passes (all unit tests)
- [ ] Wizard opens with Content Area as Step 1
- [ ] Content area descriptions are visible
- [ ] Selection counter shows "X of 3 selected"
- [ ] Can select 1-3 content areas (not more)
- [ ] Basic Info is Step 2
- [ ] Episode Config is Step 3
- [ ] Casters Step shows only casters matching selected content areas
- [ ] Caster photos load from `/assets/caster_pics/` path
- [ ] Voice samples play when clicking caster avatar
- [ ] Review Step shows all selections correctly

---

## Output Requirements

After implementation, create:
- `docs/reports/F108-frontend-implementation-report.md`

Include:
1. Summary of changes made
2. Files modified (with line counts)
3. Test results (coverage numbers)
4. Any deviations from design document
5. Known issues or follow-up items

---

**End of Implementation Prompt**
