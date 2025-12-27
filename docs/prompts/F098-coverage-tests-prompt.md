# F098 Coverage Improvement Prompt

**Agent Type**: quality-engineer
**Priority**: MEDIUM
**Estimated Duration**: 8-12 hours
**Phase**: 3 of 4

---

## Context

You are improving test coverage across PodForger's codebase to reach the 80% target. The current overall coverage is 68.69%, with several critical modules significantly below target. Your focus is on raising coverage systematically while ensuring test quality.

**Reference Document**: `docs/design/DD-F098-Tests-Enhancement.md`

---

## Your Mission

Increase test coverage for all modules below 80% to meet the production readiness target. Focus on meaningful tests that verify behavior, not just line coverage.

---

## Coverage Targets

### Priority 1: Critical Low Coverage (< 60%)

| Module | Current | Target | Lines Needed |
|--------|---------|--------|--------------|
| `app/services/task_scheduler.py` | 23.92% | 80% | ~117 lines |
| `app/services/usage_history_service.py` | 55.22% | 80% | ~33 lines |
| `app/tasks/classification_tasks.py` | 56.58% | 80% | ~18 lines |

### Priority 2: Below Target (60-80%)

| Module | Current | Target | Lines Needed |
|--------|---------|--------|--------------|
| `app/tasks/episode_tasks.py` | 60.99% | 80% | ~69 lines |
| `app/services/stripe_service.py` | 78.57% | 80% | ~3 lines |
| `app/services/rss_parser.py` | 79.03% | 80% | ~2 lines |

### Priority 3: Core Modules Without Tests

| Module | Current | Target |
|--------|---------|--------|
| `app/core/episode_metrics.py` | 0% | 80% |
| `app/core/utils.py` | Partial | 80% |

---

## Required Deliverables

### 1. Task Scheduler Tests

**File**: `tests/unit/services/test_task_scheduler.py` (create or enhance)

The `task_scheduler.py` module has only 23.92% coverage. Test these uncovered areas:

```
Lines needing coverage: 50, 56-66, 72-78, 107-147, 156-171, 181-199,
216-234, 252-274, 291-303, 320-337, 349-357, 366-373, 379-387,
396-410, 419-461, 536-632, 648
```

Test scenarios:
- [ ] `test_schedule_task_success` - Task scheduled correctly
- [ ] `test_schedule_task_with_cron_expression` - Cron parsing works
- [ ] `test_schedule_task_duplicate_handling` - Duplicate task handled
- [ ] `test_cancel_scheduled_task` - Task cancellation works
- [ ] `test_get_next_run_time` - Next run calculation correct
- [ ] `test_execute_due_tasks` - Due tasks are executed
- [ ] `test_task_retry_on_failure` - Failed tasks retry
- [ ] `test_task_max_retries_exceeded` - Task marked failed after max retries
- [ ] `test_concurrent_task_execution` - Multiple tasks run safely
- [ ] `test_task_timeout_handling` - Long-running tasks timeout

### 2. Usage History Service Tests

**File**: `tests/unit/services/test_usage_history_service.py` (enhance)

```
Lines needing coverage: 157-178, 227-277, 304-356, 382-401, 442-445, 466
```

Test scenarios:
- [ ] `test_get_usage_history_pagination` - Pagination works correctly
- [ ] `test_get_usage_history_date_range` - Date filtering works
- [ ] `test_get_usage_history_empty` - Empty history handled
- [ ] `test_aggregate_usage_by_day` - Daily aggregation correct
- [ ] `test_aggregate_usage_by_month` - Monthly aggregation correct
- [ ] `test_calculate_usage_summary` - Summary calculation correct
- [ ] `test_export_usage_report` - Export generates valid data
- [ ] `test_usage_history_timezone_handling` - Timezones handled correctly

### 3. Classification Tasks Tests

**File**: `tests/unit/tasks/test_classification_tasks.py` (enhance)

```
Lines needing coverage: 135-203
```

Test scenarios:
- [ ] `test_classify_articles_batch` - Batch classification works
- [ ] `test_classify_articles_empty_batch` - Empty batch handled
- [ ] `test_classify_articles_llm_error` - LLM failure handled
- [ ] `test_classify_articles_partial_failure` - Some articles fail, others succeed
- [ ] `test_classification_result_persistence` - Results saved to database
- [ ] `test_classification_retry_logic` - Failed classifications retry

### 4. Episode Tasks Tests

**File**: `tests/unit/tasks/test_episode_tasks.py` (enhance)

```
Lines needing coverage: 195-207, 528, 625-626, 768-1033, 1054-1127
```

Test scenarios:
- [ ] `test_generate_episode_script` - Script generation works
- [ ] `test_generate_episode_audio` - Audio generation triggered
- [ ] `test_episode_state_transitions` - State machine followed
- [ ] `test_episode_generation_failure_recovery` - Failures handled gracefully
- [ ] `test_episode_generation_timeout` - Long operations timeout
- [ ] `test_episode_notification_sent` - Notifications triggered on completion
- [ ] `test_episode_cleanup_on_failure` - Partial data cleaned up on failure

