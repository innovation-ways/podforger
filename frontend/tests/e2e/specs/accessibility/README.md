# Accessibility Testing - Quick Reference

## Running Tests

### All Accessibility Tests
```bash
npx playwright test tests/e2e/accessibility/
```

### DD-F004 Podcast Module Only
```bash
npx playwright test tests/e2e/accessibility/podcasts-accessibility.spec.ts
```

### Specific Test Suite
```bash
# Podcast List
npx playwright test tests/e2e/accessibility/podcasts-accessibility.spec.ts -g "Podcast List"

# Wizard Step 1
npx playwright test tests/e2e/accessibility/podcasts-accessibility.spec.ts -g "Wizard Step 1"

# Dark Mode
npx playwright test tests/e2e/accessibility/podcasts-accessibility.spec.ts -g "Dark Mode"
```

### With Dark Mode Browser
```bash
npx playwright test tests/e2e/accessibility/ --project=chromium-dark
```

### Debug Mode
```bash
npx playwright test tests/e2e/accessibility/ --ui
```

## Test Coverage

| Module | Tests | WCAG Criteria |
|--------|-------|---------------|
| Podcast List | 7 | 2.1.1, 2.4.4, 4.1.2, 4.1.3 |
| Wizard Step 1 | 6 | 1.3.1, 2.1.1, 3.3.1, 3.3.2, 3.3.3 |
| Wizard Step 2 | 5 | 2.1.1, 4.1.2 |
| Wizard Step 3 | 5 | 2.1.1, 4.1.2, 4.1.3 |
| Wizard Step 4 | 4 | 2.1.1, 4.1.2, 4.1.3 |
| Wizard Step 5 | 4 | 1.3.1, 2.1.1, 2.4.4, 2.4.6 |
| Detail Page | 4 | 1.3.1, 2.1.1, 2.4.6 |
| Dark Mode | 2 | 1.4.3 |
| Focus Management | 2 | 2.1.2, 2.4.3 |
| Touch Targets | 2 | 2.5.5 |

## Quick Fixes

### axe violations found
1. Check console output for violation details
2. Each violation includes:
   - Description
   - WCAG criterion
   - Remediation link
   - Affected element HTML

### Keyboard navigation broken
1. Ensure `tabindex="0"` on interactive elements
2. Check for `tabindex="-1"` accidentally applied
3. Verify focus indicators visible
4. Test event handlers respond to keyboard

### Screen reader issues
1. Add `aria-label` to interactive elements without text
2. Use `aria-describedby` for error messages
3. Add `aria-live` for dynamic content
4. Check semantic HTML structure

### Color contrast failures
1. Increase foreground color darkness
2. Lighten background colors
3. Use WebAIM contrast checker
4. Test in both light and dark modes

## WCAG 2.1 AA Checklist

- [ ] 1.3.1 - Info and Relationships
- [ ] 2.1.1 - Keyboard accessible
- [ ] 2.1.2 - No keyboard trap
- [ ] 2.4.3 - Focus order logical
- [ ] 2.4.4 - Link purpose clear
- [ ] 2.4.6 - Headings descriptive
- [ ] 3.3.1 - Error identification
- [ ] 3.3.2 - Labels provided
- [ ] 3.3.3 - Error suggestions
- [ ] 4.1.2 - Name, role, value
- [ ] 4.1.3 - Status messages
- [ ] 1.4.3 - Color contrast (4.5:1)
- [ ] 2.5.5 - Touch target size (44x44px)

## Resources

- **Full Documentation**: `/frontend/ACCESSIBILITY_TEST_IMPLEMENTATION.md`
- **WCAG 2.1**: https://www.w3.org/WAI/WCAG21/quickref/
- **axe Rules**: https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md
- **Playwright A11y**: https://playwright.dev/docs/accessibility-testing
