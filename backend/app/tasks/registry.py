"""
Task Registry

Global registry for task executors using decorator pattern.
Allows tasks to be registered and retrieved by task_type.
"""

from collections.abc import Awaitable, Callable

import structlog

logger = structlog.get_logger(__name__)

# Global task executor registry
# Maps task_type -> async callable
_TASK_REGISTRY: dict[str, Callable[[dict], Awaitable[None]]] = {}


def register_task(task_type: str) -> Callable:
    """
    Decorator to register a task executor function.

    Usage:
        @register_task("send_email")
        async def send_email_task(payload: dict) -> None:
            # Send email logic
            pass

    Args:
        task_type: Unique identifier for this task type

    Returns:
        Decorator function
    """

    def decorator(func: Callable[[dict], Awaitable[None]]) -> Callable[[dict], Awaitable[None]]:
        if task_type in _TASK_REGISTRY:
            logger.warning(
                "task_executor_overwritten",
                task_type=task_type,
                previous_func=_TASK_REGISTRY[task_type].__name__,
                new_func=func.__name__,
            )

        _TASK_REGISTRY[task_type] = func

        logger.info(
            "task_executor_registered",
            task_type=task_type,
            func_name=func.__name__,
        )

        return func

    return decorator


def get_task_executor(task_type: str) -> Callable[[dict], Awaitable[None]] | None:
    """
    Retrieve task executor by task_type.

    Args:
        task_type: Task type identifier

    Returns:
        Async callable or None if not registered
    """
    return _TASK_REGISTRY.get(task_type)


def list_registered_tasks() -> list[str]:
    """
    List all registered task types.

    Returns:
        List of registered task type strings
    """
    return list(_TASK_REGISTRY.keys())


def unregister_task(task_type: str) -> bool:
    """
    Remove task executor from registry.

    Primarily used for testing.

    Args:
        task_type: Task type to unregister

    Returns:
        True if unregistered, False if not found
    """
    if task_type in _TASK_REGISTRY:
        del _TASK_REGISTRY[task_type]
        logger.info("task_executor_unregistered", task_type=task_type)
        return True
    return False


def clear_registry() -> None:
    """
    Clear all registered tasks.

    Primarily used for testing to reset state between tests.
    """
    _TASK_REGISTRY.clear()
    logger.info("task_registry_cleared")
