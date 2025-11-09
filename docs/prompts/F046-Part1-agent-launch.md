# Agent Launch Prompts: F046-Part1 - Analytics Database Schema & Event Tracking

**Feature**: F046-Part1 - Creator Analytics Dashboard: Database Schema & Event Tracking Infrastructure
**Design Document**: `docs/design/F046-Part1-Database-Event-Tracking.md`
**Implementation Prompt**: `docs/prompts/F046-Part1-implementation-prompt.md`
**Review Prompt**: `docs/prompts/F046-Part1-review-prompt.md`

---

## Overview

This document contains **copy-paste ready prompts** for launching AI agents to implement, review, and fix F046-Part1.

**Workflow**:
1. **Developer Agent** - Implements the feature following TDD
2. **Reviewer Agent** - Reviews code for quality, security, performance
3. **Fixer Agent** - Addresses review findings (if needed)

---

## Prompt 1: Launch Developer Agent

**Purpose**: Implement F046-Part1 following strict TDD workflow

**Agent Type**: AI Developer Agent (backend-architect or general-purpose)

**Copy-Paste Prompt**:

```
I need you to implement F046-Part1: Creator Analytics Dashboard - Database Schema & Event Tracking Infrastructure.

**Your Task**:
Implement the foundational analytics infrastructure for PodForger following strict TDD discipline.

**Design Document**: `docs/design/F046-Part1-Database-Event-Tracking.md`
**Implementation Instructions**: `docs/prompts/F046-Part1-implementation-prompt.md`

**CRITICAL REQUIREMENTS**:
1. ⚠️ **MANDATORY TDD**: You MUST follow RED-GREEN-REFACTOR workflow
   - 🔴 RED: Write failing test first
   - 🟢 GREEN: Write minimal code to pass test
   - 🔵 REFACTOR: Clean up while keeping tests green
   - NO EXCEPTIONS - Code before tests will be rejected

2. **Deliverables**:
   - Alembic migration creating 7 analytics tables
   - 7 SQLAlchemy models (AnalyticsEvent, ListenerSession, etc.)
   - AnalyticsEventTracker service (event tracking with privacy)
   - 85+ tests (40 model + 30 service + 15 integration + 5 performance)
   - Updated documentation (db_datamodel.md, CLAUDE.md)

3. **Implementation Order** (from implementation prompt):
   - Phase 1: Database Schema & Migration (Days 1-2)
   - Phase 2: Event Tracking Service (Days 2-3)
   - Phase 3: Integration Testing (Day 3)
   - Phase 4: Documentation Update (Day 4)

4. **Quality Standards**:
   - Test coverage ≥ 85%
   - Event tracking latency < 10ms
   - Privacy compliance: IP hashing, no PII
   - All 7 tables with proper indexes, constraints, foreign keys

**Read these files before starting**:
1. `docs/design/F046-Part1-Database-Event-Tracking.md` (design spec)
2. `docs/prompts/F046-Part1-implementation-prompt.md` (detailed instructions)
3. `docs/db_datamodel.md` (current database schema)
4. `CLAUDE.md` (project conventions and TDD requirements)

**When complete**:
1. Run all tests: `pytest backend/tests/ -v`
2. Check coverage: `pytest --cov=backend/app/models/analytics --cov=backend/app/services/analytics_event_tracker --cov-report=term-missing`
3. Verify migration: `alembic upgrade head && alembic downgrade -1`
4. Create implementation report: `docs/reports/F046-Part1-implementation-report.md`
5. Report completion with test results and coverage percentage

**Start by reading the design document, then write your first test.**

TDD is non-negotiable. Tests first, always.
```

---

## Prompt 2: Launch Reviewer Agent

**Purpose**: Review implementation for quality, security, and performance

**Agent Type**: AI Code Reviewer Agent (code-reviewer)

**Copy-Paste Prompt**:

