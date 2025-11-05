# DD-03 Implementation Prompt: Task Queue & Scheduling System

## Context

You are an AI developer tasked with implementing the **Task Queue & Scheduling System** for PodForger. This system provides reliable asynchronous task execution with PostgreSQL-backed persistence, APScheduler integration for cron-style scheduling, and comprehensive retry/error handling.

## Required Reading (READ THESE FIRST)

**CRITICAL**: Read these documents in order before starting implementation:

1. **Project Instructions**:
   - `CLAUDE.md` - TDD requirements, quality standards

2. **Database Schema Reference**:
   - `docs/db_datamodel.md` - task_queue and scheduled_tasks tables

3. **Design Document**:
   - `docs/design/DD-03-Task-Queue-Scheduling.md` - Complete implementation specification (1960 lines)

4. **Related Designs**:
   - `docs/design/DD-01-Project-Setup-Database-Foundation.md` - Database foundation

## Your Task

Implement the complete task queue and scheduling system including:

1. **PostgreSQL-Backed Task Queue** (persistent, ACID-compliant)
2. **Task Executor** (async worker with concurrency control)
3. **APScheduler Integration** (cron-style scheduled tasks)
4. **Retry Logic** (exponential backoff, max attempts)
5. **Task Status Tracking** (pending, running, completed, failed)
6. **Comprehensive Test Suite** (80%+ coverage required)

## Implementation Order (FOLLOW THIS SEQUENCE)

### Phase 1: Dependencies Setup (1 hour)
1. Add dependencies to `pyproject.toml`:
   ```toml
   apscheduler = "^3.10.4"
   tenacity = "^8.2.3"
   ```
2. Run `poetry install`

### Phase 2: TDD - Write Tests FIRST (5 hours)
**CRITICAL**: Write ALL tests before implementation

1. Read DD-03 Section 4 for complete test specifications

2. Write task queue tests in `tests/unit/test_task_queue_service.py`:
   - Task enqueue tests (5 tests)
   - Task dequeue tests (4 tests)
   - Task status update tests (3 tests)
   - Priority ordering tests (2 tests)

3. Write task executor tests in `tests/unit/test_task_executor.py`:
   - Task execution tests (6 tests)
   - Retry logic tests (4 tests)
   - Concurrency control tests (3 tests)
   - Error handling tests (4 tests)

4. Write scheduler tests in `tests/unit/test_task_scheduler.py`:
   - Scheduled task creation tests (3 tests)
   - Cron trigger tests (3 tests)
   - Task cancellation tests (2 tests)

5. Write integration tests in `tests/integration/test_task_system.py`:
   - End-to-end task execution (4 tests)
   - Scheduled task execution (3 tests)
   - Concurrent task execution (2 tests)

**All tests should FAIL at this point** - this is expected!

### Phase 3: Database Models (2 hours)

1. **Create TaskQueue Model** (`backend/models/task_queue.py`):
   ```python
   from sqlalchemy import Column, Integer, String, JSON, TIMESTAMP, CheckConstraint
   from backend.database import Base

   class TaskQueue(Base):
       __tablename__ = "task_queue"

       task_id = Column(Integer, primary_key=True)
       task_type = Column(String(100), nullable=False)
       payload = Column(JSON, nullable=False)
       status = Column(String(20), nullable=False, default="pending")
       priority = Column(Integer, nullable=False, default=5)
       max_retries = Column(Integer, nullable=False, default=3)
       retry_count = Column(Integer, nullable=False, default=0)
       scheduled_at = Column(TIMESTAMP, nullable=False)
       started_at = Column(TIMESTAMP)
       completed_at = Column(TIMESTAMP)
       error_message = Column(String(1000))
       created_at = Column(TIMESTAMP, server_default=func.current_timestamp())

       __table_args__ = (
           CheckConstraint("status IN ('pending', 'running', 'completed', 'failed')"),
           CheckConstraint("priority BETWEEN 1 AND 10"),
           CheckConstraint("retry_count <= max_retries"),
       )
   ```

2. **Create ScheduledTask Model** (`backend/models/scheduled_task.py`):
   ```python
   class ScheduledTask(Base):
       __tablename__ = "scheduled_tasks"

       schedule_id = Column(Integer, primary_key=True)
       task_type = Column(String(100), nullable=False)
       payload = Column(JSON, nullable=False)
       cron_expression = Column(String(100), nullable=False)
       is_active = Column(Boolean, nullable=False, default=True)
       last_run_at = Column(TIMESTAMP)
       next_run_at = Column(TIMESTAMP)
       created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
   ```

