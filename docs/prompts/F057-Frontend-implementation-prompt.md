# F057 - Frontend Testing Restructure: Implementation Prompt

**For**: AI Developer Agent
**Task**: Implement frontend test restructuring
**Parent Document**: `docs/design/F057-Frontend-Testing-Restructure.md`

---

## Task Overview

Restructure frontend test suite to separate unit (component), integration (hooks/context), and E2E (Playwright) tests with proper mocking.

---

## Implementation Phases

### Phase 1: Setup Infrastructure (Days 1-2)

**Tasks**:
1. Create `tests/utils/` directory
2. Create `tests/utils/msw.ts` - MSW server setup
3. Create `tests/utils/test-utils.tsx` - Testing Library wrapper with providers
4. Create `tests/utils/fixtures.ts` - Test data factories
5. Create `tests/setup.ts` - Vitest global setup
6. Update `vitest.config.ts`

**Source**: Design doc Section 7 "Mock Utilities"

**Verification**:
```bash
npm run test -- --run
# Should detect setup.ts and load MSW
```

### Phase 2: Migrate Unit Tests (Day 3)

**Tasks**:
1. Move component tests to `tests/unit/components/`
2. Move utility tests to `tests/unit/utils/`
3. Update imports to use `@tests/utils/test-utils`
4. Replace API calls with MSW mocks

**Verification**:
```bash
npm run test:unit
# All component tests pass with mocked APIs
```

### Phase 3: Migrate Integration Tests (Day 4)

**Tasks**:
1. Move hook tests to `tests/integration/hooks/`
2. Move context tests to `tests/integration/contexts/`
3. Setup MSW handlers for API mocking
4. Test hooks with renderHook

**Verification**:
```bash
npm run test:integration
# All hooks and context tests pass
```

### Phase 4: Organize E2E Tests (Day 5)

**Tasks**:
1. Create page objects in `tests/e2e/pages/`
2. Create fixtures in `tests/e2e/fixtures/`
3. Organize specs in `tests/e2e/specs/`
4. Update `playwright.config.ts`

**Verification**:
```bash
npm run test:e2e
# Playwright tests pass
```

---

## package.json Scripts

Add these scripts:
```json
{
  "scripts": {
    "test": "vitest",
    "test:unit": "vitest run tests/unit",
    "test:integration": "vitest run tests/integration",
    "test:e2e": "playwright test",
    "test:coverage": "vitest run --coverage",
    "test:watch": "vitest watch"
  }
}
```

---

## Acceptance Criteria

- [ ] MSW setup working
- [ ] Component tests use mocked APIs
- [ ] Hooks tested with renderHook
- [ ] Playwright E2E organized
- [ ] 80%+ coverage

---

**Implementation Time**: 1 week
