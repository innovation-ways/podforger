# DD-F004: Podcast Creation Wizard - Frontend Phase 4: Integration Tests

**Design Document**: DD-F004-Frontend-Phase4-Integration-Tests
**Version**: 1.0
**Date**: 2025-06-11
**Status**: Draft
**Related Documents**:
- DD-F004-Frontend-Phase1-Types-API.md (TypeScript types and API client)
- DD-F004-Frontend-Phase2-Wizard-Components.md (React components)
- DD-F004-Frontend-Phase3-Hooks-State.md (React hooks and state management)
- DD-F004-Backend-Phase3-API-Endpoints.md (Backend API specifications)

---

## Table of Contents

1. [Overview](#overview)
2. [Testing Strategy](#testing-strategy)
3. [E2E Tests](#e2e-tests)
4. [Integration Tests](#integration-tests)
5. [Contract Tests](#contract-tests)
6. [Performance Tests](#performance-tests)
7. [Accessibility Tests](#accessibility-tests)
8. [Visual Regression Tests](#visual-regression-tests)
9. [Test Infrastructure](#test-infrastructure)
10. [CI/CD Integration](#cicd-integration)
11. [Implementation Checklist](#implementation-checklist)

---

## Overview

### Purpose

This document specifies the comprehensive testing strategy for the podcast creation wizard, focusing on:

- **E2E Tests**: Complete user journeys through all 5 wizard steps
- **Integration Tests**: Component + Hook + API interactions
- **Contract Tests**: Frontend-Backend type alignment validation
- **Performance Tests**: Re-render counts, bundle size, load times
- **Accessibility Tests**: Keyboard navigation, screen readers, WCAG 2.1 AA compliance
- **Visual Regression Tests**: UI consistency across changes

### Testing Goals

1. **95%+ Coverage**: All critical paths tested with high coverage
2. **Fast Feedback**: Unit tests < 5s, integration tests < 30s, E2E tests < 3min
3. **Reliable**: No flaky tests, deterministic results
4. **Maintainable**: Clear test structure, minimal duplication
5. **Comprehensive**: Functional + Non-functional requirements covered

### Testing Tools

```json
{
  "unit": "Vitest + React Testing Library",
  "integration": "Vitest + MSW (Mock Service Worker)",
  "e2e": "Playwright",
  "accessibility": "axe-core + Playwright",
  "performance": "Vitest benchmark + Lighthouse",
  "visual": "Playwright snapshots + Percy",
  "contract": "Pact + TypeScript type checking"
}
```

---

## Testing Strategy

### Test Pyramid

```
         /\
        /  \  E2E Tests (10%)
       /____\  - Critical user journeys
      /      \  - Cross-browser validation
     /________\ Integration Tests (30%)
    /          \ - Component + Hook + API
   /____________\ - User interaction flows
  /              \
 /________________\ Unit Tests (60%)
                    - Individual functions
                    - Component logic
                    - Hook behavior
```

### Coverage Targets

| Test Type | Target Coverage | Max Duration | Priority |
|-----------|----------------|--------------|----------|
| Unit Tests | 95%+ | 5 seconds | High |
| Integration Tests | 90%+ | 30 seconds | High |
| E2E Tests | Critical paths | 3 minutes | Medium |
| Accessibility Tests | WCAG 2.1 AA | 1 minute | High |
| Performance Tests | Key metrics | 2 minutes | Medium |
| Visual Tests | Major UI components | 5 minutes | Low |

### Test Environment Setup

```typescript
// vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'html', 'lcov'],
      include: ['app/**/*.{ts,tsx}', 'components/**/*.{ts,tsx}', 'lib/**/*.{ts,tsx}'],
      exclude: ['**/*.test.{ts,tsx}', '**/*.spec.{ts,tsx}', '**/types.ts'],
      branches: 95,
      functions: 95,
      lines: 95,
      statements: 95,
    },
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './'),
    },
  },
});
```

```typescript
// tests/setup.ts
import '@testing-library/jest-dom';
import { cleanup } from '@testing-library/react';
import { afterEach, beforeAll, afterAll, vi } from 'vitest';
import { server } from './mocks/server';

// Mock Service Worker setup
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterAll(() => server.close());
afterEach(() => {
  server.resetHandlers();
  cleanup();
  vi.clearAllMocks();
  localStorage.clear();
});

// Mock window.matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock IntersectionObserver
global.IntersectionObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Mock ResizeObserver
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));
```

---

## E2E Tests

### Test Structure

```typescript
// tests/e2e/podcast-wizard/complete-flow.spec.ts
import { test, expect } from '@playwright/test';
import { PodcastWizardPage } from './page-objects/PodcastWizardPage';

test.describe('Podcast Creation Wizard - Complete Flow', () => {
  let wizardPage: PodcastWizardPage;

  test.beforeEach(async ({ page }) => {
    wizardPage = new PodcastWizardPage(page);
    await wizardPage.goto();
  });

  test('should complete wizard with all required fields', async () => {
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
    await wizardPage.playVoiceSample('Alex Chen');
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
    await expect(wizardPage.page).toHaveURL(/\/podcasts\/\d+/);
    await expect(wizardPage.page.locator('text=Podcast created successfully')).toBeVisible();
  });

  test('should handle validation errors at each step', async () => {
    // Step 1: Try to proceed without filling required fields
    await wizardPage.clickNext();
    await expect(wizardPage.getErrorMessage('title')).toContainText('Title is required');
    await expect(wizardPage.getErrorMessage('description')).toContainText(
      'Description is required'
    );

    // Fill required fields and proceed
    await wizardPage.fillBasicInfo({
      title: 'Test Podcast',
      description: 'Test description',
      language: 'en',
    });
    await wizardPage.clickNext();

    // Step 2: Try to proceed without selecting content areas
    await wizardPage.clickNext();
    await expect(wizardPage.getErrorMessage('contentAreas')).toContainText(
      'Select at least one content area'
    );

    // Select content areas and proceed
    await wizardPage.selectContentAreas(['Technology']);
    await wizardPage.clickNext();

    // Step 3: Try to proceed without selecting casters
    await wizardPage.clickNext();
    await expect(wizardPage.getErrorMessage('host')).toContainText('Host is required');

    // Select host and proceed
    await wizardPage.selectHost('Alex Chen');
    await wizardPage.clickNext();

    // Step 4: Try to proceed with invalid segment mix
    await wizardPage.configureSegmentMix({
      totalDuration: 5,
      segments: {
        intro: { enabled: true, duration: 10 }, // Exceeds total
      },
    });
    await wizardPage.clickNext();
    await expect(wizardPage.getErrorMessage('segmentMix')).toContainText(
      'Content duration exceeds total duration'
    );
  });

  test('should allow navigation between steps', async () => {
    // Complete first 3 steps
    await wizardPage.fillBasicInfo({
      title: 'Test Podcast',
      description: 'Test',
      language: 'en',
    });
    await wizardPage.clickNext();

    await wizardPage.selectContentAreas(['Technology']);
    await wizardPage.clickNext();

    await wizardPage.selectHost('Alex Chen');
    await wizardPage.clickNext();

    // Navigate back to step 2
    await wizardPage.clickStepIndicator(2);
    await expect(wizardPage.page.locator('h2')).toContainText('Content Areas');

    // Verify data persisted
    await expect(wizardPage.getContentAreaCheckbox('Technology')).toBeChecked();

    // Navigate to step 4
    await wizardPage.clickStepIndicator(4);
    await expect(wizardPage.page.locator('h2')).toContainText('Episode Configuration');
  });

  test('should save and restore draft from localStorage', async () => {
    // Fill partial data
    await wizardPage.fillBasicInfo({
      title: 'Draft Podcast',
      description: 'Draft description',
      language: 'en',
    });

    // Wait for auto-save (30 seconds)
    await wizardPage.page.waitForTimeout(31000);

    // Reload page
    await wizardPage.page.reload();

    // Verify draft restored
    await expect(wizardPage.page.locator('text=Resume Draft')).toBeVisible();
    await wizardPage.page.locator('text=Resume Draft').click();

    await expect(wizardPage.getTitleInput()).toHaveValue('Draft Podcast');
    await expect(wizardPage.getDescriptionInput()).toHaveValue('Draft description');
  });

  test('should handle API errors gracefully', async () => {
    // Complete wizard
    await wizardPage.fillBasicInfo({
      title: 'Test Podcast',
      description: 'Test',
      language: 'en',
    });
    await wizardPage.uploadCoverImage('tests/fixtures/cover.jpg');
    await wizardPage.clickNext();

    await wizardPage.selectContentAreas(['Technology']);
    await wizardPage.clickNext();

    await wizardPage.selectHost('Alex Chen');
    await wizardPage.clickNext();

    await wizardPage.selectSchedule({
      frequency: 'daily',
      time: '08:00',
    });
    await wizardPage.clickNext();

    // Mock API error
    await wizardPage.page.route('**/api/v1/podcasts', (route) =>
      route.fulfill({
        status: 500,
        body: JSON.stringify({ detail: 'Internal server error' }),
      })
    );

    // Submit
    await wizardPage.clickSubmit();

    // Verify error displayed
    await expect(wizardPage.page.locator('text=Failed to create podcast')).toBeVisible();
    await expect(wizardPage.page.locator('text=Internal server error')).toBeVisible();

    // Verify stayed on review step
    await expect(wizardPage.page.locator('h2')).toContainText('Review');
  });

  test('should cancel wizard and discard data', async () => {
    // Fill some data
    await wizardPage.fillBasicInfo({
      title: 'Test Podcast',
      description: 'Test',
      language: 'en',
    });

    // Cancel
    await wizardPage.clickCancel();

    // Verify confirmation dialog
    await expect(wizardPage.page.locator('text=Discard changes?')).toBeVisible();
    await wizardPage.page.locator('button:has-text("Discard")').click();

    // Verify navigated away
    await expect(wizardPage.page).toHaveURL(/\/podcasts$/);

    // Verify draft cleared
    const draftExists = await wizardPage.page.evaluate(() => {
      return localStorage.getItem('podcast-wizard-draft') !== null;
    });
    expect(draftExists).toBe(false);
  });
});
```

### Page Object Model

```typescript
// tests/e2e/podcast-wizard/page-objects/PodcastWizardPage.ts
import { Page, Locator } from '@playwright/test';

export class PodcastWizardPage {
  readonly page: Page;

  constructor(page: Page) {
    this.page = page;
  }

  async goto() {
    await this.page.goto('/podcasts/new');
    await this.page.waitForLoadState('networkidle');
  }

  // Step 1: Basic Info
  getTitleInput(): Locator {
    return this.page.locator('input[name="title"]');
  }

  getDescriptionInput(): Locator {
    return this.page.locator('textarea[name="description"]');
  }

  getLanguageSelect(): Locator {
    return this.page.locator('select[name="language"]');
  }

  getCategorySelect(): Locator {
    return this.page.locator('select[name="category"]');
  }

  async fillBasicInfo(data: {
    title: string;
    description: string;
    language: string;
    category?: string;
    keywords?: string;
  }) {
    await this.getTitleInput().fill(data.title);
    await this.getDescriptionInput().fill(data.description);
    await this.getLanguageSelect().selectOption(data.language);

    if (data.category) {
      await this.getCategorySelect().selectOption(data.category);
    }

    if (data.keywords) {
      await this.page.locator('input[name="keywords"]').fill(data.keywords);
    }
  }

  async uploadCoverImage(filePath: string) {
    const fileInput = this.page.locator('input[type="file"][name="coverImage"]');
    await fileInput.setInputFiles(filePath);

    // Wait for upload to complete
    await this.page.waitForSelector('img[alt="Cover preview"]', { timeout: 5000 });
  }

  // Step 2: Content Areas
  getContentAreaCheckbox(name: string): Locator {
    return this.page.locator(`label:has-text("${name}") input[type="checkbox"]`);
  }

  async selectContentAreas(areas: string[]) {
    for (const area of areas) {
      await this.getContentAreaCheckbox(area).check();
    }
  }

  // Step 3: Casters
  async selectHost(name: string) {
    await this.page.locator(`[data-testid="caster-card-${name}"]`).click();
  }

  async selectGuests(names: string[]) {
    for (const name of names) {
      await this.page.locator(`[data-testid="caster-card-${name}"] input[type="checkbox"]`).check();
    }
  }

  async playVoiceSample(casterName: string) {
    const playButton = this.page.locator(
      `[data-testid="caster-card-${casterName}"] button[aria-label="Play voice sample"]`
    );
    await playButton.click();

    // Wait for audio to start playing
    await this.page.waitForTimeout(1000);
  }

  // Step 4: Episode Config
  async selectSchedule(schedule: {
    frequency: 'daily' | 'weekly' | 'monthly' | 'manual';
    time?: string;
    timezone?: string;
    dayOfWeek?: string;
  }) {
    await this.page.locator('select[name="schedule.frequency"]').selectOption(schedule.frequency);

    if (schedule.frequency !== 'manual' && schedule.time) {
      await this.page.locator('input[name="schedule.time"]').fill(schedule.time);
    }

    if (schedule.timezone) {
      await this.page.locator('select[name="schedule.timezone"]').selectOption(schedule.timezone);
    }

    if (schedule.frequency === 'weekly' && schedule.dayOfWeek) {
      await this.page.locator('select[name="schedule.dayOfWeek"]').selectOption(schedule.dayOfWeek);
    }
  }

  async configureSegmentMix(config: {
    totalDuration: number;
    segments: {
      intro?: { enabled: boolean; duration?: number };
      news?: { enabled: boolean; duration?: number };
      topics?: { enabled: boolean; duration?: number };
      outro?: { enabled: boolean; duration?: number };
    };
  }) {
    await this.page.locator('input[name="segmentMix.totalDuration"]').fill(String(config.totalDuration));

    for (const [segmentType, segmentConfig] of Object.entries(config.segments)) {
      const checkbox = this.page.locator(`input[name="segmentMix.segments.${segmentType}.enabled"]`);

      if (segmentConfig.enabled) {
        await checkbox.check();

        if (segmentConfig.duration !== undefined) {
          await this.page
            .locator(`input[name="segmentMix.segments.${segmentType}.duration"]`)
            .fill(String(segmentConfig.duration));
        }
      } else {
        await checkbox.uncheck();
      }
    }
  }

  // Step 5: Review
  async verifyReviewData(expected: { title?: string; host?: string; schedule?: string }) {
    if (expected.title) {
      await this.page.locator(`dt:has-text("Title") + dd:has-text("${expected.title}")`).waitFor();
    }

    if (expected.host) {
      await this.page.locator(`dt:has-text("Host") + dd:has-text("${expected.host}")`).waitFor();
    }

    if (expected.schedule) {
      await this.page.locator(`dt:has-text("Schedule") + dd:has-text("${expected.schedule}")`).waitFor();
    }
  }

  // Navigation
  async clickNext() {
    await this.page.locator('button:has-text("Next")').click();
    await this.page.waitForLoadState('networkidle');
  }

  async clickBack() {
    await this.page.locator('button:has-text("Back")').click();
  }

  async clickSubmit() {
    await this.page.locator('button:has-text("Create Podcast")').click();
  }

  async clickCancel() {
    await this.page.locator('button:has-text("Cancel")').click();
  }

  async clickStepIndicator(stepNumber: number) {
    await this.page.locator(`[data-testid="step-indicator-${stepNumber}"]`).click();
    await this.page.waitForLoadState('networkidle');
  }

  // Error handling
  getErrorMessage(fieldName: string): Locator {
    return this.page.locator(`[data-testid="error-${fieldName}"]`);
  }
}
```

### Cross-Browser Testing

```typescript
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: [
    ['html'],
    ['junit', { outputFile: 'test-results/junit.xml' }],
    ['json', { outputFile: 'test-results/results.json' }],
  ],
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
    {
      name: 'Mobile Safari',
      use: { ...devices['iPhone 12'] },
    },
  ],

  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
  },
});
```

---

## Integration Tests

### Component + Hook + API Integration

```typescript
// tests/integration/wizard/complete-wizard-flow.test.tsx
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PodcastCreationWizard } from '@/components/podcast-wizard/PodcastCreationWizard';
import { server } from '../../mocks/server';
import { rest } from 'msw';

describe('PodcastCreationWizard Integration', () => {
  const mockOnComplete = vi.fn();
  const mockOnCancel = vi.fn();
  const user = userEvent.setup();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('should complete wizard flow with API interactions', async () => {
    render(<PodcastCreationWizard onComplete={mockOnComplete} onCancel={mockOnCancel} />);

    // Step 1: Basic Info
    const titleInput = screen.getByLabelText(/title/i);
    const descriptionInput = screen.getByLabelText(/description/i);
    const languageSelect = screen.getByLabelText(/language/i);

    await user.type(titleInput, 'Tech News Daily');
    await user.type(descriptionInput, 'Daily technology news podcast');
    await user.selectOptions(languageSelect, 'en');

    // Upload cover image
    const file = new File(['cover'], 'cover.jpg', { type: 'image/jpeg' });
    const fileInput = screen.getByLabelText(/cover image/i);
    await user.upload(fileInput, file);

    // Wait for upload to complete
    await waitFor(() => {
      expect(screen.getByAltText(/cover preview/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 2: Content Areas (fetched from API)
    await waitFor(() => {
      expect(screen.getByText(/content areas/i)).toBeInTheDocument();
    });

    // Verify content areas loaded from API
    expect(screen.getByLabelText(/technology/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/science/i)).toBeInTheDocument();

    await user.click(screen.getByLabelText(/technology/i));
    await user.click(screen.getByLabelText(/science/i));
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 3: Casters (filtered by selected content areas)
    await waitFor(() => {
      expect(screen.getByText(/select host/i)).toBeInTheDocument();
    });

    // Verify casters filtered by content areas
    expect(screen.getByText(/alex chen/i)).toBeInTheDocument();
    expect(screen.getByText(/jordan lee/i)).toBeInTheDocument();

    // Select host
    await user.click(screen.getByTestId('caster-card-alex-chen'));

    // Select guests
    await user.click(screen.getByTestId('caster-card-jordan-lee').querySelector('input[type="checkbox"]')!);

    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 4: Episode Config
    await waitFor(() => {
      expect(screen.getByText(/episode configuration/i)).toBeInTheDocument();
    });

    // Configure schedule
    const frequencySelect = screen.getByLabelText(/frequency/i);
    await user.selectOptions(frequencySelect, 'daily');

    const timeInput = screen.getByLabelText(/time/i);
    await user.type(timeInput, '08:00');

    // Configure segment mix
    const totalDurationInput = screen.getByLabelText(/total duration/i);
    await user.clear(totalDurationInput);
    await user.type(totalDurationInput, '30');

    const introDurationInput = screen.getByLabelText(/intro duration/i);
    await user.clear(introDurationInput);
    await user.type(introDurationInput, '2');

    await user.click(screen.getByRole('button', { name: /next/i }));

    // Step 5: Review
    await waitFor(() => {
      expect(screen.getByText(/review/i)).toBeInTheDocument();
    });

    // Verify review data
    expect(screen.getByText(/tech news daily/i)).toBeInTheDocument();
    expect(screen.getByText(/alex chen/i)).toBeInTheDocument();
    expect(screen.getByText(/daily at 8:00 am/i)).toBeInTheDocument();

    // Submit
    await user.click(screen.getByRole('button', { name: /create podcast/i }));

    // Verify API called with correct data
    await waitFor(() => {
      expect(mockOnComplete).toHaveBeenCalledWith(expect.any(Number));
    });
  });

  it('should handle API errors during content area fetch', async () => {
    // Mock API error
    server.use(
      rest.get('/api/v1/content-areas', (req, res, ctx) => {
        return res(ctx.status(500), ctx.json({ detail: 'Server error' }));
      })
    );

    render(<PodcastCreationWizard onComplete={mockOnComplete} onCancel={mockOnCancel} />);

    // Complete step 1
    await user.type(screen.getByLabelText(/title/i), 'Test');
    await user.type(screen.getByLabelText(/description/i), 'Test');
    await user.selectOptions(screen.getByLabelText(/language/i), 'en');
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Verify error displayed
    await waitFor(() => {
      expect(screen.getByText(/failed to load content areas/i)).toBeInTheDocument();
    });

    // Verify retry button available
    expect(screen.getByRole('button', { name: /retry/i })).toBeInTheDocument();
  });

  it('should persist draft to localStorage during wizard flow', async () => {
    render(<PodcastCreationWizard onComplete={mockOnComplete} onCancel={mockOnCancel} />);

    // Fill basic info
    await user.type(screen.getByLabelText(/title/i), 'Draft Podcast');
    await user.type(screen.getByLabelText(/description/i), 'Draft description');

    // Wait for auto-save debounce (500ms)
    await waitFor(
      () => {
        const draft = localStorage.getItem('podcast-wizard-draft');
        expect(draft).not.toBeNull();
        const parsed = JSON.parse(draft!);
        expect(parsed.data.title).toBe('Draft Podcast');
      },
      { timeout: 1000 }
    );
  });

  it('should validate segment mix in real-time', async () => {
    render(<PodcastCreationWizard onComplete={mockOnComplete} onCancel={mockOnCancel} />);

    // Navigate to step 4
    await user.type(screen.getByLabelText(/title/i), 'Test');
    await user.type(screen.getByLabelText(/description/i), 'Test');
    await user.selectOptions(screen.getByLabelText(/language/i), 'en');
    await user.click(screen.getByRole('button', { name: /next/i }));

    await waitFor(() => screen.getByLabelText(/technology/i));
    await user.click(screen.getByLabelText(/technology/i));
    await user.click(screen.getByRole('button', { name: /next/i }));

    await waitFor(() => screen.getByTestId('caster-card-alex-chen'));
    await user.click(screen.getByTestId('caster-card-alex-chen'));
    await user.click(screen.getByRole('button', { name: /next/i }));

    // Now at step 4
    await waitFor(() => screen.getByLabelText(/total duration/i));

    // Set total duration to 10 minutes
    const totalDurationInput = screen.getByLabelText(/total duration/i);
    await user.clear(totalDurationInput);
    await user.type(totalDurationInput, '10');

    // Set intro duration to 15 minutes (exceeds total)
    const introDurationInput = screen.getByLabelText(/intro duration/i);
    await user.clear(introDurationInput);
    await user.type(introDurationInput, '15');

    // Wait for real-time validation
    await waitFor(() => {
      expect(screen.getByText(/content duration exceeds total/i)).toBeInTheDocument();
    });

    // Next button should be disabled
    expect(screen.getByRole('button', { name: /next/i })).toBeDisabled();
  });
});
```

### MSW Mock Handlers

```typescript
// tests/mocks/handlers.ts
import { rest } from 'msw';

export const handlers = [
  // Content Areas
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
        {
          id: 3,
          name: 'Business',
          slug: 'business',
          description: 'Business and finance news',
          createdAt: '2025-01-01T00:00:00Z',
        },
      ])
    );
  }),

  // Casters (filtered by content areas)
  rest.get('/api/v1/casters', (req, res, ctx) => {
    const contentAreaIds = req.url.searchParams.get('content_area_ids');

    const allCasters = [
      {
        id: 1,
        name: 'Alex Chen',
        bio: 'Technology journalist',
        voiceId: 'voice_alex',
        voiceSampleUrl: '/audio/alex-sample.mp3',
        personality: 'Professional, enthusiastic',
        contentAreaIds: [1, 2],
      },
      {
        id: 2,
        name: 'Jordan Lee',
        bio: 'Science communicator',
        voiceId: 'voice_jordan',
        voiceSampleUrl: '/audio/jordan-sample.mp3',
        personality: 'Curious, analytical',
        contentAreaIds: [2, 3],
      },
      {
        id: 3,
        name: 'Sam Patel',
        bio: 'Business analyst',
        voiceId: 'voice_sam',
        voiceSampleUrl: '/audio/sam-sample.mp3',
        personality: 'Insightful, strategic',
        contentAreaIds: [3],
      },
    ];

    if (contentAreaIds) {
      const ids = contentAreaIds.split(',').map(Number);
      const filtered = allCasters.filter((c) => c.contentAreaIds.some((id) => ids.includes(id)));
      return res(ctx.status(200), ctx.json(filtered));
    }

    return res(ctx.status(200), ctx.json(allCasters));
  }),

  // Create Podcast
  rest.post('/api/v1/podcasts', async (req, res, ctx) => {
    const body = await req.json();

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

  // Upload Cover Image
  rest.post('/api/v1/podcasts/:id/cover-image', async (req, res, ctx) => {
    const { id } = req.params;

    return res(
      ctx.status(200),
      ctx.json({
        coverImageUrl: `/images/podcasts/${id}/cover.jpg`,
      })
    );
  }),

  // Create Schedule
  rest.post('/api/v1/podcasts/:id/schedule', async (req, res, ctx) => {
    const { id } = req.params;
    const body = await req.json();

    return res(
      ctx.status(201),
      ctx.json({
        id: 456,
        podcastId: Number(id),
        ...body,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      })
    );
  }),
];
```

```typescript
// tests/mocks/server.ts
import { setupServer } from 'msw/node';
import { handlers } from './handlers';

export const server = setupServer(...handlers);
```

---

## Contract Tests

### Frontend-Backend Type Alignment

```typescript
// tests/contracts/api-schema-validation.test.ts
import { describe, it, expect } from 'vitest';
import { z } from 'zod';
import type {
  PodcastResponse,
  ContentAreaResponse,
  CasterResponse,
  ScheduleResponse,
} from '@/lib/api/types';

// Backend schemas (from OpenAPI spec or Pydantic models)
const BackendPodcastSchema = z.object({
  id: z.number(),
  title: z.string(),
  description: z.string(),
  language: z.string(),
  category: z.string().nullable(),
  explicitContent: z.boolean(),
  coverImageUrl: z.string().nullable(),
  keywords: z.array(z.string()),
  hostCasterId: z.number(),
  contentAreaIds: z.array(z.number()),
  createdAt: z.string().datetime(),
  updatedAt: z.string().datetime(),
});

const BackendContentAreaSchema = z.object({
  id: z.number(),
  name: z.string(),
  slug: z.string(),
  description: z.string().nullable(),
  createdAt: z.string().datetime(),
});

const BackendCasterSchema = z.object({
  id: z.number(),
  name: z.string(),
  bio: z.string().nullable(),
  voiceId: z.string(),
  voiceSampleUrl: z.string().nullable(),
  personality: z.string().nullable(),
  contentAreaIds: z.array(z.number()),
  createdAt: z.string().datetime(),
  updatedAt: z.string().datetime(),
});

const BackendScheduleSchema = z.object({
  id: z.number(),
  podcastId: z.number(),
  frequency: z.enum(['daily', 'weekly', 'monthly', 'manual']),
  dayOfWeek: z.number().nullable(),
  timeOfDay: z.string().nullable(),
  timezone: z.string(),
  nextRunAt: z.string().datetime().nullable(),
  isActive: z.boolean(),
  createdAt: z.string().datetime(),
  updatedAt: z.string().datetime(),
});

describe('API Contract Tests', () => {
  it('should validate PodcastResponse matches backend schema', () => {
    const mockBackendResponse = {
      id: 1,
      title: 'Tech News',
      description: 'Daily tech news',
      language: 'en',
      category: 'Technology',
      explicitContent: false,
      coverImageUrl: '/images/cover.jpg',
      keywords: ['tech', 'news'],
      hostCasterId: 1,
      contentAreaIds: [1, 2],
      createdAt: '2025-01-01T00:00:00Z',
      updatedAt: '2025-01-01T00:00:00Z',
    };

    // Validate backend schema
    const backendResult = BackendPodcastSchema.safeParse(mockBackendResponse);
    expect(backendResult.success).toBe(true);

    // Validate frontend type compatibility
    const frontendData: PodcastResponse = mockBackendResponse;
    expect(frontendData.id).toBe(1);
    expect(frontendData.title).toBe('Tech News');
  });

  it('should validate ContentAreaResponse matches backend schema', () => {
    const mockBackendResponse = {
      id: 1,
      name: 'Technology',
      slug: 'technology',
      description: 'Tech news',
      createdAt: '2025-01-01T00:00:00Z',
    };

    const backendResult = BackendContentAreaSchema.safeParse(mockBackendResponse);
    expect(backendResult.success).toBe(true);

    const frontendData: ContentAreaResponse = mockBackendResponse;
    expect(frontendData.name).toBe('Technology');
  });

  it('should validate CasterResponse matches backend schema', () => {
    const mockBackendResponse = {
      id: 1,
      name: 'Alex Chen',
      bio: 'Tech journalist',
      voiceId: 'voice_alex',
      voiceSampleUrl: '/audio/alex.mp3',
      personality: 'Professional',
      contentAreaIds: [1, 2],
      createdAt: '2025-01-01T00:00:00Z',
      updatedAt: '2025-01-01T00:00:00Z',
    };

    const backendResult = BackendCasterSchema.safeParse(mockBackendResponse);
    expect(backendResult.success).toBe(true);

    const frontendData: CasterResponse = mockBackendResponse;
    expect(frontendData.name).toBe('Alex Chen');
  });

  it('should validate ScheduleResponse matches backend schema', () => {
    const mockBackendResponse = {
      id: 1,
      podcastId: 1,
      frequency: 'daily' as const,
      dayOfWeek: null,
      timeOfDay: '08:00',
      timezone: 'America/New_York',
      nextRunAt: '2025-01-02T08:00:00Z',
      isActive: true,
      createdAt: '2025-01-01T00:00:00Z',
      updatedAt: '2025-01-01T00:00:00Z',
    };

    const backendResult = BackendScheduleSchema.safeParse(mockBackendResponse);
    expect(backendResult.success).toBe(true);

    const frontendData: ScheduleResponse = mockBackendResponse;
    expect(frontendData.frequency).toBe('daily');
  });

  it('should detect schema mismatches', () => {
    const invalidBackendResponse = {
      id: '1', // Should be number
      title: 'Test',
      description: 'Test',
      language: 'en',
      category: null,
      explicitContent: 'false', // Should be boolean
      coverImageUrl: null,
      keywords: ['test'],
      hostCasterId: 1,
      contentAreaIds: [1],
      createdAt: '2025-01-01T00:00:00Z',
      updatedAt: '2025-01-01T00:00:00Z',
    };

    const result = BackendPodcastSchema.safeParse(invalidBackendResponse);
    expect(result.success).toBe(false);

    if (!result.success) {
      expect(result.error.issues).toEqual(
        expect.arrayContaining([
          expect.objectContaining({
            path: ['id'],
            code: 'invalid_type',
          }),
          expect.objectContaining({
            path: ['explicitContent'],
            code: 'invalid_type',
          }),
        ])
      );
    }
  });
});
```

### Pact Contract Testing

```typescript
// tests/contracts/podcast-creation.pact.test.ts
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { Pact } from '@pact-foundation/pact';
import { podcastsApi } from '@/lib/api/endpoints';
import type { PodcastCreateRequest } from '@/lib/api/types';

describe('Podcast Creation Pact', () => {
  const provider = new Pact({
    consumer: 'PodforgerFrontend',
    provider: 'PodforgerBackend',
    port: 8080,
    log: './tests/contracts/logs/pact.log',
    dir: './tests/contracts/pacts',
  });

  beforeAll(async () => {
    await provider.setup();
  });

  afterAll(async () => {
    await provider.finalize();
  });

  it('should create a podcast with valid request', async () => {
    const request: PodcastCreateRequest = {
      title: 'Tech News Daily',
      description: 'Daily technology news podcast',
      language: 'en',
      category: 'Technology',
      explicitContent: false,
      keywords: ['technology', 'news'],
      hostCasterId: 1,
      guestCasterIds: [2, 3],
      contentAreaIds: [1, 2],
      segmentMix: {
        totalDurationMinutes: 30,
        segments: {
          intro: { enabled: true, durationMinutes: 2 },
          news: { enabled: true, durationMinutes: 10 },
          mainTransition: { enabled: true, durationMinutes: 1 },
          topic: { enabled: true, durationMinutes: 15 },
          outro: { enabled: true, durationMinutes: 1 },
        },
      },
    };

    await provider.addInteraction({
      state: 'casters 1, 2, 3 exist and content areas 1, 2 exist',
      uponReceiving: 'a request to create a podcast',
      withRequest: {
        method: 'POST',
        path: '/api/v1/podcasts',
        headers: {
          'Content-Type': 'application/json',
        },
        body: request,
      },
      willRespondWith: {
        status: 201,
        headers: {
          'Content-Type': 'application/json',
        },
        body: {
          id: 123,
          ...request,
          coverImageUrl: null,
          createdAt: '2025-01-01T00:00:00Z',
          updatedAt: '2025-01-01T00:00:00Z',
        },
      },
    });

    const response = await podcastsApi.create(request);

    expect(response.id).toBe(123);
    expect(response.title).toBe(request.title);

    await provider.verify();
  });

  it('should return 422 for invalid segment mix', async () => {
    const invalidRequest: PodcastCreateRequest = {
      title: 'Test Podcast',
      description: 'Test',
      language: 'en',
      category: null,
      explicitContent: false,
      keywords: [],
      hostCasterId: 1,
      guestCasterIds: [],
      contentAreaIds: [1],
      segmentMix: {
        totalDurationMinutes: 5,
        segments: {
          intro: { enabled: true, durationMinutes: 10 }, // Exceeds total
        },
      },
    };

    await provider.addInteraction({
      state: 'caster 1 and content area 1 exist',
      uponReceiving: 'a request with invalid segment mix',
      withRequest: {
        method: 'POST',
        path: '/api/v1/podcasts',
        headers: {
          'Content-Type': 'application/json',
        },
        body: invalidRequest,
      },
      willRespondWith: {
        status: 422,
        headers: {
          'Content-Type': 'application/json',
        },
        body: {
          detail: [
            {
              loc: ['body', 'segmentMix'],
              msg: 'Content duration exceeds total duration',
              type: 'value_error',
            },
          ],
        },
      },
    });

    await expect(podcastsApi.create(invalidRequest)).rejects.toThrow('Validation failed');

    await provider.verify();
  });
});
```

---

## Performance Tests

### Re-render Performance

```typescript
// tests/performance/wizard-renders.bench.ts
import { describe, bench } from 'vitest';
import { render } from '@testing-library/react';
import { PodcastCreationWizard } from '@/components/podcast-wizard/PodcastCreationWizard';

describe('Wizard Render Performance', () => {
  bench('initial render', () => {
    render(<PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />);
  });

  bench('render with initial data', () => {
    render(
      <PodcastCreationWizard
        onComplete={() => {}}
        onCancel={() => {}}
        initialData={{
          title: 'Test Podcast',
          description: 'Test description',
          language: 'en',
          selectedContentAreaIds: [1, 2],
          hostCasterId: 1,
          guestCasterIds: [2, 3],
        }}
      />
    );
  });

  bench('step navigation', () => {
    const { rerender } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    for (let i = 0; i < 5; i++) {
      rerender(<PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />);
    }
  });
});
```

### Hook Performance

```typescript
// tests/performance/hooks.bench.ts
import { describe, bench } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useWizardValidation } from '@/lib/hooks/useWizardValidation';
import type { WizardFormData } from '@/lib/types';

describe('Hook Performance', () => {
  const mockFormData: WizardFormData = {
    title: 'Test Podcast',
    description: 'Test description',
    language: 'en',
    category: null,
    explicitContent: false,
    keywords: ['test'],
    selectedContentAreaIds: [1, 2],
    hostCasterId: 1,
    guestCasterIds: [2, 3],
    schedule: {
      frequency: 'daily',
      dayOfWeek: null,
      timeOfDay: '08:00',
      timezone: 'America/New_York',
    },
    segmentMix: {
      totalDurationMinutes: 30,
      segments: {
        intro: { enabled: true, durationMinutes: 2 },
      },
    },
  };

  bench('useWizardValidation - validateStep', () => {
    const { result } = renderHook(() => useWizardValidation(mockFormData));

    act(() => {
      result.current.validateStep('basic-info');
    });
  });

  bench('useWizardValidation - validateAllSteps', async () => {
    const { result } = renderHook(() => useWizardValidation(mockFormData));

    await act(async () => {
      await result.current.validateAllSteps();
    });
  });
});
```

### Bundle Size Analysis

```typescript
// tests/performance/bundle-size.test.ts
import { describe, it, expect } from 'vitest';
import { analyzeMetafile } from 'esbuild';
import { build } from 'vite';
import fs from 'fs/promises';

describe('Bundle Size Analysis', () => {
  it('should keep wizard bundle under 100KB gzipped', async () => {
    const result = await build({
      build: {
        write: false,
        minify: true,
        rollupOptions: {
          input: 'components/podcast-wizard/PodcastCreationWizard.tsx',
        },
      },
    });

    const output = Array.isArray(result) ? result[0].output : result.output;
    const mainChunk = output.find((chunk) => chunk.type === 'chunk' && chunk.isEntry);

    if (!mainChunk || mainChunk.type !== 'chunk') {
      throw new Error('Main chunk not found');
    }

    const gzipSize = getGzipSize(mainChunk.code);
    expect(gzipSize).toBeLessThan(100 * 1024); // 100KB
  });

  it('should tree-shake unused components', async () => {
    const result = await build({
      build: {
        write: false,
        minify: false,
        rollupOptions: {
          input: 'components/podcast-wizard/PodcastCreationWizard.tsx',
        },
      },
    });

    const output = Array.isArray(result) ? result[0].output : result.output;
    const mainChunk = output.find((chunk) => chunk.type === 'chunk' && chunk.isEntry);

    if (!mainChunk || mainChunk.type !== 'chunk') {
      throw new Error('Main chunk not found');
    }

    // Verify unused steps are not included
    expect(mainChunk.code).not.toContain('UnusedStepComponent');
  });
});

function getGzipSize(code: string): number {
  const { gzipSync } = require('zlib');
  const buffer = Buffer.from(code, 'utf-8');
  const compressed = gzipSync(buffer);
  return compressed.length;
}
```

### Lighthouse Performance Testing

```typescript
// tests/performance/lighthouse.test.ts
import { describe, it, expect } from 'vitest';
import { chromium } from 'playwright';
import lighthouse from 'lighthouse';

describe('Lighthouse Performance', () => {
  it('should achieve performance score >= 90', async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage();

    await page.goto('http://localhost:3000/podcasts/new');

    const { lhr } = await lighthouse('http://localhost:3000/podcasts/new', {
      port: new URL(browser.wsEndpoint()).port,
      output: 'json',
      onlyCategories: ['performance'],
    });

    expect(lhr.categories.performance.score).toBeGreaterThanOrEqual(0.9);
    await browser.close();
  });

  it('should have FCP < 1.8s', async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage();

    await page.goto('http://localhost:3000/podcasts/new');

    const { lhr } = await lighthouse('http://localhost:3000/podcasts/new', {
      port: new URL(browser.wsEndpoint()).port,
      output: 'json',
    });

    const fcp = lhr.audits['first-contentful-paint'].numericValue;
    expect(fcp).toBeLessThan(1800); // 1.8 seconds

    await browser.close();
  });

  it('should have LCP < 2.5s', async () => {
    const browser = await chromium.launch();
    const page = await browser.newPage();

    await page.goto('http://localhost:3000/podcasts/new');

    const { lhr } = await lighthouse('http://localhost:3000/podcasts/new', {
      port: new URL(browser.wsEndpoint()).port,
      output: 'json',
    });

    const lcp = lhr.audits['largest-contentful-paint'].numericValue;
    expect(lcp).toBeLessThan(2500); // 2.5 seconds

    await browser.close();
  });
});
```

---

## Accessibility Tests

### axe-core Integration

```typescript
// tests/accessibility/wizard-a11y.test.tsx
import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import { axe, toHaveNoViolations } from 'jest-axe';
import { PodcastCreationWizard } from '@/components/podcast-wizard/PodcastCreationWizard';

expect.extend(toHaveNoViolations);

describe('Wizard Accessibility', () => {
  it('should have no accessibility violations on initial render', async () => {
    const { container } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('should have no violations on step 2 (content areas)', async () => {
    const { container, getByRole } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    // Navigate to step 2
    // (Fill basic info and click next - simplified for example)

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('should have no violations on step 3 (casters)', async () => {
    const { container } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    // Navigate to step 3

    const results = await axe(container);
    expect(results).toHaveNoViolations();
  });

  it('should have proper ARIA labels on form fields', () => {
    const { getByLabelText } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    expect(getByLabelText(/title/i)).toHaveAttribute('aria-required', 'true');
    expect(getByLabelText(/description/i)).toHaveAttribute('aria-required', 'true');
    expect(getByLabelText(/language/i)).toHaveAttribute('aria-required', 'true');
  });

  it('should announce validation errors to screen readers', async () => {
    const { getByRole, getByLabelText } = render(
      <PodcastCreationWizard onComplete={() => {}} onCancel={() => {}} />
    );

    const titleInput = getByLabelText(/title/i);
    const nextButton = getByRole('button', { name: /next/i });

    // Trigger validation error
    userEvent.click(nextButton);

    await waitFor(() => {
      const errorMessage = document.querySelector('[role="alert"]');
      expect(errorMessage).toBeInTheDocument();
      expect(errorMessage).toHaveTextContent(/title is required/i);
    });
  });
});
```

### Playwright Accessibility Tests

```typescript
// tests/e2e/accessibility/keyboard-navigation.spec.ts
import { test, expect } from '@playwright/test';
import { injectAxe, checkA11y } from 'axe-playwright';

test.describe('Keyboard Navigation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/podcasts/new');
    await injectAxe(page);
  });

  test('should navigate wizard using only keyboard', async ({ page }) => {
    // Tab through form fields
    await page.keyboard.press('Tab'); // Focus title input
    await page.keyboard.type('Test Podcast');

    await page.keyboard.press('Tab'); // Focus description
    await page.keyboard.type('Test description');

    await page.keyboard.press('Tab'); // Focus language select
    await page.keyboard.press('ArrowDown'); // Select option
    await page.keyboard.press('Enter');

    // Navigate to next step
    await page.keyboard.press('Tab'); // Focus next button
    await page.keyboard.press('Enter');

    // Verify step changed
    await expect(page.locator('h2')).toContainText('Content Areas');
  });

  test('should have visible focus indicators', async ({ page }) => {
    const titleInput = page.locator('input[name="title"]');
    await titleInput.focus();

    // Verify focus visible
    await expect(titleInput).toHaveCSS('outline-width', expect.not.stringMatching('0px'));
  });

  test('should trap focus in modal dialogs', async ({ page }) => {
    // Open cancel confirmation dialog
    await page.locator('button:has-text("Cancel")').click();

    // Tab through dialog elements
    await page.keyboard.press('Tab'); // Focus first element
    const firstFocused = await page.evaluate(() => document.activeElement?.textContent);

    // Tab to last element and back around
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    const lastFocused = await page.evaluate(() => document.activeElement?.textContent);

    await page.keyboard.press('Tab'); // Should wrap to first
    const wrappedFocused = await page.evaluate(() => document.activeElement?.textContent);

    expect(wrappedFocused).toBe(firstFocused);
  });

  test('should meet WCAG 2.1 AA standards', async ({ page }) => {
    await checkA11y(page, null, {
      detailedReport: true,
      detailedReportOptions: {
        html: true,
      },
    });
  });
});
```

### Screen Reader Testing

```typescript
// tests/e2e/accessibility/screen-reader.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Screen Reader Compatibility', () => {
  test('should announce step changes', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Complete step 1
    await page.fill('input[name="title"]', 'Test');
    await page.fill('textarea[name="description"]', 'Test');
    await page.selectOption('select[name="language"]', 'en');
    await page.click('button:has-text("Next")');

    // Verify ARIA live region updated
    const liveRegion = page.locator('[role="status"][aria-live="polite"]');
    await expect(liveRegion).toContainText('Step 2 of 5: Content Areas');
  });

  it('should provide descriptive button labels', async ({ page }) => {
    await page.goto('/podcasts/new');

    const nextButton = page.locator('button:has-text("Next")');
    await expect(nextButton).toHaveAttribute(
      'aria-label',
      'Continue to next step: Content Areas'
    );
  });

  test('should announce validation errors', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Submit without filling required fields
    await page.click('button:has-text("Next")');

    // Verify error announced
    const errorAlert = page.locator('[role="alert"]');
    await expect(errorAlert).toBeVisible();
    await expect(errorAlert).toContainText('Please fix the following errors');
  });

  test('should provide alt text for images', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Upload cover image
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles('tests/fixtures/cover.jpg');

    // Verify preview has alt text
    await expect(page.locator('img[alt="Cover image preview"]')).toBeVisible();
  });
});
```

---

## Visual Regression Tests

### Playwright Snapshots

```typescript
// tests/visual/wizard-snapshots.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Visual Regression Tests', () => {
  test('step 1 - basic info', async ({ page }) => {
    await page.goto('/podcasts/new');
    await expect(page).toHaveScreenshot('step1-empty.png');

    // Fill form
    await page.fill('input[name="title"]', 'Test Podcast');
    await page.fill('textarea[name="description"]', 'Test description');
    await expect(page).toHaveScreenshot('step1-filled.png');
  });

  test('step 2 - content areas', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Navigate to step 2
    await page.fill('input[name="title"]', 'Test');
    await page.fill('textarea[name="description"]', 'Test');
    await page.selectOption('select[name="language"]', 'en');
    await page.click('button:has-text("Next")');

    await expect(page).toHaveScreenshot('step2-empty.png');

    // Select content areas
    await page.check('label:has-text("Technology") input');
    await expect(page).toHaveScreenshot('step2-selected.png');
  });

  test('step 3 - casters', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Navigate to step 3
    // ... (navigation logic)

    await expect(page).toHaveScreenshot('step3-empty.png');

    // Select host
    await page.click('[data-testid="caster-card-alex-chen"]');
    await expect(page).toHaveScreenshot('step3-host-selected.png');
  });

  test('validation errors', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Trigger validation
    await page.click('button:has-text("Next")');

    await expect(page).toHaveScreenshot('validation-errors.png');
  });

  test('responsive design - mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/podcasts/new');

    await expect(page).toHaveScreenshot('mobile-step1.png');
  });

  test('responsive design - tablet', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('/podcasts/new');

    await expect(page).toHaveScreenshot('tablet-step1.png');
  });

  test('dark mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/podcasts/new');

    await expect(page).toHaveScreenshot('dark-mode-step1.png');
  });
});
```

### Percy Visual Testing

```typescript
// tests/visual/percy.spec.ts
import { test } from '@playwright/test';
import percySnapshot from '@percy/playwright';

test.describe('Percy Visual Tests', () => {
  test('wizard step 1', async ({ page }) => {
    await page.goto('/podcasts/new');
    await percySnapshot(page, 'Wizard - Step 1 (Empty)');

    await page.fill('input[name="title"]', 'Test Podcast');
    await page.fill('textarea[name="description"]', 'Test description');
    await percySnapshot(page, 'Wizard - Step 1 (Filled)');
  });

  test('wizard step 2', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Navigate to step 2
    await page.fill('input[name="title"]', 'Test');
    await page.fill('textarea[name="description"]', 'Test');
    await page.selectOption('select[name="language"]', 'en');
    await page.click('button:has-text("Next")');

    await percySnapshot(page, 'Wizard - Step 2 (Content Areas)');
  });

  test('error states', async ({ page }) => {
    await page.goto('/podcasts/new');
    await page.click('button:has-text("Next")');

    await percySnapshot(page, 'Wizard - Validation Errors');
  });

  test('responsive breakpoints', async ({ page }) => {
    await page.goto('/podcasts/new');

    // Test multiple viewports
    const viewports = [
      { name: 'Mobile', width: 375, height: 667 },
      { name: 'Tablet', width: 768, height: 1024 },
      { name: 'Desktop', width: 1280, height: 720 },
      { name: 'Wide', width: 1920, height: 1080 },
    ];

    for (const viewport of viewports) {
      await page.setViewportSize(viewport);
      await percySnapshot(page, `Wizard - Step 1 (${viewport.name})`);
    }
  });
});
```

---

## Test Infrastructure

### Test Utilities

```typescript
// tests/utils/test-utils.tsx
import { ReactElement } from 'react';
import { render, RenderOptions } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

// Create test query client with no retries
function createTestQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        cacheTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  });
}

interface AllTheProvidersProps {
  children: React.ReactNode;
}

function AllTheProviders({ children }: AllTheProvidersProps) {
  const queryClient = createTestQueryClient();

  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
}

function customRender(
  ui: ReactElement,
  options?: Omit<RenderOptions, 'wrapper'>
) {
  return render(ui, { wrapper: AllTheProviders, ...options });
}

export * from '@testing-library/react';
export { customRender as render };
```

### Test Data Factories

```typescript
// tests/factories/podcast-factory.ts
import type {
  PodcastResponse,
  ContentAreaResponse,
  CasterResponse,
  ScheduleResponse,
} from '@/lib/api/types';

let idCounter = 1;

export function createPodcast(overrides?: Partial<PodcastResponse>): PodcastResponse {
  const id = idCounter++;
  return {
    id,
    title: `Podcast ${id}`,
    description: `Description for podcast ${id}`,
    language: 'en',
    category: 'Technology',
    explicitContent: false,
    coverImageUrl: `/images/podcast-${id}.jpg`,
    keywords: ['test', 'podcast'],
    hostCasterId: 1,
    contentAreaIds: [1, 2],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides,
  };
}

export function createContentArea(
  overrides?: Partial<ContentAreaResponse>
): ContentAreaResponse {
  const id = idCounter++;
  const name = `Content Area ${id}`;
  return {
    id,
    name,
    slug: name.toLowerCase().replace(/ /g, '-'),
    description: `Description for ${name}`,
    createdAt: new Date().toISOString(),
    ...overrides,
  };
}

export function createCaster(overrides?: Partial<CasterResponse>): CasterResponse {
  const id = idCounter++;
  const name = `Caster ${id}`;
  return {
    id,
    name,
    bio: `Bio for ${name}`,
    voiceId: `voice_${id}`,
    voiceSampleUrl: `/audio/caster-${id}-sample.mp3`,
    personality: 'Professional',
    contentAreaIds: [1, 2],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides,
  };
}

export function createSchedule(overrides?: Partial<ScheduleResponse>): ScheduleResponse {
  const id = idCounter++;
  return {
    id,
    podcastId: 1,
    frequency: 'daily',
    dayOfWeek: null,
    timeOfDay: '08:00',
    timezone: 'America/New_York',
    nextRunAt: null,
    isActive: true,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    ...overrides,
  };
}
```

### Custom Matchers

```typescript
// tests/matchers/custom-matchers.ts
import { expect } from 'vitest';

interface CustomMatchers<R = unknown> {
  toHaveValidationError(fieldName: string): R;
  toHaveNoViolations(): R;
}

declare module 'vitest' {
  interface Assertion<T = any> extends CustomMatchers<T> {}
  interface AsymmetricMatchersContaining extends CustomMatchers {}
}

expect.extend({
  toHaveValidationError(received: HTMLElement, fieldName: string) {
    const errorElement = received.querySelector(`[data-testid="error-${fieldName}"]`);
    const pass = errorElement !== null && errorElement.textContent !== '';

    return {
      pass,
      message: () =>
        pass
          ? `expected not to have validation error for ${fieldName}`
          : `expected to have validation error for ${fieldName}`,
    };
  },

  async toHaveNoViolations(received: any) {
    const violations = received.violations || [];
    const pass = violations.length === 0;

    return {
      pass,
      message: () =>
        pass
          ? 'expected to have accessibility violations'
          : `expected no accessibility violations, but found ${violations.length}:\n${violations
              .map((v: any) => `- ${v.id}: ${v.description}`)
              .join('\n')}`,
    };
  },
});
```

---

## CI/CD Integration

### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  unit-tests:
    name: Unit Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run unit tests
        run: npm run test:unit

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage/lcov.info
          flags: unit

  integration-tests:
    name: Integration Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run integration tests
        run: npm run test:integration

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage/lcov.info
          flags: integration

  e2e-tests:
    name: E2E Tests
    runs-on: ubuntu-latest
    strategy:
      matrix:
        browser: [chromium, firefox, webkit]
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install --with-deps ${{ matrix.browser }}

      - name: Run E2E tests
        run: npm run test:e2e -- --project=${{ matrix.browser }}

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: playwright-results-${{ matrix.browser }}
          path: test-results/

  accessibility-tests:
    name: Accessibility Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install --with-deps chromium

      - name: Run accessibility tests
        run: npm run test:a11y

      - name: Upload axe results
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: axe-results
          path: test-results/axe/

  performance-tests:
    name: Performance Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run performance tests
        run: npm run test:perf

      - name: Upload Lighthouse results
        uses: actions/upload-artifact@v3
        with:
          name: lighthouse-results
          path: test-results/lighthouse/

  visual-tests:
    name: Visual Regression Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Install Playwright
        run: npx playwright install --with-deps chromium

      - name: Run visual tests
        run: npm run test:visual

      - name: Upload Percy snapshots
        run: npx percy upload test-results/visual/
        env:
          PERCY_TOKEN: ${{ secrets.PERCY_TOKEN }}

  contract-tests:
    name: Contract Tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run contract tests
        run: npm run test:contract

      - name: Publish Pacts
        run: npm run pact:publish
        env:
          PACT_BROKER_BASE_URL: ${{ secrets.PACT_BROKER_BASE_URL }}
          PACT_BROKER_TOKEN: ${{ secrets.PACT_BROKER_TOKEN }}
```

### Package.json Scripts

```json
{
  "scripts": {
    "test": "vitest run",
    "test:watch": "vitest",
    "test:unit": "vitest run --coverage --config vitest.config.ts",
    "test:integration": "vitest run tests/integration --coverage",
    "test:e2e": "playwright test",
    "test:e2e:headed": "playwright test --headed",
    "test:a11y": "playwright test tests/e2e/accessibility",
    "test:perf": "vitest bench tests/performance && playwright test tests/performance/lighthouse.test.ts",
    "test:visual": "playwright test tests/visual",
    "test:contract": "vitest run tests/contracts",
    "pact:publish": "pact-broker publish ./tests/contracts/pacts --consumer-app-version=$npm_package_version --tag=$BRANCH_NAME"
  }
}
```

---

## Implementation Checklist

### Phase 1: Test Infrastructure Setup (Week 1)

#### 1.1 Configure Test Frameworks
- [ ] Install Vitest, React Testing Library, Playwright
- [ ] Configure `vitest.config.ts` with coverage thresholds (95%+)
- [ ] Configure `playwright.config.ts` with cross-browser projects
- [ ] Set up `tests/setup.ts` with global test utilities
- [ ] Configure MSW for API mocking
- [ ] Install and configure axe-core for accessibility testing
- [ ] Set up Percy for visual regression testing

#### 1.2 Create Test Utilities
- [ ] Implement custom render function with providers (`tests/utils/test-utils.tsx`)
- [ ] Create test data factories (`tests/factories/`)
- [ ] Implement custom matchers (`tests/matchers/custom-matchers.ts`)
- [ ] Set up MSW handlers (`tests/mocks/handlers.ts`, `tests/mocks/server.ts`)
- [ ] Create Page Object Models for E2E tests (`tests/e2e/page-objects/`)

#### 1.3 CI/CD Integration
- [ ] Create GitHub Actions workflow (`.github/workflows/test.yml`)
- [ ] Configure Codecov for coverage reporting
- [ ] Set up Percy project and tokens
- [ ] Configure Pact Broker for contract tests
- [ ] Add required secrets to GitHub repository

**Acceptance Criteria**:
- All test frameworks installed and configured
- Test scripts executable locally
- CI/CD pipeline runs all test types
- Coverage reports generated and uploaded

---

### Phase 2: Unit Tests (Week 2)

#### 2.1 Hook Tests
- [ ] Test `usePodcastCreation` with success and error cases
- [ ] Test `useContentAreas` with loading, success, error states
- [ ] Test `useCasters` with filtering by content areas
- [ ] Test `useCoverImageUpload` with file validation
- [ ] Test `useWizardForm` with data updates
- [ ] Test `useDraftPersistence` with auto-save and restoration
- [ ] Test `useWizardValidation` for all 5 steps
- [ ] Test `useDebouncedValidation` with 500ms debounce
- [ ] Test `useWizardNavigation` with step transitions
- [ ] Test `useWizard` orchestrator integration

#### 2.2 Validation Function Tests
- [ ] Test `validateBasicInfo` with all field combinations
- [ ] Test `validateContentAreas` with min/max selection
- [ ] Test `validateCasters` with host and guest requirements
- [ ] Test `validateEpisodeConfig` with schedule validation
- [ ] Test `validateSegmentMix` with all 4 rules
- [ ] Test `validateReview` for completeness check

#### 2.3 Component Tests
- [ ] Test `PodcastCreationWizard` with initial render
- [ ] Test `StepIndicator` with active, completed, disabled states
- [ ] Test `BasicInfoStep` form inputs and validation
- [ ] Test `ContentAreasStep` checkbox selection
- [ ] Test `CastersStep` host selection and guest multi-select
- [ ] Test `CasterCard` with voice sample playback
- [ ] Test `EpisodeConfigStep` schedule and segment mix
- [ ] Test `SegmentMixBuilder` with real-time validation
- [ ] Test `ReviewStep` data display and editing

**Acceptance Criteria**:
- 95%+ unit test coverage achieved
- All hooks tested in isolation
- All validation functions tested with edge cases
- All components tested with user interactions
- Tests run in < 5 seconds

---

### Phase 3: Integration Tests (Week 3)

#### 3.1 Wizard Flow Integration
- [ ] Test complete wizard flow from step 1 to submission
- [ ] Test navigation between steps with data persistence
- [ ] Test validation errors preventing progression
- [ ] Test API interactions for content areas and casters
- [ ] Test draft persistence and restoration
- [ ] Test cancel flow with confirmation dialog

#### 3.2 Component + Hook Integration
- [ ] Test `PodcastCreationWizard` with `useWizard` hook
- [ ] Test `BasicInfoStep` with `useWizardForm` and validation
- [ ] Test `CastersStep` with `useCasters` API hook
- [ ] Test `EpisodeConfigStep` with real-time segment mix validation
- [ ] Test `ReviewStep` with all form data display

#### 3.3 Error Handling Integration
- [ ] Test API errors during content area fetch
- [ ] Test API errors during caster fetch
- [ ] Test API errors during cover image upload
- [ ] Test API errors during podcast creation
- [ ] Test network timeout handling
- [ ] Test retry mechanisms for failed requests

**Acceptance Criteria**:
- 90%+ integration test coverage
- All critical paths tested
- API interactions mocked with MSW
- Error scenarios handled gracefully
- Tests run in < 30 seconds

---

### Phase 4: E2E Tests (Week 4)

#### 4.1 Complete User Journeys
- [ ] Test complete wizard flow with all steps
- [ ] Test validation errors at each step
- [ ] Test navigation between steps
- [ ] Test draft save and restore flow
- [ ] Test cancel with confirmation
- [ ] Test API error handling with retry

#### 4.2 Cross-Browser Testing
- [ ] Test on Chromium
- [ ] Test on Firefox
- [ ] Test on WebKit
- [ ] Test on Mobile Chrome (Pixel 5)
- [ ] Test on Mobile Safari (iPhone 12)

#### 4.3 Page Object Model
- [ ] Create `PodcastWizardPage` with all interactions
- [ ] Implement step navigation methods
- [ ] Implement form filling methods
- [ ] Implement error checking methods
- [ ] Implement wait utilities

**Acceptance Criteria**:
- Critical user journeys tested E2E
- Cross-browser compatibility verified
- Page Object Model implemented
- Tests run in < 3 minutes
- No flaky tests (retries disabled)

---

### Phase 5: Contract Tests (Week 5)

#### 5.1 Schema Validation
- [ ] Validate `PodcastResponse` matches backend schema
- [ ] Validate `ContentAreaResponse` matches backend schema
- [ ] Validate `CasterResponse` matches backend schema
- [ ] Validate `ScheduleResponse` matches backend schema
- [ ] Test schema mismatch detection

#### 5.2 Pact Contract Tests
- [ ] Create Pact for podcast creation endpoint
- [ ] Create Pact for content areas endpoint
- [ ] Create Pact for casters endpoint (with filtering)
- [ ] Create Pact for cover image upload
- [ ] Create Pact for schedule creation

#### 5.3 Contract Publishing
- [ ] Publish Pacts to Pact Broker
- [ ] Set up consumer versioning
- [ ] Configure backend provider verification
- [ ] Set up can-i-deploy checks in CI

**Acceptance Criteria**:
- All API contracts documented in Pacts
- Pacts published to Pact Broker
- Backend provider verification passing
- Type mismatches detected and reported

---

### Phase 6: Accessibility & Performance Tests (Week 6)

#### 6.1 Accessibility Tests
- [ ] Test WCAG 2.1 AA compliance with axe-core
- [ ] Test keyboard navigation through wizard
- [ ] Test screen reader announcements
- [ ] Test focus management and trap
- [ ] Test ARIA labels and attributes
- [ ] Test error announcement to screen readers
- [ ] Test color contrast ratios
- [ ] Test focus indicators visibility

#### 6.2 Performance Tests
- [ ] Benchmark hook re-render performance
- [ ] Test bundle size < 100KB gzipped
- [ ] Test tree-shaking effectiveness
- [ ] Run Lighthouse performance audits
- [ ] Test FCP < 1.8s, LCP < 2.5s
- [ ] Test wizard step navigation performance
- [ ] Test form input responsiveness

**Acceptance Criteria**:
- WCAG 2.1 AA compliance achieved
- Keyboard navigation fully functional
- Performance score >= 90
- FCP < 1.8s, LCP < 2.5s
- Bundle size < 100KB gzipped

---

### Phase 7: Visual Regression Tests (Week 7)

#### 7.1 Playwright Snapshots
- [ ] Create snapshots for all 5 wizard steps (empty and filled)
- [ ] Create snapshots for validation error states
- [ ] Create snapshots for loading states
- [ ] Create snapshots for responsive breakpoints (mobile, tablet, desktop)
- [ ] Create snapshots for dark mode

#### 7.2 Percy Visual Testing
- [ ] Set up Percy project
- [ ] Create visual tests for all wizard steps
- [ ] Test responsive design at multiple viewports
- [ ] Test dark mode variations
- [ ] Configure Percy thresholds and baselines

**Acceptance Criteria**:
- Baseline snapshots captured for all states
- Visual regression detection configured
- Percy integration in CI pipeline
- False positives minimized with thresholds

---

### Phase 8: Test Maintenance & Documentation (Week 8)

#### 8.1 Test Documentation
- [ ] Document test structure and organization
- [ ] Create testing guidelines for contributors
- [ ] Document how to run specific test suites
- [ ] Document how to debug failing tests
- [ ] Document how to update snapshots

#### 8.2 Test Maintenance
- [ ] Review and refactor flaky tests
- [ ] Optimize slow-running tests
- [ ] Set up test result monitoring
- [ ] Configure test failure notifications
- [ ] Create test health dashboard

#### 8.3 Code Review Integration
- [ ] Require passing tests for PR merge
- [ ] Require 95%+ coverage for new code
- [ ] Set up automated test result comments on PRs
- [ ] Configure branch protection rules

**Acceptance Criteria**:
- Testing documentation complete
- Test suite stable with no flaky tests
- CI pipeline reliable and fast
- Test results visible in PR reviews
- Branch protection enforced

---

## Summary

This document provides a comprehensive testing strategy for the podcast creation wizard:

1. **E2E Tests**: Complete user journeys with Playwright across multiple browsers
2. **Integration Tests**: Component + Hook + API interactions with MSW mocking
3. **Contract Tests**: Frontend-Backend type alignment with Pact
4. **Performance Tests**: Bundle size, render performance, Lighthouse audits
5. **Accessibility Tests**: WCAG 2.1 AA compliance, keyboard navigation, screen readers
6. **Visual Tests**: Playwright snapshots and Percy for regression detection
7. **Test Infrastructure**: Vitest, MSW, Page Object Models, CI/CD integration
8. **Implementation Plan**: 8-week phased approach with 95%+ coverage targets

**Next Steps**:
1. Begin Phase 1: Test Infrastructure Setup
2. Configure all test frameworks and utilities
3. Set up CI/CD pipeline with GitHub Actions
4. Start writing unit tests for hooks and components
5. Progress through integration, E2E, and specialized testing phases

**Total Estimated Effort**: 8 weeks (1 developer full-time)
