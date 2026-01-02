"""
Seed data for CasterRef and ContentArea tables (test support).

This module provides minimal seed data for integration tests that require
caster references and content areas. Production data is seeded via SQL files
in database/seed/.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.caster_ref import CasterRef
from app.models.content_area import ContentArea


async def seed_content_areas(session: AsyncSession) -> None:
    """
    Seed minimal content areas for testing.

    Creates only essential content areas needed for caster reference tests.
    Production uses more comprehensive data from SQL seed files.
    """
    content_areas_data = [
        {
            "name": "Tech & AI",
            "slug": "tech-ai",
            "description": "Technology news, artificial intelligence, and software development",
            "icon_name": "tech",
            "display_order": 1,
            "is_active": True,
        },
        {
            "name": "Finance & Investing",
            "slug": "finance-investing",
            "description": "Personal finance, stock market, and investment strategies",
            "icon_name": "finance",
            "display_order": 2,
            "is_active": True,
        },
    ]

    for area_data in content_areas_data:
        # Check if already exists
        result = await session.execute(
            select(ContentArea).where(ContentArea.slug == area_data["slug"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            content_area = ContentArea(**area_data)
            session.add(content_area)

    await session.commit()


async def seed_caster_refs(session: AsyncSession) -> None:
    """
    Seed minimal caster references for testing.

    Creates at least 4 caster references (2 for tech-ai, 2 for finance-investing)
    to support tests that require multiple casters.
    """
    print("  - Seeding caster references and content areas...")
    # Ensure content areas exist first
    await seed_content_areas(session)

    caster_refs_data = [
        # Tech & AI casters
        {
            "content_area_slug": "tech-ai",
            "caster_name": "Alex Sterling",
            "caster_bio": "Veteran news anchor with 15 years of experience in technology reporting.",
            "personality_traits": {"description": "Professional, authoritative, trustworthy."},
            "expertise_areas": ["Technology News", "AI Developments", "Software Industry"],
            "voice_filename": "en-Frank_man",
            "language_code": "en",
            "is_active": True,
        },
        {
            "content_area_slug": "tech-ai",
            "caster_name": "Sarah Chen",
            "caster_bio": "Award-winning journalist specializing in technology and innovation.",
            "personality_traits": {"description": "Warm, approachable, engaging."},
            "expertise_areas": ["Tech Innovation", "Startups", "Digital Transformation"],
            "voice_filename": "en-Alice_woman",
            "language_code": "en",
            "is_active": True,
        },
        # Finance & Investing casters
        {
            "content_area_slug": "finance-investing",
            "caster_name": "Marcus Johnson",
            "caster_bio": "Former NPR host with expertise in financial communication.",
            "personality_traits": {"description": "Calm, reassuring, articulate."},
            "expertise_areas": ["Economics", "Market Analysis", "Personal Finance"],
            "voice_filename": "en-Frank_man",
            "language_code": "en",
            "is_active": True,
        },
        {
            "content_area_slug": "finance-investing",
            "caster_name": "Ryan Mitchell",
            "caster_bio": "Business journalist covering startups and innovation.",
            "personality_traits": {"description": "Charismatic, persuasive, dynamic."},
            "expertise_areas": ["Startups", "Venture Capital", "Market Trends"],
            "voice_filename": "en-Carter_man",
            "language_code": "en",
            "is_active": True,
        },
    ]

    for caster_data in caster_refs_data:
        # Check if already exists (by name and content area)
        result = await session.execute(
            select(CasterRef).where(
                CasterRef.caster_name == caster_data["caster_name"],
                CasterRef.content_area_slug == caster_data["content_area_slug"],
            )
        )
        existing = result.scalar_one_or_none()

        if not existing:
            caster_ref = CasterRef(**caster_data)
            session.add(caster_ref)

    await session.commit()
    print(f"    -> Seeded {len(caster_refs_data)} caster references successfully")