### 5. Core Module Tests

**Create**: `tests/unit/core/test_episode_metrics.py`

Test scenarios:
- [ ] `test_calculate_episode_duration` - Duration calculation correct
- [ ] `test_calculate_listen_progress` - Progress tracking works
- [ ] `test_aggregate_podcast_metrics` - Podcast-level aggregation
- [ ] `test_metrics_with_incomplete_data` - Missing data handled

**Enhance**: `tests/unit/core/test_utils.py`

Test any uncovered utility functions.

### 6. Model Validation Tests

**Create**: `tests/unit/models/test_billing_models.py`

Test scenarios:
- [ ] `test_subscription_plan_validation` - Plan constraints enforced
- [ ] `test_subscription_status_transitions` - Only valid transitions allowed
- [ ] `test_invoice_amount_validation` - Amount must be positive
- [ ] `test_payment_method_expiry_validation` - Expiry date validated

---

## Implementation Guidelines

### 1. Finding Uncovered Lines

Run coverage with line numbers:
```bash
pytest tests/unit/services/test_task_scheduler.py --cov=app/services/task_scheduler --cov-report=term-missing
```

### 2. Test Structure for Coverage

```python
"""
Tests for task_scheduler.py to increase coverage from 23.92% to 80%.

Focus areas:
- Task scheduling and execution
- Error handling and retries
- Concurrent execution safety
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

from app.services.task_scheduler import TaskScheduler


class TestTaskScheduling:
    """Tests for task scheduling functionality."""

    @pytest.fixture
    def scheduler(self, db_session):
        """Create scheduler instance."""
        return TaskScheduler(db_session)

    async def test_schedule_task_success(self, scheduler):
        """Successfully schedule a task for future execution."""
        # Arrange
        task_name = "test_task"
        run_at = datetime.utcnow() + timedelta(hours=1)

        # Act
        task_id = await scheduler.schedule_task(task_name, run_at)

        # Assert
        assert task_id is not None
        scheduled_task = await scheduler.get_task(task_id)
        assert scheduled_task.name == task_name
        assert scheduled_task.scheduled_at == run_at
        assert scheduled_task.status == "pending"
```

### 3. Testing Error Paths

```python
async def test_task_retry_on_failure(self, scheduler):
    """Task should retry on failure up to max retries."""
    # Arrange
    task = await scheduler.schedule_task("failing_task", datetime.utcnow())

    with patch.object(scheduler, '_execute_task', side_effect=Exception("Failed")):
        # Act
        await scheduler.process_due_tasks()

    # Assert
    updated_task = await scheduler.get_task(task.id)
    assert updated_task.retry_count == 1
    assert updated_task.status == "pending"  # Still pending for retry
```

### 4. Coverage-Focused Testing

When targeting specific lines, read the source code first:

```python
# Source code line 156-171 might be:
def _calculate_next_run(self, cron_expr: str) -> datetime:
    if not cron_expr:
        raise ValueError("Cron expression required")
    # ... parsing logic

# Test to cover this:
async def test_calculate_next_run_empty_cron_raises(self, scheduler):
    """Empty cron expression should raise ValueError."""
    with pytest.raises(ValueError, match="Cron expression required"):
        scheduler._calculate_next_run("")
```

### 5. Avoiding Coverage Gaming

```python
# BAD - Covers lines but doesn't test behavior
def test_covers_lines(self):
    result = service.process(data)
    # No assertion!

# GOOD - Covers lines AND verifies behavior
def test_process_returns_expected_result(self):
    result = service.process(data)
    assert result.status == "success"
    assert result.items_processed == 5
    assert result.errors == []
```

---

## Quality Checklist

Before marking complete, verify:

- [ ] Each target module reaches 80%+ coverage
- [ ] Tests verify behavior, not just line execution
- [ ] Error paths have explicit assertions
- [ ] Edge cases tested (empty inputs, boundaries, nulls)
- [ ] Tests are independent and isolated
- [ ] Mocks used appropriately for external dependencies
- [ ] No flaky tests (deterministic results)

---

## Success Criteria

1. Overall coverage ≥ 80%
2. `task_scheduler.py` ≥ 80%
3. `usage_history_service.py` ≥ 80%
4. `classification_tasks.py` ≥ 80%
5. `episode_tasks.py` ≥ 80%
6. All core modules have test files
7. Full test suite passes: `pytest --cov=app --cov-fail-under=80`

---

## Verification Command

After implementing tests, verify coverage improvement:

```bash
# Check specific module
pytest tests/unit/services/test_task_scheduler.py \
    --cov=app/services/task_scheduler \
    --cov-report=term-missing

# Check overall
pytest tests/unit --cov=app --cov-report=term | grep "TOTAL"
```

Target output:
```
TOTAL                               21255   4251  80.00%
```

---

## Notes

- Focus on the highest-impact modules first (task_scheduler, episode_tasks)
- Read source code to understand what each uncovered line does
- Some lines may be unreachable (dead code) - document these
- Integration tests may already cover some lines - check before duplicating
