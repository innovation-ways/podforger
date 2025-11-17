#!/usr/bin/env python3
"""
Trigger RSS Feed Retrieval Script

This script triggers RSS feed retrieval for all active RSS sources and monitors
the fetch jobs until completion.

Usage:
    python scripts/trigger_rss_fetch.py
    python scripts/trigger_rss_fetch.py --verbose
    python scripts/trigger_rss_fetch.py --quiet

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (required)

Exit Codes:
    0: Success - All fetch jobs completed
    1: General error (e.g., database connection failure)
    2: Partial failure - Some fetch jobs failed
    3: Validation error - No active RSS sources found
"""

import argparse
import asyncio
import os
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload

# Compatibility for SQLAlchemy versions
try:
    from sqlalchemy.ext.asyncio import async_sessionmaker
except ImportError:
    # SQLAlchemy < 2.0
    from sqlalchemy.orm import sessionmaker
    def async_sessionmaker(engine, **kwargs):
        return sessionmaker(engine, class_=AsyncSession, **kwargs)


# Add backend to path for imports
# Detect if running in Docker container or on host
in_docker = os.path.exists('/app/app') and os.getcwd() == '/app'

if not in_docker:
    # Add backend to path for imports (only needed when running from host)
    backend_path = os.path.join(os.path.dirname(__file__), '..', 'backend')
    if os.path.exists(backend_path) and backend_path not in sys.path:
        sys.path.insert(0, backend_path)

from app.models.rss import RSSSource, RSSFetchJob
from app.models.task_queue import TaskQueue


# ============================================================================
# Configuration
# ============================================================================

POLL_INTERVAL = 3.0  # seconds between status checks
MAX_DISPLAY_ERRORS = 5  # Maximum number of error messages to display


# ============================================================================
# Output Formatting
# ============================================================================

class OutputLevel:
    QUIET = 0
    NORMAL = 1
    VERBOSE = 2


class Logger:
    def __init__(self, level: int):
        self.level = level
        self.start_time = time.time()

    def quiet(self, msg: str):
        """Always print (errors only)"""
        print(msg, file=sys.stderr)

    def normal(self, msg: str):
        """Print in normal and verbose modes"""
        if self.level >= OutputLevel.NORMAL:
            print(msg)

    def verbose(self, msg: str):
        """Print in verbose mode only"""
        if self.level >= OutputLevel.VERBOSE:
            print(msg)

    def elapsed_time(self) -> str:
        """Get elapsed time since start"""
        elapsed = time.time() - self.start_time
        return f"{elapsed:.1f}"


# ============================================================================
# Database Operations
# ============================================================================

async def get_active_sources(session: AsyncSession) -> List[RSSSource]:
    """Get all active RSS sources"""
    result = await session.execute(
        select(RSSSource)
        .where(RSSSource.is_active == True)
        .order_by(RSSSource.rss_id)
    )
    return list(result.scalars().all())


async def create_fetch_tasks(session: AsyncSession, sources: List[RSSSource], logger: Logger) -> List[int]:
    """Create task queue entries for RSS fetching"""
    task_ids = []

    for source in sources:
        task = TaskQueue(
            task_type="rss_fetch_single",
            priority=5,
            status="pending",
            task_payload={
                "source_id": source.rss_id,
                "source_name": source.rss_name
            }
        )
        session.add(task)
        await session.flush()
        task_ids.append(task.task_id)

        logger.verbose(f"  Created task {task.task_id} for source {source.rss_id}: {source.rss_name}")

    await session.commit()
    return task_ids


async def get_fetch_jobs_for_sources(session: AsyncSession, source_ids: List[int]) -> List[RSSFetchJob]:
    """Get fetch jobs for specific source IDs (most recent per source)"""
    # Get the most recent job for each source
    subq = (
        select(
            RSSFetchJob.source_id,
            func.max(RSSFetchJob.job_id).label('max_job_id')
        )
        .where(RSSFetchJob.source_id.in_(source_ids))
        .group_by(RSSFetchJob.source_id)
        .subquery()
    )

    result = await session.execute(
        select(RSSFetchJob)
        .join(subq, and_(
            RSSFetchJob.source_id == subq.c.source_id,
            RSSFetchJob.job_id == subq.c.max_job_id
        ))
        .options(selectinload(RSSFetchJob.source))
        .order_by(RSSFetchJob.source_id)
    )
    return list(result.scalars().all())


async def monitor_fetch_jobs(
    session: AsyncSession,
    source_ids: List[int],
    logger: Logger
) -> Dict[str, int]:
    """Monitor fetch jobs until all complete or fail"""
    logger.normal("\n⏳ Monitoring fetch jobs...")

    completed_sources = set()
    last_status_update = time.time()

    while True:
        # Refresh session to get latest data
        await session.commit()

        jobs = await get_fetch_jobs_for_sources(session, source_ids)

        # Check status of all jobs
        all_done = True
        status_counts = {
            'pending': 0,
            'running': 0,
            'completed': 0,
            'failed': 0
        }

        for job in jobs:
            status_counts[job.status] = status_counts.get(job.status, 0) + 1

            if job.status in ('pending', 'running'):
                all_done = False

            # Log newly completed sources
            if job.status in ('completed', 'failed') and job.source_id not in completed_sources:
                completed_sources.add(job.source_id)
                source_name = job.source.rss_name if job.source else f"Source {job.source_id}"

                if job.status == 'completed':
                    logger.verbose(
                        f"  ✓ {source_name}: {job.articles_new} new, "
                        f"{job.articles_duplicate} duplicate, {job.articles_error} errors"
                    )
                else:
                    logger.verbose(f"  ✗ {source_name}: {job.error_message or 'Unknown error'}")

        # Print status summary every 10 seconds in verbose mode
        current_time = time.time()
        if logger.level >= OutputLevel.VERBOSE and current_time - last_status_update >= 10:
            logger.verbose(
                f"  Status: {status_counts['pending']} pending, {status_counts['running']} running, "
                f"{status_counts['completed']} completed, {status_counts['failed']} failed "
                f"[{logger.elapsed_time()}s]"
            )
            last_status_update = current_time

        if all_done:
            break

        await asyncio.sleep(POLL_INTERVAL)

    return status_counts