3. **Create Alembic Migration**:
   ```bash
   alembic revision --autogenerate -m "add task queue tables"
   alembic upgrade head
   ```

**Validation**: Model tests should start passing

### Phase 4: Task Queue Service (4 hours)

1. **Implement TaskQueueService** (`backend/services/task_queue_service.py`):
   ```python
   from datetime import datetime, timedelta
   from sqlalchemy import select, and_, or_
   from sqlalchemy.ext.asyncio import AsyncSession
   from backend.models import TaskQueue
   import structlog

   logger = structlog.get_logger(__name__)

   class TaskQueueService:
       def __init__(self, session: AsyncSession):
           self.session = session

       async def enqueue(
           self,
           task_type: str,
           payload: dict,
           priority: int = 5,
           scheduled_at: Optional[datetime] = None,
           max_retries: int = 3
       ) -> TaskQueue:
           """
           Enqueue a task for execution

           Args:
               task_type: Type of task (e.g., "fetch_rss", "classify_article")
               payload: Task-specific data (must be JSON-serializable)
               priority: 1 (highest) to 10 (lowest)
               scheduled_at: When to run (default: immediate)
               max_retries: Maximum retry attempts

           Returns:
               Created TaskQueue object
           """
           if scheduled_at is None:
               scheduled_at = datetime.utcnow()

           task = TaskQueue(
               task_type=task_type,
               payload=payload,
               priority=priority,
               scheduled_at=scheduled_at,
               max_retries=max_retries,
               status="pending"
           )

           self.session.add(task)
           await self.session.commit()
           await self.session.refresh(task)

           logger.info(
               "task_enqueued",
               task_id=task.task_id,
               task_type=task_type,
               priority=priority
           )

           return task

       async def dequeue(self, limit: int = 1) -> list[TaskQueue]:
           """
           Dequeue tasks ready for execution

           Returns tasks ordered by:
           1. Priority (1 = highest)
           2. Scheduled time (earliest first)
           """
           now = datetime.utcnow()

           query = (
               select(TaskQueue)
               .where(
                   and_(
                       TaskQueue.status == "pending",
                       TaskQueue.scheduled_at <= now
                   )
               )
               .order_by(
                   TaskQueue.priority.asc(),
                   TaskQueue.scheduled_at.asc()
               )
               .limit(limit)
               .with_for_update(skip_locked=True)  # Prevent concurrent workers grabbing same task
           )

           result = await self.session.execute(query)
           tasks = list(result.scalars().all())

           # Mark as running
           for task in tasks:
               task.status = "running"
               task.started_at = datetime.utcnow()

           await self.session.commit()

           logger.info("tasks_dequeued", count=len(tasks))
           return tasks

       async def complete_task(self, task_id: int):
           """Mark task as completed"""
           task = await self.session.get(TaskQueue, task_id)
           if task:
               task.status = "completed"
               task.completed_at = datetime.utcnow()
               await self.session.commit()
               logger.info("task_completed", task_id=task_id)

       async def fail_task(self, task_id: int, error_message: str):
           """Mark task as failed or retry"""
           task = await self.session.get(TaskQueue, task_id)
           if not task:
               return

           task.retry_count += 1

           if task.retry_count < task.max_retries:
               # Retry with exponential backoff
               delay_seconds = 2 ** task.retry_count  # 2, 4, 8 seconds
               task.scheduled_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
               task.status = "pending"
               logger.warning(
                   "task_retry_scheduled",
                   task_id=task_id,
                   retry_count=task.retry_count,
                   delay_seconds=delay_seconds
               )
           else:
               # Max retries exceeded
               task.status = "failed"
               task.error_message = error_message[:1000]
               task.completed_at = datetime.utcnow()
               logger.error(
                   "task_failed",
                   task_id=task_id,
                   error=error_message
               )

           await self.session.commit()

       async def get_task_status(self, task_id: int) -> Optional[str]:
           """Get current task status"""
           task = await self.session.get(TaskQueue, task_id)
           return task.status if task else None
   ```

**Validation**: Task queue service tests should pass

### Phase 5: Task Executor (5 hours)

1. **Create Task Registry** (`backend/tasks/registry.py`):
   ```python
   from typing import Callable, Dict, Any

   # Global task registry
   TASK_EXECUTORS: Dict[str, Callable] = {}

   def register_task(task_type: str):
       """Decorator to register task executors"""
       def decorator(func: Callable):
           TASK_EXECUTORS[task_type] = func
           return func
       return decorator

   def get_task_executor(task_type: str) -> Optional[Callable]:
       """Get executor function for task type"""
       return TASK_EXECUTORS.get(task_type)
   ```

