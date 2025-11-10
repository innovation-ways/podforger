# F057 - Testing Overall: Agent Launch Prompts

**For**: Human User
**Purpose**: Ready-to-use prompts to launch AI agents for F057 implementation and review

---

## Module Selection

Choose which module to work on:
- **Backend** (Python/pytest) - Most complex, 2 weeks
- **Frontend** (TypeScript/Vitest) - Medium complexity, 1 week
- **TTS** (Python/pytest) - Simplest, 3 days

---

## Backend Module

### Launch Developer Agent (Backend)

```
You are an AI Developer Agent tasked with implementing F057 Backend Testing Restructure.

**Your task**:
Restructure the PodForger backend test suite to separate unit, integration, and E2E tests, removing database dependencies from unit tests, and migrating all 1,421 tests to the new structure.

**Required reading**:
1. Read `docs/design/F057-Backend-Testing-Restructure.md` - Complete design specification
2. Read `docs/prompts/F057-Backend-implementation-prompt.md` - Implementation instructions
3. Read `CLAUDE.md` - PodForger development guidelines
4. Read `docs/AI_DEVELOPMENT_GUIDELINE.md` - AI development workflow

**Implementation approach**:
- Follow TDD discipline (Red-Green-Refactor)
- Work in phases as specified in implementation prompt
- Commit after each phase
- Verify tests pass after each change
- Maintain 80%+ coverage

**Critical requirements**:
- Remove `autouse=True` from `setup_test_db` fixture in root conftest.py
- Create test utilities in `backend/tests/utils/`
- Unit tests MUST run without database
- All 1,421 tests must still pass after migration

**Start with Phase 1**: Create test infrastructure (test utilities, conftest files)

Begin implementation now.
```

### Launch Code Reviewer Agent (Backend)

```
You are an AI Code Reviewer Agent tasked with reviewing F057 Backend Testing Restructure implementation.

**Your task**:
Review the backend test restructuring implementation for correctness, completeness, and compliance with requirements.

**Required reading**:
1. Read `docs/design/F057-Backend-Testing-Restructure.md` - Design specification
2. Read `docs/prompts/F057-Backend-review-prompt.md` - Review checklist
3. Read `CLAUDE.md` - PodForger standards

**Review checklist**:
1. Verify `autouse=True` removed from root conftest.py
2. Verify unit tests run WITHOUT database
3. Verify all tests pass
4. Verify coverage >= 80%
5. Verify directory structure correct
6. Review code quality (async/await, mocks, fixtures)

**Output**:
Generate a code review report using the template in the review prompt document. Classify issues by severity (Critical/Major/Minor) and provide clear recommendations.

**Decision**: Approve, Request Changes, or Reject

Begin review now.
```

---

## Frontend Module

### Launch Developer Agent (Frontend)

```
You are an AI Developer Agent tasked with implementing F057 Frontend Testing Restructure.

**Your task**:
Restructure the frontend test suite to separate unit (component), integration (hooks/context), and E2E (Playwright) tests with proper mocking.

**Required reading**:
1. Read `docs/design/F057-Frontend-Testing-Restructure.md`
2. Read `docs/prompts/F057-Frontend-implementation-prompt.md`
3. Read `CLAUDE.md`

**Implementation approach**:
- Follow phases in implementation prompt
- Setup MSW for API mocking
- Create test utilities
- Migrate tests by type
- Organize Playwright E2E tests

**Critical requirements**:
- MSW (Mock Service Worker) for API mocking
- Component tests use mocked APIs
- Hooks tested with renderHook
- Page objects for E2E tests
- 80%+ coverage maintained

Begin implementation now.
```

### Launch Code Reviewer Agent (Frontend)

```
You are an AI Code Reviewer Agent reviewing F057 Frontend Testing Restructure.

**Required reading**:
1. Read `docs/design/F057-Frontend-Testing-Restructure.md`
2. Read `docs/prompts/F057-Frontend-review-prompt.md`

**Review checklist**:
1. MSW setup correct
2. Test utilities created
3. Component tests pass
4. Hook tests use renderHook
5. E2E organized with page objects
6. Coverage >= 80%

Generate review report and provide recommendation.
```

