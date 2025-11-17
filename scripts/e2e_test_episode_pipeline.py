#!/usr/bin/env python3
"""
End-to-End Episode Pipeline Test Script

This script runs the complete episode generation pipeline from start to finish:
1. Trigger RSS feed retrieval for all active sources
2. Trigger article classification for a specific podcast
3. Trigger episode generation for a specific podcast and date

The script runs all three phases sequentially and provides a comprehensive
summary of the entire pipeline execution.

Usage:
    python scripts/e2e_test_episode_pipeline.py
    python scripts/e2e_test_episode_pipeline.py --podcast-id 2
    python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --date 2025-11-09
    python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --verbose
    python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --quiet

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (required)

Exit Codes:
    0: Success - All phases completed
    1: General error (e.g., database connection failure)
    2: Phase 1 failed (RSS fetch)
    3: Phase 2 failed (classification)
    4: Phase 3 failed (episode generation)
    5: Validation error (podcast not found, no sources, etc.)
"""

import argparse
import asyncio
import os
import sys
import time
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload


# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.app.models.podcast import Podcast
from backend.app.models.episode import Episode, EpisodeStatus
from backend.app.models.classification import ClassificationJob
from backend.app.models.rss import RSSSource, RSSFetchJob, RSSArticle
from backend.app.models.task_queue import TaskQueue


# ============================================================================
# Configuration
# ============================================================================

POLL_INTERVAL = 3.0  # seconds between status checks
DEFAULT_PODCAST_ID = 1
LOOKBACK_DAYS = 7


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
        self.phase_start_time = time.time()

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

    def phase_elapsed_time(self) -> str:
        """Get elapsed time for current phase"""
        elapsed = time.time() - self.phase_start_time
        return f"{elapsed:.1f}"

    def reset_phase_timer(self):
        """Reset phase timer for new phase"""
        self.phase_start_time = time.time()


# ============================================================================
# Phase 1: RSS Feed Retrieval
# ============================================================================

async def phase1_rss_fetch(
    session: AsyncSession,
    logger: Logger
) -> Tuple[bool, Dict]:
    """
    Phase 1: Trigger RSS feed retrieval for all active sources
    Returns: (success, stats)
    """
    logger.normal("\n" + "=" * 60)
    logger.normal("PHASE 1: RSS FEED RETRIEVAL")
    logger.normal("=" * 60)
    logger.reset_phase_timer()

    try:
        # Get active sources
        logger.normal("🔍 Finding active RSS sources...")
        result = await session.execute(
            select(RSSSource).where(RSSSource.is_active == True).order_by(RSSSource.rss_id)
        )
        sources = list(result.scalars().all())

        if not sources:
            logger.quiet("ERROR: No active RSS sources found")
            return False, {"error": "No active sources"}

        logger.normal(f"✓ Found {len(sources)} active RSS sources")

        # Create fetch tasks
        logger.normal("📋 Creating fetch tasks...")
        for source in sources:
            task = TaskQueue(
                task_type="rss_fetch_single",
                priority=5,
                status="pending",
                payload={"source_id": source.rss_id, "source_name": source.rss_name},
                created_at=datetime.utcnow()
            )
            session.add(task)
        await session.commit()
        logger.normal(f"✓ Created {len(sources)} fetch tasks")

        # Monitor fetch jobs
        logger.normal("⏳ Monitoring fetch jobs...")
        source_ids = [s.rss_id for s in sources]
        completed_sources = set()

        while True:
            await session.commit()

            # Get most recent job for each source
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
            )
            jobs = list(result.scalars().all())

            # Check status
            all_done = True
            status_counts = {'pending': 0, 'running': 0, 'completed': 0, 'failed': 0}

            for job in jobs:
                status_counts[job.status] = status_counts.get(job.status, 0) + 1
                if job.status in ('pending', 'running'):
                    all_done = False

                # Log newly completed
                if job.status in ('completed', 'failed') and job.source_id not in completed_sources:
                    completed_sources.add(job.source_id)
                    source_name = job.source.rss_name if job.source else f"Source {job.source_id}"
                    if job.status == 'completed':
                        logger.verbose(f"  ✓ {source_name}: {job.articles_new} new articles")
                    else:
                        logger.verbose(f"  ✗ {source_name}: Failed")

            if all_done:
                break

            await asyncio.sleep(POLL_INTERVAL)

        # Calculate stats
        total_new = sum(job.articles_new for job in jobs)
        total_duplicate = sum(job.articles_duplicate for job in jobs)

        stats = {
            "sources": len(sources),
            "completed": status_counts['completed'],
            "failed": status_counts['failed'],
            "articles_new": total_new,
            "articles_duplicate": total_duplicate,
            "duration": logger.phase_elapsed_time()
        }

        logger.normal(f"✓ Phase 1 completed: {stats['articles_new']} new articles fetched")
        logger.verbose(f"  Duration: {stats['duration']}s")

        return status_counts['failed'] == 0, stats

    except Exception as e:
        logger.quiet(f"ERROR in Phase 1: {str(e)}")
        return False, {"error": str(e)}


