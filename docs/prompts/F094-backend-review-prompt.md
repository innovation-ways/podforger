# F094 Backend Code Review Prompt

**Feature**: Usage History View - Backend API
**Design Document**: `docs/design/DD-F094-Usage-History.md`
**Implementation Prompt**: `docs/prompts/F094-backend-implementation-prompt.md`

---

## Review Context

You are reviewing the backend implementation of F094 Usage History feature. The implementation should provide a paginated API endpoint for retrieving usage history with running balance calculations.

**Required Documents to Review:**
1. `docs/design/DD-F094-Usage-History.md` - Design specification
2. `docs/prompts/F094-backend-implementation-prompt.md` - Implementation requirements
3. Implementation report (if generated)

---

## Files to Review

### New Files
- `backend/app/schemas/usage.py`
- `backend/app/services/usage_history_service.py`
- `backend/app/api/v1/usage.py`
- `backend/tests/unit/services/test_usage_history_service.py`
- `backend/tests/integration/api/test_usage_history_api.py`

### Modified Files
- `backend/app/api/v1/__init__.py` (router registration)

---

## Review Checklist

### 1. Schema Verification ⚠️ HIGH

```markdown
[ ] UsageEventMetadata schema has all optional fields
    - episode_id, episode_title, package_name, invoice_id, tier

[ ] UsageHistoryEvent schema has all required fields
    - id, type, minutes, balance_after, description, created_at

[ ] UsageEventType literal matches design
    - 'monthly_quota', 'purchase', 'consumption', 'expired', 'manual_grant'

[ ] UsageHistoryResponse structure matches API spec
    - events: list[UsageHistoryEvent]
    - summary: UsageSummary
    - pagination: UsagePagination

[ ] All schemas use proper Pydantic V2 syntax
    - BaseModel, Field, proper type hints
```

### 2. Service Layer Verification ⚠️ CRITICAL

```markdown
[ ] Running balance calculation is correct
    - Uses cumulative sum up to and including each event
    - Orders by created_at then usage_record_id
    - Returns historical balance (not current)

[ ] Type filtering works correctly
    - Filters by record_type when types provided
    - Shows all types when types is None/empty

[ ] Date filtering works correctly
    - Includes events >= from_date
    - Includes events <= to_date
    - Both from_date and to_date are optional

[ ] Pagination with cursor works correctly
    - Uses usage_record_id as cursor
    - Returns limit+1 to check has_more
    - next_cursor is correct (last event's ID if has_more)

[ ] This month summary is correct
    - Uses user's current billing period (from subscription)
    - Counts consumption records as episodes_generated
    - Sums absolute minutes for minutes_used

[ ] Expiring soon detection is correct
    - Finds packages expiring within 30 days
    - Calculates remaining minutes (original - consumed)
    - Returns only packages with remaining > 0
    - Returns soonest expiring first

[ ] Description building is correct
    - monthly_quota: "{tier} tier monthly allocation"
    - purchase: Uses record description or "Minute package"
    - consumption: "Episode: {title}" (joins with episodes)
    - expired: "Unused minutes expired"
    - manual_grant: Uses record description or "Admin credit"
```

### 3. API Endpoint Verification ⚠️ CRITICAL

```markdown
[ ] Endpoint path is correct: GET /api/v1/usage/history

[ ] Query parameters match specification
    - types: list[str] (optional)
    - from_date: datetime (optional)
    - to_date: datetime (optional)
    - cursor: str (optional)
    - limit: int with ge=1, le=100, default=50

[ ] Authentication is required
    - Uses get_current_user dependency

[ ] Response model is correct
    - response_model=UsageHistoryResponse

[ ] Router is properly registered in __init__.py
```

### 4. Security Verification ⚠️ CRITICAL

