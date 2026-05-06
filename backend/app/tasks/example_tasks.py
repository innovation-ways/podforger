"""
Example Task Executors

Sample task implementations demonstrating the task system.
These can be used for testing and as templates for real tasks.
"""

import asyncio

import structlog

from app.tasks.registry import register_task

logger = structlog.get_logger(__name__)


@register_task("example_task")
async def example_task(payload: dict) -> None:
    """
    Example task that demonstrates basic task execution.

    Payload:
        message (str): Message to log
        delay (int, optional): Seconds to simulate work
    """
    message = payload.get("message", "Hello from example task!")
    delay = payload.get("delay", 0)

    logger.info("example_task_started", message=message, delay=delay)

    # Simulate work
    if delay > 0:
        await asyncio.sleep(delay)

    logger.info("example_task_completed", message=message)


@register_task("send_email")
async def send_email_task(payload: dict) -> None:
    """
    Example email sending task.

    In production, this would integrate with email service (SMTP, SendGrid, etc.)

    Payload:
        to (str): Recipient email
        subject (str): Email subject
        body (str): Email body
        template (str, optional): Email template name
    """
    to = payload.get("to")
    subject = payload.get("subject")
    body = payload.get("body")
    template = payload.get("template")

    logger.info(
        "send_email_task_started",
        to=to,
        subject=subject,
        template=template,
    )

    # TODO: Integrate with actual email service
    # For now, just log
    logger.info(
        "send_email_simulated",
        to=to,
        subject=subject,
        body_length=len(body) if body else 0,
    )

    # Simulate email sending delay
    await asyncio.sleep(0.5)

    logger.info("send_email_task_completed", to=to)


@register_task("failing_task")
async def failing_task(payload: dict) -> None:
    """
    Example task that always fails.

    Useful for testing retry logic.

    Payload:
        error_message (str, optional): Custom error message
    """
    error_message = payload.get("error_message", "This task always fails!")

    logger.info("failing_task_started")

    # Intentionally fail
    raise RuntimeError(error_message)


@register_task("slow_task")
async def slow_task(payload: dict) -> None:
    """
    Example task that takes a long time.

    Useful for testing timeout behavior.

    Payload:
        duration (int): Seconds to sleep
    """
    duration = payload.get("duration", 10)

    logger.info("slow_task_started", duration=duration)

    await asyncio.sleep(duration)

    logger.info("slow_task_completed", duration=duration)


@register_task("conditional_failure_task")
async def conditional_failure_task(payload: dict) -> None:
    """
    Example task that fails conditionally.

    Useful for testing retry success after initial failures.

    Payload:
        fail_count (int): Number of times to fail before succeeding
        attempt (int): Current attempt number (tracked externally)
    """
    fail_count = payload.get("fail_count", 1)
    attempt = payload.get("attempt", 1)

    logger.info(
        "conditional_failure_task_started",
        fail_count=fail_count,
        attempt=attempt,
    )

    if attempt <= fail_count:
        raise ValueError(f"Intentional failure on attempt {attempt}")

    logger.info("conditional_failure_task_completed", attempt=attempt)


@register_task("data_processing")
async def data_processing_task(payload: dict) -> None:
    """
    Example data processing task.

    Demonstrates processing a batch of items.

    Payload:
        items (list): List of items to process
        operation (str): Operation to perform ('uppercase', 'lowercase', 'reverse')
    """
    items = payload.get("items", [])
    operation = payload.get("operation", "uppercase")

    logger.info(
        "data_processing_task_started",
        item_count=len(items),
        operation=operation,
    )

    processed = []

    for item in items:
        # Simulate processing
        await asyncio.sleep(0.01)

        if operation == "uppercase" and isinstance(item, str):
            processed.append(item.upper())
        elif operation == "lowercase" and isinstance(item, str):
            processed.append(item.lower())
        elif operation == "reverse" and isinstance(item, str):
            processed.append(item[::-1])
        else:
            processed.append(item)

    logger.info(
        "data_processing_task_completed",
        item_count=len(processed),
        operation=operation,
    )


@register_task("scheduled_maintenance")
async def scheduled_maintenance_task(payload: dict) -> None:
    """
    Example scheduled maintenance task.

    Demonstrates a task typically run on a schedule (e.g., daily cleanup).

    Payload:
        maintenance_type (str): Type of maintenance ('cleanup', 'backup', 'report')
        date (str): Date for maintenance (injected by scheduler)
    """
    maintenance_type = payload.get("maintenance_type", "cleanup")
    date = payload.get("date", "unknown")

    logger.info(
        "scheduled_maintenance_task_started",
        maintenance_type=maintenance_type,
        date=date,
    )

    # Simulate maintenance work
    await asyncio.sleep(1)

    logger.info(
        "scheduled_maintenance_task_completed",
        maintenance_type=maintenance_type,
        date=date,
    )