# ============================================================================
# Phase 2: Article Classification
# ============================================================================

async def phase2_classification(
    session: AsyncSession,
    podcast_id: int,
    logger: Logger
) -> Tuple[bool, Dict]:
    """
    Phase 2: Trigger article classification for podcast
    Returns: (success, stats)
    """
    logger.normal("\n" + "=" * 60)
    logger.normal("PHASE 2: ARTICLE CLASSIFICATION")
    logger.normal("=" * 60)
    logger.reset_phase_timer()

    try:
        # Get podcast
        logger.normal(f"🔍 Finding podcast {podcast_id}...")
        result = await session.execute(
            select(Podcast).where(Podcast.podcast_id == podcast_id)
        )
        podcast = result.scalar_one_or_none()

        if not podcast:
            logger.quiet(f"ERROR: Podcast {podcast_id} not found")
            return False, {"error": "Podcast not found"}

        logger.normal(f"✓ Found podcast: {podcast.title}")

        # Count unclassified articles
        cutoff_date = datetime.utcnow() - timedelta(days=LOOKBACK_DAYS)
        result = await session.execute(
            select(func.count(RSSArticle.article_id))
            .where(
                and_(
                    RSSArticle.published_date >= cutoff_date,
                    RSSArticle.classification_status == 'pending',
                    RSSArticle.full_content.isnot(None)
                )
            )
        )
        article_count = result.scalar() or 0

        if article_count == 0:
            logger.quiet(f"ERROR: No unclassified articles found")
            return False, {"error": "No articles to classify"}

        logger.normal(f"✓ Found {article_count} unclassified articles")

        # Create classification task
        logger.normal("📋 Creating classification task...")
        task = TaskQueue(
            task_type="classify_batch",
            priority=5,
            status="pending",
            payload={"podcast_id": podcast_id, "limit": 100},
            created_at=datetime.utcnow()
        )
        session.add(task)
        await session.commit()
        logger.normal(f"✓ Created classification task")

        # Monitor classification job
        logger.normal("⏳ Monitoring classification job...")
        last_processed = 0

        while True:
            await session.commit()

            result = await session.execute(
                select(ClassificationJob)
                .where(ClassificationJob.podcast_id == podcast_id)
                .order_by(desc(ClassificationJob.job_id))
                .limit(1)
            )
            job = result.scalar_one_or_none()

            if not job:
                await asyncio.sleep(POLL_INTERVAL)
                continue

            # Log progress
            if job.status == 'running' and job.articles_processed > last_processed:
                if job.total_articles > 0:
                    progress_pct = (job.articles_processed / job.total_articles) * 100
                    logger.verbose(
                        f"  Progress: {job.articles_processed}/{job.total_articles} "
                        f"({progress_pct:.1f}%) - {job.articles_classified_relevant} relevant"
                    )
                last_processed = job.articles_processed

            if job.status in ('completed', 'failed'):
                break

            await asyncio.sleep(POLL_INTERVAL)

        # Calculate stats
        stats = {
            "total_articles": job.total_articles,
            "processed": job.articles_processed,
            "relevant": job.articles_classified_relevant,
            "failed": job.articles_failed,
            "duration": logger.phase_elapsed_time()
        }

        if job.status == 'completed':
            logger.normal(f"✓ Phase 2 completed: {stats['relevant']} relevant articles")
            logger.verbose(f"  Duration: {stats['duration']}s")
            return True, stats
        else:
            logger.quiet(f"ERROR: Classification failed - {job.error_message}")
            return False, {**stats, "error": job.error_message}

    except Exception as e:
        logger.quiet(f"ERROR in Phase 2: {str(e)}")
        return False, {"error": str(e)}


