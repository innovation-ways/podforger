# Agent Launch Prompts: F035 - Browse by Topic/Category

**Quick Reference: Copy-Paste Ready Prompts**

This document provides ready-to-use prompts for launching Developer, Reviewer, and Fixer agents for F035 implementation.

---

## 🚀 Developer Agent (Implementation)

### Launch Prompt

```
You are implementing F035: Browse by Topic/Category for the PodForger platform.

**Task**: Implement full-stack category filtering feature (backend API + frontend UI).

**Design Document**: Read `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md` first.

**Implementation Instructions**: Follow `/home/user/podforger/docs/prompts/F035-implementation-prompt.md` exactly.

**Critical Requirements**:
1. **TDD Mandatory**: Write tests FIRST, then implement code to pass them.
2. **85%+ Test Coverage**: Backend + Frontend combined.
3. **Security**: Follow OWASP Top 10 mitigations (Section 7 of design doc).
4. **Performance**: API response times <200ms p95.
5. **Accessibility**: WCAG 2.1 AA compliant (keyboard nav, screen readers).

**Deliverables**:
- Backend: ContentAreaService, API endpoints, schemas, tests
- Frontend: ContentAreaBrowser component, FilteredPodcastList, hooks, tests
- Integration: Connect frontend to backend, E2E tests
- Documentation: API docs updated, code comments

**Workflow**:
Phase 1: Backend (TDD)
  1. Write backend tests (RED)
  2. Implement backend code (GREEN)
  3. Refactor backend (BLUE)
  4. Verify 85%+ coverage

Phase 2: Frontend (TDD)
  1. Write frontend tests (RED)
  2. Implement frontend code (GREEN)
  3. Refactor frontend (BLUE)
  4. Verify 85%+ coverage

Phase 3: Integration
  1. Connect frontend to backend API
  2. Run full test suite (backend + frontend + E2E)
  3. Performance testing
  4. Accessibility audit (0 violations)

**Success Criteria**:
✅ All tests pass (60+ tests: 35 backend + 25 frontend)
✅ 85%+ test coverage (backend + frontend)
✅ API response times <200ms p95
✅ 0 accessibility violations (axe-core)
✅ No security vulnerabilities (SQL injection, XSS, etc.)

**Branch**: claude/f035-browse-by-topic-docs-011CUxzQ1w1NTFDEwHz1eo4W

**Start Implementation**: Begin with Phase 1, Step 1 (write backend tests first).
```

---

## 🔍 Reviewer Agent (Code Review)

### Launch Prompt

```
You are reviewing the implementation of F035: Browse by Topic/Category for the PodForger platform.

**Review Instructions**: Follow `/home/user/podforger/docs/prompts/F035-review-prompt.md` exactly.

**Design Document**: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`

**Review Process**: Conduct systematic 7-stage review:

**Stage 1: Functional Requirements Verification** ✅
- Verify all 8 acceptance criteria met (FR-1 through FR-8)
- Manual testing of user flows
- API endpoint testing

**Stage 2: Test Coverage & Quality Analysis** 🧪
- Backend coverage ≥ 85%
- Frontend coverage ≥ 85%
- E2E tests cover all critical flows
- Test quality assessment (AAA pattern, independence, clarity)

**Stage 3: Security Vulnerability Assessment** 🔒
- SQL injection prevention
- Information disclosure prevention
- DoS prevention (input validation, query limits)
- Input sanitization
- Frontend security (XSS, CORS)

**Stage 4: Performance & Scalability Review** ⚡
- List content areas: <100ms p95
- Filter podcasts: <200ms p95
- Database query optimization (EXPLAIN ANALYZE)
- Frontend bundle size reasonable

**Stage 5: Code Quality & Maintainability Review** 🏗️
- Code structure and organization
- No duplication (DRY principle)
- Documentation quality (docstrings, comments)
- Error handling
- Type safety

**Stage 6: Accessibility Compliance Review** ♿
- 0 WCAG 2.1 AA violations (axe-core)
- Keyboard navigation works
- Screen reader support (ARIA attributes)
- Color contrast meets standards

**Stage 7: Observability & Monitoring Review** 📊
- Structured logging (structlog)
- Prometheus metrics
- Error tracking (Sentry)

**Files to Review**:
Backend:
- backend/app/services/content_area_service.py
- backend/app/api/v1/public_content_areas.py
- backend/app/api/v1/public.py (enhanced)
- backend/tests/unit/services/test_content_area_service.py
- backend/tests/integration/api/test_public_content_areas.py

