# Code Review Prompt: F046-Part1 - Analytics Database Schema & Event Tracking

**Feature**: F046-Part1 - Creator Analytics Dashboard: Database Schema & Event Tracking Infrastructure
**Design Document**: `docs/design/F046-Part1-Database-Event-Tracking.md`
**Implementation Prompt**: `docs/prompts/F046-Part1-implementation-prompt.md`
**Review Type**: Comprehensive Code Quality & Security Review
**Target Agent**: AI Code Reviewer Agent

---

## Instructions for AI Code Reviewer Agent

You are reviewing the implementation of **F046-Part1: Analytics Database Schema & Event Tracking Infrastructure** for PodForger.

### Review Scope

**Files to Review**:
- `backend/alembic/versions/2025_11_09_*_f046_part1_analytics_schema.py` - Migration
- `backend/app/models/analytics.py` - SQLAlchemy models (7 models)
- `backend/app/services/analytics_event_tracker.py` - Event tracking service
- `backend/tests/unit/models/test_analytics_models.py` - Model tests
- `backend/tests/unit/services/test_analytics_event_tracker.py` - Service tests
- `backend/tests/integration/test_analytics_tracking_e2e.py` - Integration tests
- `backend/tests/performance/test_analytics_event_performance.py` - Performance tests
- `docs/db_datamodel.md` - Updated documentation

---

## Review Process (7 Stages)

Perform systematic review in **7 sequential stages**. Document findings for each stage.

---

### Stage 1: TDD Compliance Verification ⚠️ CRITICAL

**Purpose**: Verify strict RED-GREEN-REFACTOR workflow was followed

**Checklist**:
- [ ] **Git history shows tests before implementation**
  - Run: `git log --oneline --name-status` and verify test commits precede implementation commits
  - For EACH feature, there should be test commit THEN implementation commit
- [ ] **All tests exist and pass**
  - Run: `pytest backend/tests/unit/models/test_analytics_models.py -v`
  - Run: `pytest backend/tests/unit/services/test_analytics_event_tracker.py -v`
  - Run: `pytest backend/tests/integration/test_analytics_tracking_e2e.py -v`
  - Expected: ≥85 tests, all passing
- [ ] **No implementation code without corresponding tests**
  - For each public method in `AnalyticsEventTracker`, there must be ≥3 tests
  - For each model, there must be tests for constraints, relationships, defaults
- [ ] **No TODO comments in production code**
- [ ] **No stub functions (raise NotImplementedError)**
- [ ] **No commented-out code blocks**

**RED FLAGS** (Automatic rejection if found):
- ❌ Implementation commits before test commits
- ❌ Functions/methods without tests
- ❌ TODO comments in production code
- ❌ Stub functions or placeholders

**Output**:
```markdown
## Stage 1: TDD Compliance

**Status**: ✅ PASS / ❌ FAIL

**Git History**:
- [Date] [Commit Hash] Add analytics models tests (40 tests) ✅
- [Date] [Commit Hash] Implement analytics models ✅
- [Date] [Commit Hash] Add event tracker service tests (30 tests) ✅
- [Date] [Commit Hash] Implement event tracker service ✅

**Test Execution**:
- Model tests: 40 passed ✅
- Service tests: 30 passed ✅
- Integration tests: 15 passed ✅
- Performance tests: 5 passed ✅
- Total: 90 tests

**Violations Found**:
- None / [List violations]
```

---

### Stage 2: Test Coverage Analysis

**Purpose**: Verify 85%+ test coverage requirement

**Checklist**:
- [ ] **Overall coverage ≥ 85%**
  - Run: `pytest --cov=backend/app/models/analytics --cov=backend/app/services/analytics_event_tracker --cov-report=term-missing --cov-report=html`
  - Check coverage report for gaps
- [ ] **Critical paths 100% covered**
  - Event tracking methods: 100% coverage
  - IP hashing: 100% coverage
  - Device parsing: 100% coverage
- [ ] **Edge cases tested**
  - Invalid event types (should raise IntegrityError)
  - Completion percentage out of range (should raise)
  - Null handling for optional fields
  - Foreign key cascade deletes