# ============================================================================
# Phase 3: Episode Generation
# ============================================================================

async def phase3_episode_generation(
    session: AsyncSession,
    podcast_id: int,
    episode_date: date,
    logger: Logger
) -> Tuple[bool, Dict]:
    """
    Phase 3: Trigger episode generation
    Returns: (success, stats)
    """
    logger.normal("\n" + "=" * 60)
    logger.normal("PHASE 3: EPISODE GENERATION")
    logger.normal("=" * 60)
    logger.reset_phase_timer()

    try:
        logger.normal(f"📅 Episode date: {episode_date}")

        # Create episode generation task
        logger.normal("📋 Creating episode generation task...")
        task = TaskQueue(
            task_type="episode_full_generation",
            priority=5,
            status="pending",
            payload={"podcast_id": podcast_id, "date": episode_date.isoformat()},
            created_at=datetime.utcnow()
        )
        session.add(task)
        await session.commit()
        logger.normal(f"✓ Created episode generation task")

        # Monitor episode
        logger.normal("⏳ Monitoring episode generation...")
        last_status = None

        while True:
            await session.commit()

            result = await session.execute(
                select(Episode)
                .where(Episode.podcast_id == podcast_id)
                .order_by(desc(Episode.episode_id))
                .limit(1)
                .options(
                    selectinload(Episode.topics),
                    selectinload(Episode.segments)
                )
            )
            episode = result.scalar_one_or_none()

            if not episode:
                logger.verbose("  Waiting for episode creation...")
                await asyncio.sleep(POLL_INTERVAL)
                continue

            # Log status changes
            if episode.status != last_status:
                status_names = {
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
                status_name = status_names.get(episode.status, episode.status)
                logger.verbose(f"  → {status_name}")
                last_status = episode.status

            if episode.status == EpisodeStatus.COMPLETED:
                break
            elif episode.status == EpisodeStatus.FAILED:
                break

            await asyncio.sleep(POLL_INTERVAL)

        # Calculate stats
        stats = {
            "episode_id": episode.episode_id,
            "episode_number": episode.episode_number,
            "title": episode.title or "Untitled",
            "topics": len(episode.topics) if episode.topics else 0,
            "segments": len(episode.segments) if episode.segments else 0,
            "duration_seconds": episode.audio_duration_seconds,
            "cost_usd": float(episode.total_cost_usd) if episode.total_cost_usd else 0.0,
            "status": episode.status,
            "duration": logger.phase_elapsed_time()
        }

        if episode.status == EpisodeStatus.COMPLETED:
            logger.normal(f"✓ Phase 3 completed: Episode {episode.episode_number}")
            logger.verbose(f"  Duration: {stats['duration']}s")
            return True, stats
        else:
            logger.quiet(f"ERROR: Episode generation failed")
            return False, stats

    except Exception as e:
        logger.quiet(f"ERROR in Phase 3: {str(e)}")
        return False, {"error": str(e)}


# ============================================================================
# Pipeline Summary
# ============================================================================

def print_pipeline_summary(
    phase1_success: bool,
    phase1_stats: Dict,
    phase2_success: bool,
    phase2_stats: Dict,
    phase3_success: bool,
    phase3_stats: Dict,
    total_duration: str
):
    """Print comprehensive pipeline summary"""
    print("\n" + "=" * 60)
    print("END-TO-END PIPELINE SUMMARY")
    print("=" * 60)

    # Phase 1
    print("\nPhase 1: RSS Feed Retrieval")
    if phase1_success:
        print(f"  Status:          ✓ SUCCESS")
        print(f"  Sources:         {phase1_stats.get('sources', 0)}")
        print(f"  New Articles:    {phase1_stats.get('articles_new', 0)}")
        print(f"  Duration:        {phase1_stats.get('duration', 0)}s")
    else:
        print(f"  Status:          ✗ FAILED")
        print(f"  Error:           {phase1_stats.get('error', 'Unknown')}")

    # Phase 2
    print("\nPhase 2: Article Classification")
    if phase2_success:
        print(f"  Status:          ✓ SUCCESS")
        print(f"  Total Articles:  {phase2_stats.get('total_articles', 0)}")
        print(f"  Relevant:        {phase2_stats.get('relevant', 0)}")
        print(f"  Duration:        {phase2_stats.get('duration', 0)}s")
    else:
        print(f"  Status:          ✗ FAILED")
        print(f"  Error:           {phase2_stats.get('error', 'Unknown')}")

    # Phase 3
    print("\nPhase 3: Episode Generation")
    if phase3_success:
        print(f"  Status:          ✓ SUCCESS")
        print(f"  Episode ID:      {phase3_stats.get('episode_id', 0)}")
        print(f"  Episode Number:  {phase3_stats.get('episode_number', 0)}")
        print(f"  Topics:          {phase3_stats.get('topics', 0)}")
        print(f"  Segments:        {phase3_stats.get('segments', 0)}")
        if phase3_stats.get('duration_seconds'):
            mins = phase3_stats['duration_seconds'] // 60
            secs = phase3_stats['duration_seconds'] % 60
            print(f"  Audio Duration:  {mins}m {secs}s")
        print(f"  Cost:            ${phase3_stats.get('cost_usd', 0):.4f}")
        print(f"  Duration:        {phase3_stats.get('duration', 0)}s")
    else:
        print(f"  Status:          ✗ FAILED")
        if 'error' in phase3_stats:
            print(f"  Error:           {phase3_stats['error']}")

    print("\n" + "-" * 60)
    print(f"Total Pipeline Duration: {total_duration}s")

    # Overall status
    all_success = phase1_success and phase2_success and phase3_success
    print("\n" + "=" * 60)
    if all_success:
        print("PIPELINE STATUS: ✓ SUCCESS - All phases completed")
    else:
        print("PIPELINE STATUS: ✗ FAILED - One or more phases failed")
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

    logger.normal("🚀 Starting End-to-End Episode Pipeline Test")
    logger.normal(f"   Podcast ID: {args.podcast_id}")
    logger.normal(f"   Episode Date: {episode_date}")

    try:
        # Create async engine and session
        engine = create_async_engine(database_url, echo=False)
        async_session_maker = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session_maker() as session:
            # Phase 1: RSS Fetch
            phase1_success, phase1_stats = await phase1_rss_fetch(session, logger)
            if not phase1_success:
                logger.quiet("Pipeline aborted: Phase 1 failed")
                print_pipeline_summary(
                    phase1_success, phase1_stats,
                    False, {},
                    False, {},
                    logger.elapsed_time()
                )
                return 2

            # Phase 2: Classification
            phase2_success, phase2_stats = await phase2_classification(
                session, args.podcast_id, logger
            )
            if not phase2_success:
                logger.quiet("Pipeline aborted: Phase 2 failed")
                print_pipeline_summary(
                    phase1_success, phase1_stats,
                    phase2_success, phase2_stats,
                    False, {},
                    logger.elapsed_time()
                )
                return 3

            # Phase 3: Episode Generation
            phase3_success, phase3_stats = await phase3_episode_generation(
                session, args.podcast_id, episode_date, logger
            )

            # Print final summary
            print_pipeline_summary(
                phase1_success, phase1_stats,
                phase2_success, phase2_stats,
                phase3_success, phase3_stats,
                logger.elapsed_time()
            )

            if not phase3_success:
                return 4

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
        description="Run end-to-end episode generation pipeline test",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/e2e_test_episode_pipeline.py
  python scripts/e2e_test_episode_pipeline.py --podcast-id 2
  python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --date 2025-11-09
  python scripts/e2e_test_episode_pipeline.py --podcast-id 1 --verbose

Exit Codes:
  0 - Success (all phases completed)
  1 - General error (database connection, etc.)
  2 - Phase 1 failed (RSS fetch)
  3 - Phase 2 failed (classification)
  4 - Phase 3 failed (episode generation)
  5 - Validation error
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
