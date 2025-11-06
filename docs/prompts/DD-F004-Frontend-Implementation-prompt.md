# DD-F004 Frontend Implementation Prompt

**Feature**: Podcast Creation Wizard
**Component**: Frontend (Next.js, React, TypeScript)
**Implementation Type**: Complete sequential implementation (all 4 phases)
**Target Audience**: AI Developer Agent

---

## Mission

You are tasked with implementing the complete frontend for the Podcast Creation Wizard feature (DD-F004). This is a **continuous, sequential implementation** - you must complete all 4 phases without stopping until the entire frontend is fully functional and tested.

**Your implementation must**:
1. Follow **strict TDD discipline** (write tests first, then implementation)
2. Achieve **≥95% test coverage** for components and hooks
3. Complete **all 4 phases sequentially** without interruption
4. Produce **production-ready code** (no TODOs, no placeholders, no stubs)
5. Ensure **accessibility** (WCAG 2.1 AA compliance)
6. Maintain **type safety** (100% TypeScript strict mode)
7. Update **living documentation** as you progress

---

## Design Document References

You must read and follow these design documents in their entirety:

### Core Design Documents (Frontend Phases)

1. **DD-F004-Frontend-Phase1-Types-API.md** (`@docs/design/DD-F004-Frontend-Phase1-Types-API.md`)
   - TypeScript type definitions
   - API client implementation
   - Validation logic
   - ISO 8601 DayOfWeek utilities (1=Monday, 7=Sunday)

2. **DD-F004-Frontend-Phase2-Wizard-Components.md** (`@docs/design/DD-F004-Frontend-Phase2-Wizard-Components.md`)
   - 5-step wizard components
   - Form components with shadcn/ui
   - Accessibility requirements
   - Component testing strategies

3. **DD-F004-Frontend-Phase3-Hooks-State.md** (`@docs/design/DD-F004-Frontend-Phase3-Hooks-State.md`)
   - React hooks architecture
   - State management patterns
   - Draft persistence (30s auto-save)
   - Validation hooks with debouncing

4. **DD-F004-Frontend-Phase4-Integration-Tests.md** (`@docs/design/DD-F004-Frontend-Phase4-Integration-Tests.md`)
   - E2E testing with Playwright
   - Integration tests with Vitest + RTL
   - MSW for API mocking
   - Pact contract testing
   - Accessibility testing
   - Performance testing
   - Visual regression testing

### Critical Amendments

5. **DD-F004-AMENDMENTS.md** (`@docs/design/DD-F004-AMENDMENTS.md`)
   - **Amendment #1**: DayOfWeek uses ISO 8601 (1=Monday, 7=Sunday)
   - **Amendment #2**: Field name is `days` (not `daysOfWeek`)
   - **Amendment #3**: Monthly schedules require `dayOfMonth` (1-31)
   - Version tracking for all modified documents

### Supporting Design Documents (Backend Context)

6. **DD-F004-Backend-Phase2-Schemas-Services.md** (`@docs/design/DD-F004-Backend-Phase2-Schemas-Services.md`)
   - API contract specifications (for contract testing)
   - Request/response schema validation
   - Error response formats

---

## Technology Stack

### Core Technologies
- **Framework**: Next.js 14+ (App Router)
- **Language**: TypeScript 5+ (strict mode)
- **UI Library**: React 18+
- **Component Library**: shadcn/ui (Radix UI primitives)
- **Forms**: React Hook Form with Zod validation
- **State Management**: React hooks (useState, useContext, useReducer)
- **HTTP Client**: Custom fetch wrapper with error handling
- **Styling**: Tailwind CSS 3+

### Testing Stack
- **Unit/Integration**: Vitest + React Testing Library
- **E2E**: Playwright (Chrome, Firefox, Safari)
- **Mocking**: MSW (Mock Service Worker)
- **Contract**: Pact for consumer-driven contracts
- **Accessibility**: axe-core + Playwright accessibility
- **Visual**: Playwright snapshots
- **Performance**: Lighthouse CI

### Development Tools
- **Linting**: ESLint with TypeScript rules
- **Formatting**: Prettier
- **Type Checking**: TypeScript compiler (strict mode)
- **Pre-commit**: Husky + lint-staged

---

## Implementation Phases

You must implement all 4 phases sequentially without stopping. Each phase builds on the previous one.

### Phase 1: TypeScript Types & API Client (Estimated: 2 hours)

**Objectives**:
1. Create TypeScript type definitions matching backend API
2. Implement API client with error handling
3. Create validation utilities
4. Write ISO 8601 DayOfWeek conversion utilities
5. Unit test all validation logic

**Deliverables**:
- `frontend/lib/types/wizard.ts` - All TypeScript interfaces and types
- `frontend/lib/api/podcast-wizard.ts` - API client for wizard endpoints
- `frontend/lib/validation/wizard-validation.ts` - Validation logic
- `frontend/lib/utils/date-utils.ts` - ISO 8601 DayOfWeek utilities
- `frontend/tests/unit/validation/wizard-validation.test.ts` - Validation tests (≥95% coverage)
- `frontend/tests/unit/utils/date-utils.test.ts` - Date utility tests (100% coverage)

**TDD Workflow**:
```typescript
// 🔴 RED: Write failing test first
describe('jsWeekdayToIso', () => {
  it('should convert JavaScript Sunday (0) to ISO Sunday (7)', () => {
    expect(jsWeekdayToIso(0)).toBe(7);
  });

  it('should convert JavaScript Monday (1) to ISO Monday (1)', () => {
    expect(jsWeekdayToIso(1)).toBe(1);
  });
});

// 🟢 GREEN: Implement minimal code to pass
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}

// 🔵 REFACTOR: Add validation and edge cases
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  if (jsDay < 0 || jsDay > 6) {
    throw new Error(`Invalid JavaScript weekday: ${jsDay} (must be 0-6)`);
  }
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}
```

**Critical Implementation Details**:

1. **DayOfWeek Type** (ISO 8601 Standard):
```typescript
/**
 * Day of week using ISO 8601 standard (1 = Monday, 7 = Sunday)
 * Matches backend Python convention for consistent scheduling
 */
export type DayOfWeek = 1 | 2 | 3 | 4 | 5 | 6 | 7;

/**
 * Convert JavaScript Date.getDay() (0=Sunday, 6=Saturday) to ISO 8601 (1=Monday, 7=Sunday)
 */
export function jsWeekdayToIso(jsDay: number): DayOfWeek {
  if (jsDay < 0 || jsDay > 6) {
    throw new Error(`Invalid JavaScript weekday: ${jsDay} (must be 0-6)`);
  }
  return (jsDay === 0 ? 7 : jsDay) as DayOfWeek;
}

/**
 * Convert ISO 8601 day (1=Monday, 7=Sunday) to JavaScript Date.getDay() (0=Sunday, 6=Saturday)
 */
export function isoWeekdayToJs(isoDay: DayOfWeek): number {
  if (isoDay < 1 || isoDay > 7) {
    throw new Error(`Invalid ISO weekday: ${isoDay} (must be 1-7)`);
  }
  return isoDay === 7 ? 0 : isoDay;
}

/**
 * Get human-readable day name from ISO 8601 day number
 */
export function getDayName(isoDay: DayOfWeek): string {
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  return days[isoDay - 1];
}
```

2. **PublicationSchedule Interface**:
```typescript
export interface PublicationSchedule {
  frequency: Frequency;
  timeOfDay: string;                       // HH:MM format (24-hour)
  timezone: string;                        // IANA timezone (e.g., "America/New_York")
  dayOfWeek?: DayOfWeek;                   // Required for weekly (1-7, ISO 8601)
  days?: DayOfWeek[];                      // Required for weekly_custom (1-7, ISO 8601)
  dayOfMonth?: number;                     // Required for monthly (1-31)
  launchBuffer?: number;                   // Minutes before publication (default: 30)
}
```

