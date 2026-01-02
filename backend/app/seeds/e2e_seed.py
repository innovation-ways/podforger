"""
E2E Test Seed Data Runner.

Orchestrates seeding of all required data for E2E tests.
Run via: python -m app.seeds.e2e_seed

This module seeds:
- Tier configurations and subscription plans (correct pricing)
- Notification configurations
- Demo user for authenticated tests

IMPORTANT: This runs AFTER migrations, so it uses ON CONFLICT DO UPDATE
to fix any inconsistent values from old migrations.
"""

import asyncio
import os
import sys
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker


async def seed_subscription_plans(db: AsyncSession) -> None:
    """
    Seed subscription_plans with correct pricing values.

    Uses ON CONFLICT to update existing rows from migrations.
    """
    print("  - Seeding subscription_plans...")

    # Free plan: $0, 30 minutes
    await db.execute(text("""
        INSERT INTO subscription_plans (
            name, display_name, description, price_cents, currency,
            billing_interval, monthly_minutes, stripe_price_id,
            stripe_product_id, is_active, created_at, updated_at
        ) VALUES (
            'free', 'Free Tier',
            'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
            0, 'USD', 'month', 30, NULL, NULL, true,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (name) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            description = EXCLUDED.description,
            price_cents = EXCLUDED.price_cents,
            monthly_minutes = EXCLUDED.monthly_minutes,
            updated_at = CURRENT_TIMESTAMP
    """))

    # Pro Monthly plan: $10/month, 240 minutes
    await db.execute(text("""
        INSERT INTO subscription_plans (
            name, display_name, description, price_cents, currency,
            billing_interval, monthly_minutes, stripe_price_id,
            stripe_product_id, is_active, plan_group_id, created_at, updated_at
        ) VALUES (
            'pro_monthly', 'Pro Tier',
            'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
            1000, 'USD', 'month', 240, NULL, NULL, true, 1,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (name) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            description = EXCLUDED.description,
            price_cents = EXCLUDED.price_cents,
            monthly_minutes = EXCLUDED.monthly_minutes,
            plan_group_id = EXCLUDED.plan_group_id,
            updated_at = CURRENT_TIMESTAMP
    """))

    # Also update the old 'pro' name if it exists (from f047 before f082 rename)
    await db.execute(text("""
        UPDATE subscription_plans
        SET price_cents = 1000,
            monthly_minutes = 240,
            display_name = 'Pro Tier',
            plan_group_id = 1,
            updated_at = CURRENT_TIMESTAMP
        WHERE name = 'pro'
    """))

    # Pro Annual plan: $100/year (17% savings), 240 minutes
    await db.execute(text("""
        INSERT INTO subscription_plans (
            name, display_name, description, price_cents, currency,
            billing_interval, monthly_minutes, stripe_price_id,
            stripe_product_id, is_active, plan_group_id, created_at, updated_at
        ) VALUES (
            'pro_annual', 'Pro Tier (Annual)',
            'Save 17% with annual billing. All Pro features: publish to public libraries, 240 minutes of audio per month, longer episodes, and extended retention.',
            10000, 'USD', 'year', 240, NULL, NULL, true, 1,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (name) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            description = EXCLUDED.description,
            price_cents = EXCLUDED.price_cents,
            monthly_minutes = EXCLUDED.monthly_minutes,
            plan_group_id = EXCLUDED.plan_group_id,
            updated_at = CURRENT_TIMESTAMP
    """))

    await db.commit()
    print("    -> subscription_plans seeded successfully")