2. **Implement TaskExecutor** (`backend/services/task_executor.py`):
   ```python
   import asyncio
   from typing import Optional
   from backend.services.task_queue_service import TaskQueueService
   from backend.tasks.registry import get_task_executor
   from backend.database import async_session_maker
   import structlog

   logger = structlog.get_logger(__name__)

   class TaskExecutor:
       def __init__(self, max_concurrent: int = 5):
           self.max_concurrent = max_concurrent
           self.running = False
           self.semaphore = asyncio.Semaphore(max_concurrent)

       async def start(self):
           """Start task executor worker"""
           self.running = True
           logger.info("task_executor_started", max_concurrent=self.max_concurrent)

           while self.running:
               try:
                   await self._process_batch()
                   await asyncio.sleep(1)  # Poll interval
               except Exception as e:
                   logger.exception("task_executor_error", error=str(e))
                   await asyncio.sleep(5)

       async def stop(self):
           """Stop task executor"""
           self.running = False
           logger.info("task_executor_stopped")

       async def _process_batch(self):
           """Process a batch of tasks"""
           async with async_session_maker() as session:
               queue_service = TaskQueueService(session)
               tasks = await queue_service.dequeue(limit=self.max_concurrent)

               if not tasks:
                   return

               # Execute tasks concurrently
               await asyncio.gather(*[
                   self._execute_task(task)
                   for task in tasks
               ])

       async def _execute_task(self, task):
           """Execute single task with concurrency control"""
           async with self.semaphore:
               async with async_session_maker() as session:
                   queue_service = TaskQueueService(session)

                   try:
                       # Get executor function
                       executor = get_task_executor(task.task_type)
                       if not executor:
                           raise ValueError(f"No executor for task type: {task.task_type}")

                       # Execute task
                       logger.info(
                           "task_execution_started",
                           task_id=task.task_id,
                           task_type=task.task_type
                       )

                       await executor(task.payload)

                       # Mark as completed
                       await queue_service.complete_task(task.task_id)

                       logger.info(
                           "task_execution_completed",
                           task_id=task.task_id
                       )

                   except Exception as e:
                       logger.exception(
                           "task_execution_error",
                           task_id=task.task_id,
                           error=str(e)
                       )
                       await queue_service.fail_task(task.task_id, str(e))
   ```

**Validation**: Task executor tests should pass

### Phase 6: APScheduler Integration (4 hours)

1. **Implement TaskScheduler** (`backend/services/task_scheduler.py`):
   ```python
   from apscheduler.schedulers.asyncio import AsyncIOScheduler
   from apscheduler.triggers.cron import CronTrigger
   from sqlalchemy import select
   from backend.models import ScheduledTask
   from backend.services.task_queue_service import TaskQueueService
   from backend.database import async_session_maker
   import structlog

   logger = structlog.get_logger(__name__)

   class TaskScheduler:
       def __init__(self):
           self.scheduler = AsyncIOScheduler()

       async def start(self):
           """Start scheduler and load scheduled tasks"""
           # Load scheduled tasks from database
           await self._load_scheduled_tasks()

           self.scheduler.start()
           logger.info("task_scheduler_started")

       async def stop(self):
           """Stop scheduler"""
           self.scheduler.shutdown()
           logger.info("task_scheduler_stopped")

       async def add_scheduled_task(
           self,
           task_type: str,
           payload: dict,
           cron_expression: str,
           task_name: Optional[str] = None
       ) -> int:
           """Add new scheduled task"""
           async with async_session_maker() as session:
               scheduled_task = ScheduledTask(
                   task_type=task_type,
                   payload=payload,
                   cron_expression=cron_expression,
                   is_active=True
               )
               session.add(scheduled_task)
               await session.commit()
               await session.refresh(scheduled_task)

               # Add to APScheduler
               self.scheduler.add_job(
                   self._execute_scheduled_task,
                   trigger=CronTrigger.from_crontab(cron_expression),
                   args=[scheduled_task.schedule_id],
                   id=f"scheduled_{scheduled_task.schedule_id}",
                   name=task_name or f"{task_type}_{scheduled_task.schedule_id}",
                   replace_existing=True
               )

               logger.info(
                   "scheduled_task_added",
                   schedule_id=scheduled_task.schedule_id,
                   task_type=task_type,
                   cron=cron_expression
               )

               return scheduled_task.schedule_id

       async def _execute_scheduled_task(self, schedule_id: int):
           """Execute a scheduled task by enqueueing it"""
           async with async_session_maker() as session:
               scheduled_task = await session.get(ScheduledTask, schedule_id)
               if not scheduled_task or not scheduled_task.is_active:
                   return

               # Enqueue task
               queue_service = TaskQueueService(session)
               await queue_service.enqueue(
                   task_type=scheduled_task.task_type,
                   payload=scheduled_task.payload,
                   priority=4  # High priority for scheduled tasks
               )

               # Update last run
               scheduled_task.last_run_at = datetime.utcnow()
               await session.commit()

               logger.info(
                   "scheduled_task_executed",
                   schedule_id=schedule_id,
                   task_type=scheduled_task.task_type
               )

       async def _load_scheduled_tasks(self):
           """Load active scheduled tasks from database"""
           async with async_session_maker() as session:
               result = await session.execute(
                   select(ScheduledTask).where(ScheduledTask.is_active == True)
               )
               scheduled_tasks = result.scalars().all()

               for task in scheduled_tasks:
                   self.scheduler.add_job(
                       self._execute_scheduled_task,
                       trigger=CronTrigger.from_crontab(task.cron_expression),
                       args=[task.schedule_id],
                       id=f"scheduled_{task.schedule_id}",
                       replace_existing=True
                   )

               logger.info("scheduled_tasks_loaded", count=len(scheduled_tasks))
   ```