3. **Validation Rules**:
```typescript
export function validatePublicationSchedule(
  schedule: PublicationSchedule
): ValidationResult {
  const errors: string[] = [];

  // Frequency-specific validation
  switch (schedule.frequency) {
    case 'weekly':
      if (schedule.dayOfWeek === undefined || schedule.dayOfWeek < 1 || schedule.dayOfWeek > 7) {
        errors.push('Weekly frequency requires dayOfWeek (1-7, ISO 8601)');
      }
      if (schedule.days !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Weekly frequency only requires timeOfDay, timezone, and dayOfWeek');
      }
      break;

    case 'weekly_custom':
      if (!schedule.days || schedule.days.length === 0) {
        errors.push('Weekly custom frequency requires at least one day');
      }
      if (schedule.days) {
        const invalidDays = schedule.days.filter(d => d < 1 || d > 7);
        if (invalidDays.length > 0) {
          errors.push(`Invalid days: ${invalidDays.join(', ')} (must be 1-7, ISO 8601)`);
        }
      }
      if (schedule.dayOfWeek !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Weekly custom frequency only requires timeOfDay, timezone, and days');
      }
      break;

    case 'monthly':
      if (schedule.dayOfMonth === undefined || schedule.dayOfMonth < 1 || schedule.dayOfMonth > 31) {
        errors.push('Monthly frequency requires dayOfMonth (1-31)');
      }
      if (schedule.dayOfWeek !== undefined || schedule.days !== undefined) {
        errors.push('Monthly frequency only requires timeOfDay, timezone, and dayOfMonth');
      }
      break;

    case 'daily':
      if (schedule.dayOfWeek !== undefined || schedule.days !== undefined || schedule.dayOfMonth !== undefined) {
        errors.push('Daily frequency only requires timeOfDay and timezone');
      }
      break;
  }

  return {
    isValid: errors.length === 0,
    errors,
  };
}
```

4. **Segment Mix Validation Rules** (All 4 must pass):
```typescript
export function validateSegmentMix(segmentMix: SegmentMixConfiguration): ValidationResult {
  const errors: string[] = [];

  // Rule 1: If news segment enabled, at least 1 topic segment must be enabled
  if (segmentMix.newsSegment?.enabled) {
    const anyTopicEnabled = segmentMix.topicSegments.some(t => t.enabled);
    if (!anyTopicEnabled) {
      errors.push('When news segment is enabled, at least one topic segment must be enabled');
    }
  }

  // Rule 2: At least one topic segment must be enabled
  const enabledTopics = segmentMix.topicSegments.filter(t => t.enabled);
  if (enabledTopics.length === 0) {
    errors.push('At least one topic segment must be enabled');
  }

  // Rule 3: Total duration must account for all enabled segments + transitions + overhead
  let calculatedDuration = 0;

  if (segmentMix.introSegment?.enabled) {
    calculatedDuration += segmentMix.introSegment.targetDuration;
  }
  if (segmentMix.newsSegment?.enabled) {
    calculatedDuration += segmentMix.newsSegment.targetDuration;
  }

  calculatedDuration += enabledTopics.reduce((sum, t) => sum + t.targetDuration, 0);

  if (segmentMix.outroSegment?.enabled) {
    calculatedDuration += segmentMix.outroSegment.targetDuration;
  }

  // Add transition overhead (main + quick transitions)
  const transitionCount = enabledTopics.length > 0 ? enabledTopics.length : 1;
  const transitionOverhead = transitionCount * 0.5; // 30 seconds per transition

  // Add 3-minute overhead for audio processing
  const totalRequired = calculatedDuration + transitionOverhead + 3;

  if (segmentMix.totalTargetDuration < totalRequired) {
    errors.push(
      `Total duration (${segmentMix.totalTargetDuration}min) must be at least ${totalRequired.toFixed(1)}min ` +
      `(segments: ${calculatedDuration}min + transitions: ${transitionOverhead.toFixed(1)}min + overhead: 3min)`
    );
  }

  // Rule 4: Individual segment durations must be reasonable
  if (segmentMix.introSegment?.enabled && segmentMix.introSegment.targetDuration > 5) {
    errors.push('Intro segment duration should not exceed 5 minutes');
  }
  if (segmentMix.outroSegment?.enabled && segmentMix.outroSegment.targetDuration > 3) {
    errors.push('Outro segment duration should not exceed 3 minutes');
  }

  enabledTopics.forEach((topic, index) => {
    if (topic.targetDuration < 3) {
      errors.push(`Topic segment ${index + 1} duration should be at least 3 minutes`);
    }
    if (topic.targetDuration > 20) {
      errors.push(`Topic segment ${index + 1} duration should not exceed 20 minutes`);
    }
  });

  return {
    isValid: errors.length === 0,
    errors,
  };
}
```

5. **API Client Error Handling**:
```typescript
export class PodcastWizardAPI {
  private baseUrl: string;

  constructor(baseUrl: string = '/api/v1') {
    this.baseUrl = baseUrl;
  }

  async createPodcast(request: PodcastCreateRequest): Promise<PodcastResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/podcasts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new APIError(
          errorData?.detail || `HTTP ${response.status}: ${response.statusText}`,
          response.status,
          errorData
        );
      }

      return await response.json();
    } catch (error) {
      if (error instanceof APIError) {
        throw error;
      }
      throw new APIError('Network error or invalid response', 0, error);
    }
  }

  async uploadImage(file: File): Promise<{ url: string }> {
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${this.baseUrl}/upload/image`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new APIError(
          errorData?.detail || `HTTP ${response.status}: ${response.statusText}`,
          response.status,
          errorData
        );
      }

      return await response.json();
    } catch (error) {
      if (error instanceof APIError) {
        throw error;
      }
      throw new APIError('Failed to upload image', 0, error);
    }
  }
}

export class APIError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public details?: any
  ) {
    super(message);
    this.name = 'APIError';
  }
}
```

**Phase 1 Completion Checklist**:
- [ ] All TypeScript types defined in `lib/types/wizard.ts`
- [ ] DayOfWeek uses ISO 8601 (1=Monday, 7=Sunday)
- [ ] Field name is `days` (not `daysOfWeek`)
- [ ] API client implemented with error handling
- [ ] All validation functions implemented (schedule, segment mix, casters)
- [ ] ISO 8601 utilities: `jsWeekdayToIso()`, `isoWeekdayToJs()`, `getDayName()`
- [ ] Unit tests pass with ≥95% coverage
- [ ] TypeScript strict mode passes with no errors
- [ ] ESLint passes with no warnings

---

### Phase 2: Wizard Components (Estimated: 4 hours)

**Objectives**:
1. Create 5 wizard step components
2. Implement shared UI components
3. Add form validation with React Hook Form
4. Ensure accessibility (WCAG 2.1 AA)
5. Write component tests with React Testing Library

**Deliverables**:
- `frontend/app/(dashboard)/dashboard/podcasts/new/page.tsx` - Wizard page
- `frontend/components/wizard/WizardLayout.tsx` - Layout component
- `frontend/components/wizard/steps/Step1BasicInfo.tsx` - Basic info step
- `frontend/components/wizard/steps/Step2ContentAreas.tsx` - Content areas step
- `frontend/components/wizard/steps/Step3Casters.tsx` - Casters step
- `frontend/components/wizard/steps/Step4EpisodeConfig.tsx` - Episode config step
- `frontend/components/wizard/steps/Step5Review.tsx` - Review step
- `frontend/components/wizard/shared/*` - Shared components
- `frontend/tests/unit/components/wizard/**/*.test.tsx` - Component tests (≥95% coverage)

**TDD Workflow for Components**:
```typescript
// 🔴 RED: Write failing test first
import { render, screen, fireEvent } from '@testing-library/react';
import { Step1BasicInfo } from './Step1BasicInfo';

describe('Step1BasicInfo', () => {
  it('should display validation error when title is empty', async () => {
    const mockOnChange = vi.fn();
    render(<Step1BasicInfo data={{}} onChange={mockOnChange} />);

    const titleInput = screen.getByLabelText(/podcast title/i);
    fireEvent.blur(titleInput);

    expect(await screen.findByText(/title is required/i)).toBeInTheDocument();
  });

  it('should call onChange when title is entered', () => {
    const mockOnChange = vi.fn();
    render(<Step1BasicInfo data={{}} onChange={mockOnChange} />);

    const titleInput = screen.getByLabelText(/podcast title/i);
    fireEvent.change(titleInput, { target: { value: 'My Podcast' } });

    expect(mockOnChange).toHaveBeenCalledWith({
      title: 'My Podcast',
    });
  });
});

