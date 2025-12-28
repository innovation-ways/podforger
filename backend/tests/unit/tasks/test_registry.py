"""
Unit tests for tasks/registry.py - Task Registration System.

Tests the global task registry that manages task executors using decorator pattern.

Following TDD best practices:
- Test task registration
- Test task lookup
- Test task unregistration
- Test registry clearing
- Test overwrite warnings
- Test logging behavior
- Target: 95%+ coverage
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tasks.registry import (
    _TASK_REGISTRY,
    clear_registry,
    get_task_executor,
    list_registered_tasks,
    register_task,
    unregister_task,
)


# Test fixtures and helper functions
@pytest.fixture(autouse=True)
def clean_registry():
    """Clear registry before and after each test."""
    clear_registry()
    yield
    clear_registry()


async def dummy_task(payload: dict) -> None:
    """Dummy task for testing."""
    pass


async def another_task(payload: dict) -> None:
    """Another dummy task for testing."""
    pass


class TestTaskRegistration:
    """Test task registration using decorator."""

    def test_register_task_decorator_exists(self):
        """Test register_task decorator function exists."""
        assert register_task is not None
        assert callable(register_task)

    def test_register_task_adds_to_registry(self):
        """Test decorator adds task to registry."""

        @register_task("test_task")
        async def test_func(payload: dict) -> None:
            pass

        # Task should be in registry
        assert "test_task" in _TASK_REGISTRY
        assert _TASK_REGISTRY["test_task"] == test_func

    def test_register_task_returns_original_function(self):
        """Test decorator returns the original function."""

        async def test_func(payload: dict) -> None:
            pass

        decorated = register_task("test_task")(test_func)

        # Should return the same function
        assert decorated is test_func

    def test_register_multiple_tasks(self):
        """Test registering multiple different tasks."""

        @register_task("task_1")
        async def task_1(payload: dict) -> None:
            pass

        @register_task("task_2")
        async def task_2(payload: dict) -> None:
            pass

        # Both should be registered
        assert "task_1" in _TASK_REGISTRY
        assert "task_2" in _TASK_REGISTRY
        assert _TASK_REGISTRY["task_1"] == task_1
        assert _TASK_REGISTRY["task_2"] == task_2

    def test_register_task_with_same_type_overwrites(self):
        """Test registering task with same type overwrites previous."""

        @register_task("duplicate_task")
        async def first_func(payload: dict) -> None:
            pass

        @register_task("duplicate_task")
        async def second_func(payload: dict) -> None:
            pass

        # Second function should overwrite first
        assert _TASK_REGISTRY["duplicate_task"] == second_func
        assert _TASK_REGISTRY["duplicate_task"] != first_func

    def test_register_task_logs_registration(self):
        """Test task registration is logged."""
        with patch("app.tasks.registry.logger") as mock_logger:

            @register_task("logged_task")
            async def test_func(payload: dict) -> None:
                pass

            # Should log info
            mock_logger.info.assert_called_once()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "task_executor_registered"
            assert call_args[1]["task_type"] == "logged_task"
            assert call_args[1]["func_name"] == "test_func"

    def test_register_task_logs_warning_on_overwrite(self):
        """Test warning logged when overwriting existing task."""
        with patch("app.tasks.registry.logger") as mock_logger:

            @register_task("overwrite_task")
            async def first_func(payload: dict) -> None:
                pass

            # Reset mock to check second registration
            mock_logger.reset_mock()

            @register_task("overwrite_task")
            async def second_func(payload: dict) -> None:
                pass

            # Should log warning
            mock_logger.warning.assert_called_once()
            call_args = mock_logger.warning.call_args
            assert call_args[0][0] == "task_executor_overwritten"
            assert call_args[1]["task_type"] == "overwrite_task"
            assert call_args[1]["previous_func"] == "first_func"
            assert call_args[1]["new_func"] == "second_func"

    @pytest.mark.asyncio
    async def test_registered_task_can_be_called(self):
        """Test registered task function can be called."""
        executed = False

        @register_task("callable_task")
        async def test_func(payload: dict) -> None:
            nonlocal executed
            executed = True

        # Call the registered function
        await test_func({"key": "value"})

        assert executed is True

    def test_register_task_with_special_characters(self):
        """Test task type can contain special characters."""

        @register_task("task:email:send")
        async def test_func(payload: dict) -> None:
            pass

        assert "task:email:send" in _TASK_REGISTRY

    def test_register_task_case_sensitive(self):
        """Test task type is case sensitive."""

        @register_task("TaskOne")
        async def task_1(payload: dict) -> None:
            pass

        @register_task("taskone")
        async def task_2(payload: dict) -> None:
            pass

        # Both should be registered as different tasks
        assert "TaskOne" in _TASK_REGISTRY
        assert "taskone" in _TASK_REGISTRY
        assert _TASK_REGISTRY["TaskOne"] != _TASK_REGISTRY["taskone"]


class TestGetTaskExecutor:
    """Test task executor retrieval."""

    def test_get_task_executor_exists(self):
        """Test get_task_executor function exists."""
        assert get_task_executor is not None
        assert callable(get_task_executor)

    def test_get_task_executor_returns_registered_task(self):
        """Test retrieval of registered task."""

        @register_task("retrieval_test")
        async def test_func(payload: dict) -> None:
            pass

        executor = get_task_executor("retrieval_test")

        assert executor is not None
        assert executor == test_func

    def test_get_task_executor_returns_none_for_unregistered(self):
        """Test get_task_executor returns None for unregistered tasks."""
        executor = get_task_executor("nonexistent_task")

        assert executor is None

    def test_get_task_executor_with_empty_registry(self):
        """Test retrieval from empty registry returns None."""
        clear_registry()

        executor = get_task_executor("any_task")

        assert executor is None

    def test_get_task_executor_multiple_tasks(self):
        """Test retrieving specific task from multiple registered tasks."""

        @register_task("task_a")
        async def task_a(payload: dict) -> None:
            pass

        @register_task("task_b")
        async def task_b(payload: dict) -> None:
            pass

        @register_task("task_c")
        async def task_c(payload: dict) -> None:
            pass

        # Retrieve specific task
        executor = get_task_executor("task_b")

        assert executor == task_b
        assert executor != task_a
        assert executor != task_c

    @pytest.mark.asyncio
    async def test_get_task_executor_result_is_callable(self):
        """Test retrieved executor is callable."""

        @register_task("callable_check")
        async def test_func(payload: dict) -> None:
            pass

        executor = get_task_executor("callable_check")

        # Should be able to call it
        await executor({"test": "data"})


class TestListRegisteredTasks:
    """Test listing all registered tasks."""

    def test_list_registered_tasks_exists(self):
        """Test list_registered_tasks function exists."""
        assert list_registered_tasks is not None
        assert callable(list_registered_tasks)

    def test_list_registered_tasks_returns_list(self):
        """Test function returns a list."""
        result = list_registered_tasks()

        assert isinstance(result, list)

    def test_list_registered_tasks_empty_registry(self):
        """Test listing tasks from empty registry."""
        clear_registry()

        tasks = list_registered_tasks()

        assert tasks == []

    def test_list_registered_tasks_single_task(self):
        """Test listing single registered task."""

        @register_task("single_task")
        async def test_func(payload: dict) -> None:
            pass

        tasks = list_registered_tasks()

        assert len(tasks) == 1
        assert "single_task" in tasks

    def test_list_registered_tasks_multiple_tasks(self):
        """Test listing multiple registered tasks."""

        @register_task("task_1")
        async def task_1(payload: dict) -> None:
            pass

        @register_task("task_2")
        async def task_2(payload: dict) -> None:
            pass

        @register_task("task_3")
        async def task_3(payload: dict) -> None:
            pass

        tasks = list_registered_tasks()

        assert len(tasks) == 3
        assert "task_1" in tasks
        assert "task_2" in tasks
        assert "task_3" in tasks

    def test_list_registered_tasks_returns_keys_only(self):
        """Test list returns task types, not functions."""

        @register_task("key_test")
        async def test_func(payload: dict) -> None:
            pass

        tasks = list_registered_tasks()

        # Should contain string keys, not functions
        assert all(isinstance(task, str) for task in tasks)
        assert test_func not in tasks

    def test_list_registered_tasks_after_overwrite(self):
        """Test list doesn't contain duplicates after overwrite."""

        @register_task("overwrite_test")
        async def first_func(payload: dict) -> None:
            pass

        @register_task("overwrite_test")
        async def second_func(payload: dict) -> None:
            pass

        tasks = list_registered_tasks()

        # Should only have one entry for overwrite_test
        assert tasks.count("overwrite_test") == 1