- [ ] **Error handling tested**
  - Database connection failures
  - Invalid input data
  - Missing episodes/podcasts

**Coverage Requirements**:
- `backend/app/models/analytics.py`: ≥85%
- `backend/app/services/analytics_event_tracker.py`: ≥90% (critical service)
- All public methods: 100%

**Output**:
```markdown
## Stage 2: Test Coverage

**Status**: ✅ PASS / ❌ FAIL

**Coverage Report**:
- Overall: 87% (target: 85%) ✅
- models/analytics.py: 86% ✅
- services/analytics_event_tracker.py: 92% ✅

**Untested Lines**:
- [File:Line] [Reason if acceptable]

**Missing Test Cases**:
- None / [List missing tests]
```

---

### Stage 3: Database Schema Review

**Purpose**: Verify database design correctness and performance

**Checklist**:
- [ ] **Migration correctness**
  - [ ] All 7 tables created in upgrade()
  - [ ] All 7 tables dropped in downgrade()
  - [ ] All indexes created (including partial indexes)
  - [ ] All foreign keys with correct ON DELETE behavior
  - [ ] All check constraints implemented
  - [ ] Unique constraints on composite keys (podcast_id + date)
  - [ ] Triggers created for updated_at columns
- [ ] **Migration tested**
  - Run: `alembic upgrade head` (verify no errors)
  - Run: `alembic downgrade -1` (verify clean rollback)
  - Check tables exist: `psql -c "\dt analytics_*"`
- [ ] **Index strategy optimal**
  - Queries on episode_id + event_timestamp use index
  - Partial index for recent events (7-day window)
  - No missing indexes for common query patterns
- [ ] **Data types appropriate**
  - BIGINT for high-volume event_id ✅
  - UUID for session_id, listener_id ✅
  - CHAR(2) for country_code (ISO 3166-1) ✅
  - Numeric(5,2) for percentages ✅
  - TIMESTAMP WITH TIME ZONE for timestamps ✅
- [ ] **Constraints enforced**
  - Event type enum constraint
  - Device type enum constraint
  - Platform enum constraint
  - Completion percentage 0-100 range
  - XOR constraint for topic_id/caster_id

**Performance Checks**:
- [ ] Partial index for recent events query < 100ms
- [ ] Bulk insert 1000 events < 1 second

**Output**:
```markdown
## Stage 3: Database Schema Review

**Status**: ✅ PASS / ❌ FAIL

**Migration**:
- Upgrade successful: ✅
- Downgrade successful: ✅
- Tables created: 7/7 ✅

**Index Verification**:
- [List indexes created]
- Partial index for recent events: ✅

**Performance**:
- Recent events query: 45ms ✅
- Bulk insert 1000 events: 0.8s ✅

**Issues Found**:
- None / [List issues]
```

---

### Stage 4: Security Review

**Purpose**: Verify privacy compliance and security best practices

**Checklist**:
- [ ] **Privacy compliance (GDPR/CCPA)**
  - [ ] IP addresses NEVER stored in plaintext
  - [ ] IP addresses hashed with SHA-256 (64-char hex)
  - [ ] Hash verification: same IP → same hash
  - [ ] Listener IDs are anonymous UUIDs (not linked to users)
  - [ ] No PII in analytics_events table
  - [ ] User agent sanitized (no email/phone patterns)
- [ ] **SQL injection prevention**
  - [ ] All queries use SQLAlchemy ORM (no raw SQL concatenation)
  - [ ] Parameterized queries only
  - [ ] No user input directly in SQL strings
- [ ] **Access control**
  - [ ] Event tracking service does not expose sensitive data in logs
  - [ ] No plaintext IPs in log messages
  - [ ] Errors logged without sensitive details
- [ ] **Data retention**
  - [ ] Background job spec for 90-day cleanup (future Part 2)
  - [ ] Aggregated data retained 2 years

**Security Tests**:
- [ ] Test: IP address never stored plaintext
- [ ] Test: IP hash is SHA-256 (64 chars)
- [ ] Test: No PII in event data
- [ ] Test: User agent sanitized