```
I need you to perform a comprehensive code review for F046-Part1: Analytics Database Schema & Event Tracking Infrastructure.

**Your Task**:
Conduct a systematic 7-stage code review following the review protocol.

**Review Instructions**: `docs/prompts/F046-Part1-review-prompt.md`
**Design Document**: `docs/design/F046-Part1-Database-Event-Tracking.md`

**Files to Review**:
- `backend/alembic/versions/2025_11_09_*_f046_part1_analytics_schema.py`
- `backend/app/models/analytics.py` (7 models)
- `backend/app/services/analytics_event_tracker.py`
- `backend/tests/unit/models/test_analytics_models.py`
- `backend/tests/unit/services/test_analytics_event_tracker.py`
- `backend/tests/integration/test_analytics_tracking_e2e.py`
- `backend/tests/performance/test_analytics_event_performance.py`
- `docs/db_datamodel.md`
- `docs/reports/F046-Part1-implementation-report.md`

**Review Stages** (systematic, sequential):
1. **TDD Compliance Verification** ⚠️ CRITICAL
   - Verify git history shows tests before implementation
   - Check for TODOs, stubs, placeholder code
   - Verify 85+ tests exist and pass

2. **Test Coverage Analysis**
   - Run coverage report (target: ≥85%)
   - Identify untested code paths
   - Verify edge cases tested

3. **Database Schema Review**
   - Verify all 7 tables created correctly
   - Check indexes (including partial indexes)
   - Test migration upgrade/downgrade
   - Verify constraints enforced

4. **Security Review** ⚠️ CRITICAL
   - VERIFY: IP addresses NEVER stored in plaintext
   - VERIFY: IP hashing with SHA-256
   - VERIFY: No PII in analytics events
   - VERIFY: SQL injection prevention (parameterized queries)

5. **Code Quality & Architecture**
   - Check naming conventions
   - Verify type hints
   - Review error handling
   - Check async/await patterns

6. **Performance Review**
   - Event insert latency < 10ms (P95)
   - Bulk insert > 1000/s
   - Query performance < 100ms

7. **Documentation Review**
   - Verify db_datamodel.md updated (table count 42→49)
   - Verify CLAUDE.md updated
   - Check implementation report exists

**AUTOMATIC REJECTION if**:
- ❌ TDD not followed (implementation before tests)
- ❌ Test coverage < 85%
- ❌ IP addresses stored in plaintext
- ❌ SQL injection vulnerability
- ❌ Migration fails
- ❌ Performance targets not met

**Deliverable**:
Create comprehensive review summary using template from review prompt.

**Read the review prompt first for detailed instructions.**
```

---

## Prompt 3: Launch Fixer Agent

**Purpose**: Address code review findings and fix issues

**Agent Type**: AI Developer Agent (backend-architect or general-purpose)

**Copy-Paste Prompt**:

```
I need you to address code review findings for F046-Part1: Analytics Database Schema & Event Tracking Infrastructure.

**Your Task**:
Fix all critical issues and warnings identified in the code review.

**Code Review Report**: `docs/reviews/F046-Part1-code-review-report.md` (read this first)
**Design Document**: `docs/design/F046-Part1-Database-Event-Tracking.md`
**Original Implementation Prompt**: `docs/prompts/F046-Part1-implementation-prompt.md`

**CRITICAL**: You MUST continue following TDD workflow when making fixes:
- 🔴 RED: Write test that fails due to the bug/issue
- 🟢 GREEN: Fix the code to make test pass
- 🔵 REFACTOR: Clean up if needed

**Process**:
1. Read the code review report thoroughly
2. Prioritize fixes:
   - **CRITICAL** (blocking merge): Fix immediately
   - **WARNINGS** (should fix): Address if time permits
   - **RECOMMENDATIONS** (optional): Skip for now
3. For each issue:
   - Write test that exposes the issue (if not already tested)
   - Fix the code
   - Verify test passes
   - Run full test suite to ensure no regressions
4. Update implementation report with fixes made

**Example Fix Workflow**:

If review found: "IP address stored in plaintext in analytics_events.ip_address"

1. 🔴 RED: Write test
```python
def test_ip_address_never_stored_plaintext(self, test_db):
    """Should never store IP in plaintext"""
    tracker = AnalyticsEventTracker(test_db)
    request = self._mock_request(client_ip="203.0.113.42")

    await tracker.track_play_event(episode_id=1, request=request)

    event = test_db.query(AnalyticsEvent).first()
    assert "203.0.113.42" not in str(event.ip_address_hash)
    assert len(event.ip_address_hash) == 64  # SHA-256
