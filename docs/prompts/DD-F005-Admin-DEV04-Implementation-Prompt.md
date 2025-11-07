# DD-F005 Implementation Prompt: DEV04 - Task Queue Monitoring

## ⚠️ CRITICAL INSTRUCTIONS - READ THIS FIRST ⚠️

**YOU MUST COMPLETE THIS ENTIRE MODULE WITHOUT STOPPING**

This means:
1. ❌ **DO NOT STOP** after reading the documents
2. ❌ **DO NOT STOP** after writing tests
3. ❌ **DO NOT STOP** after implementing backend
4. ❌ **DO NOT STOP** after implementing frontend
5. ❌ **DO NOT STOP** until ALL success criteria below are met
6. ❌ **DO NOT ASK** "Should I proceed?" or "Ready to continue?" - JUST CONTINUE

**You are ONLY done when you can confidently say:**
- ✅ All 10 API endpoints implemented and working
- ✅ All 6 frontend components implemented and rendering
- ✅ All 50 tests passing
- ✅ 80%+ test coverage verified
- ✅ All linting passes
- ✅ Manual testing completed successfully

**Expected work duration**: 8-10 hours of continuous implementation

**If you encounter ANY blockers**, document them and work around them. Do NOT stop the implementation process.

---

## Context

You are DEV04 implementing **Task Queue Monitoring** for PodForger (DD-F005 Phase 3).

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting:

1. `CLAUDE.md` - TDD requirements, quality standards
2. `docs/design/DD-F005-Admin-AI-DEV-Guidelines.md` - Your role and standards
3. `docs/design/DD-F005-Admin-Technical-Specifications-Summary.md` - **KEY DOCUMENT** - All technical specs
4. `docs/design/DD-F005-Admin-Phase3-Step1-2*.md` - Detailed specifications (if available)
5. `docs/db_datamodel.md` - Database schema

## Your Task

Implement **Task Queue Monitoring** following TDD discipline (RED-GREEN-REFACTOR).

**See Technical Specifications Summary for complete implementation details.**

---

## Implementation Workflow (DO ALL PHASES WITHOUT STOPPING)

### Phase 1: Read & Understand (30 min)
- Read all required documents
- Understand the module's role in the admin panel
- Review database schema for relevant tables
- Identify dependencies on other modules

**✅ Checkpoint 1**: Understanding complete → CONTINUE TO PHASE 2

---

### Phase 2: TDD - Write ALL Tests FIRST (3-4 hours)

**CRITICAL**: Write ALL tests BEFORE implementing any functionality.

**Backend Tests**:
```bash
# Create test file
touch backend/tests/unit/api/admin/test_[module].py

# Write ALL tests for all 10 endpoints
# Include: success cases, error cases, authorization, edge cases

# Run tests (should FAIL - RED phase)
pytest backend/tests/unit/api/admin/test_[module].py -v
# Expected: All tests FAILING
```

**Frontend Tests**:
```bash
# Create test files for all 6 components
mkdir -p frontend/tests/unit/admin/[module]

# Write ALL component tests
# Include: rendering, user interactions, API calls, error states

# Run tests (should FAIL - RED phase)
npm test -- tests/unit/admin/[module]/
# Expected: All tests FAILING
```

**✅ Checkpoint 2**: All 50 tests written and failing → CONTINUE TO PHASE 3

---

### Phase 3: Backend Implementation (3-4 hours)

#### 3.1 Pydantic Schemas
Create `backend/app/schemas/admin/[module].py` with ALL schemas:
- Request schemas (for POST/PUT endpoints)
- Response schemas (for all endpoints)
- Nested schemas as needed
- Field validation rules

#### 3.2 API Endpoints
Create `backend/app/api/v1/admin/[module].py` and implement ALL 10 endpoints:

**Refer to Technical Specifications Summary Phase 3 section for:**
- Endpoint paths and methods
- Request/response schemas
- Business logic
- Error handling
- Authorization checks (`require_admin` on all)
- Audit logging