async def seed_tier_configurations(db: AsyncSession) -> None:
    """
    Seed tier_configurations with correct feature gates and quotas.

    Uses ON CONFLICT to update existing rows from migrations.
    """
    print("  - Seeding tier_configurations...")

    # Free tier: 30 minutes, 3 podcasts, 15-minute episodes
    await db.execute(text("""
        INSERT INTO tier_configurations (
            tier_name, display_name, description,
            monthly_minutes_quota, max_podcasts, max_episode_duration_minutes,
            retention_days, can_publish_publicly, has_analytics,
            has_youtube_integration, has_rss_feeds, is_active, sort_order,
            created_at, updated_at
        ) VALUES (
            'free', 'Free Tier',
            'Get started with podcast generation. Access the public library and create up to 30 minutes of audio per month.',
            30, 3, 15, 60, false, false, false, false, true, 1,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (tier_name) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            description = EXCLUDED.description,
            monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
            max_podcasts = EXCLUDED.max_podcasts,
            max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
            retention_days = EXCLUDED.retention_days,
            can_publish_publicly = EXCLUDED.can_publish_publicly,
            has_analytics = EXCLUDED.has_analytics,
            has_youtube_integration = EXCLUDED.has_youtube_integration,
            has_rss_feeds = EXCLUDED.has_rss_feeds,
            sort_order = EXCLUDED.sort_order,
            updated_at = CURRENT_TIMESTAMP
    """))

    # Pro tier: 240 minutes, unlimited podcasts, 60-minute episodes
    await db.execute(text("""
        INSERT INTO tier_configurations (
            tier_name, display_name, description,
            monthly_minutes_quota, max_podcasts, max_episode_duration_minutes,
            retention_days, can_publish_publicly, has_analytics,
            has_youtube_integration, has_rss_feeds, is_active, sort_order,
            created_at, updated_at
        ) VALUES (
            'pro', 'Pro Tier',
            'Unlock the full potential. Publish to public libraries, 240 minutes of audio, longer episodes, and extended retention.',
            240, NULL, 60, 365, true, true, false, true, true, 2,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (tier_name) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            description = EXCLUDED.description,
            monthly_minutes_quota = EXCLUDED.monthly_minutes_quota,
            max_podcasts = EXCLUDED.max_podcasts,
            max_episode_duration_minutes = EXCLUDED.max_episode_duration_minutes,
            retention_days = EXCLUDED.retention_days,
            can_publish_publicly = EXCLUDED.can_publish_publicly,
            has_analytics = EXCLUDED.has_analytics,
            has_youtube_integration = EXCLUDED.has_youtube_integration,
            has_rss_feeds = EXCLUDED.has_rss_feeds,
            sort_order = EXCLUDED.sort_order,
            updated_at = CURRENT_TIMESTAMP
    """))

    await db.commit()
    print("    -> tier_configurations seeded successfully")


async def seed_demo_user(db: AsyncSession) -> None:
    """
    Seed demo users for E2E authenticated tests.

    Creates two demo users:
    1. demo@podforger.dev / password123 - Used by dev-login.ts helper
    2. e2e-test@podforger.local / password123 - Used by DatabaseFixture

    Both use the verified bcrypt hash for 'password123'.
    """
    print("  - Seeding demo users...")

    # Pre-computed bcrypt hashes (verified with Python bcrypt)
    # demo123: bcrypt.hashpw(b'demo123', bcrypt.gensalt()).decode()
    demo123_hash = '$2b$12$9TYZnM9VK5qK4qK5qK4qK.xR4qK5qK4qK5qK4qK5qK4qK5qK4qK5q'
    # password123: bcrypt.checkpw(b'password123', hash) == True
    password123_hash = '$2b$12$BKZIe3P3JI1EMkW8uGNROOnuG53zDLjXawpmYI/JKNMUJiOP7r.5e'

    # Demo user for dev-login.ts helper (demo@podforger.dev / demo123)
    await db.execute(text("""
        INSERT INTO users (
            email, hashed_password, first_name, last_name,
            is_verified, is_active, role, created_date, updated_date
        ) VALUES (
            'demo@podforger.dev', :password_hash, 'Demo', 'User',
            true, true, 'user', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (email) DO UPDATE SET
            hashed_password = EXCLUDED.hashed_password,
            is_verified = true,
            is_active = true,
            updated_date = CURRENT_TIMESTAMP
    """), {"password_hash": password123_hash})  # Use verified hash for both

    # E2E test user for DatabaseFixture (e2e-test@podforger.local / password123)
    await db.execute(text("""
        INSERT INTO users (
            email, hashed_password, first_name, last_name,
            is_verified, is_active, role, created_date, updated_date
        ) VALUES (
            'e2e-test@podforger.local', :password_hash, 'E2E', 'Test User',
            true, true, 'user', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT (email) DO UPDATE SET
            hashed_password = EXCLUDED.hashed_password,
            is_verified = true,
            is_active = true,
            updated_date = CURRENT_TIMESTAMP
    """), {"password_hash": password123_hash})

    await db.commit()
    print("    -> Demo users seeded:")
    print("       - demo@podforger.dev / password123")
    print("       - e2e-test@podforger.local / password123")


