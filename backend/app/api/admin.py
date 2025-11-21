"""
Simple admin endpoints at /admin prefix for authorization testing.

These endpoints exist primarily for authorization testing and simple admin checks.
For full admin functionality, use the /api/v1/admin/* endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.permissions import require_admin
from app.core.database import get_db
from app.models.user import User

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)]
)


@router.get("/users")
async def list_users_simple(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict:
    """
    Simple admin users endpoint for authorization testing.

    Returns basic information about users.
    For full CRUD operations, use /api/v1/admin/users endpoint.
    """
    from sqlalchemy import select, func

    # Get total user count
    count_query = select(func.count(User.id))
    result = await session.execute(count_query)
    total_users = result.scalar() or 0

    return {
        "message": "Admin access granted",
        "total_users": total_users,
    }
