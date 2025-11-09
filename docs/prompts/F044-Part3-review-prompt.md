# Code Review Prompt: F044-Part3 - Frontend Integration

**Feature ID**: F044-Part3
**Design Document**: `docs/design/F044-Part3-Frontend.md`
**Created**: 2025-11-09

---

## Review Stages

### Stage 1: Component Verification ⚠️ CRITICAL
- ConnectYouTubeButton renders and triggers OAuth
- PublishToYouTubeToggle shows progress bar
- YouTubeVideoEmbed displays video correctly
- All components use TypeScript properly

### Stage 2: E2E Tests ⚠️ CRITICAL
- 10+ Playwright tests exist
- All tests pass (100%)
- OAuth flow tested end-to-end
- Publish/unpublish flow tested
- Error cases tested

### Stage 3: Accessibility 📊 HIGH
- WCAG AA compliant
- Keyboard navigation works
- Screen reader compatible
- Color contrast sufficient

### Stage 4: Mobile Responsive 📊 MEDIUM
- Works on mobile (375px width)
- Touch-friendly buttons
- Popup fallback for mobile

### Stage 5: Performance 📊 MEDIUM
- Lighthouse score > 90
- No console errors
- No memory leaks (polling cleanup)

## Pass/Fail Criteria

✅ PASS: Zero CRITICAL + Zero HIGH issues
❌ FAIL: Any CRITICAL or unresolved HIGH issues

