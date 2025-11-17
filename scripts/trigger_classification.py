#!/usr/bin/env python3
"""
Trigger Article Classification Script

This script triggers article classification for a specific podcast and monitors
the classification job until completion.

Usage:
    python scripts/trigger_classification.py
    python scripts/trigger_classification.py --podcast-id 2
    python scripts/trigger_classification.py --podcast-id 1 --verbose
    python scripts/trigger_classification.py --podcast-id 1 --quiet

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (required)

Exit Codes:
    0: Success - Classification completed
    1: General error (e.g., database connection failure)
    2: Classification job failed
    3: Validation error (podcast not found, no articles to classify)
"""

import argparse
import asyncio
import os
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import select, func, and_, desc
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

from app.models.podcast import Podcast
from app.models.classification import ClassificationJob, RSSArticleClassification
from app.models.rss import RSSArticle
from app.models.task_queue import TaskQueue


# ============================================================================
# Configuration
# ============================================================================

POLL_INTERVAL = 3.0  # seconds between status checks
DEFAULT_PODCAST_ID = 1
LOOKBACK_DAYS = 7  # Default lookback period for articles
MAX_ARTICLES_TO_CLASSIFY = 100  # Limit for classification batch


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

async def get_podcast(session: AsyncSession, podcast_id: int) -> Optional[Podcast]:
    """Get podcast by ID"""
    result = await session.execute(
        select(Podcast)
        .where(Podcast.podcast_id == podcast_id)
        .options(selectinload(Podcast.content_areas))
    )
    return result.scalar_one_or_none()


async def count_unclassified_articles(
    session: AsyncSession,
    podcast_id: int,
    lookback_days: int = LOOKBACK_DAYS
) -> int:
    """Count unclassified articles for the podcast"""
    cutoff_date = datetime.utcnow() - timedelta(days=lookback_days)

    # Use LEFT JOIN to find articles without a classification for this podcast
    result = await session.execute(
        select(func.count(RSSArticle.article_id))
        .outerjoin(
            RSSArticleClassification,
            and_(
                RSSArticleClassification.article_id == RSSArticle.article_id,
                RSSArticleClassification.podcast_id == podcast_id
            )
        )
        .where(
            and_(
                RSSArticle.published_date >= cutoff_date,
                RSSArticle.content.isnot(None),
                RSSArticleClassification.classification_id.is_(None)  # Not yet classified
            )
        )
    )
    return result.scalar() or 0


async def create_classification_task(
    session: AsyncSession,
    podcast_id: int,
    logger: Logger
) -> int:
    """Create task queue entry for classification"""
    task = TaskQueue(
        task_type="classify_batch",
        priority=5,
        status="pending",
        task_payload={
            "podcast_id": podcast_id,
            "limit": MAX_ARTICLES_TO_CLASSIFY
        }
    )
    session.add(task)
    await session.flush()

    task_id = task.task_id
    await session.commit()

    logger.verbose(f"  Created task {task_id} for podcast {podcast_id}")
    return task_id


async def get_latest_classification_job(
    session: AsyncSession,
    podcast_id: int
) -> Optional[ClassificationJob]:
    """Get the most recent classification job for a podcast"""
    result = await session.execute(
        select(ClassificationJob)
        .where(ClassificationJob.podcast_id == podcast_id)
        .order_by(desc(ClassificationJob.job_id))
        .limit(1)
    )
    return result.scalar_one_or_none()


