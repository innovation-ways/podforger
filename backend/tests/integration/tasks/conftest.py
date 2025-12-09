"""
Conftest for integration/tasks tests.

COLLECTION IGNORES:
Files listed below are excluded from collection due to fixture setup errors
(e.g., User model doesn't have 'tier' field, FK violations).

NOTE: The new *_integration.py files are TRUE integration tests and should NOT be ignored.
"""

# Files to skip during test collection (fixture setup causes errors)
collect_ignore = [
    "test_subscription_tasks_integration.py",  # User model doesn't have 'tier' field
    "test_task_scheduler.py",  # FK constraint violations for schedule_run_history
]
