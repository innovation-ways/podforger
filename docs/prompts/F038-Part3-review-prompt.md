# Code Review Prompt: F038-Part3 - Frontend UI & Integration

**AI Agent Role**: Code Reviewer Agent
**Feature**: F038-Part3 - Frontend UI & Integration
**Design Document**: `docs/design/F038-Part3-Frontend-UI.md`

---

## 7-Stage Systematic Review

### Stage 1: Design Compliance
- [ ] All 4 components implemented (StarRating, StarDisplay, RatingDistribution, RatingForm)
- [ ] All 4 API hooks implemented (useRatings, useMyRating, useSubmitRating, useDeleteRating)
- [ ] Podcast detail page integration complete
- [ ] Podcast card integration complete

### Stage 2: Component Testing
- [ ] Component tests written BEFORE implementation (verify git history)
- [ ] Component tests pass (35+ tests total)
- [ ] E2E tests pass (10+ scenarios)
- [ ] Test coverage ≥ 85%
- [ ] Storybook stories created for all components

### Stage 3: Accessibility Review ⚠️ CRITICAL
**WCAG 2.1 AA Compliance**:
- [ ] Touch targets ≥ 44x44px (measure in DevTools)
- [ ] Keyboard navigation works (Tab, Arrow keys, Enter)
- [ ] All interactive elements have ARIA labels
- [ ] Focus indicators visible
- [ ] Screen reader tested (VoiceOver/NVDA)
- [ ] Form labels associated with inputs
- [ ] Error messages in aria-live regions

**Test with**:
```bash
# Manual keyboard test
# Tab through all interactive elements
# Enter to activate buttons
# Arrow keys in star rating

# Screen reader test (macOS)
# Turn on VoiceOver (Cmd+F5)
# Navigate through rating form
```

### Stage 4: Code Quality
**React Best Practices**:
- [ ] TypeScript interfaces for all props
- [ ] Proper component composition
- [ ] No prop drilling (use context if needed)
- [ ] Memoization where appropriate (React.memo, useMemo)
- [ ] Proper cleanup in useEffect

**React Query Usage**:
- [ ] Optimistic updates implemented
- [ ] Error handling with rollback
- [ ] Query invalidation on mutations
- [ ] Stale time configured appropriately

### Stage 5: Mobile Responsiveness
**Test Viewports**:
- [ ] 320px (iPhone SE)
- [ ] 375px (iPhone 13)
- [ ] 768px (iPad)
- [ ] 1920px (Desktop)

**Responsive Design**:
- [ ] No horizontal scrolling
- [ ] Touch targets ≥ 44px
- [ ] Text readable (font-size ≥ 16px to prevent zoom)
- [ ] Star rating usable on mobile
- [ ] Form inputs full-width on mobile

### Stage 6: Security Review
- [ ] Review text sanitized (DOMPurify or similar)
- [ ] XSS prevention (no dangerouslySetInnerHTML without sanitization)
- [ ] API errors don't expose sensitive data
- [ ] Authorization: Rating form hidden if user owns podcast

### Stage 7: UX Review
**User Experience**:
- [ ] Loading states during submission
- [ ] Success/error toast notifications
- [ ] Confirmation dialog before delete
- [ ] Disabled state prevents double-submission
- [ ] Optimistic updates feel instant
- [ ] Error recovery (retry, undo)

---

## Review Decision

- **APPROVE**: Zero CRITICAL issues, all accessibility requirements met
- **APPROVE WITH COMMENTS**: Minor issues only, accessibility passing
- **REQUEST CHANGES**: Accessibility failures, missing tests, broken mobile

Create review report: `docs/reports/F038-Part3-review-report.md`

---

## Critical Quality Gates

✅ All components keyboard accessible
✅ Touch targets ≥ 44px verified
✅ Screen reader tested (VoiceOver or NVDA)
✅ Mobile responsive (320px to 1920px)
✅ E2E tests pass on mobile viewport
✅ Optimistic UI updates working
✅ Error handling with rollback

**Accessibility is NON-NEGOTIABLE**: Any WCAG 2.1 AA violations are CRITICAL issues requiring changes before approval.

**END OF REVIEW PROMPT**