# ============================================================================
# Summary Report
# ============================================================================

async def print_summary(
    session: AsyncSession,
    source_ids: List[int],
    status_counts: Dict[str, int],
    logger: Logger
):
    """Print final summary report"""
    jobs = await get_fetch_jobs_for_sources(session, source_ids)

    total_new = sum(job.articles_new for job in jobs)
    total_duplicate = sum(job.articles_duplicate for job in jobs)
    total_error = sum(job.articles_error for job in jobs)
    total_fetched = sum(job.articles_fetched for job in jobs)

    # Collect failed jobs
    failed_jobs = [job for job in jobs if job.status == 'failed']

    print("\n" + "=" * 60)
    print("RSS FEED FETCH SUMMARY")
    print("=" * 60)
    print(f"Total sources:     {len(source_ids)}")
    print(f"Successful:        {status_counts['completed']}")
    print(f"Failed:            {status_counts['failed']}")
    print(f"-" * 60)
    print(f"Articles fetched:  {total_fetched}")
    print(f"  - New:           {total_new}")
    print(f"  - Duplicate:     {total_duplicate}")
    print(f"  - Errors:        {total_error}")
    print(f"-" * 60)
    print(f"Duration:          {logger.elapsed_time()} seconds")

    if failed_jobs:
        print(f"\nFailed Sources ({len(failed_jobs)}):")
        for i, job in enumerate(failed_jobs[:MAX_DISPLAY_ERRORS]):
            source_name = job.source.rss_name if job.source else f"Source {job.source_id}"
            error_msg = job.error_message or "Unknown error"
            # Truncate long error messages
            if len(error_msg) > 100:
                error_msg = error_msg[:97] + "..."
            print(f"  {i+1}. {source_name}")
            print(f"     Error: {error_msg}")

        if len(failed_jobs) > MAX_DISPLAY_ERRORS:
            print(f"  ... and {len(failed_jobs) - MAX_DISPLAY_ERRORS} more")

    print("=" * 60)


# ============================================================================
# Main Function
# ============================================================================

async def main(args: argparse.Namespace) -> int:
    """Main execution function"""

    # Set output level
    if args.quiet:
        output_level = OutputLevel.QUIET
    elif args.verbose:
        output_level = OutputLevel.VERBOSE
    else:
        output_level = OutputLevel.NORMAL

    logger = Logger(output_level)

    # Get database URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.quiet("ERROR: DATABASE_URL environment variable not set")
        return 1

    # Convert to async URL if needed
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    logger.verbose(f"Connecting to database...")

    try:
        # Create async engine and session
        engine = create_async_engine(database_url, echo=False)
        async_session_maker = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session_maker() as session:
            # Get active sources
            logger.normal("🔍 Finding active RSS sources...")
            sources = await get_active_sources(session)

            if not sources:
                logger.quiet("ERROR: No active RSS sources found")
                return 3

            logger.normal(f"✓ Found {len(sources)} active RSS sources")

            if logger.level >= OutputLevel.VERBOSE:
                for source in sources:
                    logger.verbose(f"  - {source.rss_id}: {source.rss_name}")

            # Create fetch tasks
            logger.normal("\n📋 Creating fetch tasks...")
            task_ids = await create_fetch_tasks(session, sources, logger)
            logger.normal(f"✓ Created {len(task_ids)} fetch tasks")

            source_ids = [source.rss_id for source in sources]

            # Monitor jobs
            status_counts = await monitor_fetch_jobs(session, source_ids, logger)

            # Print summary
            await print_summary(session, source_ids, status_counts, logger)

            # Determine exit code
            if status_counts['failed'] > 0:
                return 2  # Partial failure
            else:
                return 0  # Success

    except Exception as e:
        logger.quiet(f"ERROR: {str(e)}")
        if logger.level >= OutputLevel.VERBOSE:
            import traceback
            traceback.print_exc()
        return 1
    finally:
        await engine.dispose()


# ============================================================================
# CLI Entry Point
# ============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Trigger RSS feed retrieval for all active sources",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/trigger_rss_fetch.py
  python scripts/trigger_rss_fetch.py --verbose
  python scripts/trigger_rss_fetch.py --quiet

Exit Codes:
  0 - Success (all fetch jobs completed)
  1 - General error (database connection, etc.)
  2 - Partial failure (some fetch jobs failed)
  3 - Validation error (no active sources)
        """
    )

    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output with detailed progress"
    )
    output_group.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress output except for errors and final summary"
    )

    args = parser.parse_args()

    exit_code = asyncio.run(main(args))
    sys.exit(exit_code)