#### 3.3 Add Router to Main API
```python
# backend/app/api/v1/__init__.py
from app.api.v1.admin.[module] import router as [module]_router
app.include_router([module]_router)
```

#### 3.4 Run Backend Tests (GREEN phase)
```bash
pytest backend/tests/unit/api/admin/test_[module].py -v
# Expected: ALL backend tests PASSING
```

**✅ Checkpoint 3**: All backend tests passing → CONTINUE TO PHASE 4

---

### Phase 4: Frontend Implementation (3-4 hours)

#### 4.1 TypeScript Types
Create `frontend/src/admin/resources/[module]/types.ts` with ALL types:
- Request/response interfaces
- Component prop types
- Enum types
- State types

#### 4.2 Components
Create ALL 6 components in `frontend/src/admin/resources/[module]/`:

**Refer to Technical Specifications Summary for:**
- Component structure
- React-Admin patterns (List, Edit, Create, Show)
- API integration with dataProvider
- Error handling
- Loading states

**Common components to implement**:
- List component with filters and bulk actions
- Edit component with form validation
- Create component
- Show component with detail view
- Custom action buttons as needed

#### 4.3 Run Frontend Tests (GREEN phase)
```bash
npm test -- tests/unit/admin/[module]/
# Expected: ALL frontend tests PASSING
```

#### 4.4 Integration with React-Admin
```typescript
// frontend/src/admin/App.tsx
import { [Module]List, [Module]Edit, [Module]Create, [Module]Show } from './resources/[module]';

<Admin ...>
  <Resource
    name="[module]"
    list={[Module]List}
    edit={[Module]Edit}
    create={[Module]Create}
    show={[Module]Show}
  />
</Admin>
```

**✅ Checkpoint 4**: All frontend tests passing → CONTINUE TO PHASE 5

---

### Phase 5: Observability (1 hour)

#### 5.1 Structured Logging
Add to ALL endpoints:
```python
import structlog
logger = structlog.get_logger()

# Success logs
logger.info("[operation]_success", resource_id=id, admin_id=admin.id)

# Error logs
logger.error("[operation]_error", error=str(e), admin_id=admin.id)
```

#### 5.2 Prometheus Metrics
```python
from prometheus_client import Counter, Histogram

[module]_operations = Counter(
    "admin_[module]_operations_total",
    "Total [module] operations",
    ["operation_type", "success"]
)

[module]_response_time = Histogram(
    "admin_[module]_response_seconds",
    "[Module] response time",
    ["endpoint"]
)
```

#### 5.3 Audit Logging
Ensure ALL operations create audit log entries:
```python
session.add(AuditLog(
    user_id=admin.id,
    action_type="[operation]",
    resource_type="[module]",
    resource_id=resource.id,
    details={...}
))
```

**✅ Checkpoint 5**: Observability complete → CONTINUE TO PHASE 6

---

### Phase 6: Testing & Validation (2 hours)

#### 6.1 Run Full Test Suite
```bash
# Backend with coverage
pytest backend/tests/unit/api/admin/test_[module].py -v --cov --cov-report=term-missing
# Expected: 50 tests passing, Coverage >= 80%

# Frontend with coverage
npm test -- tests/unit/admin/[module]/ --coverage
# Expected: All tests passing, Coverage >= 80%
```

#### 6.2 Manual Testing
```bash
# Start development server
uvicorn backend.main:app --reload

# In browser: http://localhost:3000/admin#/[module]

# Test ALL operations:
# ✅ List view loads and displays data
# ✅ Create operation works
# ✅ Edit operation works
# ✅ Delete operation works
# ✅ Bulk operations work (if applicable)
# ✅ Custom actions work (if applicable)
# ✅ Filters work (if applicable)
# ✅ Error handling works (test invalid inputs)
```

**✅ Checkpoint 6**: All tests passing, manual testing successful → CONTINUE TO PHASE 7

---

### Phase 7: Code Review & Quality (1 hour)