class TestUnregisterTask:
    """Test task unregistration."""

    def test_unregister_task_exists(self):
        """Test unregister_task function exists."""
        assert unregister_task is not None
        assert callable(unregister_task)

    def test_unregister_task_removes_from_registry(self):
        """Test unregister removes task from registry."""

        @register_task("to_unregister")
        async def test_func(payload: dict) -> None:
            pass

        # Verify it's registered
        assert "to_unregister" in _TASK_REGISTRY

        # Unregister
        result = unregister_task("to_unregister")

        # Should be removed
        assert "to_unregister" not in _TASK_REGISTRY
        assert result is True

    def test_unregister_task_returns_true_on_success(self):
        """Test unregister returns True when task exists."""

        @register_task("success_test")
        async def test_func(payload: dict) -> None:
            pass

        result = unregister_task("success_test")

        assert result is True

    def test_unregister_task_returns_false_when_not_found(self):
        """Test unregister returns False when task doesn't exist."""
        result = unregister_task("nonexistent_task")

        assert result is False

    def test_unregister_task_logs_success(self):
        """Test unregister logs when successful."""

        @register_task("log_test")
        async def test_func(payload: dict) -> None:
            pass

        with patch("app.tasks.registry.logger") as mock_logger:
            unregister_task("log_test")

            # Should log info
            mock_logger.info.assert_called()
            call_args = mock_logger.info.call_args
            assert call_args[0][0] == "task_executor_unregistered"
            assert call_args[1]["task_type"] == "log_test"

    def test_unregister_task_does_not_log_on_failure(self):
        """Test unregister doesn't log when task not found."""
        with patch("app.tasks.registry.logger") as mock_logger:
            # Reset mock to ignore any previous logs
            mock_logger.reset_mock()

            unregister_task("nonexistent")

            # Should not log anything
            mock_logger.info.assert_not_called()

    def test_unregister_task_multiple_times(self):
        """Test unregistering same task multiple times."""

        @register_task("multi_unregister")
        async def test_func(payload: dict) -> None:
            pass

        # First unregister - should succeed
        result1 = unregister_task("multi_unregister")
        assert result1 is True

        # Second unregister - should fail (already removed)
        result2 = unregister_task("multi_unregister")
        assert result2 is False

    def test_unregister_task_does_not_affect_others(self):
        """Test unregistering one task doesn't affect others."""

        @register_task("task_keep")
        async def task_1(payload: dict) -> None:
            pass

        @register_task("task_remove")
        async def task_2(payload: dict) -> None:
            pass

        # Unregister one
        unregister_task("task_remove")

        # Other should still exist
        assert "task_keep" in _TASK_REGISTRY
        assert "task_remove" not in _TASK_REGISTRY