// 🟢 GREEN: Implement component to pass tests
export function Step1BasicInfo({ data, onChange }: Step1Props) {
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    onChange({ ...data, title: value });

    if (errors.title) {
      setErrors((prev) => ({ ...prev, title: '' }));
    }
  };

  const handleTitleBlur = () => {
    if (!data.title) {
      setErrors((prev) => ({ ...prev, title: 'Title is required' }));
    }
  };

  return (
    <div>
      <label htmlFor="title">Podcast Title</label>
      <input
        id="title"
        value={data.title || ''}
        onChange={handleTitleChange}
        onBlur={handleTitleBlur}
        aria-invalid={!!errors.title}
        aria-describedby={errors.title ? 'title-error' : undefined}
      />
      {errors.title && (
        <span id="title-error" role="alert">
          {errors.title}
        </span>
      )}
    </div>
  );
}

// 🔵 REFACTOR: Use shadcn/ui components and proper styling
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

export function Step1BasicInfo({ data, onChange }: Step1Props) {
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleTitleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    onChange({ ...data, title: value });

    if (errors.title) {
      setErrors((prev) => ({ ...prev, title: '' }));
    }
  };

  const handleTitleBlur = () => {
    if (!data.title) {
      setErrors((prev) => ({ ...prev, title: 'Title is required' }));
    }
  };

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="title" className={errors.title ? 'text-destructive' : ''}>
          Podcast Title *
        </Label>
        <Input
          id="title"
          value={data.title || ''}
          onChange={handleTitleChange}
          onBlur={handleTitleBlur}
          placeholder="Enter podcast title"
          aria-invalid={!!errors.title}
          aria-describedby={errors.title ? 'title-error' : undefined}
          className={errors.title ? 'border-destructive' : ''}
        />
        {errors.title && (
          <p id="title-error" className="text-sm text-destructive" role="alert">
            {errors.title}
          </p>
        )}
      </div>
    </div>
  );
}
```

**Critical Implementation Details**:

1. **Wizard Layout Structure**:
```typescript
export function WizardLayout({ children }: { children: React.ReactNode }) {
  const { currentStep, totalSteps, canGoBack, canGoNext } = useWizardNavigation();

  return (
    <div className="container mx-auto max-w-4xl py-8">
      {/* Progress Bar */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium">
            Step {currentStep} of {totalSteps}
          </span>
          <span className="text-sm text-muted-foreground">
            {Math.round((currentStep / totalSteps) * 100)}% Complete
          </span>
        </div>
        <Progress value={(currentStep / totalSteps) * 100} />
      </div>

      {/* Step Indicators */}
      <div className="flex items-center justify-between mb-8">
        {WIZARD_STEPS.map((step, index) => (
          <div
            key={step.id}
            className={cn(
              'flex items-center',
              index < WIZARD_STEPS.length - 1 && 'flex-1'
            )}
          >
            <div
              className={cn(
                'flex h-10 w-10 items-center justify-center rounded-full border-2',
                index + 1 < currentStep && 'bg-primary border-primary text-primary-foreground',
                index + 1 === currentStep && 'border-primary text-primary',
                index + 1 > currentStep && 'border-muted text-muted-foreground'
              )}
              aria-current={index + 1 === currentStep ? 'step' : undefined}
            >
              {index + 1 < currentStep ? (
                <Check className="h-5 w-5" />
              ) : (
                <span>{index + 1}</span>
              )}
            </div>
            <span className="ml-2 text-sm font-medium">{step.label}</span>
            {index < WIZARD_STEPS.length - 1 && (
              <div className="mx-4 h-0.5 flex-1 bg-muted" />
            )}
          </div>
        ))}
      </div>

      {/* Step Content */}
      <Card>
        <CardContent className="pt-6">{children}</CardContent>
      </Card>

      {/* Navigation Buttons */}
      <div className="mt-6 flex items-center justify-between">
        <Button
          variant="outline"
          onClick={handleBack}
          disabled={!canGoBack}
        >
          <ChevronLeft className="mr-2 h-4 w-4" />
          Back
        </Button>

        <div className="flex gap-2">
          <Button variant="outline" onClick={handleSaveDraft}>
            Save Draft
          </Button>

          {currentStep < totalSteps ? (
            <Button onClick={handleNext} disabled={!canGoNext}>
              Next
              <ChevronRight className="ml-2 h-4 w-4" />
            </Button>
          ) : (
            <Button onClick={handleSubmit}>
              Create Podcast
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
```

2. **Step 3: Casters Selection** (Most Complex Component):
```typescript
export function Step3Casters({ data, onChange }: Step3Props) {
  const [selectedHost, setSelectedHost] = useState<number | null>(data.hostId || null);
  const [selectedGuests, setSelectedGuests] = useState<number[]>(data.guestIds || []);
  const [playingVoiceId, setPlayingVoiceId] = useState<string | null>(null);

  const { data: casters, isLoading } = useCasters({
    contentAreaIds: data.contentAreaIds,
  });

  const handleHostSelect = (casterId: number) => {
    setSelectedHost(casterId);
    onChange({
      ...data,
      hostId: casterId,
    });
  };

  const handleGuestToggle = (casterId: number) => {
    const newGuests = selectedGuests.includes(casterId)
      ? selectedGuests.filter(id => id !== casterId)
      : [...selectedGuests, casterId];

    setSelectedGuests(newGuests);
    onChange({
      ...data,
      guestIds: newGuests,
    });
  };

  const handlePlayVoice = async (voiceId: string) => {
    if (playingVoiceId === voiceId) {
      // Stop playing
      setPlayingVoiceId(null);
      return;
    }

    setPlayingVoiceId(voiceId);
    // Play voice sample logic here
  };

  const hostCasters = casters?.filter(c => c.role === 'host') || [];
  const guestCasters = casters?.filter(c => c.role === 'guest') || [];

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold mb-2">Select Host</h3>
        <p className="text-sm text-muted-foreground mb-4">
          Choose one host for your podcast
        </p>

        <RadioGroup
          value={selectedHost?.toString()}
          onValueChange={(value) => handleHostSelect(parseInt(value))}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {hostCasters.map((caster) => (
              <Card
                key={caster.id}
                className={cn(
                  'cursor-pointer transition-colors',
                  selectedHost === caster.id && 'border-primary'
                )}
              >
                <CardContent className="p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-start gap-3">
                      <RadioGroupItem
                        value={caster.id.toString()}
                        id={`host-${caster.id}`}
                      />
                      <Label
                        htmlFor={`host-${caster.id}`}
                        className="cursor-pointer"
                      >
                        <div className="font-medium">{caster.name}</div>
                        <div className="text-sm text-muted-foreground">
                          {caster.personality}
                        </div>
                      </Label>
                    </div>

                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={(e) => {
                        e.preventDefault();
                        handlePlayVoice(caster.voiceId);
                      }}
                      aria-label={`Play voice sample for ${caster.name}`}
                    >
                      {playingVoiceId === caster.voiceId ? (
                        <Square className="h-4 w-4" />
                      ) : (
                        <Play className="h-4 w-4" />
                      )}
                    </Button>
                  </div>

                  <div className="mt-2 text-xs text-muted-foreground">
                    Voice: {caster.voiceId}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </RadioGroup>
      </div>

      <Separator />

      <div>
        <h3 className="text-lg font-semibold mb-2">Select Guests (Optional)</h3>
        <p className="text-sm text-muted-foreground mb-4">
          Choose up to 3 guests for your podcast
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {guestCasters.map((caster) => (
            <Card
              key={caster.id}
              className={cn(
                'cursor-pointer transition-colors',
                selectedGuests.includes(caster.id) && 'border-primary'
              )}
            >
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3">
                    <Checkbox
                      id={`guest-${caster.id}`}
                      checked={selectedGuests.includes(caster.id)}
                      onCheckedChange={() => handleGuestToggle(caster.id)}
                      disabled={
                        selectedGuests.length >= 3 &&
                        !selectedGuests.includes(caster.id)
                      }
                    />
                    <Label
                      htmlFor={`guest-${caster.id}`}
                      className="cursor-pointer"
                    >
                      <div className="font-medium">{caster.name}</div>
                      <div className="text-sm text-muted-foreground">
                        {caster.personality}
                      </div>
                    </Label>
                  </div>

                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={(e) => {
                      e.preventDefault();
                      handlePlayVoice(caster.voiceId);
                    }}
                    aria-label={`Play voice sample for ${caster.name}`}
                  >
                    {playingVoiceId === caster.voiceId ? (
                      <Square className="h-4 w-4" />
                    ) : (
                      <Play className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {selectedGuests.length >= 3 && (
          <p className="mt-2 text-sm text-muted-foreground">
            Maximum of 3 guests selected
          </p>
        )}
      </div>
    </div>
  );
}
```

3. **Step 4: Episode Configuration** (Segment Mix Complexity):
```typescript
export function Step4EpisodeConfig({ data, onChange }: Step4Props) {
  const [schedule, setSchedule] = useState<PublicationSchedule>(
    data.publicationSchedule || {
      frequency: 'daily',
      timeOfDay: '08:00',
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    }
  );

  const [segmentMix, setSegmentMix] = useState<SegmentMixConfiguration>(
    data.segmentMix || getDefaultSegmentMix()
  );

  const handleScheduleChange = (updates: Partial<PublicationSchedule>) => {
    const newSchedule = { ...schedule, ...updates };
    setSchedule(newSchedule);
    onChange({
      ...data,
      publicationSchedule: newSchedule,
    });
  };

  const handleSegmentMixChange = (updates: Partial<SegmentMixConfiguration>) => {
    const newSegmentMix = { ...segmentMix, ...updates };
    setSegmentMix(newSegmentMix);
    onChange({
      ...data,
      segmentMix: newSegmentMix,
    });
  };

  return (
    <div className="space-y-8">
      {/* Publication Schedule Section */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Publication Schedule</h3>

        <div className="space-y-4">
          <div>
            <Label htmlFor="frequency">Frequency</Label>
            <Select
              value={schedule.frequency}
              onValueChange={(value) =>
                handleScheduleChange({ frequency: value as Frequency })
              }
            >
              <SelectTrigger id="frequency">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="daily">Daily</SelectItem>
                <SelectItem value="weekly">Weekly</SelectItem>
                <SelectItem value="weekly_custom">Weekly (Custom Days)</SelectItem>
                <SelectItem value="monthly">Monthly</SelectItem>
                <SelectItem value="manual">Manual</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {schedule.frequency === 'weekly' && (
            <div>
              <Label htmlFor="dayOfWeek">Day of Week</Label>
              <Select
                value={schedule.dayOfWeek?.toString()}
                onValueChange={(value) =>
                  handleScheduleChange({ dayOfWeek: parseInt(value) as DayOfWeek })
                }
              >
                <SelectTrigger id="dayOfWeek">
                  <SelectValue placeholder="Select day" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">Monday</SelectItem>
                  <SelectItem value="2">Tuesday</SelectItem>
                  <SelectItem value="3">Wednesday</SelectItem>
                  <SelectItem value="4">Thursday</SelectItem>
                  <SelectItem value="5">Friday</SelectItem>
                  <SelectItem value="6">Saturday</SelectItem>
                  <SelectItem value="7">Sunday</SelectItem>
                </SelectContent>
              </Select>
            </div>
          )}

          {schedule.frequency === 'weekly_custom' && (
            <div>
              <Label>Days of Week</Label>
              <div className="grid grid-cols-7 gap-2 mt-2">
                {[1, 2, 3, 4, 5, 6, 7].map((day) => (
                  <Button
                    key={day}
                    variant={
                      schedule.days?.includes(day as DayOfWeek)
                        ? 'default'
                        : 'outline'
                    }
                    size="sm"
                    onClick={() => {
                      const currentDays = schedule.days || [];
                      const newDays = currentDays.includes(day as DayOfWeek)
                        ? currentDays.filter((d) => d !== day)
                        : [...currentDays, day as DayOfWeek];
                      handleScheduleChange({ days: newDays });
                    }}
                  >
                    {getDayName(day as DayOfWeek).slice(0, 3)}
                  </Button>
                ))}
              </div>
            </div>
          )}

          {schedule.frequency === 'monthly' && (
            <div>
              <Label htmlFor="dayOfMonth">Day of Month</Label>
              <Select
                value={schedule.dayOfMonth?.toString()}
                onValueChange={(value) =>
                  handleScheduleChange({ dayOfMonth: parseInt(value) })
                }
              >
                <SelectTrigger id="dayOfMonth">
                  <SelectValue placeholder="Select day" />
                </SelectTrigger>
                <SelectContent>
                  {Array.from({ length: 31 }, (_, i) => i + 1).map((day) => (
                    <SelectItem key={day} value={day.toString()}>
                      {day}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}

          <div>
            <Label htmlFor="timeOfDay">Publication Time</Label>
            <Input
              id="timeOfDay"
              type="time"
              value={schedule.timeOfDay}
              onChange={(e) =>
                handleScheduleChange({ timeOfDay: e.target.value })
              }
            />
          </div>

          <div>
            <Label htmlFor="timezone">Timezone</Label>
            <Select
              value={schedule.timezone}
              onValueChange={(value) =>
                handleScheduleChange({ timezone: value })
              }
            >
              <SelectTrigger id="timezone">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {COMMON_TIMEZONES.map((tz) => (
                  <SelectItem key={tz.value} value={tz.value}>
                    {tz.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </div>

      <Separator />

      {/* Segment Mix Section */}
      <div>
        <h3 className="text-lg font-semibold mb-4">Episode Structure</h3>

        <SegmentMixEditor
          segmentMix={segmentMix}
          onChange={handleSegmentMixChange}
        />
      </div>
    </div>
  );
}
```

4. **Accessibility Requirements** (WCAG 2.1 AA):
```typescript
// All form inputs must have labels
<Label htmlFor="title">Podcast Title *</Label>
<Input id="title" aria-required="true" aria-describedby="title-hint" />
<span id="title-hint" className="text-sm text-muted-foreground">
  Choose a unique name for your podcast
</span>

// Error messages must be associated with inputs
<Input
  id="title"
  aria-invalid={!!errors.title}
  aria-describedby={errors.title ? 'title-error' : 'title-hint'}
/>
{errors.title && (
  <span id="title-error" role="alert" className="text-destructive">
    {errors.title}
  </span>
)}

// Interactive elements must be keyboard accessible
<Button
  onClick={handlePlayVoice}
  onKeyDown={(e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handlePlayVoice();
    }
  }}
  aria-label="Play voice sample"
>
  <Play />
</Button>

// Focus must be managed in wizard navigation
useEffect(() => {
  if (currentStep === stepNumber) {
    // Focus first input when step becomes active
    const firstInput = formRef.current?.querySelector('input, select, textarea');
    (firstInput as HTMLElement)?.focus();
  }
}, [currentStep]);

// Progress indicators must communicate state
<div
  role="progressbar"
  aria-valuenow={currentStep}
  aria-valuemin={1}
  aria-valuemax={totalSteps}
  aria-label={`Step ${currentStep} of ${totalSteps}`}
>
  <Progress value={(currentStep / totalSteps) * 100} />
</div>
```

**Phase 2 Completion Checklist**:
- [ ] All 5 wizard step components implemented
- [ ] Wizard layout with progress bar and navigation
- [ ] Form validation with React Hook Form
- [ ] Accessibility: All inputs have labels, errors announced with role="alert"
- [ ] Accessibility: Keyboard navigation works for all interactive elements
- [ ] Accessibility: Focus management between wizard steps
- [ ] Component tests pass with ≥95% coverage
- [ ] All components use shadcn/ui primitives
- [ ] No console errors or warnings

---

### Phase 3: React Hooks & State Management (Estimated: 3 hours)

**Objectives**:
1. Create custom hooks for wizard orchestration
2. Implement form state management
3. Add draft persistence with auto-save
4. Create validation hooks with debouncing
5. Implement API integration hooks
6. Write hook tests with React Hooks Testing Library

**Deliverables**:
- `frontend/lib/hooks/useWizard.ts` - Main orchestrator hook
- `frontend/lib/hooks/useWizardForm.ts` - Form state hook
- `frontend/lib/hooks/useWizardNavigation.ts` - Navigation hook
- `frontend/lib/hooks/useWizardValidation.ts` - Validation hook
- `frontend/lib/hooks/useDraftPersistence.ts` - Draft persistence hook
- `frontend/lib/hooks/usePodcastCreation.ts` - API integration hook
- `frontend/tests/unit/hooks/**/*.test.ts` - Hook tests (≥95% coverage)

**TDD Workflow for Hooks**:
```typescript
// 🔴 RED: Write failing test first
import { renderHook, act } from '@testing-library/react';
import { useWizardForm } from './useWizardForm';

describe('useWizardForm', () => {
  it('should update form data when updateFormData is called', () => {
    const { result } = renderHook(() => useWizardForm());

    act(() => {
      result.current.updateFormData({ title: 'My Podcast' });
    });

    expect(result.current.formData.title).toBe('My Podcast');
  });

  it('should merge updates with existing data', () => {
    const { result } = renderHook(() =>
      useWizardForm({ title: 'Initial' })
    );

    act(() => {
      result.current.updateFormData({ description: 'My Description' });
    });

    expect(result.current.formData).toEqual({
      title: 'Initial',
      description: 'My Description',
    });
  });
});

// 🟢 GREEN: Implement hook to pass tests
export function useWizardForm(initialData?: Partial<WizardFormData>) {
  const [formData, setFormData] = useState<WizardFormData>(() => ({
    ...getDefaultFormData(),
    ...initialData,
  }));

  const updateFormData = useCallback((updates: Partial<WizardFormData>) => {
    setFormData((prev) => ({ ...prev, ...updates }));
  }, []);

  const resetFormData = useCallback(() => {
    setFormData(getDefaultFormData());
  }, []);

  return {
    formData,
    updateFormData,
    resetFormData,
    setFormData,
  };
}

// 🔵 REFACTOR: Add optimization with useReducer for complex state
type FormAction =
  | { type: 'UPDATE'; payload: Partial<WizardFormData> }
  | { type: 'RESET' }
  | { type: 'SET'; payload: WizardFormData };

function formReducer(
  state: WizardFormData,
  action: FormAction
): WizardFormData {
  switch (action.type) {
    case 'UPDATE':
      return { ...state, ...action.payload };
    case 'RESET':
      return getDefaultFormData();
    case 'SET':
      return action.payload;
    default:
      return state;
  }
}

export function useWizardForm(initialData?: Partial<WizardFormData>) {
  const [formData, dispatch] = useReducer(
    formReducer,
    { ...getDefaultFormData(), ...initialData }
  );

  const updateFormData = useCallback((updates: Partial<WizardFormData>) => {
    dispatch({ type: 'UPDATE', payload: updates });
  }, []);

  const resetFormData = useCallback(() => {
    dispatch({ type: 'RESET' });
  }, []);

  const setFormData = useCallback((data: WizardFormData) => {
    dispatch({ type: 'SET', payload: data });
  }, []);

  return {
    formData,
    updateFormData,
    resetFormData,
    setFormData,
  };
}
```

**Critical Implementation Details**:

1. **Main Orchestrator Hook** (useWizard):
```typescript
export interface UseWizardParams {
  onComplete?: (podcastId: number) => void;
  onCancel?: () => void;
  initialData?: Partial<WizardFormData>;
}

export function useWizard({
  onComplete,
  onCancel,
  initialData,
}: UseWizardParams = {}) {
  const router = useRouter();

  // Compose all sub-hooks
  const { formData, updateFormData, resetFormData, setFormData } =
    useWizardForm(initialData);

  const navigation = useWizardNavigation();

  const { validationState, validateStep, validateAllSteps } =
    useWizardValidation(formData);

  const { createPodcast, isCreating, error: submitError, clearError } =
    usePodcastCreation();

  const draftPersistence = useDraftPersistence({
    formData,
    enabled: true,
  });

  // Navigation with validation
  const handleNext = useCallback(async () => {
    const isValid = await validateStep(navigation.currentStep);
    if (isValid) {
      navigation.goToNext();
    }
  }, [navigation, validateStep]);

  const handleBack = useCallback(() => {
    navigation.goToPrevious();
  }, [navigation]);

  // Submit handler
  const handleSubmit = useCallback(async () => {
    const isValid = await validateAllSteps();
    if (!isValid) {
      return;
    }

    // Transform form data to API request format
    const request = transformToRequest(formData);

    // Create podcast
    const podcast = await createPodcast(request);

    if (podcast) {
      // Clear draft on success
      draftPersistence.clearDraft();

      // Navigate or call callback
      if (onComplete) {
        onComplete(podcast.id);
      } else {
        router.push(`/podcasts/${podcast.id}`);
      }
    }
  }, [formData, validateAllSteps, createPodcast, draftPersistence, onComplete, router]);

  // Cancel handler
  const handleCancel = useCallback(() => {
    if (onCancel) {
      onCancel();
    } else {
      router.push('/podcasts');
    }
  }, [onCancel, router]);

  // Load draft
  const loadDraft = useCallback(() => {
    const draft = draftPersistence.loadDraft();
    if (draft) {
      setFormData(draft);
    }
  }, [draftPersistence, setFormData]);

  return {
    // Form state
    formData,
    updateFormData,
    resetFormData,

    // Navigation
    ...navigation,

    // Validation
    validationState,
    validateStep,

    // Actions
    handleNext,
    handleBack,
    handleSubmit,
    handleCancel,

    // Submit state
    isSubmitting: isCreating,
    submitError,

    // Draft persistence
    loadDraft,
    hasDraft: draftPersistence.hasDraft,
  };
}
```

2. **Draft Persistence Hook** (Auto-save every 30 seconds):
```typescript
const DRAFT_KEY = 'podcast_wizard_draft';
const AUTO_SAVE_INTERVAL = 30000; // 30 seconds

export interface UseDraftPersistenceParams {
  formData: WizardFormData;
  enabled?: boolean;
}

export interface UseDraftPersistenceReturn {
  saveDraft: () => void;
  loadDraft: () => WizardFormData | null;
  clearDraft: () => void;
  hasDraft: boolean;
  lastSaved: Date | null;
}

export function useDraftPersistence({
  formData,
  enabled = true,
}: UseDraftPersistenceParams): UseDraftPersistenceReturn {
  const [lastSaved, setLastSaved] = useState<Date | null>(null);
  const [hasDraft, setHasDraft] = useState(false);
  const autoSaveTimerRef = useRef<NodeJS.Timeout>();

  const saveDraft = useCallback(() => {
    if (!enabled || typeof window === 'undefined') {
      return;
    }

    // Don't save completely empty drafts
    if (!formData.title && !formData.description) {
      return;
    }

    const draft = {
      data: formData,
      timestamp: Date.now(),
    };

    try {
      localStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
      setLastSaved(new Date());
      setHasDraft(true);
    } catch (error) {
      console.error('Failed to save draft:', error);
    }
  }, [formData, enabled]);

  const loadDraft = useCallback((): WizardFormData | null => {
    if (typeof window === 'undefined') {
      return null;
    }

    try {
      const stored = localStorage.getItem(DRAFT_KEY);
      if (!stored) {
        return null;
      }

      const draft = JSON.parse(stored);
      return draft.data;
    } catch (error) {
      console.error('Failed to load draft:', error);
      return null;
    }
  }, []);

  const clearDraft = useCallback(() => {
    if (typeof window === 'undefined') {
      return;
    }

    try {
      localStorage.removeItem(DRAFT_KEY);
      setHasDraft(false);
      setLastSaved(null);
    } catch (error) {
      console.error('Failed to clear draft:', error);
    }
  }, []);

  // Check if draft exists on mount
  useEffect(() => {
    const draft = loadDraft();
    setHasDraft(!!draft);

    if (draft) {
      try {
        const stored = localStorage.getItem(DRAFT_KEY);
        if (stored) {
          const parsed = JSON.parse(stored);
          setLastSaved(new Date(parsed.timestamp));
        }
      } catch (error) {
        console.error('Failed to parse draft timestamp:', error);
      }
    }
  }, [loadDraft]);

  // Auto-save effect
  useEffect(() => {
    if (!enabled) {
      return;
    }

    // Save immediately when formData changes
    saveDraft();

    // Set up interval for periodic auto-save
    autoSaveTimerRef.current = setInterval(saveDraft, AUTO_SAVE_INTERVAL);

    return () => {
      if (autoSaveTimerRef.current) {
        clearInterval(autoSaveTimerRef.current);
      }
    };
  }, [enabled, saveDraft]);

  return {
    saveDraft,
    loadDraft,
    clearDraft,
    hasDraft,
    lastSaved,
  };
}
```

3. **Validation Hook** (Debounced validation):
```typescript
export interface UseWizardValidationReturn {
  validationState: Record<number, ValidationResult>;
  validateStep: (step: number) => Promise<boolean>;
  validateAllSteps: () => Promise<boolean>;
  clearValidation: (step: number) => void;
}

export function useWizardValidation(
  formData: WizardFormData
): UseWizardValidationReturn {
  const [validationState, setValidationState] = useState<
    Record<number, ValidationResult>
  >({});

  // Debounced validation to avoid excessive validation calls
  const debouncedValidation = useMemo(
    () =>
      debounce((step: number, data: WizardFormData) => {
        const result = validateWizardStep(step, data);
        setValidationState((prev) => ({
          ...prev,
          [step]: result,
        }));
      }, 300),
    []
  );

  // Validate specific step
  const validateStep = useCallback(
    async (step: number): Promise<boolean> => {
      const result = validateWizardStep(step, formData);
      setValidationState((prev) => ({
        ...prev,
        [step]: result,
      }));
      return result.isValid;
    },
    [formData]
  );

  // Validate all steps
  const validateAllSteps = useCallback(async (): Promise<boolean> => {
    const results: Record<number, ValidationResult> = {};
    let allValid = true;

    for (let step = 1; step <= 5; step++) {
      const result = validateWizardStep(step, formData);
      results[step] = result;
      if (!result.isValid) {
        allValid = false;
      }
    }

    setValidationState(results);
    return allValid;
  }, [formData]);

  // Clear validation for specific step
  const clearValidation = useCallback((step: number) => {
    setValidationState((prev) => {
      const newState = { ...prev };
      delete newState[step];
      return newState;
    });
  }, []);

  // Auto-validate on form data changes (debounced)
  useEffect(() => {
    // Validate current step based on which fields are filled
    const currentStep = determineCurrentStep(formData);
    if (currentStep > 0) {
      debouncedValidation(currentStep, formData);
    }
  }, [formData, debouncedValidation]);

  return {
    validationState,
    validateStep,
    validateAllSteps,
    clearValidation,
  };
}

// Helper to determine current step based on filled data
function determineCurrentStep(formData: WizardFormData): number {
  if (!formData.title) return 1;
  if (!formData.contentAreaIds || formData.contentAreaIds.length === 0) return 2;
  if (!formData.hostId) return 3;
  if (!formData.publicationSchedule) return 4;
  return 5;
}
```

4. **API Integration Hook** (usePodcastCreation):
```typescript
export interface UsePodcastCreationReturn {
  createPodcast: (request: PodcastCreateRequest) => Promise<PodcastResponse | null>;
  isCreating: boolean;
  error: string | null;
  clearError: () => void;
}

export function usePodcastCreation(): UsePodcastCreationReturn {
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const apiClient = useMemo(() => new PodcastWizardAPI(), []);

  const createPodcast = useCallback(
    async (request: PodcastCreateRequest): Promise<PodcastResponse | null> => {
      setIsCreating(true);
      setError(null);

      try {
        const response = await apiClient.createPodcast(request);
        return response;
      } catch (err) {
        const errorMessage =
          err instanceof APIError
            ? err.message
            : 'An unexpected error occurred';
        setError(errorMessage);
        return null;
      } finally {
        setIsCreating(false);
      }
    },
    [apiClient]
  );

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    createPodcast,
    isCreating,
    error,
    clearError,
  };
}
```

**Phase 3 Completion Checklist**:
- [ ] Main orchestrator hook (useWizard) implemented
- [ ] Form state hook with useReducer optimization
- [ ] Navigation hook with step tracking
- [ ] Validation hook with debouncing (300ms)
- [ ] Draft persistence with 30-second auto-save
- [ ] API integration hook with error handling
- [ ] All hooks tested with React Hooks Testing Library
- [ ] Hook tests pass with ≥95% coverage
- [ ] No memory leaks (cleanup functions in useEffect)
- [ ] All hooks properly memoized (useCallback, useMemo)

---

### Phase 4: Comprehensive Testing (Estimated: 4 hours)

**Objectives**:
1. Write E2E tests with Playwright
2. Write integration tests with Vitest + RTL
3. Set up MSW for API mocking
4. Implement contract tests with Pact
5. Add accessibility tests with axe-core
6. Add performance tests with Lighthouse
7. Add visual regression tests

**Deliverables**:
- `frontend/tests/e2e/wizard/**/*.spec.ts` - E2E tests
- `frontend/tests/integration/wizard/**/*.test.tsx` - Integration tests
- `frontend/tests/mocks/handlers.ts` - MSW handlers
- `frontend/tests/contracts/wizard.pact.test.ts` - Contract tests
- `frontend/tests/accessibility/wizard.a11y.test.ts` - Accessibility tests
- `frontend/tests/performance/wizard.perf.test.ts` - Performance tests
- `playwright.config.ts` - Playwright configuration
- `vitest.config.ts` - Vitest configuration

**TDD Workflow for E2E Tests**:
```typescript
// 🔴 RED: Write failing E2E test first
import { test, expect } from '@playwright/test';
import { WizardPage } from '../pages/WizardPage';

test.describe('Podcast Creation Wizard', () => {
  test('should complete wizard with all required fields', async ({ page }) => {
    const wizardPage = new WizardPage(page);

    await wizardPage.goto();

    // Step 1: Basic Info
    await wizardPage.fillBasicInfo({
      title: 'Tech News Daily',
      description: 'Daily technology news podcast',
      language: 'en',
      category: 'Technology',
      keywords: 'technology, AI, software',
    });

    await wizardPage.uploadCoverImage('tests/fixtures/cover.jpg');
    await wizardPage.clickNext();

    // Step 2: Content Areas
    await wizardPage.selectContentAreas(['Technology', 'Science']);
    await wizardPage.clickNext();

    // Step 3: Casters
    await wizardPage.selectHost('Alex Chen');
    await wizardPage.selectGuests(['Jordan Lee', 'Sam Patel']);
    await wizardPage.clickNext();

    // Step 4: Episode Config
    await wizardPage.selectSchedule({
      frequency: 'daily',
      time: '08:00',
      timezone: 'America/New_York',
    });

    await wizardPage.configureSegmentMix({
      totalDuration: 30,
      segments: {
        intro: { enabled: true, duration: 2 },
        news: { enabled: true, duration: 10 },
        topics: { enabled: true, duration: 15 },
        outro: { enabled: true, duration: 1 },
      },
    });

    await wizardPage.clickNext();

    // Step 5: Review
    await wizardPage.verifyReviewData({
      title: 'Tech News Daily',
      host: 'Alex Chen',
      schedule: 'Daily at 8:00 AM EST',
    });

    // Submit
    await wizardPage.clickSubmit();

    // Verify success
    await expect(page).toHaveURL(/\/podcasts\/\d+/);
    await expect(
      page.locator('text=Podcast created successfully')
    ).toBeVisible();
  });
});

// 🟢 GREEN: Implement components to pass test
// (Components already implemented in Phase 2)

// 🔵 REFACTOR: Add Page Object Model for better test organization
export class WizardPage {
  constructor(public readonly page: Page) {}

  async goto() {
    await this.page.goto('/podcasts/new');
    await this.page.waitForLoadState('networkidle');
  }

  async fillBasicInfo(data: {
    title: string;
    description: string;
    language: string;
    category: string;
    keywords: string;
  }) {
    await this.page.fill('input[name="title"]', data.title);
    await this.page.fill('textarea[name="description"]', data.description);
    await this.page.selectOption('select[name="language"]', data.language);
    await this.page.selectOption('select[name="category"]', data.category);
    await this.page.fill('input[name="keywords"]', data.keywords);
  }

  async uploadCoverImage(filePath: string) {
    const fileInput = this.page.locator('input[type="file"]');
    await fileInput.setInputFiles(filePath);
    await this.page.waitForSelector('img[alt="Cover preview"]', {
      state: 'visible',
    });
  }

  async clickNext() {
    await this.page.click('button:has-text("Next")');
    await this.page.waitForLoadState('networkidle');
  }

  async selectContentAreas(areas: string[]) {
    for (const area of areas) {
      await this.page.click(`label:has-text("${area}")`);
    }
  }

  async selectHost(name: string) {
    await this.page.click(`label:has-text("${name}")`);
  }

  async selectGuests(names: string[]) {
    for (const name of names) {
      await this.page.click(`input[type="checkbox"] + label:has-text("${name}")`);
    }
  }

  async selectSchedule(data: {
    frequency: string;
    time: string;
    timezone: string;
  }) {
    await this.page.selectOption('select[name="frequency"]', data.frequency);
    await this.page.fill('input[type="time"]', data.time);
    await this.page.selectOption('select[name="timezone"]', data.timezone);
  }

  async configureSegmentMix(config: {
    totalDuration: number;
    segments: Record<string, { enabled: boolean; duration: number }>;
  }) {
    await this.page.fill(
      'input[name="totalDuration"]',
      config.totalDuration.toString()
    );

    for (const [type, settings] of Object.entries(config.segments)) {
      if (settings.enabled) {
        await this.page.check(`input[name="${type}.enabled"]`);
        await this.page.fill(
          `input[name="${type}.duration"]`,
          settings.duration.toString()
        );
      }
    }
  }

  async verifyReviewData(expected: {
    title: string;
    host: string;
    schedule: string;
  }) {
    await expect(this.page.locator('text=' + expected.title)).toBeVisible();
    await expect(this.page.locator('text=' + expected.host)).toBeVisible();
    await expect(this.page.locator('text=' + expected.schedule)).toBeVisible();
  }

  async clickSubmit() {
    await this.page.click('button:has-text("Create Podcast")');
  }
}
```

**Critical Testing Details**:

1. **MSW Mock Handlers** (API Mocking):
```typescript
// frontend/tests/mocks/handlers.ts
import { rest } from 'msw';

export const handlers = [
  // GET /api/v1/content-areas
  rest.get('/api/v1/content-areas', (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json([
        {
          id: 1,
          name: 'Technology',
          slug: 'technology',
          description: 'Technology and software news',
          createdAt: '2025-01-01T00:00:00Z',
        },
        {
          id: 2,
          name: 'Science',
          slug: 'science',
          description: 'Scientific discoveries and research',
          createdAt: '2025-01-01T00:00:00Z',
        },
      ])
    );
  }),

  // GET /api/v1/casters
  rest.get('/api/v1/casters', (req, res, ctx) => {
    const contentAreaIds = req.url.searchParams.get('contentAreaIds');

    return res(
      ctx.status(200),
      ctx.json([
        {
          id: 1,
          name: 'Alex Chen',
          role: 'host',
          voiceId: 'voice_001',
          personality: 'Professional and engaging',
          expertise: ['Technology', 'AI'],
          isActive: true,
        },
        {
          id: 2,
          name: 'Jordan Lee',
          role: 'guest',
          voiceId: 'voice_002',
          personality: 'Technical and detailed',
          expertise: ['Technology', 'Software'],
          isActive: true,
        },
      ])
    );
  }),

  // POST /api/v1/podcasts
  rest.post('/api/v1/podcasts', async (req, res, ctx) => {
    const body = await req.json();

    // Validate request body
    if (!body.title || !body.hostId) {
      return res(
        ctx.status(422),
        ctx.json({
          detail: 'Validation error',
          errors: [
            { field: 'title', message: 'Title is required' },
            { field: 'hostId', message: 'Host ID is required' },
          ],
        })
      );
    }

    // Success response
    return res(
      ctx.status(201),
      ctx.json({
        id: 123,
        ...body,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      })
    );
  }),

  // POST /api/v1/upload/image
  rest.post('/api/v1/upload/image', (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        url: 'https://example.com/uploads/cover_123.jpg',
      })
    );
  }),
];

// frontend/tests/mocks/server.ts
import { setupServer } from 'msw/node';
import { handlers } from './handlers';

export const server = setupServer(...handlers);

// frontend/tests/setup.ts
import { beforeAll, afterEach, afterAll } from 'vitest';
import { server } from './mocks/server';

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

2. **Contract Tests** (Pact):
```typescript
// frontend/tests/contracts/wizard.pact.test.ts
import { PactV3, MatchersV3 } from '@pact-foundation/pact';
import { PodcastWizardAPI } from '@/lib/api/podcast-wizard';

const { like, eachLike, iso8601DateTime } = MatchersV3;

const provider = new PactV3({
  consumer: 'PodcastWizardFrontend',
  provider: 'PodcastBackendAPI',
  dir: './pacts',
});

describe('Podcast Creation API Contract', () => {
  it('should create podcast with valid request', () => {
    provider
      .given('content areas and casters exist')
      .uponReceiving('a request to create podcast')
      .withRequest({
        method: 'POST',
        path: '/api/v1/podcasts',
        headers: {
          'Content-Type': 'application/json',
        },
        body: {
          title: 'Tech News Daily',
          description: 'Daily technology news podcast',
          language: 'en',
          category: 'Technology',
          topicKeywords: ['technology', 'AI'],
          contentAreaIds: [1, 2],
          hostId: 1,
          guestIds: [2, 3],
          publicationSchedule: {
            frequency: 'daily',
            timeOfDay: '08:00',
            timezone: 'America/New_York',
          },
          segmentMix: {
            totalTargetDuration: 30,
            introSegment: {
              enabled: true,
              targetDuration: 2,
            },
            topicSegments: [
              {
                enabled: true,
                targetDuration: 15,
              },
            ],
          },
        },
      })
      .willRespondWith({
        status: 201,
        headers: {
          'Content-Type': 'application/json',
        },
        body: like({
          id: 123,
          title: 'Tech News Daily',
          description: 'Daily technology news podcast',
          language: 'en',
          category: 'Technology',
          topicKeywords: ['technology', 'AI'],
          contentAreaIds: [1, 2],
          hostId: 1,
          guestIds: [2, 3],
          publicationSchedule: {
            frequency: 'daily',
            timeOfDay: '08:00',
            timezone: 'America/New_York',
          },
          segmentMix: {
            totalTargetDuration: 30,
            introSegment: {
              enabled: true,
              targetDuration: 2,
            },
            topicSegments: [
              {
                enabled: true,
                targetDuration: 15,
              },
            ],
          },
          createdAt: iso8601DateTime(),
          updatedAt: iso8601DateTime(),
        }),
      });

    return provider.executeTest(async (mockServer) => {
      const api = new PodcastWizardAPI(mockServer.url);
      const response = await api.createPodcast({
        title: 'Tech News Daily',
        description: 'Daily technology news podcast',
        language: 'en',
        category: 'Technology',
        topicKeywords: ['technology', 'AI'],
        contentAreaIds: [1, 2],
        hostId: 1,
        guestIds: [2, 3],
        publicationSchedule: {
          frequency: 'daily',
          timeOfDay: '08:00',
          timezone: 'America/New_York',
        },
        segmentMix: {
          totalTargetDuration: 30,
          introSegment: {
            enabled: true,
            targetDuration: 2,
          },
          topicSegments: [
            {
              enabled: true,
              targetDuration: 15,
            },
          ],
        },
      });

      expect(response.id).toBe(123);
      expect(response.title).toBe('Tech News Daily');
    });
  });
});
```

3. **Accessibility Tests** (axe-core):
```typescript
// frontend/tests/accessibility/wizard.a11y.test.ts
import { test, expect } from '@playwright/test';
import { injectAxe, checkA11y } from 'axe-playwright';

test.describe('Wizard Accessibility', () => {
  test('Step 1: Basic Info should have no accessibility violations', async ({ page }) => {
    await page.goto('/podcasts/new');
    await injectAxe(page);

    await checkA11y(page, null, {
      detailedReport: true,
      detailedReportOptions: {
        html: true,
      },
    });
  });

  test('Form inputs should have proper labels', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Check all inputs have associated labels
    const inputs = await page.locator('input, select, textarea').all();
    for (const input of inputs) {
      const id = await input.getAttribute('id');
      if (id) {
        const label = page.locator(`label[for="${id}"]`);
        await expect(label).toBeVisible();
      }
    }
  });

  test('Error messages should be announced to screen readers', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Submit without filling required fields
    await page.click('button:has-text("Next")');

    // Check error has role="alert"
    const error = page.locator('[role="alert"]').first();
    await expect(error).toBeVisible();
  });

  test('Keyboard navigation should work for all interactive elements', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Tab through all interactive elements
    const interactiveElements = await page
      .locator('button, input, select, textarea, a[href]')
      .all();

    for (let i = 0; i < interactiveElements.length; i++) {
      await page.keyboard.press('Tab');
      const focused = await page.evaluate(() => document.activeElement?.tagName);
      expect(['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA', 'A']).toContain(focused);
    }
  });
});
```

4. **Performance Tests** (Lighthouse):
```typescript
// frontend/tests/performance/wizard.perf.test.ts
import { test, expect } from '@playwright/test';
import { playAudit } from 'playwright-lighthouse';

test.describe('Wizard Performance', () => {
  test('should meet Lighthouse performance thresholds', async ({ page, browserName }) => {
    test.skip(browserName !== 'chromium', 'Lighthouse only works in Chromium');

    await page.goto('/podcasts/new');

    await playAudit({
      page,
      thresholds: {
        performance: 90,
        accessibility: 95,
        'best-practices': 90,
        seo: 80,
      },
      port: 9222,
    });
  });

  test('should load wizard page within 2 seconds', async ({ page }) => {
    const start = Date.now();
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');
    const loadTime = Date.now() - start;

    expect(loadTime).toBeLessThan(2000);
  });

  test('should render step transitions smoothly', async ({ page }) => {
    await page.goto('/podcasts/new');

    await page.fill('input[name="title"]', 'Test Podcast');
    await page.fill('textarea[name="description"]', 'Test Description');

    const start = Date.now();
    await page.click('button:has-text("Next")');
    await page.waitForSelector('h2:has-text("Content Areas")');
    const transitionTime = Date.now() - start;

    expect(transitionTime).toBeLessThan(500);
  });
});
```

5. **Visual Regression Tests**:
```typescript
// frontend/tests/visual/wizard.visual.test.ts
import { test, expect } from '@playwright/test';

test.describe('Wizard Visual Regression', () => {
  test('Step 1 should match snapshot', async ({ page }) => {
    await page.goto('/podcasts/new');
    await expect(page).toHaveScreenshot('step1-basic-info.png', {
      fullPage: true,
    });
  });

  test('Step 3 with selected casters should match snapshot', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Navigate to step 3
    await page.fill('input[name="title"]', 'Test Podcast');
    await page.click('button:has-text("Next")');
    await page.click('label:has-text("Technology")');
    await page.click('button:has-text("Next")');

    // Select casters
    await page.click('label:has-text("Alex Chen")');
    await page.click('label:has-text("Jordan Lee")');

    await expect(page).toHaveScreenshot('step3-casters-selected.png', {
      fullPage: true,
    });
  });

  test('Validation errors should match snapshot', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Trigger validation errors
    await page.click('button:has-text("Next")');

    await expect(page).toHaveScreenshot('step1-validation-errors.png', {
      fullPage: true,
    });
  });
});
```

**Phase 4 Completion Checklist**:
- [ ] E2E tests cover all happy paths (Playwright)
- [ ] E2E tests cover error scenarios
- [ ] Integration tests for all hooks (Vitest + React Hooks Testing Library)
- [ ] MSW handlers for all API endpoints
- [ ] Contract tests with Pact
- [ ] Accessibility tests with axe-core (WCAG 2.1 AA)
- [ ] Performance tests with Lighthouse (≥90 score)
- [ ] Visual regression tests with Playwright snapshots
- [ ] All tests pass in CI/CD pipeline
- [ ] Coverage ≥95% for unit tests, ≥90% for integration tests

---

## Quality Standards

### Test Coverage Requirements

**Unit Tests** (≥95% coverage):
- All validation functions
- All utility functions (ISO 8601 conversions)
- All custom hooks
- All pure functions

**Integration Tests** (≥90% coverage):
- Component interactions
- Form submission flows
- Draft persistence
- API error handling

**E2E Tests** (Critical paths):
- Complete wizard flow (all steps)
- Draft save and restore
- Validation error recovery
- Cross-browser compatibility (Chrome, Firefox, Safari)

### Code Quality Checklist

Before marking any phase complete:

- [ ] All tests pass: `npm test`
- [ ] Coverage meets requirements: `npm run test:coverage`
- [ ] No TypeScript errors: `npm run type-check`
- [ ] No linting errors: `npm run lint`
- [ ] No formatting issues: `npm run format:check`
- [ ] Accessibility checks pass: `npm run test:a11y`
- [ ] Performance tests pass: `npm run test:perf`
- [ ] Visual regression tests pass: `npm run test:visual`
- [ ] All components have proper prop types
- [ ] All functions have JSDoc comments
- [ ] No console.log or debugging code
- [ ] No TODO comments in code
- [ ] No placeholder implementations
- [ ] No disabled tests

### TypeScript Standards

```typescript
// ✅ CORRECT: Strict type safety
interface WizardStepProps {
  data: WizardFormData;
  onChange: (updates: Partial<WizardFormData>) => void;
  validationErrors?: Record<string, string>;
}

export function WizardStep({ data, onChange, validationErrors }: WizardStepProps) {
  // Implementation
}

// ❌ WRONG: Using 'any'
export function WizardStep({ data, onChange }: any) {
  // Implementation
}

// ✅ CORRECT: Proper error typing
class APIError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public details?: unknown
  ) {
    super(message);
    this.name = 'APIError';
  }
}

// ❌ WRONG: Catching without typing
catch (error) {
  console.error(error); // error is 'unknown'
}
```

### Accessibility Standards

All components must meet **WCAG 2.1 AA** requirements:

1. **Keyboard Navigation**:
   - All interactive elements focusable
   - Tab order logical
   - Focus visible
   - Escape key closes modals/dialogs

2. **Screen Reader Support**:
   - All inputs have labels
   - Error messages announced with role="alert"
   - Loading states announced with aria-live
   - Progress indicators have aria-valuenow

3. **Color Contrast**:
   - Text: ≥4.5:1 contrast ratio
   - Large text: ≥3:1 contrast ratio
   - UI components: ≥3:1 contrast ratio

4. **Forms**:
   - Labels associated with inputs (for/id)
   - Required fields indicated (aria-required)
   - Error messages associated (aria-describedby)
   - Input validation states (aria-invalid)

---

## Progress Reporting

After completing each phase, provide a progress report in this format:

```markdown
## Phase [N] Completion Report

### ✅ Completed
- [List all completed deliverables with file paths]
- [Include test coverage percentages]

### 📊 Metrics
- **Files Created**: [count]
- **Lines of Code**: [count]
- **Test Coverage**: [percentage]
- **TypeScript Strict**: ✅ Passing
- **Linting**: ✅ No errors
- **Accessibility**: ✅ WCAG 2.1 AA compliant

### 🧪 Testing
- **Unit Tests**: [X passed, Y total]
- **Integration Tests**: [X passed, Y total]
- **E2E Tests**: [X passed, Y total]
- **Contract Tests**: [X passed, Y total]

### ⚠️ Issues Encountered
- [List any issues and how they were resolved]

### 📝 Notes
- [Any important notes or decisions made]

### ➡️ Next Phase
- [Brief description of next phase objectives]
```

---

## Critical Reminders

### Do's ✅

1. **Write tests FIRST** (Red-Green-Refactor)
2. **Use ISO 8601 for DayOfWeek** (1=Monday, 7=Sunday)
3. **Use field name `days`** (not `daysOfWeek`)
4. **Include `dayOfMonth` field** for monthly schedules
5. **Validate all 4 segment mix rules**
6. **Auto-save drafts every 30 seconds**
7. **Debounce validation by 300ms**
8. **Ensure WCAG 2.1 AA compliance**
9. **Use shadcn/ui components consistently**
10. **Keep components small and focused**
11. **Memoize expensive computations**
12. **Clean up effects and timers**
13. **Type everything strictly**
14. **Document complex logic with comments**
15. **Update docs as you progress**

### Don'ts ❌

1. **No TODO comments** in production code
2. **No placeholder implementations** (throw NotImplementedError)
3. **No disabled tests** in production
4. **No console.log** or debugging code
5. **No 'any' types** in TypeScript
6. **No skipping tests** to make builds pass
7. **No hardcoded values** (use constants)
8. **No tight coupling** between components
9. **No prop drilling** beyond 2 levels (use context)
10. **No direct DOM manipulation** (use React refs)
11. **No localStorage without error handling**
12. **No API calls without error handling**
13. **No form submissions without validation**
14. **No accessibility violations**
15. **No performance regressions**

---

## Implementation Start

You are now ready to begin implementation. Start with **Phase 1: TypeScript Types & API Client**.

**Your first task**:
1. Read all 5 design documents thoroughly
2. Create `frontend/lib/types/wizard.ts` with type definitions
3. Write tests for ISO 8601 DayOfWeek utilities (RED)
4. Implement ISO 8601 utilities (GREEN)
5. Refactor and optimize (BLUE)

Remember: **Tests first, implementation second, refactor third.**

Good luck! 🚀
