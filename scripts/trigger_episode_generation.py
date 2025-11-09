#!/usr/bin/env python3
"""
Trigger Episode Generation Script

This script triggers episode generation for a specific podcast and date, then
monitors the episode through its complete lifecycle until completion or failure.

Usage:
    python scripts/trigger_episode_generation.py
    python scripts/trigger_episode_generation.py --podcast-id 2
    python scripts/trigger_episode_generation.py --podcast-id 1 --date 2025-11-09
    python scripts/trigger_episode_generation.py --podcast-id 1 --verbose
    python scripts/trigger_episode_generation.py --podcast-id 1 --quiet

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (required)

Exit Codes:
    0: Success - Episode completed
    1: General error (e.g., database connection failure)
    2: Episode generation failed
    3: Validation error (podcast not found, no classified articles)
"""

import argparse
import asyncio
import os
import sys
import time
from datetime import datetime, date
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


# Detect if running in Docker container or on host
# In Docker: /app/app exists and working dir is /app
# On host: need to add backend to path
in_docker = os.path.exists('/app/app') and os.getcwd() == '/app'

if not in_docker:
    # Add backend to path for imports (only needed when running from host)
    backend_path = os.path.join(os.path.dirname(__file__), '..', 'backend')
    if os.path.exists(backend_path) and backend_path not in sys.path:
        sys.path.insert(0, backend_path)

from app.models.podcast import Podcast
from app.models.episode import Episode, EpisodeStatus
from app.models.task_queue import TaskQueue


# ============================================================================
# Configuration
# ============================================================================

POLL_INTERVAL = 3.0  # seconds between status checks
DEFAULT_PODCAST_ID = 1

# Episode status progression order
STATUS_PROGRESSION = [
    EpisodeStatus.PENDING,
    EpisodeStatus.GENERATING_CONTENT,
    EpisodeStatus.GENERATING_TOPICS,
    EpisodeStatus.WRITING_SCRIPT,
    EpisodeStatus.SCRIPT_GENERATION,
    EpisodeStatus.GENERATING_AUDIO,
    EpisodeStatus.AUDIO_GENERATION,
    EpisodeStatus.PROCESSING_AUDIO,
    EpisodeStatus.CONCATENATING_AUDIO,
    EpisodeStatus.COMPLETED,
]

# Status display names
STATUS_DISPLAY = {
    EpisodeStatus.PENDING: "Pending",
    EpisodeStatus.GENERATING_CONTENT: "Fetching Articles",
    EpisodeStatus.GENERATING_TOPICS: "Generating Topics",
    EpisodeStatus.WRITING_SCRIPT: "Writing Script",
    EpisodeStatus.SCRIPT_GENERATION: "Script Generation",
    EpisodeStatus.GENERATING_AUDIO: "Generating Audio",
    EpisodeStatus.AUDIO_GENERATION: "Audio Generation",
    EpisodeStatus.PROCESSING_AUDIO: "Processing Audio",
    EpisodeStatus.CONCATENATING_AUDIO: "Concatenating Audio",
    EpisodeStatus.COMPLETED: "Completed",
    EpisodeStatus.FAILED: "Failed",
}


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
    )
    return result.scalar_one_or_none()


async def create_episode_task(
    session: AsyncSession,
    podcast_id: int,
    episode_date: date,
    logger: Logger
) -> int:
    """Create task queue entry for episode generation"""
    task = TaskQueue(
        task_type="episode_full_generation",
        priority=5,
        status="pending",
        payload={
            "podcast_id": podcast_id,
            "date": episode_date.isoformat()
        },
        created_at=datetime.utcnow()
    )
    session.add(task)
    await session.flush()

    task_id = task.task_id
    await session.commit()

    logger.verbose(f"  Created task {task_id} for podcast {podcast_id}, date {episode_date}")
    return task_id


async def get_latest_episode(
    session: AsyncSession,
    podcast_id: int
) -> Optional[Episode]:
    """Get the most recent episode for a podcast"""
    result = await session.execute(
        select(Episode)
        .where(Episode.podcast_id == podcast_id)
        .order_by(desc(Episode.episode_id))
        .limit(1)
        .options(
            selectinload(Episode.podcast),
            selectinload(Episode.topics),
            selectinload(Episode.segments)
        )
    )
    return result.scalar_one_or_none()


async def monitor_episode_generation(
    session: AsyncSession,
    podcast_id: int,
    logger: Logger
) -> Episode:
    """Monitor episode generation through state machine"""
    logger.normal("\n⏳ Monitoring episode generation...")

    last_status = None
    status_start_time = {}
    current_status_start = time.time()

    while True:
        # Refresh session to get latest data
        await session.commit()

        episode = await get_latest_episode(session, podcast_id)

        if not episode:
            logger.verbose("  Waiting for episode to be created...")
            await asyncio.sleep(POLL_INTERVAL)
            continue

        current_status = episode.status

        # Log status changes
        if current_status != last_status:
            if last_status is not None:
                # Calculate time spent in previous status
                time_in_status = time.time() - current_status_start
                status_name = STATUS_DISPLAY.get(last_status, last_status)
                logger.verbose(f"  ✓ {status_name} completed ({time_in_status:.1f}s)")

            # Log new status
            status_name = STATUS_DISPLAY.get(current_status, current_status)
            logger.normal(f"  → {status_name}...")

            last_status = current_status
            current_status_start = time.time()

        # Check if episode is done
        if current_status == EpisodeStatus.COMPLETED:
            time_in_status = time.time() - current_status_start
            logger.verbose(f"  ✓ Episode completed ({time_in_status:.1f}s)")
            return episode
        elif current_status == EpisodeStatus.FAILED:
            logger.verbose(f"  ✗ Episode generation failed")
            return episode

        await asyncio.sleep(POLL_INTERVAL)