class TestClearRegistry:
    """Test clearing the entire registry."""

    def test_clear_registry_exists(self):
        """Test clear_registry function exists."""
        assert clear_registry is not None
        assert callable(clear_registry)

    def test_clear_registry_removes_all_tasks(self):
        """Test clear removes all registered tasks."""

        @register_task("task_1")
        async def task_1(payload: dict) -> None:
            pass

        @register_task("task_2")
        async def task_2(payload: dict) -> None:
            pass

        @register_task("task_3")
        async def task_3(payload: dict) -> None:
            pass

        # Verify tasks are registered
        assert len(_TASK_REGISTRY) == 3

        # Clear registry
        clear_registry()

        # Should be empty
        assert len(_TASK_REGISTRY) == 0
        assert list_registered_tasks() == []

    def test_clear_registry_on_empty_registry(self):
        """Test clearing already empty registry doesn't raise error."""
        clear_registry()  # First clear
        clear_registry()  # Second clear - should not raise

        assert len(_TASK_REGISTRY) == 0

    def test_clear_registry_logs_action(self):
        """Test clear registry logs the action."""
        with patch("app.tasks.registry.logger") as mock_logger:
            clear_registry()

            # Should log info
            mock_logger.info.assert_called_once()
            assert mock_logger.info.call_args[0][0] == "task_registry_cleared"

    def test_clear_registry_allows_re_registration(self):
        """Test tasks can be re-registered after clearing."""

        @register_task("task_1")
        async def task_1(payload: dict) -> None:
            pass

        clear_registry()

        # Re-register with same name
        @register_task("task_1")
        async def task_1_new(payload: dict) -> None:
            pass

        # Should be registered again
        assert "task_1" in _TASK_REGISTRY
        assert _TASK_REGISTRY["task_1"] == task_1_new


