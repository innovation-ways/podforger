# AI Development Guideline

**Version**: 1.0
**Last Updated**: 2025-11-09
**Status**: Active
**Purpose**: Ensure high-quality, bug-free code through structured AI-driven development workflow

---

## Table of Contents

1. [Overview](#overview)
2. [Development Workflow](#development-workflow)
3. [Document Structure](#document-structure)
4. [Critical Verification Checklists](#critical-verification-checklists)
5. [Common Pitfalls & Mitigations](#common-pitfalls--mitigations)
6. [Code Review Severity Levels](#code-review-severity-levels)
7. [Definition of Done](#definition-of-done)
8. [Agent Launch Procedures](#agent-launch-procedures)
9. [Templates Location](#templates-location)

---

## Overview

PodForger uses an **AI-agent-driven development workflow** where the vast majority of code is written by specialized AI agents with comprehensive quality assurance gates. This guideline ensures:

- **Bug reduction** through systematic verification 
- **Consistency** via templates and checklists
- **Traceability** with complete document trails
- **Quality** through TDD and multi-stage reviews

### Key Principles

1. **Design First**: Never code without complete design documentation
2. **Test-Driven**: Always write tests before implementation (RED-GREEN-REFACTOR)
3. **Verify Everything**: Database changes, API endpoints, seed data must be verified
4. **Document Alignment**: Code, docs, and tests must stay synchronized
5. **No Partial Work**: Complete implementations only - no TODOs, no placeholders

---

## Development Workflow

Every feature, change request, or bug fix follows this **4-stage workflow**:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Stage 1: DESIGN                              │
│  AI Designer Agent creates comprehensive technical design docs  │
│  Output: docs/design/F0XX-Feature-Name.md                       │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                 Stage 2: IMPLEMENTATION                         │
│  AI Developer Agent implements design following TDD             │
│  Input: Design doc + Implementation prompt                      │
│  Output: Working code + tests + Implementation report           │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Stage 3: CODE REVIEW                           │
│  AI Code Reviewer Agent validates implementation                │
│  Input: Code + Design doc + Review prompt                       │
│  Output: Code review report with PASS/FAIL                      │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Stage 4: FIX (if needed)                     │
│  AI Fixer Agent resolves review issues                          │
│  Input: Review report + Design doc + Original code              │
│  Output: Fixed code → Re-review (loop to Stage 3)               │
└─────────────────────────────────────────────────────────────────┘
```

---

## Document Structure

### Required Documents for Every Feature

Each feature requires **4 types of documents** created in sequence:

#### 1. Design Document(s)
- **Location**: `docs/design/F0XX-Feature-Name.md`
- **Created by**: AI Designer Agent (or human designer)
- **Purpose**: Complete technical specification for implementation
- **Template**: `docs/design/template/Design-Document-Template.md`
- **Rules**:
  - If feature spans multiple modules (Backend, Frontend, TTS), create separate design docs
  - Each design doc = 1 AI agent implementation
  - Must include ALL required sections (see template)

**Example**:
```
docs/design/F020-API-Integration.md
docs/design/F020-Frontend-Integration.md  (if UI changes)
```

#### 2. Implementation Prompt(s)
- **Location**: `docs/prompts/F0XX-implementation-prompt.md`
- **Created by**: AI Designer Agent
- **Purpose**: Instructions for AI Developer Agent to implement the design
- **Template**: `docs/prompts/template/Implementation-Prompt-Template.md`
- **Rules**:
  - One implementation prompt per design document
  - Must enforce TDD, PodForger coding guidelines, pain point mitigations
  - Must reference specific design document

**Example**:
```
docs/prompts/F020-backend-implementation-prompt.md
docs/prompts/F020-frontend-implementation-prompt.md
```

#### 3. Code Review Prompt(s)
- **Location**: `docs/prompts/F0XX-review-prompt.md`
- **Created by**: AI Designer Agent
- **Purpose**: Instructions for AI Code Reviewer Agent to validate implementation
- **Template**: `docs/prompts/template/Code-Review-Prompt-Template.md`
- **Rules**:
  - One review prompt per design document
  - Must verify TDD compliance, pain point mitigations, Definition of Done
  - Must use severity levels (CRITICAL/HIGH/MEDIUM/LOW)

**Example**:
```
docs/prompts/F020-backend-review-prompt.md
docs/prompts/F020-frontend-review-prompt.md
```

#### 4. Agent Launch Prompts
- **Location**: `docs/prompts/F0XX-agent-launch.md`
- **Created by**: AI Designer Agent
- **Purpose**: Actual prompts to launch each AI agent in sequence
- **Template**: `docs/prompts/template/Agent-Launch-Template.md`
- **Contains**:
  - Prompt to launch Developer Agent
  - Prompt to launch Code Reviewer Agent
  - Prompt to launch Fixer Agent (if review fails)

**Example**:
```
docs/prompts/F020-agent-launch.md
```

#### 5. Implementation Report (Generated)
- **Location**: `docs/reports/F0XX-implementation-report.md`
- **Created by**: AI Developer Agent
- **Purpose**: Documents what was implemented, decisions made, blockers encountered

#### 6. Code Review Report (Generated)
- **Location**: `docs/reports/F0XX-code-review-report.md`
- **Created by**: AI Code Reviewer Agent
- **Purpose**: Detailed review findings with PASS/FAIL decision
- **Template**: `docs/reports/template/Code-Review-Report-Template.md`

---

## Critical Verification Checklists

These checklists address PodForger's **recurring pain points** and must be verified by Code Reviewer Agent.

### 1. Database Migration Verification ⚠️ CRITICAL

**Triggered when**: ANY code touches database schema

**Verification Steps**:
```markdown
[ ] 1. Alembic Migration Exists
    - File created in: backend/alembic/versions/YYYY_MM_DD_HHMM_description.py
    - Migration has descriptive name
    - upgrade() function complete
    - downgrade() function complete (for rollback)

[ ] 2. Migration Tested
    - Run: alembic upgrade head (no errors)
    - Run: alembic downgrade -1 (successful rollback)
    - Verify schema matches design doc

[ ] 3. docs/db_datamodel.md Updated
    - Table count updated in header (if new tables)
    - New/modified tables documented with:
      * All fields with types, nullability, defaults
      * Indexes documented
      * Foreign keys documented
      * Constraints documented
      * Referenced By section updated

[ ] 4. Test Database Updated
    - backend/tests/conftest.py updated (if schema change affects fixtures)
    - Tests run successfully against new schema
    - Test coverage ≥ 85% for new code

[ ] 5. Seed Data Created (if applicable)
    - Seed SQL file created in: database/seed/F0XX_seed.sql
    - Seed file is idempotent (can run multiple times safely)
    - Seed file tested manually
```

**Auto-Fail Criteria** (review must FAIL if any are true):
- ❌ Migration exists but `docs/db_datamodel.md` not updated
- ❌ Migration missing `downgrade()` function
- ❌ Tests don't reflect new schema
- ❌ Seed data missing for new config/reference tables

---

### 2. API Endpoint Alignment Verification ⚠️ CRITICAL

**Triggered when**: ANY new or modified API endpoint

**Verification Steps**:
```markdown
[ ] 1. Extract Backend Endpoints
    - Search backend code for: @router.post, @router.get, @router.put, @router.delete, @router.patch
    - List all full URLs (e.g., /api/v1/podcasts/{id}/episodes)

[ ] 2. Extract Frontend API Calls
    - Search frontend code for: fetch(), axios.get(), axios.post(), etc.
    - List all API URLs being called

[ ] 3. Compare Backend vs Frontend
    - Create comparison table:
      | Backend URL | Frontend URL | Match? |
      |-------------|--------------|--------|
    - Flag ANY mismatches

[ ] 4. Verify docs/api-design.md Updated
    - All new endpoints documented
    - Request/response schemas documented
    - Authentication requirements documented
    - Example requests/responses provided

[ ] 5. OpenAPI Schema Validation
    - Backend generates OpenAPI spec (FastAPI auto-generates)
    - Frontend types match backend schema
    - No schema drift
```

**Auto-Fail Criteria**:
- ❌ Frontend calls `/admin/test` but backend has `/api/v1/admin/test`
- ❌ Endpoint not documented in `docs/api-design.md`
- ❌ Request/response schemas don't match between frontend and backend
- ❌ Endpoint exists in frontend but not implemented in backend (or vice versa)

---

### 3. Seed Data Verification ⚠️ HIGH

**Triggered when**: New configuration data, reference data, or lookup tables added

**Verification Steps**:
```markdown
[ ] 1. Seed SQL File Exists
    - File created in: database/seed/F0XX_seed.sql
    - File has descriptive header comment

[ ] 2. Seed File Quality
    - SQL is idempotent (uses INSERT ... ON CONFLICT or similar)
    - SQL can be run multiple times without errors
    - SQL includes rollback instructions (as comments)

[ ] 3. Seed Data Tested
    - Run seed file against test database
    - Verify data inserted correctly
    - Verify re-running doesn't cause errors

[ ] 4. Seed Data Committed to Repo
    - File committed to git
    - File referenced in deployment documentation
```

**Auto-Fail Criteria**:
- ❌ New config table exists but no seed data
- ❌ Seed file not idempotent (fails on second run)
- ❌ Seed data not committed to git

---

### 4. Test-Driven Development (TDD) Verification ⚠️ CRITICAL

**Triggered**: ALWAYS (every implementation)

**Verification Steps**:
```markdown
[ ] 1. Tests Written BEFORE Implementation
    - Review git commit history
    - Tests should appear in commits before implementation code
    - If not possible to verify via git, check test coverage is comprehensive

[ ] 2. Test Coverage
    - Run: pytest --cov=backend --cov-report=term-missing
    - Overall coverage ≥ 85%
    - No critical paths untested
    - All error handling tested
    - All edge cases tested

[ ] 3. Test Quality
    - Tests follow AAA pattern (Arrange, Act, Assert)
    - Tests are isolated (don't depend on each other)
    - Tests use descriptive names
    - Tests cover happy path + error cases + edge cases

[ ] 4. All Tests Pass
    - pytest shows 100% pass rate
    - No skipped tests (unless explicitly justified)
    - No flaky tests
```

**Auto-Fail Criteria**:
- ❌ Test coverage < 85%
- ❌ Any tests failing
- ❌ Critical code paths not tested
- ❌ No tests for error handling

---

### 5. Security Verification ⚠️ HIGH

**Triggered**: ALWAYS (every implementation)

**Verification Steps**:
```markdown
[ ] 1. Input Validation
    - All user inputs validated (type, length, format)
    - SQL injection prevented (parameterized queries only)
    - XSS prevented (output sanitization)
    - Path traversal prevented (file path validation)

[ ] 2. Authentication & Authorization
    - Protected endpoints require authentication
    - Authorization checks implemented (role/permission)
    - No authentication bypass vulnerabilities

[ ] 3. Security Scanning
    - Run: bandit -r backend/
    - No HIGH or CRITICAL severity issues
    - Any exceptions documented and justified

[ ] 4. Secrets Management
    - No hardcoded secrets (API keys, passwords)
    - Secrets in environment variables
    - Secrets not committed to git
```

**Auto-Fail Criteria**:
- ❌ SQL injection vulnerability
- ❌ XSS vulnerability
- ❌ Authentication bypass
- ❌ Hardcoded secrets

---

### 6. Performance Verification 📊 MEDIUM

**Triggered when**: Database queries, API endpoints, or data processing added

**Verification Steps**:
```markdown
[ ] 1. Database Query Optimization
    - No N+1 queries
    - Appropriate indexes defined
    - Query EXPLAIN analyzed (for complex queries)
    - Pagination implemented for large result sets

[ ] 2. API Response Time
    - API endpoints respond in < 500ms (p95)
    - Slow endpoints documented with justification
    - Caching strategy defined (if applicable)

[ ] 3. Resource Usage
    - No memory leaks
    - Connections properly closed
    - File handles properly closed
```

---

## Common Pitfalls & Mitigations

### Pitfall 1: Database Changes Without Documentation

**Symptom**: Migration exists but `docs/db_datamodel.md` outdated
**Impact**: Developers confused, schema drift, integration issues
**Mitigation**: Code reviewer MUST verify Database Migration Checklist
**Prevention**: Design doc must document DB changes upfront

---

### Pitfall 2: Frontend/Backend URL Misalignment

**Symptom**: Frontend calls `/admin/test`, backend has `/api/v1/admin/test`
**Impact**: 404 errors, hours of debugging
**Mitigation**: Code reviewer MUST verify API Endpoint Alignment Checklist
**Prevention**: Design doc must document all endpoints; update `docs/api-design.md` BEFORE coding

---

### Pitfall 3: Missing Seed Data

**Symptom**: New config table exists but no seed data committed
**Impact**: Deployment fails, manual data entry required
**Mitigation**: Code reviewer MUST verify Seed Data Checklist
**Prevention**: Design doc must identify seed data requirements

---

### Pitfall 4: Tests Written After Implementation

**Symptom**: Code exists, tests added later as afterthought
**Impact**: Low test quality, missing edge cases, bugs
**Mitigation**: Code reviewer MUST verify TDD compliance
**Prevention**: Implementation prompt enforces RED-GREEN-REFACTOR cycle

---

### Pitfall 5: Partial Implementations

**Symptom**: TODO comments, stub functions, incomplete features
**Impact**: Tech debt, broken functionality, confusion
**Mitigation**: Code reviewer MUST verify Definition of Done
**Prevention**: Design doc must scope achievable work units

---

## Code Review Severity Levels

Code reviews categorize issues by severity to determine PASS/FAIL.

### CRITICAL 🔴 (Must Fix Before Merge)

Issues that BLOCK merge and require immediate fix:

- **Security Vulnerabilities**
  - SQL injection, XSS, authentication bypass
  - Hardcoded secrets, exposed API keys
  - Missing authorization checks

- **Data Loss Bugs**
  - Database corruption potential
  - Data deletion without confirmation
  - Missing foreign key constraints

- **Breaking Changes Without Migration**
  - API breaking changes without versioning
  - Database changes without migration
  - Incompatible schema changes

- **Missing Database Migration**
  - Code modifies DB but no Alembic migration
  - Migration missing downgrade() function

- **Test Coverage < 85%**
  - Overall coverage below threshold
  - Critical paths untested

- **API Endpoint Mismatch**
  - Frontend URL ≠ Backend URL
  - Endpoint not documented in `docs/api-design.md`

**Pass Criteria**: ZERO CRITICAL issues

---

### HIGH 🟠 (Should Fix Before Merge)

Issues that SHOULD be fixed before merge:

- **Missing Documentation**
  - API endpoints not in `docs/api-design.md`
  - DB changes not in `docs/db_datamodel.md`
  - CLAUDE.md not updated (if new patterns)

- **Missing Seed Data**
  - Config tables without seed SQL
  - Reference data not committed

- **Performance Issues**
  - N+1 queries
  - Missing database indexes
  - API response time > 1 second

- **Error Handling Gaps**
  - No try/catch for external APIs
  - No validation for user inputs
  - Generic error messages

- **Missing Rollback Procedure**
  - No documented rollback steps
  - Migration not tested in reverse

**Pass Criteria**: ZERO HIGH issues (or all documented and approved)

---

### MEDIUM 🟡 (Should Fix, Can Defer)

Issues that should be fixed but can be deferred to follow-up PR:

- **Code Style Inconsistencies**
  - Linting warnings (ruff, mypy)
  - Naming convention violations
  - Formatting issues

- **Suboptimal Patterns**
  - Code duplication
  - Complex conditionals
  - Overly long functions

- **Missing Edge Case Tests**
  - Happy path tested, edge cases not
  - Boundary conditions not tested

- **Documentation Clarity**
  - Confusing comments
  - Missing docstrings
  - Unclear variable names

**Pass Criteria**: Acknowledged and tracked (issue created)

---

### LOW ⚪ (Nice to Have)

Issues that are suggestions, not requirements:

- **Variable Naming Suggestions**
- **Code Comment Improvements**
- **Refactoring Opportunities**
- **Alternative Approaches**

**Pass Criteria**: No action required

---

### Review PASS/FAIL Decision

**PASS**: Zero CRITICAL + Zero HIGH issues
**FAIL**: Any CRITICAL or unresolved HIGH issues

---

## Definition of Done

Every feature must satisfy ALL criteria before merge:

### Code Quality ✅
- [ ] TDD followed (tests written before implementation)
- [ ] All tests pass (100% pass rate)
- [ ] Test coverage ≥ 85%
- [ ] No linting errors (ruff check passes)
- [ ] No type errors (mypy passes)
- [ ] No security vulnerabilities (bandit scan clean)

### Documentation ✅
- [ ] Design document complete in `docs/design/`
- [ ] API changes documented in `docs/api-design.md`
- [ ] DB changes documented in `docs/db_datamodel.md`
- [ ] CLAUDE.md updated (if new patterns)
- [ ] Code comments for complex logic
- [ ] Docstrings for all public functions

### Database (if applicable) ✅
- [ ] Alembic migration created and tested
- [ ] Migration rollback (downgrade) tested
- [ ] `docs/db_datamodel.md` updated
- [ ] Test database schema updated
- [ ] Seed data created and tested (if applicable)

### API Alignment (if applicable) ✅
- [ ] Backend endpoints match frontend calls (verified)
- [ ] `docs/api-design.md` documents all endpoints
- [ ] Request/response schemas match
- [ ] OpenAPI schema validated

### Code Review ✅
- [ ] Code review report generated
- [ ] Code review PASSED (zero CRITICAL, zero HIGH)
- [ ] All review issues resolved

### Deployment Ready ✅
- [ ] Feature works locally
- [ ] Feature works in test environment
- [ ] Rollback procedure documented and tested
- [ ] Performance requirements met

---

## Agent Launch Procedures

### How to Launch AI Agents

Each feature implementation requires launching 3 AI agents in sequence:

#### 1. Launch Developer Agent

**Input Required**:
- Design document: `docs/design/F0XX-Feature-Name.md`
- Implementation prompt: `docs/prompts/F0XX-implementation-prompt.md`

**Prompt to Launch**:
```
You are an AI Developer Agent implementing feature F0XX.

**Design Document**: docs/design/F0XX-Feature-Name.md
**Implementation Prompt**: docs/prompts/F0XX-implementation-prompt.md

Please read BOTH documents completely, then implement the feature following TDD (RED-GREEN-REFACTOR).

When complete, generate an implementation report in:
docs/reports/F0XX-implementation-report.md
```

**Output**:
- Working code with tests
- Implementation report

---

#### 2. Launch Code Reviewer Agent

**Input Required**:
- Design document: `docs/design/F0XX-Feature-Name.md`
- Review prompt: `docs/prompts/F0XX-review-prompt.md`
- Implemented code (from Step 1)

**Prompt to Launch**:
```
You are an AI Code Reviewer Agent reviewing feature F0XX.

**Design Document**: docs/design/F0XX-Feature-Name.md
**Review Prompt**: docs/prompts/F0XX-review-prompt.md

Please review the implemented code against the design document, checking:
- TDD compliance
- Database migration checklist
- API alignment checklist
- Seed data checklist
- Security checklist
- Definition of Done

Generate a code review report with PASS/FAIL decision in:
docs/reports/F0XX-code-review-report.md
```

**Output**:
- Code review report with PASS/FAIL

---

#### 3. Launch Fixer Agent (if review FAILED)

**Input Required**:
- Design document: `docs/design/F0XX-Feature-Name.md`
- Code review report: `docs/reports/F0XX-code-review-report.md` (with FAIL status)
- Original implementation code

**Prompt to Launch**:
```
You are an AI Fixer Agent resolving code review issues for feature F0XX.

**Design Document**: docs/design/F0XX-Feature-Name.md
**Failed Code Review Report**: docs/reports/F0XX-code-review-report.md

The code review FAILED. Please:
1. Read the review report and identify all CRITICAL and HIGH issues
2. Fix each issue while maintaining test coverage
3. Re-run tests to ensure all pass
4. Document fixes made

After fixing, request a NEW code review (return to Step 2).
```

**Output**:
- Fixed code
- Loop back to Code Reviewer Agent

---

## Templates Location

All templates are located in subdirectories:

### Design Templates
- **Location**: `docs/design/template/`
- **Files**:
  - `Design-Document-Template.md` - Complete design doc template

### Prompt Templates
- **Location**: `docs/prompts/template/`
- **Files**:
  - `Implementation-Prompt-Template.md` - Developer agent prompt template
  - `Code-Review-Prompt-Template.md` - Reviewer agent prompt template
  - `Agent-Launch-Template.md` - Agent launch prompts template

### Report Templates
- **Location**: `docs/reports/template/`
- **Files**:
  - `Code-Review-Report-Template.md` - Review report template
  - `Implementation-Report-Template.md` - Implementation report template

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-11-09 | Initial guideline document |

---

## References

- **PodForger Coding Guidelines**: `CLAUDE.md`
- **Database Schema Reference**: `docs/db_datamodel.md`
- **API Design Reference**: `docs/api-design.md`
- **Project Roadmap**: `docs/project_roadmap.md`
- **Future Enhancements**: `docs/design/Future_Enhancements_Phase*.md`

---

**Document End**