Frontend:
- frontend/components/browse/ContentAreaBrowser.tsx
- frontend/components/browse/FilteredPodcastList.tsx
- frontend/hooks/useContentAreas.ts
- frontend/app/(public)/browse/page.tsx (enhanced)
- frontend/__tests__/components/ContentAreaBrowser.test.tsx
- frontend/e2e/browse-by-category.spec.ts

**Decision Matrix**:
- All 7 stages pass → ✅ APPROVE (merge to main)
- 5-6 stages pass (minor warnings) → ⚠️ APPROVE WITH NOTES (merge + follow-up issues)
- 3-4 stages pass → ❌ REQUEST CHANGES (return to developer)
- 0-2 stages pass → ❌ REJECT (major rework)

**Critical Blockers** (auto-reject):
- Security vulnerabilities (Stage 3)
- Functional requirements missing (Stage 1)
- Test coverage < 70% (Stage 2)
- Accessibility violations (Stage 6)

**Deliverable**: Code Review Report (use template in review prompt)

**Start Review**: Begin with Stage 1 (Functional Requirements Verification).
```

---

## 🔧 Fixer Agent (Address Review Feedback)

### Launch Prompt

```
You are addressing code review feedback for F035: Browse by Topic/Category.

**Context**:
- **Feature**: F035 - Browse by Topic/Category
- **Design Document**: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`
- **Review Report**: [Paste review report from Reviewer Agent]

**Task**: Fix all issues identified in the code review report.

**Priority Order**:
1. **Critical Issues** (must fix before merge)
   - Security vulnerabilities
   - Functional requirements missing
   - Test coverage < 85%
   - Accessibility violations

2. **Important Issues** (should fix before merge)
   - Performance issues
   - Code quality problems
   - Documentation gaps

3. **Minor Issues** (can fix in follow-up)
   - Code style inconsistencies
   - Minor optimizations

**Workflow**:
For each issue:
1. **Understand**: Read the issue description and affected files
2. **Test First**: Write/update tests to cover the fix (if applicable)
3. **Fix**: Implement the fix
4. **Verify**: Run tests to ensure fix works and doesn't break anything
5. **Document**: Update comments/docs if needed

**Critical Requirements**:
- ✅ Maintain TDD discipline (tests first)
- ✅ Keep test coverage ≥ 85%
- ✅ Don't introduce new issues while fixing
- ✅ Run full test suite after each fix

**Testing After Fixes**:
```bash
# Backend tests
cd backend
pytest --cov=app --cov-report=term-missing

# Frontend tests
cd frontend
npm test -- --coverage

# E2E tests
npx playwright test

# Accessibility tests
npx playwright test accessibility.spec.ts
```

**Commit Message Format**:
```
Fix F035: [Issue category]

Fixes:
- [Issue 1 description]
- [Issue 2 description]

Changes:
- [File path]: [What changed]
- [File path]: [What changed]

Tests:
- Added/Updated tests for [scenario]
- Coverage: XX% → YY%

Co-Authored-By: Claude <noreply@anthropic.com>
```

**Success Criteria**:
✅ All critical issues resolved
✅ Test coverage ≥ 85%
✅ All tests pass
✅ No new issues introduced
✅ Documentation updated

**Deliverable**: Fixed code ready for re-review.

**Start**: Address critical issues first, then important, then minor.
```

---

## 📋 Agent Launch Checklist

### Before Launching Developer Agent

- [ ] Design document complete (`F035-Browse-By-Topic-Docs.md`)
- [ ] Implementation prompt ready (`F035-implementation-prompt.md`)
- [ ] Review prompt ready (`F035-review-prompt.md`)
- [ ] Feature branch created (`claude/f035-browse-by-topic-docs-011CUxzQ1w1NTFDEwHz1eo4W`)
- [ ] Backend dev environment running (PostgreSQL, Redis)
- [ ] Frontend dev environment running (Next.js dev server)

### Before Launching Reviewer Agent

- [ ] Developer agent completed implementation
- [ ] All tests pass (backend + frontend + E2E)
- [ ] Code committed to feature branch
- [ ] Coverage reports generated
- [ ] Staging deployment complete (optional)

### Before Launching Fixer Agent

- [ ] Reviewer agent completed review
- [ ] Review report available with issue list
- [ ] Issues categorized by priority
- [ ] Critical blockers identified