class TestTaskRegistryIntegration:
    """Test integration scenarios with task registry."""

    def test_full_workflow_register_retrieve_unregister(self):
        """Test complete workflow: register -> retrieve -> use -> unregister."""

        @register_task("workflow_task")
        async def workflow_func(payload: dict) -> None:
            pass

        # Retrieve
        executor = get_task_executor("workflow_task")
        assert executor is not None

        # Verify it's in the list
        assert "workflow_task" in list_registered_tasks()

        # Unregister
        result = unregister_task("workflow_task")
        assert result is True

        # Verify it's gone
        assert get_task_executor("workflow_task") is None
        assert "workflow_task" not in list_registered_tasks()

    def test_registry_isolation_between_tests(self):
        """Test registry is properly isolated between tests."""

        # This test verifies the clean_registry fixture works
        @register_task("isolation_test")
        async def test_func(payload: dict) -> None:
            pass

        assert "isolation_test" in _TASK_REGISTRY

    def test_multiple_registrations_and_retrievals(self):
        """Test complex scenario with multiple operations."""

        # Register multiple tasks
        @register_task("email")
        async def send_email(payload: dict) -> None:
            pass

        @register_task("sms")
        async def send_sms(payload: dict) -> None:
            pass

        @register_task("push")
        async def send_push(payload: dict) -> None:
            pass

        # Verify all registered
        tasks = list_registered_tasks()
        assert len(tasks) == 3

        # Retrieve each
        assert get_task_executor("email") == send_email
        assert get_task_executor("sms") == send_sms
        assert get_task_executor("push") == send_push

        # Unregister one
        unregister_task("sms")

        # Verify remaining
        assert len(list_registered_tasks()) == 2
        assert get_task_executor("sms") is None
        assert get_task_executor("email") is not None

    def test_task_registry_thread_safety_assumption(self):
        """Test that registry operations are atomic (single thread assumption)."""
        # Note: The registry uses a simple dict, which is thread-safe for
        # basic operations in CPython due to GIL, but this is not guaranteed
        # for complex operations. This test documents the assumption.

        @register_task("atomic_test")
        async def test_func(payload: dict) -> None:
            pass

        # Single operation should be atomic
        assert "atomic_test" in _TASK_REGISTRY

        # Note: For true thread safety in production, consider using locks
        # or thread-safe data structures if tasks are registered from
        # multiple threads/processes


class TestTaskRegistryEdgeCases:
    """Test edge cases and error conditions."""

    def test_register_task_with_empty_string_type(self):
        """Test registering task with empty string as type."""

        @register_task("")
        async def test_func(payload: dict) -> None:
            pass

        # Empty string should work (though not recommended)
        assert "" in _TASK_REGISTRY

    def test_register_task_with_very_long_type(self):
        """Test registering task with very long type name."""
        long_type = "a" * 1000

        @register_task(long_type)
        async def test_func(payload: dict) -> None:
            pass

        assert long_type in _TASK_REGISTRY

    def test_get_task_executor_with_empty_string(self):
        """Test retrieving task with empty string."""
        result = get_task_executor("")

        assert result is None

    def test_unregister_task_with_empty_string(self):
        """Test unregistering with empty string."""
        result = unregister_task("")

        assert result is False

    def test_registry_survives_function_redefinition(self):
        """Test registry maintains references even if function is redefined."""

        @register_task("redefine_test")
        async def original_func(payload: dict) -> None:
            pass

        original_executor = get_task_executor("redefine_test")

        # Redefine function in local scope (doesn't affect registry)
        async def original_func(payload: dict) -> None:
            pass

        # Registry should still have original reference
        assert get_task_executor("redefine_test") is original_executor
