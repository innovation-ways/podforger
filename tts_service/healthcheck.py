#!/usr/bin/env python3
"""
Health check script for TTS service Docker container.

Verifies:
1. Python environment is functional
2. Critical imports are available
3. Database connection is working (if DATABASE_URL set)
"""
import asyncio
import os
import sys


async def check_database():
    """Check database connectivity."""
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        # No database URL configured, skip check
        return True

    try:
        import asyncpg

        # Try to connect with short timeout
        conn = await asyncpg.connect(database_url, timeout=5.0)
        await conn.close()
        return True
    except Exception as e:
        print(f"Database health check failed: {e}", file=sys.stderr)
        return False


async def main():
    """Run all health checks."""
    try:
        # Check critical imports
        import torch
        import structlog
        import asyncpg

        # Check database connectivity
        db_ok = await check_database()

        if db_ok:
            print("Health check passed", file=sys.stderr)
            sys.exit(0)
        else:
            print("Health check failed: database unreachable", file=sys.stderr)
            sys.exit(1)

    except ImportError as e:
        print(f"Health check failed: missing dependency {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Health check failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
