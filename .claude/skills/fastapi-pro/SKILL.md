---
name: fastapi-development
description: Build high-performance async APIs with FastAPI, SQLAlchemy 2.0, and Pydantic V2. Use when asked to create API endpoints, implement backend services, work with FastAPI, or optimize async code (e.g., "create an endpoint for X", "implement the API for Y", "add a FastAPI route", "optimize async performance").
---

# FastAPI Development

Build production-ready async APIs using FastAPI best practices with SQLAlchemy 2.0 and Pydantic V2.

## Endpoint Patterns

### Basic CRUD Endpoint

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.episode import EpisodeCreate, EpisodeResponse
from app.services.episode_service import EpisodeService

router = APIRouter(prefix="/episodes", tags=["episodes"])

@router.post("/", response_model=EpisodeResponse, status_code=status.HTTP_201_CREATED)
async def create_episode(
    data: EpisodeCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> EpisodeResponse:
    """Create a new episode."""
    service = EpisodeService(db)
    episode = await service.create(data, user_id=user.id)
    return episode

@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
) -> EpisodeResponse:
    """Get episode by ID."""
    service = EpisodeService(db)
    episode = await service.get_by_id(episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    return episode
```

### Pagination Pattern

```python
from app.schemas.common import PaginatedResponse, PaginationParams

@router.get("/", response_model=PaginatedResponse[EpisodeResponse])
async def list_episodes(
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[EpisodeResponse]:
    """List episodes with pagination."""
    service = EpisodeService(db)
    episodes, total = await service.list(
        skip=pagination.skip,
        limit=pagination.limit,
    )
    return PaginatedResponse(
        items=episodes,
        total=total,
        page=pagination.page,
        page_size=pagination.limit,
    )
```

## Pydantic V2 Schemas

```python
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

class EpisodeBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)

class EpisodeCreate(EpisodeBase):
    podcast_id: int

class EpisodeUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)

class EpisodeResponse(EpisodeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    podcast_id: int
    created_at: datetime
    updated_at: datetime | None
```

## Service Layer

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

class EpisodeService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: EpisodeCreate, user_id: int) -> Episode:
        episode = Episode(**data.model_dump(), user_id=user_id)
        self.db.add(episode)
        await self.db.commit()
        await self.db.refresh(episode)
        return episode

    async def get_by_id(self, episode_id: int) -> Episode | None:
        result = await self.db.execute(
            select(Episode).where(Episode.id == episode_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self, skip: int = 0, limit: int = 20
    ) -> tuple[list[Episode], int]:
        # Get items
        result = await self.db.execute(
            select(Episode).offset(skip).limit(limit)
        )
        items = result.scalars().all()

        # Get total count
        count_result = await self.db.execute(
            select(func.count(Episode.id))
        )
        total = count_result.scalar_one()

        return list(items), total
```

## Async Patterns

### Database Operations
```python
# Always use async session
async with AsyncSession(engine) as session:
    result = await session.execute(query)

# Use selectinload for relationships
from sqlalchemy.orm import selectinload

query = select(Podcast).options(
    selectinload(Podcast.episodes)
).where(Podcast.id == podcast_id)
```

### Concurrent Operations
```python
import asyncio

async def fetch_all_data(ids: list[int]) -> list[Data]:
    tasks = [fetch_single(id) for id in ids]
    return await asyncio.gather(*tasks)
```

## Error Handling

```python
from fastapi import HTTPException, status

# Not found
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="Resource not found"
)

# Validation error
raise HTTPException(
    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
    detail={"field": "email", "message": "Invalid email format"}
)

# Permission denied
raise HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="You don't have permission to perform this action"
)
```

## Dependency Injection

```python
from functools import lru_cache

@lru_cache
def get_settings() -> Settings:
    return Settings()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    # Validate token and return user
    ...
```

## Output Requirements

1. **Async everything**: All database operations use async/await
2. **Type hints**: Full typing on all functions
3. **Validation**: Pydantic schemas for all request/response
4. **Error handling**: Appropriate HTTP status codes
5. **Dependency injection**: Use Depends() for services

## Anti-Patterns

- **Don't use sync operations**: No `session.query()`, use `select()`
- **Don't bypass service layer**: API → Service → Repository
- **Don't ignore transactions**: Use proper commit/rollback
- **Don't hardcode values**: Use configuration and dependencies