#### 7.1 Linting
```bash
# Backend
ruff check backend/
black backend/
mypy backend/

# Frontend
npm run lint
npm run format
```

**Fix ALL linting errors.**

#### 7.2 Self-Review Checklist

**Implementation Completeness**:
- [ ] All 10 API endpoints implemented
- [ ] All 6 frontend components implemented
- [ ] No TODO comments in code
- [ ] No placeholder implementations
- [ ] All business logic implemented

**Testing**:
- [ ] 50 tests passing
- [ ] Backend coverage >= 80%
- [ ] Frontend coverage >= 80%
- [ ] Edge cases tested
- [ ] Error scenarios tested
- [ ] Authorization tested

**Code Quality**:
- [ ] Type hints on ALL functions
- [ ] Docstrings on ALL public methods
- [ ] Consistent naming conventions
- [ ] No commented-out code
- [ ] No console.log in production

**Security**:
- [ ] All endpoints use `require_admin`
- [ ] Input validation with Pydantic
- [ ] No SQL injection vulnerabilities
- [ ] No sensitive data in logs
- [ ] Audit logging on ALL operations

**Observability**:
- [ ] Structured logging implemented
- [ ] Prometheus metrics implemented
- [ ] Error logs include context
- [ ] All operations tracked

**Functionality** (from manual testing):
- [ ] CRUD operations work correctly
- [ ] Bulk operations work (if applicable)
- [ ] Filters work (if applicable)
- [ ] Error handling works
- [ ] UI is responsive

**✅ Checkpoint 7**: ALL checklist items complete → YOU ARE DONE!

---

## Final Success Criteria

**YOU ARE ONLY DONE WHEN ALL OF THESE ARE TRUE**:

1. ✅ **10 API endpoints** implemented and responding correctly
2. ✅ **6 frontend components** implemented and rendering
3. ✅ **50 tests passing** with 80%+ coverage
4. ✅ **All linting passes** (ruff, black, mypy, eslint)
5. ✅ **Manual testing successful** - all CRUD operations work
6. ✅ **No TODOs** in implementation code
7. ✅ **No placeholders** - everything fully implemented
8. ✅ **Observability complete** - logging, metrics, audit trails
9. ✅ **Self-review checklist** - all items checked
10. ✅ **Ready for code review** - confident in quality

**If even ONE of these is not complete, YOU ARE NOT DONE. Keep working.**

---

## Key Implementation Details

**Refer to Technical Specifications Summary, Phase 3 section for:**
- Complete endpoint specifications
- Request/response schemas
- Business logic requirements
- Database queries and relations
- Frontend component patterns
- Integration points with other modules

---

## Dealing with Blockers

**If you encounter blockers**:

1. **Missing dependencies**: Install them and continue
2. **API changes needed**: Make the changes and continue
3. **Test failures**: Fix the code and continue
4. **Unclear requirements**: Make reasonable assumptions based on similar patterns and continue
5. **Integration issues**: Document and work around, don't stop

**DO NOT STOP** to ask for clarification on minor details.

---

## Common Pitfalls to Avoid

1. ❌ Stopping after each phase to ask if you should continue
2. ❌ Skipping TDD - tests MUST come first
3. ❌ Leaving TODOs or placeholders
4. ❌ Skipping manual testing
5. ❌ Not checking test coverage
6. ❌ Ignoring linting errors
7. ❌ Forgetting audit logging
8. ❌ Not implementing observability

---

## References

- **Technical Summary**: `docs/design/DD-F005-Admin-Technical-Specifications-Summary.md` ⭐ **PRIMARY**
- **Detailed Design**: `docs/design/DD-F005-Admin-Phase3-Step1-2*.md`
- **Guidelines**: `docs/design/DD-F005-Admin-AI-DEV-Guidelines.md`
- **TDD Standards**: `CLAUDE.md`

---

## START IMPLEMENTING NOW

Read the required documents (especially Technical Specifications Summary), then begin Phase 1 immediately.

Work through ALL 7 phases without stopping until ALL success criteria are met.

**Good luck! 🚀**