**Output**:
```markdown
## Stage 4: Security Review

**Status**: ✅ PASS / ❌ FAIL

**Privacy Compliance**:
- IP hashing: SHA-256 ✅
- Listener anonymization: UUID ✅
- No PII in events: ✅

**SQL Injection**:
- All queries parameterized: ✅
- No raw SQL concatenation: ✅

**Vulnerabilities Found**:
- None / [List vulnerabilities with severity]

**Security Test Results**:
- IP privacy test: ✅
- PII prevention test: ✅
```

---

### Stage 5: Code Quality & Architecture

**Purpose**: Verify code follows best practices and project conventions

**Checklist**:
- [ ] **Code organization**
  - [ ] Models in `backend/app/models/analytics.py` ✅
  - [ ] Service in `backend/app/services/analytics_event_tracker.py` ✅
  - [ ] Tests in appropriate directories (unit/, integration/, performance/)
- [ ] **Naming conventions**
  - [ ] snake_case for Python variables/functions ✅
  - [ ] Classes in PascalCase ✅
  - [ ] Private methods prefixed with underscore ✅
- [ ] **Type hints**
  - [ ] All public methods have type hints
  - [ ] Return types specified
  - [ ] Optional types used correctly
- [ ] **Docstrings**
  - [ ] All public classes have docstrings (Google style)
  - [ ] All public methods have docstrings
  - [ ] Complex private methods have comments
- [ ] **Error handling**
  - [ ] Event tracking failures logged but don't raise (non-blocking)
  - [ ] Database rollback on error
  - [ ] Specific exception types caught (not bare except:)
- [ ] **Async/await patterns**
  - [ ] All database operations async
  - [ ] Await used correctly
  - [ ] No blocking I/O in async functions

**Code Smells**:
- [ ] No magic numbers (use constants)
- [ ] No deeply nested loops/conditions
- [ ] No duplicate code (DRY principle)
- [ ] Functions < 50 lines (preferably < 30)

**Output**:
```markdown
## Stage 5: Code Quality & Architecture

**Status**: ✅ PASS / ❌ FAIL

**Conventions**:
- Naming: ✅
- Type hints: ✅
- Docstrings: ✅

**Error Handling**:
- Non-blocking event tracking: ✅
- Proper exception handling: ✅

**Code Smells**:
- None / [List code smells]

**Recommendations**:
- [Improvement suggestions]
```

---

### Stage 6: Performance Review

**Purpose**: Verify performance requirements met

**Checklist**:
- [ ] **Event tracking latency**
  - Target: < 10ms per event (P95)
  - Run: `pytest backend/tests/performance/test_analytics_event_performance.py::test_track_event_latency_under_10ms`
  - Verify: P95 latency < 10ms
- [ ] **Bulk insert throughput**
  - Target: > 1000 events/second
  - Run: `pytest backend/tests/performance/test_analytics_event_performance.py::test_bulk_event_insert_1000_events_under_1_second`
  - Verify: 1000 inserts < 1 second
- [ ] **Query performance**
  - Recent events query: < 100ms
  - Partial index utilized
- [ ] **Resource usage**
  - No memory leaks (monitor with profiler)
  - Database connections properly closed
  - No N+1 query patterns

**Performance Tests**:
- [ ] Event insert latency test exists and passes
- [ ] Bulk insert test exists and passes
- [ ] Query performance test exists and passes

**Output**:
```markdown
## Stage 6: Performance Review

**Status**: ✅ PASS / ❌ FAIL

**Performance Metrics**:
- Event insert latency (P95): 8ms ✅ (target: < 10ms)
- Bulk insert throughput: 1200/s ✅ (target: > 1000/s)
- Recent events query: 45ms ✅ (target: < 100ms)

**Performance Tests**:
- All performance tests passing: ✅

**Bottlenecks**:
- None / [List bottlenecks]
```

---

### Stage 7: Documentation Review

**Purpose**: Verify documentation updated and accurate

**Checklist**:
- [ ] **db_datamodel.md updated**
  - [ ] Table count incremented (42 → 49)
  - [ ] New "Analytics Tables" section added
  - [ ] All 7 tables documented with:
    - Table description
    - All fields with types, nullable, defaults
    - All indexes listed
    - All constraints documented
    - Foreign key relationships shown
  - [ ] Examples provided for common queries