# ============================================================================
# Summary Report
# ============================================================================

async def print_summary(
    session: AsyncSession,
    podcast: Podcast,
    episode: Episode,
    logger: Logger
):
    """Print final summary report"""
    print("\n" + "=" * 60)
    print("EPISODE GENERATION SUMMARY")
    print("=" * 60)
    print(f"Podcast:           {podcast.title} (ID: {podcast.podcast_id})")
    print(f"Episode ID:        {episode.episode_id}")
    print(f"Episode Number:    {episode.episode_number}")

    if episode.title:
        print(f"Title:             {episode.title}")

    print(f"Status:            {STATUS_DISPLAY.get(episode.status, episode.status).upper()}")
    print(f"-" * 60)

    # Topics
    if episode.topics:
        print(f"Topics:            {len(episode.topics)}")
        if logger.level >= OutputLevel.VERBOSE:
            for i, topic in enumerate(episode.topics[:5], 1):
                print(f"  {i}. {topic.topic_title}")
            if len(episode.topics) > 5:
                print(f"  ... and {len(episode.topics) - 5} more")

    # Segments
    if episode.segments:
        print(f"Segments:          {len(episode.segments)}")
        if logger.level >= OutputLevel.VERBOSE:
            segment_types = {}
            for segment in episode.segments:
                segment_types[segment.segment_type] = segment_types.get(segment.segment_type, 0) + 1
            for seg_type, count in sorted(segment_types.items()):
                print(f"  - {seg_type}: {count}")

    # Audio details
    if episode.audio_file_path:
        print(f"Audio File:        {os.path.basename(episode.audio_file_path)}")

    if episode.audio_duration_seconds:
        minutes = episode.audio_duration_seconds // 60
        seconds = episode.audio_duration_seconds % 60
        print(f"Duration:          {minutes}m {seconds}s")

    if episode.audio_file_size_bytes:
        size_mb = episode.audio_file_size_bytes / (1024 * 1024)
        print(f"File Size:         {size_mb:.2f} MB")

    # Cost
    if episode.total_cost_usd:
        print(f"Total Cost:        ${episode.total_cost_usd:.4f}")

    print(f"-" * 60)

    # Timestamps
    if episode.created_date:
        print(f"Created:           {episode.created_date.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    if episode.completed_date:
        print(f"Completed:         {episode.completed_date.strftime('%Y-%m-%d %H:%M:%S UTC')}")

        if episode.created_date:
            duration = (episode.completed_date - episode.created_date).total_seconds()
            minutes = int(duration // 60)
            seconds = int(duration % 60)
            print(f"Generation Time:   {minutes}m {seconds}s")
    else:
        print(f"Generation Time:   {logger.elapsed_time()}s")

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

    # Parse date
    if args.date:
        try:
            episode_date = datetime.strptime(args.date, "%Y-%m-%d").date()
        except ValueError:
            logger.quiet(f"ERROR: Invalid date format '{args.date}'. Use YYYY-MM-DD")
            return 1
    else:
        episode_date = date.today()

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
            logger.normal(f"📅 Episode date: {episode_date}")

            # Create episode generation task
            logger.normal(f"\n📋 Creating episode generation task...")
            task_id = await create_episode_task(session, args.podcast_id, episode_date, logger)
            logger.normal(f"✓ Created task {task_id}")

            # Monitor episode
            episode = await monitor_episode_generation(session, args.podcast_id, logger)

            # Print summary
            await print_summary(session, podcast, episode, logger)

            # Determine exit code
            if episode.status == EpisodeStatus.FAILED:
                return 2  # Episode generation failed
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
        description="Trigger episode generation for a specific podcast and date",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/trigger_episode_generation.py
  python scripts/trigger_episode_generation.py --podcast-id 2
  python scripts/trigger_episode_generation.py --podcast-id 1 --date 2025-11-09
  python scripts/trigger_episode_generation.py --podcast-id 1 --verbose

Exit Codes:
  0 - Success (episode completed)
  1 - General error (database connection, etc.)
  2 - Episode generation failed
  3 - Validation error (podcast not found)
        """
    )

    parser.add_argument(
        "--podcast-id",
        type=int,
        default=DEFAULT_PODCAST_ID,
        help=f"Podcast ID to generate episode for (default: {DEFAULT_PODCAST_ID})"
    )

    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Episode date in YYYY-MM-DD format (default: today)"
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
