# F095 Frontend Implementation Prompt

**Feature**: F095 - Podcast Generation Instructions (LLM Description)
**Component**: Frontend (Next.js/React/TypeScript)
**Design Document**: `docs/design/DD-F095-LLM-Description.md`

---

## Context

You are implementing the frontend portion of F095, which adds a new `descriptionLlm` field to podcasts. This field allows users to provide detailed, private instructions for the AI about how their podcast content should be generated.

**Key UI Requirements**:
- Collapsible section in wizard (Step 1) and edit form
- Collapsed by default to not overwhelm new users
- Info box explaining the difference between description and descriptionLlm
- Character counter (0/5000)
- Field visible ONLY in private views (not in public podcast pages)

---

## Pre-Implementation Checklist

Before starting, verify:
- [ ] Read the design document: `docs/design/DD-F095-LLM-Description.md`
- [ ] Read `CLAUDE.md` for project conventions
- [ ] Understand existing wizard: `frontend/components/wizard/Step1BasicInfo.tsx`
- [ ] Understand existing edit form: `frontend/components/podcasts/PodcastEditForm.tsx`
- [ ] Understand collapsible component: `frontend/components/ui/collapsible.tsx`
- [ ] Backend implementation is complete (API returns `descriptionLlm`)

---

## TDD Implementation Order

Follow strict TDD (Red-Green-Refactor):

### Phase 1: TypeScript Types

**1.1 Update WizardFormData type**

Modify `frontend/lib/types/wizard.ts`:

```typescript
export interface WizardFormData {
  // Existing fields...
  title: string;
  description: string;
  descriptionLlm?: string;  // F095: Add this field
  language: string;
  // ... rest of fields
}
```

**1.2 Update/Generate API types**

Modify `frontend/src/types/api/podcasts.generated.ts` (or regenerate from OpenAPI):

```typescript
export interface PodcastCreate {
  title: string;
  description?: string;
  descriptionLlm?: string;  // F095
  // ... other fields
}

export interface PodcastUpdate {
  title?: string;
  description?: string;
  descriptionLlm?: string;  // F095
  // ... other fields
}

export interface PodcastResponse {
  podcastId: number;
  title: string;
  description?: string | null;
  descriptionLlm?: string | null;  // F095
  // ... other fields
}
```

---

### Phase 2: Unit Tests - Wizard Component

**2.1 RED - Write failing tests**

Create or update `frontend/tests/unit/components/wizard/Step1BasicInfo.test.tsx`:

```typescript
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Step1BasicInfo } from '@/components/wizard/Step1BasicInfo';

const defaultFormData = {
  title: '',
  description: '',
  descriptionLlm: '',
  language: 'en',
  category: '',
  topicKeywords: [],
  coverImageData: undefined,
  coverImagePreview: undefined,
};

const mockOnChange = jest.fn();

describe('Step1BasicInfo - F095 LLM Description', () => {
  beforeEach(() => {
    mockOnChange.mockClear();
  });

  it('renders collapsible Podcast Generation Instructions section', () => {
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);
    expect(screen.getByText('Podcast Generation Instructions')).toBeInTheDocument();
  });

  it('shows section as collapsed by default', () => {
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);
    // The textarea should not be visible when collapsed
    expect(screen.queryByLabelText(/generation instructions/i)).not.toBeInTheDocument();
  });

  it('expands section when trigger is clicked', async () => {
    const user = userEvent.setup();
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    // Now the textarea should be visible
    expect(screen.getByLabelText(/generation instructions/i)).toBeInTheDocument();
  });

  it('shows character count for descriptionLlm', async () => {
    const user = userEvent.setup();
    const formData = { ...defaultFormData, descriptionLlm: 'Test instructions here' };
    render(<Step1BasicInfo formData={formData} onChange={mockOnChange} />);

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    expect(screen.getByText('22 / 5000 characters')).toBeInTheDocument();
  });

  it('calls onChange when descriptionLlm is updated', async () => {
    const user = userEvent.setup();
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    const textarea = screen.getByLabelText(/generation instructions/i);
    await user.type(textarea, 'New instructions');

    expect(mockOnChange).toHaveBeenCalledWith({ descriptionLlm: 'New instructions' });
  });

  it('displays info text explaining the field purpose', async () => {
    const user = userEvent.setup();
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    expect(screen.getByText(/only visible to you/i)).toBeInTheDocument();
  });

  it('enforces maxLength of 5000 characters', async () => {
    const user = userEvent.setup();
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    const textarea = screen.getByLabelText(/generation instructions/i);
    expect(textarea).toHaveAttribute('maxLength', '5000');
  });

  it('shows (Optional) label next to section title', () => {
    render(<Step1BasicInfo formData={defaultFormData} onChange={mockOnChange} />);
    expect(screen.getByText('(Optional)')).toBeInTheDocument();
  });
});
```