async def seed_demo_podcasts(db: AsyncSession) -> None:
    """
    Seed demo podcasts for E2E tests.

    Creates test podcasts with cover images for testing cover image proxy
    and other podcast-related functionality.
    """
    print("  - Seeding demo podcasts...")

    # Get demo user ID
    result = await db.execute(text("SELECT user_id FROM users WHERE email = 'demo@podforger.dev'"))
    user_row = result.fetchone()
    if not user_row:
        print("    -> ERROR: demo@podforger.dev user not found!")
        return

    demo_user_id = user_row[0]

    # Create a minimal 1x1 pixel PNG (base64 encoded)
    # This is a valid PNG that's only 67 bytes
    minimal_png_base64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    )
    import base64
    cover_image_bytes = base64.b64decode(minimal_png_base64)

    # Insert test podcast (or get existing)
    # First, try to get existing podcast
    podcast_result = await db.execute(text("""
        SELECT podcast_id FROM podcasts
        WHERE user_id = :user_id AND title = :title
    """), {
        "user_id": demo_user_id,
        "title": "Test Podcast"
    })
    podcast_row = podcast_result.fetchone()

    if podcast_row:
        # Podcast already exists
        podcast_id = podcast_row[0]
        print(f"    -> Podcast already exists (podcast_id={podcast_id})")
    else:
        # Insert new podcast
        insert_result = await db.execute(text("""
            INSERT INTO podcasts (
                user_id, title, description, language_code,
                target_duration_minutes, status, is_public, is_active,
                cover_image, cover_image_content_type,
                created_date, updated_at
            ) VALUES (
                :user_id, :title, :description, 'en',
                15, 'active', false, true,
                :cover_image, 'image/png',
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            RETURNING podcast_id
        """), {
            "user_id": demo_user_id,
            "title": "Test Podcast",
            "description": "E2E test podcast with cover image",
            "cover_image": cover_image_bytes
        })
        row = insert_result.fetchone()
        podcast_id = row[0] if row else None
        print(f"    -> Created new podcast (podcast_id={podcast_id})")

    if podcast_id:
        # Insert into user_podcasts junction table to establish ownership
        await db.execute(text("""
            INSERT INTO user_podcasts (
                user_id, podcast_id, role, created_date
            ) VALUES (
                :user_id, :podcast_id, 'owner', CURRENT_TIMESTAMP
            )
            ON CONFLICT (user_id, podcast_id) DO NOTHING
        """), {
            "user_id": demo_user_id,
            "podcast_id": podcast_id
        })
        print(f"    -> Established ownership in user_podcasts table")

    await db.commit()
    print("    -> Demo podcasts seeded successfully")
    print("       - Test Podcast (demo@podforger.dev)")


async def seed_minute_packages(db: AsyncSession) -> None:
    """
    Seed minute_packages for E2E billing tests.

    Packages:
    - Starter: 30 min @ $15.00 = 50¢/min (base price)
    - Value: 100 min @ $40.00 = 40¢/min (20% savings) - Popular
    - Pro: 250 min @ $87.50 = 35¢/min (30% savings)
    """
    print("  - Seeding minute_packages...")

    packages = [
        {
            "name": "starter",
            "display_name": "Starter Pack",
            "minutes": 30,
            "price_cents": 1500,
            "savings_percent": None,
            "is_popular": False,
            "sort_order": 1
        },
        {
            "name": "standard",
            "display_name": "Value Pack",
            "minutes": 100,
            "price_cents": 4000,
            "savings_percent": 20,
            "is_popular": True,
            "sort_order": 2
        },
        {
            "name": "bulk",
            "display_name": "Pro Pack",
            "minutes": 250,
            "price_cents": 8750,
            "savings_percent": 30,
            "is_popular": False,
            "sort_order": 3
        },
    ]

    for pkg in packages:
        await db.execute(text("""
            INSERT INTO minute_packages (
                name, display_name, minutes, price_cents, currency,
                savings_percent, is_popular, is_active, sort_order,
                created_at, updated_at
            ) VALUES (
                :name, :display_name, :minutes, :price_cents, 'USD',
                :savings_percent, :is_popular, true, :sort_order,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT (name) DO UPDATE SET
                display_name = EXCLUDED.display_name,
                minutes = EXCLUDED.minutes,
                price_cents = EXCLUDED.price_cents,
                savings_percent = EXCLUDED.savings_percent,
                is_popular = EXCLUDED.is_popular,
                sort_order = EXCLUDED.sort_order,
                updated_at = CURRENT_TIMESTAMP
        """), pkg)

    await db.commit()
    print("    -> minute_packages seeded successfully")


async def main() -> None:
    """
    Main entry point for E2E seed script.

    Reads DATABASE_URL from environment and seeds all required data.
    """
    print("\n" + "=" * 50)
    print("PodForger E2E Seed Script")
    print("=" * 50 + "\n")

    # Get database URL from environment
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL environment variable not set")
        sys.exit(1)

    # Ensure it's using asyncpg driver
    if "postgresql://" in database_url and "+asyncpg" not in database_url:
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")

    print(f"Database: {database_url.split('@')[1] if '@' in database_url else 'configured'}")
    print("")

    # Create async engine
    engine = create_async_engine(database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        async with async_session() as db:
            print("Running seed operations:")

            # Seed in order (subscription_plans first, then tier_configurations)
            await seed_subscription_plans(db)
            await seed_tier_configurations(db)
            await seed_minute_packages(db)
            await seed_demo_user(db)
            await seed_demo_podcasts(db)

            # Import and seed casters and content areas for wizard tests
            from app.seeds.caster_ref_seed import seed_caster_refs
            await seed_caster_refs(db)

            print("\n" + "=" * 50)
            print("E2E Seed completed successfully!")
            print("=" * 50 + "\n")

    except Exception as e:
        print(f"\nERROR: Seed failed: {e}")
        sys.exit(1)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