```markdown
[ ] User can only access their own data
    - Service uses current_user.user_id
    - No way to query other users' history

[ ] Input validation is proper
    - Types are validated against allowed values
    - Dates are parsed correctly
    - Limit is bounded (1-100)

[ ] No SQL injection vulnerabilities
    - Uses SQLAlchemy ORM/parameterized queries
    - No raw SQL with string interpolation

[ ] No sensitive data exposed
    - No password fields, tokens, or secrets in response
```

### 5. Performance Verification ⚠️ HIGH

```markdown
[ ] Running balance uses efficient query
    - Window function preferred over subquery loop
    - Single pass calculation, not N queries

[ ] Pagination prevents large result sets
    - Default limit is 50
    - Max limit is 100
    - Cursor-based (not offset-based)

[ ] Joins are efficient
    - Only necessary joins (episodes for consumption)
    - Uses indexes on user_id, created_at

[ ] Summary queries are optimized
    - Single query for this_month stats
    - Single query for expiring_soon
```

### 6. Test Verification ⚠️ CRITICAL

```markdown
[ ] Unit tests exist for UsageHistoryService
    - test_get_usage_history_returns_events_in_descending_order
    - test_get_usage_history_calculates_running_balance_correctly
    - test_get_usage_history_filters_by_type
    - test_get_usage_history_filters_by_date_range
    - test_get_usage_history_pagination_with_cursor
    - test_get_usage_history_empty_history
    - test_get_summary_this_month_stats
    - test_get_summary_expiring_soon_found
    - test_get_summary_expiring_soon_none_expiring
    - test_build_event_description_for_all_types

[ ] Integration tests exist for API endpoint
    - test_get_usage_history_requires_authentication
    - test_get_usage_history_returns_200_with_valid_response
    - test_get_usage_history_type_filter
    - test_get_usage_history_date_filter
    - test_get_usage_history_pagination_flow
    - test_get_usage_history_includes_summary

[ ] Test coverage >= 85% for new code

[ ] All tests pass
```

### 7. Code Quality Verification ⚠️ MEDIUM

```markdown
[ ] Type hints on all functions
[ ] Docstrings on all public methods
[ ] No hardcoded magic numbers
[ ] Consistent naming conventions (snake_case)
[ ] Proper error handling with HTTPException
[ ] All async functions use await properly
[ ] No unused imports
[ ] ruff check passes
[ ] mypy check passes
```

### 8. TDD Compliance Verification ⚠️ HIGH

```markdown
[ ] Tests were written before implementation
    - Check git commit history if available
    - Verify test coverage is comprehensive

[ ] Tests follow AAA pattern
    - Arrange: Setup test data
    - Act: Call method under test
    - Assert: Verify results

[ ] Edge cases are tested
    - Empty history
    - No matching filters
    - Single event
    - Large result sets
    - Expired packages
```

---

## Severity Levels

### CRITICAL 🔴 (Must Fix)
- Security vulnerabilities (data leakage, auth bypass)
- Running balance calculation errors
- Incorrect API response structure
- Missing authentication
- Test coverage < 85%

### HIGH 🟠 (Should Fix)
- Missing edge case handling
- Performance issues (N+1 queries)
- Incomplete test coverage
- Missing error handling
- Pagination bugs

### MEDIUM 🟡 (Should Fix, Can Defer)
- Code style issues
- Missing docstrings
- Suboptimal query structure
- Minor naming inconsistencies

### LOW ⚪ (Nice to Have)
- Additional helpful comments
- Optional refactoring suggestions
- Alternative approaches

---

## Review Decision

**PASS Criteria**: Zero CRITICAL + Zero HIGH issues

**FAIL Criteria**: Any CRITICAL or unresolved HIGH issues

---

## Output Requirements

Generate code review report: `docs/reports/F094-backend-code-review-report.md`

Report must include:
1. **Summary**: PASS/FAIL decision
2. **Files Reviewed**: List of files checked
3. **Issues Found**: Categorized by severity
4. **Checklist Status**: Each item marked ✅ or ❌
5. **Recommendations**: Suggested improvements
6. **Test Coverage**: Coverage percentage for new code