Run tests - they should FAIL:
```bash
npm run test -- Step1BasicInfo
```

**2.2 GREEN - Implement wizard component changes**

Modify `frontend/components/wizard/Step1BasicInfo.tsx`:

Add imports at top:
```typescript
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import { ChevronRight, Info } from 'lucide-react';
import { cn } from '@/lib/utils';
```

Update props interface:
```typescript
export interface Step1BasicInfoProps {
  formData: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  errors?: Record<string, string[]>;
}
```

Add state for collapsible:
```typescript
const [llmSectionOpen, setLlmSectionOpen] = React.useState(false);
```

Add the collapsible section after the Description field (before Language/Category row):

```tsx
{/* F095: Podcast Generation Instructions - Collapsible Section */}
<Collapsible open={llmSectionOpen} onOpenChange={setLlmSectionOpen}>
  <CollapsibleTrigger
    className="flex items-center gap-2 w-full p-3 bg-muted/50 rounded-lg hover:bg-muted transition-colors"
    aria-expanded={llmSectionOpen}
  >
    <ChevronRight
      className={cn(
        "h-4 w-4 transition-transform duration-200",
        llmSectionOpen && "rotate-90"
      )}
    />
    <span className="font-medium">Podcast Generation Instructions</span>
    <span className="text-xs text-muted-foreground">(Optional)</span>
  </CollapsibleTrigger>

  <CollapsibleContent className="pt-4 space-y-4">
    {/* Info box */}
    <div className="p-3 bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800 rounded-lg text-sm">
      <div className="flex gap-2">
        <Info className="h-4 w-4 text-blue-600 dark:text-blue-400 mt-0.5 flex-shrink-0" />
        <div>
          <p className="font-medium text-blue-800 dark:text-blue-200">About this field:</p>
          <ul className="mt-2 space-y-1 text-blue-700 dark:text-blue-300 list-disc list-inside">
            <li>This is <strong>only visible to you</strong></li>
            <li>Use it to give detailed instructions to the AI about how your podcast should be generated</li>
            <li>Examples: language style, content focus, topic preferences, audience level</li>
            <li>The &quot;Description&quot; above is what appears on your podcast page and is visible to everyone if you make your podcast public</li>
          </ul>
        </div>
      </div>
    </div>

    {/* Textarea */}
    <div className="space-y-2">
      <Label htmlFor="descriptionLlm">Generation Instructions</Label>
      <Textarea
        id="descriptionLlm"
        value={formData.descriptionLlm || ''}
        onChange={(e) => onChange({ descriptionLlm: e.target.value })}
        placeholder="e.g., Focus on practical applications. Use accessible language suitable for intermediate developers. Prioritize stories about sustainability and green tech. Keep the tone professional but approachable."
        rows={6}
        maxLength={5000}
        aria-describedby="descriptionLlm-count"
      />
      <div
        id="descriptionLlm-count"
        className="flex justify-between text-xs text-muted-foreground"
      >
        <span>
          {(formData.descriptionLlm || '').length} / 5000 characters
        </span>
      </div>
      {errors?.descriptionLlm && (
        <p className="text-sm text-red-600">{errors.descriptionLlm[0]}</p>
      )}
    </div>
  </CollapsibleContent>
</Collapsible>
```

Run tests - they should PASS:
```bash
npm run test -- Step1BasicInfo
```

---

### Phase 3: Unit Tests - Edit Form Component

**3.1 RED - Write failing tests**

Create or update `frontend/tests/unit/components/podcasts/PodcastEditForm.test.tsx`:

```typescript
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PodcastEditForm } from '@/components/podcasts/PodcastEditForm';

// Mock podcast data
const mockPodcast = {
  podcastId: 1,
  title: 'Test Podcast',
  description: 'Test description',
  descriptionLlm: 'Existing AI instructions',
  languageCode: 'en',
  targetDurationMinutes: 15,
  isActive: true,
  // ... other required fields
};

const mockOnSave = jest.fn();
const mockOnCancel = jest.fn();

describe('PodcastEditForm - F095 LLM Description', () => {
  beforeEach(() => {
    mockOnSave.mockClear();
    mockOnCancel.mockClear();
  });

  it('renders Podcast Generation Instructions collapsible section', () => {
    render(
      <PodcastEditForm
        podcast={mockPodcast}
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    );
    expect(screen.getByText('Podcast Generation Instructions')).toBeInTheDocument();
  });

  it('displays existing descriptionLlm value when expanded', async () => {
    const user = userEvent.setup();
    render(
      <PodcastEditForm
        podcast={mockPodcast}
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    );

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    const textarea = screen.getByLabelText(/generation instructions/i);
    expect(textarea).toHaveValue('Existing AI instructions');
  });

  it('allows updating descriptionLlm', async () => {
    const user = userEvent.setup();
    render(
      <PodcastEditForm
        podcast={mockPodcast}
        onSave={mockOnSave}
        onCancel={mockOnCancel}
      />
    );

    const trigger = screen.getByRole('button', { name: /podcast generation instructions/i });
    await user.click(trigger);

    const textarea = screen.getByLabelText(/generation instructions/i);
    await user.clear(textarea);
    await user.type(textarea, 'Updated instructions');

    // Submit form
    const saveButton = screen.getByRole('button', { name: /save/i });
    await user.click(saveButton);

    expect(mockOnSave).toHaveBeenCalledWith(
      expect.objectContaining({
        descriptionLlm: 'Updated instructions',
      })
    );
  });
});
```

Run tests - they should FAIL:
```bash
npm run test -- PodcastEditForm
```

**3.2 GREEN - Implement edit form changes**

Modify `frontend/components/podcasts/PodcastEditForm.tsx`:

Add the same collapsible section structure as the wizard, but within the "Basic Info" section of the form.

Run tests - they should PASS.

---

### Phase 4: Podcast Detail View

**4.1 Update podcast detail to show descriptionLlm for owner**

Modify `frontend/components/podcasts/PodcastDetailView.tsx` (or equivalent):

```tsx
{/* F095: Show Generation Instructions for owner only */}
{isOwner && podcast.descriptionLlm && (
  <div className="mt-4 p-4 bg-muted/30 rounded-lg">
    <div className="flex items-center gap-2 mb-2">
      <Settings className="h-4 w-4 text-muted-foreground" />
      <span className="font-medium text-sm text-muted-foreground">
        Generation Instructions
      </span>
      <span className="text-xs text-muted-foreground">(Only visible to you)</span>
    </div>
    <p className="text-sm">{podcast.descriptionLlm}</p>
  </div>
)}
```

**4.2 Verify public views exclude the field**

Check that `frontend/components/library/` components and public podcast pages do NOT display `descriptionLlm`.

---

### Phase 5: E2E Tests

**5.1 Create E2E test file**

Create `frontend/tests/e2e/specs/podcast-llm-description.spec.ts`:

```typescript
import { test, expect } from '@playwright/test';

test.describe('F095: Podcast Generation Instructions', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    await page.goto('/auth/signin');
    await page.fill('input[name="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('input[name="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard**');
  });

  test('wizard allows adding generation instructions', async ({ page }) => {
    // Navigate to create podcast
    await page.goto('/dashboard');
    await page.click('text=Create Podcast');

    // Step 1: Basic Info
    await page.fill('input[name="title"]', 'F095 Test Podcast');
    await page.fill('textarea[name="description"]', 'Test description');

    // Expand generation instructions section
    await page.click('text=Podcast Generation Instructions');

    // Fill generation instructions
    const textarea = page.locator('textarea[name="descriptionLlm"], textarea#descriptionLlm');
    await expect(textarea).toBeVisible();
    await textarea.fill('Focus on practical applications. Use accessible language.');

    // Verify info message is visible
    await expect(page.locator('text=only visible to you')).toBeVisible();

    // Verify character count
    await expect(page.locator('text=/\\d+ \\/ 5000 characters/')).toBeVisible();
  });

  test('edit form shows and updates generation instructions', async ({ page }) => {
    // Navigate to existing podcast settings
    await page.goto('/podcasts/1/settings');

    // Expand generation instructions section
    await page.click('text=Podcast Generation Instructions');

    // Update instructions
    const textarea = page.locator('textarea[name="descriptionLlm"], textarea#descriptionLlm');
    await textarea.fill('Updated AI instructions for E2E test');

    // Save
    await page.click('button:has-text("Save")');

    // Verify success (toast or message)
    await expect(page.locator('text=saved').or(page.locator('text=success'))).toBeVisible({ timeout: 5000 });
  });

  test('generation instructions visible in own podcast detail', async ({ page }) => {
    // Navigate to own podcast
    await page.goto('/podcasts/1');

    // Should see generation instructions if set
    // This depends on whether the test podcast has descriptionLlm set
  });

  test('generation instructions NOT visible in public library', async ({ page }) => {
    // Navigate to public library podcast (without auth)
    await page.goto('/library/podcasts/1');

    // Should NOT see generation instructions
    await expect(page.locator('text=Generation Instructions')).not.toBeVisible();
    await expect(page.locator('text=descriptionLlm')).not.toBeVisible();
  });
});
```

---

## Files to Create/Modify

| File | Action | Description |
|------|--------|-------------|
| `frontend/lib/types/wizard.ts` | MODIFY | Add descriptionLlm to WizardFormData |
| `frontend/src/types/api/podcasts.generated.ts` | MODIFY | Add descriptionLlm to types |
| `frontend/components/wizard/Step1BasicInfo.tsx` | MODIFY | Add collapsible section |
| `frontend/components/podcasts/PodcastEditForm.tsx` | MODIFY | Add collapsible section |
| `frontend/components/podcasts/PodcastDetailView.tsx` | MODIFY | Show field for owner |
| `frontend/tests/unit/components/wizard/Step1BasicInfo.test.tsx` | CREATE/MODIFY | Add F095 tests |
| `frontend/tests/unit/components/podcasts/PodcastEditForm.test.tsx` | CREATE/MODIFY | Add F095 tests |
| `frontend/tests/e2e/specs/podcast-llm-description.spec.ts` | CREATE | E2E tests |

---

## UI/UX Guidelines

### Collapsible Section Design

```
┌─────────────────────────────────────────────────────────────┐
│ ▶ Podcast Generation Instructions  (Optional)              │
└─────────────────────────────────────────────────────────────┘

When expanded:
┌─────────────────────────────────────────────────────────────┐
│ ▼ Podcast Generation Instructions  (Optional)              │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ ℹ️ About this field:                                    │ │
│ │ • This is only visible to you                           │ │
│ │ • Use it to give detailed instructions to the AI...     │ │
│ │ • The "Description" above is what appears on your...    │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│ Generation Instructions                                     │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ e.g., Focus on practical applications...                │ │
│ │                                                         │ │
│ │                                                         │ │
│ │                                                         │ │
│ └─────────────────────────────────────────────────────────┘ │
│ 0 / 5000 characters                                         │
└─────────────────────────────────────────────────────────────┘
```

### Styling Notes

- Use `bg-muted/50` for trigger background
- Use `bg-blue-50 dark:bg-blue-950` for info box
- Use Lucide icons: `ChevronRight`, `Info`
- Maintain dark mode compatibility
- Follow existing component patterns in the project

---

## Verification Checklist

Before completing:

- [ ] All unit tests pass: `npm run test`
- [ ] All E2E tests pass: `npm run test:e2e`
- [ ] TypeScript compiles: `npm run type-check`
- [ ] No linting errors: `npm run lint`
- [ ] Tested in browser manually:
  - [ ] Wizard: Section collapsed by default, expands on click
  - [ ] Wizard: Info text visible
  - [ ] Wizard: Character counter works
  - [ ] Wizard: Value persists through wizard steps
  - [ ] Edit form: Same functionality
  - [ ] Detail view: Shows for owner, hidden for public
- [ ] Responsive design works on mobile
- [ ] Dark mode works correctly

---

## Post-Implementation

After implementation:
- [ ] Create implementation report: `docs/reports/F095-frontend-implementation-report.md`

---

**Document End**