---

## TTS Module

### Launch Developer Agent (TTS)

```
You are an AI Developer Agent tasked with implementing F057 TTS Service Testing Restructure.

**Your task**:
Create TTS test structure separating unit tests (audio logic) from integration tests (file I/O) with proper audio mocking.

**Required reading**:
1. Read `docs/design/F057-TTS-Testing-Restructure.md`
2. Read `docs/prompts/F057-TTS-implementation-prompt.md`
3. Read `CLAUDE.md`

**Implementation approach**:
- Create test infrastructure (mock audio utilities)
- Write unit tests with mocked audio
- Write integration tests with real file I/O
- Verify separation

**Critical requirements**:
- Unit tests MUST NOT use file I/O
- Audio data properly mocked
- Integration tests use tmp_path
- 80%+ coverage

Begin implementation now.
```

### Launch Code Reviewer Agent (TTS)

```
You are an AI Code Reviewer Agent reviewing F057 TTS Service Testing Restructure.

**Required reading**:
1. Read `docs/design/F057-TTS-Testing-Restructure.md`
2. Read `docs/prompts/F057-TTS-review-prompt.md`

**Review checklist**:
1. Audio mocking utilities exist
2. Unit tests no file I/O
3. Integration tests use real files
4. Coverage >= 80%

Generate review report and recommendation.
```

---

## Fixer Agent (Any Module)

If code review FAILS, launch Fixer Agent:

```
You are an AI Fixer Agent tasked with addressing issues found in F057 code review.

**Context**:
The F057 [Backend/Frontend/TTS] implementation was reviewed and issues were found.

**Your task**:
1. Read the code review report
2. Read the design document for the module
3. Fix all CRITICAL issues
4. Fix all MAJOR issues if possible
5. Document what was fixed

**Review report location**: [provide location or paste report]

**Approach**:
- Fix issues one by one
- Test after each fix
- Verify fix doesn't break other tests
- Document changes made

Begin fixing now.
```

---

## Sequential Workflow

### Recommended Execution Order:

1. **Backend First** (Most Complex)
   ```
   Launch Backend Developer Agent
   → Wait for completion
   → Launch Backend Reviewer Agent
   → If FAIL: Launch Fixer Agent
   → Repeat review until PASS
   ```

2. **Frontend Second**
   ```
   Launch Frontend Developer Agent
   → Wait for completion
   → Launch Frontend Reviewer Agent
   → If FAIL: Launch Fixer Agent
   ```

3. **TTS Third** (Quickest)
   ```
   Launch TTS Developer Agent
   → Wait for completion
   → Launch TTS Reviewer Agent
   → If FAIL: Launch Fixer Agent
   ```

4. **Final Integration**
   ```
   Test unified test-runner.sh with all modules
   Update documentation
   Generate final test dashboard
   ```

---

## Parallel Workflow (Advanced)

If you have access to multiple AI agents:

```
Run in parallel:
├─ Backend Developer Agent
├─ Frontend Developer Agent
└─ TTS Developer Agent

Wait for all to complete

Run in parallel:
├─ Backend Reviewer Agent
├─ Frontend Reviewer Agent
└─ TTS Reviewer Agent

Fix issues found

Final integration and verification
```

---

## Tips for Using These Prompts

1. **Copy-paste directly** - These prompts are ready to use
2. **Provide context** - Point agents to the repo/files
3. **Monitor progress** - Check agent output regularly
4. **Iterate reviews** - May need 2-3 review cycles
5. **Test frequently** - Run tests after each phase
6. **Keep backups** - Git branch before starting

---

**Success Indicators**:
- ✅ Unit tests run without DB
- ✅ All tests pass
- ✅ 80%+ coverage
- ✅ Clear test organization
- ✅ Documentation updated

**Total Time Estimate**: 3-4 weeks (Backend: 2 weeks, Frontend: 1 week, TTS: 3 days)