```

2. 🟢 GREEN: Fix code
```python
def _track_event(self, ...):
    ip_hash = self._hash_ip_address(request.client.host)  # Hash instead of store
    event = AnalyticsEvent(
        ip_address_hash=ip_hash,  # Store hash, not plaintext
        ...
    )
```

3. 🔵 REFACTOR: Verify all tests pass
```bash
pytest backend/tests/ -v
```

**After fixing all critical issues**:
1. Run full test suite
2. Run coverage report
3. Update implementation report with fixes
4. Request re-review from Reviewer Agent

**Start by reading the code review report to understand all findings.**
```

---

## Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     F046-Part1 Implementation                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                  ┌─────────────────────┐
                  │  Launch Developer   │
                  │      Agent          │
                  │  (Prompt 1)         │
                  └─────────┬───────────┘
                            │
                            │ Implements feature
                            │ following TDD
                            │
                            ▼
                  ┌─────────────────────┐
                  │   Implementation    │
                  │     Complete        │
                  │  (90+ tests pass)   │
                  └─────────┬───────────┘
                            │
                            ▼
                  ┌─────────────────────┐
                  │  Launch Reviewer    │
                  │      Agent          │
                  │  (Prompt 2)         │
                  └─────────┬───────────┘
                            │
                            │ Performs 7-stage
                            │ code review
                            │
                            ▼
                      ┌─────────────┐
                      │   Review    │
                      │  Complete   │
                      └──────┬──────┘
                             │
                 ┌───────────┴───────────┐
                 │                       │
                 ▼                       ▼
          ✅ APPROVED            ⚠️ NEEDS FIXES
                 │                       │
                 │                       ▼
                 │             ┌─────────────────────┐
                 │             │   Launch Fixer      │
                 │             │      Agent          │
                 │             │   (Prompt 3)        │
                 │             └─────────┬───────────┘
                 │                       │
                 │                       │ Fixes issues
                 │                       │ following TDD
                 │                       │
                 │                       ▼
                 │             ┌─────────────────────┐
                 │             │   Re-run Review     │
                 │             │   (Prompt 2 again)  │
                 │             └─────────┬───────────┘
                 │                       │
                 └───────────────────────┘
                             │
                             ▼
                   ┌─────────────────────┐
                   │   ✅ APPROVED       │
                   │   Merge to main     │
                   └─────────────────────┘
                             │
                             ▼
                   ┌─────────────────────┐
                   │  Proceed to Part 2  │
                   │  (Backend Services) │
                   └─────────────────────┘
```

---

## Quick Reference

**For Developer**:
- Read: Design doc → Implementation prompt → Start with tests
- Follow: RED → GREEN → REFACTOR
- Deliverables: Migration + Models + Service + 85+ Tests + Docs

**For Reviewer**:
- Read: Review prompt → Perform 7-stage review
- Focus: TDD compliance, security (IP hashing!), performance, coverage
- Deliverable: Review report with APPROVE/REJECT decision

**For Fixer**:
- Read: Review report → Fix critical issues with TDD
- Follow: Write test for bug → Fix code → Verify tests pass
- Deliverable: Fixed code + updated implementation report

---

**Document End**
