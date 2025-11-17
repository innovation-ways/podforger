"""
Create an admin user for PodForger.

This script creates a default admin user with superuser privileges.
Run this after database migrations to set up initial admin access.

Usage:
    python -m scripts.create_admin_user

Environment Variables:
    ADMIN_EMAIL: Admin email (default: admin@podforger.local)
    ADMIN_PASSWORD: Admin password (default: admin123)
    ADMIN_FIRST_NAME: Admin first name (default: Admin)
    ADMIN_LAST_NAME: Admin last name (default: User)
"""

import asyncio
import os
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from app.models.user import User
from app.auth.password import hash_password
from app.core.config import settings


async def create_admin_user():
    """Create admin user if it doesn't exist."""
    # Get admin details from environment or use defaults
    admin_email = os.getenv("ADMIN_EMAIL", "admin@podforger.local")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin123")
    admin_first_name = os.getenv("ADMIN_FIRST_NAME", "Admin")
    admin_last_name = os.getenv("ADMIN_LAST_NAME", "User")

    # Create database connection
    engine = create_async_engine(settings.DATABASE_URL, echo=False)

    async with AsyncSession(engine) as session:
        # Check if admin user already exists
        result = await session.execute(
            select(User).where(User.email == admin_email)
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            print(f"✅ Admin user already exists: {admin_email}")
            print(f"   User ID: {existing_user.id}")
            print(f"   Is Superuser: {existing_user.is_superuser}")
            print(f"   Role: {existing_user.role}")
            return

        # Create admin user
        admin_user = User(
            email=admin_email,
            hashed_password=hash_password(admin_password),
            first_name=admin_first_name,
            last_name=admin_last_name,
            role="admin",
            is_active=True,
            is_verified=True,
            is_superuser=True,
        )

        session.add(admin_user)
        await session.commit()
        await session.refresh(admin_user)

        print("✅ Admin user created successfully!")
        print(f"   Email: {admin_email}")
        print(f"   Password: {admin_password}")
        print(f"   User ID: {admin_user.id}")
        print(f"   Is Superuser: {admin_user.is_superuser}")
        print(f"   Role: {admin_user.role}")
        print("\n⚠️  IMPORTANT: Change the default password after first login!")

    await engine.dispose()


if __name__ == "__main__":
    print("Creating admin user...")
    asyncio.run(create_admin_user())
