# Page Objects

This directory contains Page Object Model (POM) implementations for E2E tests.

## What are Page Objects?

Page objects encapsulate page-specific elements and interactions, making tests:
- **More maintainable**: Update selectors in one place
- **More readable**: Tests read like user stories
- **More reusable**: Share common interactions across tests

## Usage Example

```typescript
import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';
import { DashboardPage } from '../pages/DashboardPage';

test('user can login and view dashboard', async ({ page }) => {
  const loginPage = new LoginPage(page);
  const dashboardPage = new DashboardPage(page);

  // Navigate to login
  await loginPage.goto();

  // Perform login
  await loginPage.login('user@example.com', 'password123');

  // Verify dashboard loads
  await dashboardPage.goto();
  expect(await dashboardPage.getPodcastCount()).toBeGreaterThan(0);
});
```

## Available Page Objects

- **LoginPage**: Login page interactions
- **DashboardPage**: Dashboard page interactions
- **PodcastWizardPage**: Podcast creation wizard interactions

## Creating New Page Objects

When creating a new page object:

1. **Extend from a base class** (if needed)
2. **Use descriptive locator names**: `emailInput`, `submitButton`
3. **Encapsulate page interactions**: `login()`, `clickNext()`
4. **Return meaningful data**: `getPodcastCount()`, `getCurrentStep()`
5. **Use data-testid attributes** for stable selectors

Example template:

```typescript
import { Page, Locator } from '@playwright/test';

export class MyPage {
  readonly page: Page;
  readonly myElement: Locator;

  constructor(page: Page) {
    this.page = page;
    this.myElement = page.locator('[data-testid="my-element"]');
  }

  async goto() {
    await this.page.goto('/my-page');
  }

  async doSomething() {
    await this.myElement.click();
  }

  async getSomeValue(): Promise<string | null> {
    return await this.myElement.textContent();
  }
}
```

## Best Practices

✅ **DO**:
- Use `data-testid` attributes for stable selectors
- Keep methods focused (single responsibility)
- Return meaningful data from getter methods
- Use TypeScript for type safety

❌ **DON'T**:
- Include test assertions in page objects
- Share state between page objects
- Use hardcoded delays (use `waitFor` instead)
- Access page object internals from tests