- [ ] **CLAUDE.md updated**
  - [ ] F046-Part1 referenced in appropriate section
  - [ ] Analytics infrastructure noted
- [ ] **Code comments**
  - [ ] Complex logic explained
  - [ ] Privacy implementation documented
  - [ ] Performance optimizations noted
- [ ] **Implementation report exists**
  - [ ] File: `docs/reports/F046-Part1-implementation-report.md`
  - [ ] Contains test results, coverage, blockers

**Output**:
```markdown
## Stage 7: Documentation Review

**Status**: ✅ PASS / ❌ FAIL

**Documentation Updated**:
- db_datamodel.md: ✅ (table count updated, all tables documented)
- CLAUDE.md: ✅ (F046-Part1 referenced)
- Implementation report: ✅

**Documentation Issues**:
- None / [List issues]
```

---

## Final Review Summary

**Template**:

```markdown
# Code Review Summary: F046-Part1

**Reviewer**: AI Code Reviewer Agent
**Date**: 2025-11-09
**Overall Status**: ✅ APPROVED / ⚠️ APPROVED WITH MINOR CHANGES / ❌ REJECTED

---

## Stage Results

| Stage | Status | Critical Issues | Warnings |
|-------|--------|-----------------|----------|
| 1. TDD Compliance | ✅ PASS | 0 | 0 |
| 2. Test Coverage | ✅ PASS | 0 | 0 |
| 3. Database Schema | ✅ PASS | 0 | 0 |
| 4. Security Review | ✅ PASS | 0 | 0 |
| 5. Code Quality | ✅ PASS | 0 | 1 |
| 6. Performance | ✅ PASS | 0 | 0 |
| 7. Documentation | ✅ PASS | 0 | 0 |

---

## Critical Issues (Must Fix Before Merge)

**None** / [List critical issues]

---

## Warnings (Should Fix)

**None** / [List warnings]

Example warning:
- [ ] `analytics_event_tracker.py:123` - Consider extracting `_parse_device_type` to separate utility module for reusability

---

## Recommendations (Optional Improvements)

- [ ] Add caching for device type parsing (low priority)
- [ ] Consider adding Sentry integration for error tracking (future enhancement)

---

## Security Findings

**Privacy Compliance**: ✅ PASS
- IP hashing: Implemented correctly with SHA-256
- No PII in analytics events
- Listener IDs anonymous

**Vulnerabilities**: None found

---

## Performance Findings

**Metrics**:
- Event insert latency: 8ms (target: < 10ms) ✅
- Bulk insert: 1200/s (target: > 1000/s) ✅
- Query performance: All queries < 100ms ✅

**Optimization Opportunities**:
- None critical

---

## Test Results

**Coverage**: 87% (target: 85%) ✅

**Test Breakdown**:
- Model tests: 40 passed ✅
- Service tests: 30 passed ✅
- Integration tests: 15 passed ✅
- Performance tests: 5 passed ✅
- **Total**: 90 passed, 0 failed ✅

---

## Final Recommendation

**Approve for merge**: ✅ YES / ❌ NO

**Justification**:
Implementation meets all requirements:
- TDD workflow followed correctly
- Test coverage exceeds target (87%)
- All database constraints implemented
- Privacy compliance verified
- Performance targets met
- Documentation complete

**Next Steps**:
1. Merge to main branch
2. Deploy migration to development environment
3. Proceed to F046-Part2: Backend Analytics Services & API

---

**Signature**: AI Code Reviewer Agent
**Date**: 2025-11-09
```

---

## Rejection Criteria (Automatic Rejection)

**Reject immediately if ANY of the following**:

- ❌ TDD not followed (implementation before tests)
- ❌ Test coverage < 85%
- ❌ Critical security vulnerability found
- ❌ IP addresses stored in plaintext
- ❌ SQL injection vulnerability
- ❌ Migration fails to upgrade or downgrade
- ❌ Performance requirements not met (> 10ms latency)
- ❌ Documentation not updated

---

**Document End**