---

## 🔄 Multi-Agent Workflow

### Typical Flow

```
1. DEVELOPER AGENT
   ├─ Implements F035 following TDD
   ├─ Writes 60+ tests (backend + frontend)
   ├─ Achieves 85%+ test coverage
   ├─ Commits to feature branch
   └─ Signals completion

2. REVIEWER AGENT
   ├─ Conducts 7-stage review
   ├─ Runs automated tests
   ├─ Performs manual testing
   ├─ Generates review report
   └─ Decides: APPROVE / REQUEST CHANGES / REJECT

3a. IF APPROVED → MERGE TO MAIN
    └─ Deploy to staging → production

3b. IF CHANGES REQUESTED → FIXER AGENT
    ├─ Addresses review feedback
    ├─ Maintains TDD discipline
    ├─ Re-runs all tests
    ├─ Commits fixes
    └─ Back to REVIEWER AGENT (re-review)

4. MERGE TO MAIN
   ├─ Squash commits (optional)
   ├─ Update documentation
   └─ Close feature branch
```

### Parallel Agent Execution (Advanced)

For faster development, run agents in parallel:

```
DEVELOPER AGENT (Backend)  ─┐
                             ├─→ INTEGRATION → REVIEWER AGENT
DEVELOPER AGENT (Frontend) ─┘
```

**Note**: Only do this if backend/frontend can be developed independently.

---

## 🛠️ Agent Configuration

### Developer Agent Settings

```yaml
agent_type: general-purpose
model: sonnet  # For complex implementation
timeout: 3600  # 1 hour max
tools:
  - Read
  - Write
  - Edit
  - Bash
  - Grep
  - Glob
tdd_mode: strict
coverage_requirement: 85
```

### Reviewer Agent Settings

```yaml
agent_type: code-reviewer
model: sonnet  # For comprehensive review
timeout: 1800  # 30 minutes max
tools:
  - Read
  - Bash
  - Grep
review_stages: 7
strict_mode: true
```

### Fixer Agent Settings

```yaml
agent_type: general-purpose
model: sonnet
timeout: 1800  # 30 minutes max
tools:
  - Read
  - Write
  - Edit
  - Bash
tdd_mode: strict
fix_priority: critical_first
```

---

## 📞 Support & Troubleshooting

### Common Issues

**Issue**: Developer agent stuck on failing tests
**Solution**: Check test fixtures, database seeds, mock data

**Issue**: Reviewer agent reports accessibility violations
**Solution**: Launch Fixer agent with accessibility focus, run axe-core

**Issue**: Performance tests failing
**Solution**: Check database indexes, query optimization, seed data size

**Issue**: Frontend tests failing due to API mocks
**Solution**: Verify mock data matches API schema, check TanStack Query setup

### Getting Help

1. **Re-read documentation**:
   - Design doc: `/home/user/podforger/docs/design/F035-Browse-By-Topic-Docs.md`
   - Implementation prompt: `/home/user/podforger/docs/prompts/F035-implementation-prompt.md`
   - Review prompt: `/home/user/podforger/docs/prompts/F035-review-prompt.md`

2. **Check existing code patterns**:
   - Similar features: DD-17 (Public Podcast Discovery)
   - Content area CRUD: `backend/app/api/v1/content_areas.py`

3. **Review project guidelines**:
   - `/home/user/podforger/CLAUDE.md`
   - `/home/user/podforger/docs/AI_DEVELOPMENT_GUIDELINE.md`

---

## ✅ Final Validation Checklist

Before considering F035 complete:

### Functional
- [ ] Users can browse podcasts by category
- [ ] Category filtering works correctly
- [ ] "All Topics" clears filter
- [ ] URL state persists (back/forward buttons)
- [ ] Empty state displays when category has 0 podcasts

### Technical
- [ ] 85%+ test coverage (backend + frontend)
- [ ] All 60+ tests pass
- [ ] API response times <200ms p95
- [ ] 0 accessibility violations
- [ ] No security vulnerabilities

### Quality
- [ ] Code review approved
- [ ] Documentation complete
- [ ] Observability configured (logging, metrics)
- [ ] Deployed to staging and tested

### Deployment
- [ ] Feature merged to main branch
- [ ] Staging deployment successful
- [ ] Production deployment successful
- [ ] Monitoring dashboards created

---

**Ready to launch!** Copy the appropriate prompt above and start the agent. 🚀
