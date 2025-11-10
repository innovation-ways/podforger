# F057 - Frontend Testing Restructure: Code Review Prompt

**For**: AI Code Reviewer Agent
**Task**: Review frontend test restructuring implementation
**Parent Document**: `docs/design/F057-Frontend-Testing-Restructure.md`

---

## Review Checklist

### 1. MSW Setup ✅

**Check**: `tests/utils/msw.ts` exists and configured correctly

**Expected**:
- MSW server setup function exists
- API handlers defined
- Proper error responses

**Severity**: 🔴 CRITICAL

---

### 2. Test Utils ✅

**Check**: `tests/utils/test-utils.tsx` wraps components with providers

**Expected**:
- BrowserRouter wrapped
- QueryClientProvider wrapped
- AuthProvider wrapped
- Custom render function exported

**Severity**: 🟡 MAJOR

---

### 3. Component Tests ✅

**Check**:
```bash
npm run test:unit
```

**Expected**: All component tests pass with mocked APIs

**Severity**: 🔴 CRITICAL

---

### 4. Hook Tests ✅

**Check**: Hooks tested with `renderHook`

**Expected**:
- Uses `@testing-library/react` renderHook
- MSW handles API calls
- Proper cleanup

**Severity**: 🟡 MAJOR

---

### 5. E2E Tests ✅

**Check**: Playwright tests organized with page objects

**Expected**:
- Page objects in `tests/e2e/pages/`
- Specs in `tests/e2e/specs/`
- Fixtures defined

**Severity**: 🟡 MAJOR

---

### 6. Coverage ✅

**Check**:
```bash
npm run test:coverage
```

**Expected**: Coverage >= 80%

**Severity**: 🟡 MAJOR

---

## Pass/Fail Criteria

### ✅ PASS if:
- [ ] MSW configured correctly
- [ ] All tests pass
- [ ] Coverage >= 80%
- [ ] No critical issues

### ❌ FAIL if:
- [ ] MSW not working
- [ ] Tests failing
- [ ] Coverage < 80%

---

**Review Time**: 1-2 hours