**Validation**: Scheduler tests should pass

### Phase 7: Example Task Executors (2 hours)

1. **Create Example Tasks** (`backend/tasks/example_tasks.py`):
   ```python
   from backend.tasks.registry import register_task
   import structlog

   logger = structlog.get_logger(__name__)

   @register_task("example_task")
   async def execute_example_task(payload: dict):
       """Example task executor"""
       logger.info("example_task_executed", payload=payload)
       # Task implementation here

   @register_task("send_email")
   async def execute_send_email(payload: dict):
       """Send email task"""
       email_to = payload.get("to")
       subject = payload.get("subject")
       body = payload.get("body")

       # Email sending logic
       logger.info(
           "email_sent",
           to=email_to,
           subject=subject
       )
   ```

2. **Import Tasks** (`backend/tasks/__init__.py`):
   ```python
   # Import all task modules to register them
   from backend.tasks import example_tasks
   ```

### Phase 8: Testing & Validation (4 hours)

1. **Run Full Test Suite**:
   ```bash
   pytest tests/ -v --cov=backend.services.task --cov=backend.tasks --cov-report=term-missing
   ```

2. **Integration Testing**:
   - Test task enqueue → dequeue → execute flow
   - Test retry logic with failing tasks
   - Test concurrent task execution
   - Test scheduled task execution
   - Test priority ordering

3. **Verify 80%+ Coverage**

### Phase 9: Observability (2 hours)

1. **Add Metrics** (`backend/services/task_metrics.py`):
   ```python
   from prometheus_client import Counter, Histogram, Gauge

   task_enqueued_counter = Counter(
       "task_enqueued_total",
       "Total tasks enqueued",
       ["task_type"]
   )

   task_execution_duration_histogram = Histogram(
       "task_execution_duration_seconds",
       "Task execution duration",
       ["task_type"],
       buckets=[0.1, 0.5, 1, 5, 10, 30, 60, 300]
   )

   task_queue_size_gauge = Gauge(
       "task_queue_pending_count",
       "Number of pending tasks"
   )

   task_retry_counter = Counter(
       "task_retry_total",
       "Total task retries",
       ["task_type"]
   )
   ```

2. **Add Structured Logging** to all services

## Success Criteria

- [ ] Task queue enqueue/dequeue working
- [ ] Task executor processing tasks asynchronously
- [ ] Retry logic with exponential backoff
- [ ] APScheduler integration working
- [ ] Scheduled tasks executing on cron schedule
- [ ] Concurrency control working (max concurrent tasks)
- [ ] Priority ordering working
- [ ] All tests passing (80%+ coverage)
- [ ] Metrics and logging in place
- [ ] No race conditions or deadlocks

## Time Estimates

- **Total Estimated Time**: 30 hours
- **Core Queue System**: 12 hours
- **Task Executor**: 8 hours
- **Scheduler Integration**: 6 hours
- **Testing**: 4 hours

## Final Checklist

- [ ] Read all required documentation
- [ ] TDD: tests written FIRST
- [ ] Task queue service implemented
- [ ] Task executor working
- [ ] Scheduler integrated
- [ ] All tests passing (80%+ coverage)
- [ ] Retry logic working
- [ ] Concurrency control working
- [ ] Metrics and logging implemented

```bash
# Start implementing
cat docs/design/DD-03-Task-Queue-Scheduling.md
poetry add apscheduler tenacity
# Follow Phase 1-9 above
```

Remember: **Reliability is critical** - tasks must never be lost!
