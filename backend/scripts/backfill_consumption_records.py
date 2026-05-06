"""
Backfill consumption records for existing completed episodes.

This script creates usage_records for completed episodes that don't have
consumption tracking records. This is a one-time migration to fix missing
consumption data from before the tracking was implemented.

Usage:
    python -m scripts.backfill_consumption_records

Options:
    --dry-run: Show what would be done without making changes
    --user-id: Only backfill for a specific user ID
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import selectinload

from app.models.episode import Episode
from app.models.podcast import Podcast
from app.models.billing import UsageRecord
from app.core.config import settings


async def backfill_consumption_records(dry_run: bool = False, user_id: int = None):
    """
    Backfill consumption records for completed episodes missing tracking.

    Args:
        dry_run: If True, only report what would be done
        user_id: If provided, only backfill for this user
    """
    engine = create_async_engine(settings.DATABASE_URL, echo=False)

    async with AsyncSession(engine) as session:
        # Find completed episodes with duration that have no consumption record
        subquery = select(UsageRecord.episode_id).where(
            UsageRecord.record_type == "consumption",
            UsageRecord.episode_id.isnot(None)
        ).scalar_subquery()

        query = (
            select(Episode)
            .options(selectinload(Episode.podcast))
            .where(
                Episode.status == "completed",
                Episode.audio_duration_seconds.isnot(None),
                Episode.audio_duration_seconds > 0,
                Episode.episode_id.notin_(subquery)
            )
            .order_by(Episode.created_date.asc())
        )

        # Filter by user if specified
        if user_id is not None:
            query = query.join(Podcast).where(Podcast.user_id == user_id)

        result = await session.execute(query)
        episodes = result.scalars().all()

        if not episodes:
            print("No episodes need backfilling.")
            await engine.dispose()
            return

        print(f"Found {len(episodes)} episodes needing consumption records:")
        print("-" * 80)

        total_minutes = 0
        records_created = 0
        users_affected = set()

        for episode in episodes:
            if not episode.podcast:
                print(f"  ⚠️  Episode {episode.episode_id}: No podcast relationship, skipping")
                continue

            minutes = episode.audio_duration_seconds / 60.0
            total_minutes += minutes
            users_affected.add(episode.podcast.user_id)

            print(f"  Episode {episode.episode_id} (User {episode.podcast.user_id}): "
                  f"{minutes:.1f} min - {episode.title[:40] if episode.title else 'Untitled'}...")

            if not dry_run:
                # Create consumption record
                usage_record = UsageRecord(
                    user_id=episode.podcast.user_id,
                    episode_id=episode.episode_id,
                    record_type="consumption",
                    minutes=-int(minutes),  # Negative for consumption
                    expires_at=None,
                    description=f"Episode {episode.episode_number}: "
                               f"{episode.title[:50] if episode.title else 'Untitled'} (backfilled)"
                )
                session.add(usage_record)
                records_created += 1

        if not dry_run and records_created > 0:
            await session.commit()
            print("-" * 80)
            print(f"✅ Created {records_created} consumption records")
        else:
            print("-" * 80)
            print(f"DRY RUN: Would create {len(episodes)} consumption records")

        print(f"   Total minutes: {total_minutes:.1f}")
        print(f"   Users affected: {len(users_affected)}")

        # Show per-user summary
        if users_affected:
            print("\nPer-user summary:")
            for uid in sorted(users_affected):
                user_episodes = [e for e in episodes if e.podcast and e.podcast.user_id == uid]
                user_minutes = sum(e.audio_duration_seconds / 60.0 for e in user_episodes)
                print(f"  User {uid}: {len(user_episodes)} episodes, {user_minutes:.1f} minutes")

    await engine.dispose()


def main():
    parser = argparse.ArgumentParser(
        description="Backfill consumption records for completed episodes"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without making changes"
    )
    parser.add_argument(
        "--user-id",
        type=int,
        default=None,
        help="Only backfill for a specific user ID"
    )

    args = parser.parse_args()

    print("=" * 80)
    print("Backfill Consumption Records")
    print("=" * 80)

    if args.dry_run:
        print("MODE: Dry run (no changes will be made)")
    else:
        print("MODE: Live run (records will be created)")

    if args.user_id:
        print(f"FILTER: User ID {args.user_id}")

    print("=" * 80)
    print()

    asyncio.run(backfill_consumption_records(
        dry_run=args.dry_run,
        user_id=args.user_id
    ))


if __name__ == "__main__":
    main()
