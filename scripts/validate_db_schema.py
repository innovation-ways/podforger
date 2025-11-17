#!/usr/bin/env python3
"""
Database Schema Validation Script

Validates actual database schema against db_datamodel.md documentation.
Generates a comprehensive report of discrepancies.
"""

import asyncio
import os
import sys
from typing import Dict, List, Set, Tuple

# Add backend to path for imports
backend_path = os.path.join(os.path.dirname(__file__), '..', 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from sqlalchemy import text, inspect

# Compatibility for SQLAlchemy versions
try:
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
except ImportError:
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker
    def async_sessionmaker(engine, **kwargs):
        return sessionmaker(engine, class_=AsyncSession, **kwargs)


# Expected tables from db_datamodel.md (42 tables)
DOCUMENTED_TABLES = {
    # Core Platform (8)
    "podcasts", "casters", "casters_ref", "content_areas",
    "podcast_content_areas", "content_area_rss_sources",
    "scheduled_episodes", "scheduled_tasks",
    # Configuration (1)
    "podforger_config",
    # Auth & User (5)
    "users", "user_preferences", "user_sessions", "user_api_keys", "user_roles",
    # Task Processing (2)
    "task_queue", "metrics",
    # Audit & Security (3)
    "audit_logs", "security_incidents", "minute_purchases",
    # RSS & Content (5)
    "rss_sources", "rss_articles", "rss_fetch_jobs",
    "podcast_rss_sources", "rss_article_classifications",
    # Episodes & Audio (10)
    "episodes", "episode_topics", "episode_segments",
    "episode_segment_casters", "episode_articles",
    "audio_files", "audio_generation_jobs", "tts_jobs",
    "tts_workers", "episode_publishing_jobs",
    # LLM & Classification (5)
    "llm_configurations", "llm_usage_logs", "classification_jobs",
    "podcast_topics", "podcast_rss_articles",
    # Topics & Research (3)
    "topics", "topic_search_results", "topic_research_jobs",
}


async def get_database_tables(engine) -> Set[str]:
    """Get all tables from database (excluding alembic_version)"""
    async with engine.connect() as conn:
        result = await conn.execute(text("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public'
            AND tablename != 'alembic_version'
            ORDER BY tablename
        """))
        return {row[0] for row in result.fetchall()}


async def get_table_schema(engine, table_name: str) -> Dict:
    """Get detailed schema for a table"""
    async with engine.connect() as conn:
        # Get columns
        columns_result = await conn.execute(text(f"""
            SELECT
                column_name,
                data_type,
                character_maximum_length,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = '{table_name}'
            ORDER BY ordinal_position
        """))
        columns = [
            {
                "name": row[0],
                "type": row[1],
                "length": row[2],
                "nullable": row[3] == "YES",
                "default": row[4]
            }
            for row in columns_result.fetchall()
        ]

        # Get indexes
        indexes_result = await conn.execute(text(f"""
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE schemaname = 'public' AND tablename = '{table_name}'
        """))
        indexes = [{"name": row[0], "definition": row[1]} for row in indexes_result.fetchall()]

        # Get constraints
        constraints_result = await conn.execute(text(f"""
            SELECT
                con.conname as constraint_name,
                con.contype as constraint_type,
                pg_get_constraintdef(con.oid) as definition
            FROM pg_constraint con
            JOIN pg_class rel ON rel.oid = con.conrelid
            JOIN pg_namespace nsp ON nsp.oid = connamespace
            WHERE nsp.nspname = 'public'
            AND rel.relname = '{table_name}'
        """))
        constraints = [
            {
                "name": row[0],
                "type": row[1],  # p=PRIMARY, f=FOREIGN, c=CHECK, u=UNIQUE
                "definition": row[2]
            }
            for row in constraints_result.fetchall()
        ]

        return {
            "table_name": table_name,
            "columns": columns,
            "indexes": indexes,
            "constraints": constraints
        }


async def main():
    """Main validation function"""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL environment variable not set")
        return 1

    # Convert to async URL if needed
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    engine = create_async_engine(database_url, echo=False)

    try:
        print("=" * 80)
        print("DATABASE SCHEMA VALIDATION REPORT")
        print("=" * 80)
        print()

        # Get actual database tables
        db_tables = await get_database_tables(engine)

        print(f"📊 Database Tables: {len(db_tables)}")
        print(f"📄 Documented Tables: {len(DOCUMENTED_TABLES)}")
        print()

        # Find discrepancies
        missing_from_docs = db_tables - DOCUMENTED_TABLES
        missing_from_db = DOCUMENTED_TABLES - db_tables
        matching_tables = db_tables & DOCUMENTED_TABLES

        # Report missing tables
        if missing_from_docs:
            print("⚠️  TABLES IN DATABASE BUT NOT IN DOCUMENTATION:")
            print("-" * 80)
            for table in sorted(missing_from_docs):
                print(f"   - {table}")
            print()

        if missing_from_db:
            print("⚠️  TABLES IN DOCUMENTATION BUT NOT IN DATABASE:")
            print("-" * 80)
            for table in sorted(missing_from_db):
                print(f"   - {table}")
            print()

        if not missing_from_docs and not missing_from_db:
            print("✅ All documented tables exist in database")
            print()

        # Get schema details for matching tables
        print("=" * 80)
        print("TABLE SCHEMA DETAILS")
        print("=" * 80)
        print()

        for table_name in sorted(matching_tables):
            schema = await get_table_schema(engine, table_name)
            print(f"Table: {table_name}")
            print(f"  Columns: {len(schema['columns'])}")
            for col in schema['columns']:
                nullable = "NULL" if col['nullable'] else "NOT NULL"
                type_str = col['type']
                if col['length']:
                    type_str += f"({col['length']})"
                default = f" DEFAULT {col['default']}" if col['default'] else ""
                print(f"    - {col['name']:<30} {type_str:<25} {nullable}{default}")

            if schema['indexes']:
                print(f"  Indexes: {len(schema['indexes'])}")
                for idx in schema['indexes']:
                    print(f"    - {idx['name']}")

            if schema['constraints']:
                print(f"  Constraints: {len(schema['constraints'])}")
                for const in schema['constraints']:
                    type_map = {'p': 'PRIMARY KEY', 'f': 'FOREIGN KEY', 'c': 'CHECK', 'u': 'UNIQUE'}
                    print(f"    - {const['name']}: {type_map.get(const['type'], const['type'])}")

            print()

        # New tables analysis (in DB but not documented)
        if missing_from_docs:
            print("=" * 80)
            print("NEW TABLES SCHEMA (Not in documentation)")
            print("=" * 80)
            print()

            for table_name in sorted(missing_from_docs):
                schema = await get_table_schema(engine, table_name)
                print(f"Table: {table_name}")
                print(f"  Columns: {len(schema['columns'])}")
                for col in schema['columns']:
                    nullable = "NULL" if col['nullable'] else "NOT NULL"
                    type_str = col['type']
                    if col['length']:
                        type_str += f"({col['length']})"
                    default = f" DEFAULT {col['default']}" if col['default'] else ""
                    print(f"    - {col['name']:<30} {type_str:<25} {nullable}{default}")
                print()

        print("=" * 80)
        print("VALIDATION SUMMARY")
        print("=" * 80)
        print(f"✅ Matching tables: {len(matching_tables)}")
        print(f"⚠️  Tables in DB but not documented: {len(missing_from_docs)}")
        print(f"⚠️  Tables documented but missing from DB: {len(missing_from_db)}")
        print()
        print("=" * 80)

        return 0

    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        await engine.dispose()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