async def monitor_classification_job(
    session: AsyncSession,
    podcast_id: int,
    logger: Logger
) -> ClassificationJob:
    """Monitor classification job until complete or failed"""
    logger.normal("\n⏳ Monitoring classification job...")

    last_progress_log = time.time()
    last_processed = 0

    while True:
        # Refresh session to get latest data
        await session.commit()

        job = await get_latest_classification_job(session, podcast_id)

        if not job:
            await asyncio.sleep(POLL_INTERVAL)
            continue

        # Log progress updates
        if job.status == 'running':
            current_time = time.time()
            if logger.level >= OutputLevel.VERBOSE and current_time - last_progress_log >= 5:
                if job.total_articles > 0:
                    progress_pct = (job.articles_processed / job.total_articles) * 100
                    logger.verbose(
                        f"  Progress: {job.articles_processed}/{job.total_articles} "
                        f"({progress_pct:.1f}%) - {job.articles_classified_relevant} relevant "
                        f"[{logger.elapsed_time()}s]"
                    )
                    last_progress_log = current_time

                if job.articles_processed > last_processed:
                    last_processed = job.articles_processed

        # Check if job is done
        if job.status in ('completed', 'failed'):
            if job.status == 'completed':
                logger.verbose(f"  ✓ Classification completed")
            else:
                logger.verbose(f"  ✗ Classification failed: {job.error_message or 'Unknown error'}")
            return job

        await asyncio.sleep(POLL_INTERVAL)


# ============================================================================
# Summary Report
# ============================================================================

def print_summary(
    podcast: Podcast,
    job: ClassificationJob,
    logger: Logger
):
    """Print final summary report"""
    print("\n" + "=" * 60)
    print("ARTICLE CLASSIFICATION SUMMARY")
    print("=" * 60)
    print(f"Podcast:           {podcast.title} (ID: {podcast.podcast_id})")
    print(f"Job ID:            {job.job_id}")
    print(f"Status:            {job.status.upper()}")
    print(f"-" * 60)
    print(f"Total articles:    {job.total_articles}")
    print(f"Processed:         {job.articles_processed}")
    print(f"Relevant:          {job.articles_classified_relevant}")
    print(f"Failed:            {job.articles_failed}")

    if job.total_articles > 0:
        relevance_pct = (job.articles_classified_relevant / job.total_articles) * 100
        print(f"Relevance rate:    {relevance_pct:.1f}%")

    print(f"-" * 60)

    if job.started_at and job.completed_at:
        duration = (job.completed_at - job.started_at).total_seconds()
        print(f"Duration:          {duration:.1f} seconds")

        if job.articles_processed > 0:
            avg_time = duration / job.articles_processed
            print(f"Avg per article:   {avg_time:.2f} seconds")
    else:
        print(f"Duration:          {logger.elapsed_time()} seconds")

    if job.status == 'failed' and job.error_message:
        print(f"\nError Message:")
        print(f"  {job.error_message}")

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
            # Get podcast
            logger.normal(f"🔍 Finding podcast {args.podcast_id}...")
            podcast = await get_podcast(session, args.podcast_id)

            if not podcast:
                logger.quiet(f"ERROR: Podcast {args.podcast_id} not found")
                return 3

            logger.normal(f"✓ Found podcast: {podcast.title}")

            # Count unclassified articles
            logger.normal(f"\n📊 Counting unclassified articles...")
            article_count = await count_unclassified_articles(session, args.podcast_id)

            if article_count == 0:
                logger.quiet(f"ERROR: No unclassified articles found for podcast {args.podcast_id}")
                logger.quiet(f"       (looking back {LOOKBACK_DAYS} days)")
                return 3

            logger.normal(f"✓ Found {article_count} unclassified articles")

            # Create classification task
            logger.normal(f"\n📋 Creating classification task...")
            task_id = await create_classification_task(session, args.podcast_id, logger)
            logger.normal(f"✓ Created task {task_id}")

            # Monitor job
            job = await monitor_classification_job(session, args.podcast_id, logger)

            # Print summary
            print_summary(podcast, job, logger)

            # Determine exit code
            if job.status == 'failed':
                return 2  # Classification failed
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
        description="Trigger article classification for a specific podcast",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/trigger_classification.py
  python scripts/trigger_classification.py --podcast-id 2
  python scripts/trigger_classification.py --podcast-id 1 --verbose

Exit Codes:
  0 - Success (classification completed)
  1 - General error (database connection, etc.)
  2 - Classification job failed
  3 - Validation error (podcast not found, no articles)
        """
    )

    parser.add_argument(
        "--podcast-id",
        type=int,
        default=DEFAULT_PODCAST_ID,
        help=f"Podcast ID to classify articles for (default: {DEFAULT_PODCAST_ID})"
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
