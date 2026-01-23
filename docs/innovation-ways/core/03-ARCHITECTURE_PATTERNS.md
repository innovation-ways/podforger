# Architecture Patterns

**Version**: 1.0
**Last Updated**: 2025-01-23
**Audience**: Both Human Developers and AI Agents

---

## Overview

This document defines Innovation Ways' standard architectural patterns for building scalable, maintainable applications. These patterns are technology-agnostic principles applied to our specific stack (FastAPI, Next.js, PostgreSQL).

## Why This Matters

Inconsistent architecture leads to:
- **Maintenance nightmares** from scattered business logic
- **Testing difficulties** from tightly coupled components
- **Onboarding delays** when patterns vary across the codebase
- **Bug propagation** from unclear responsibility boundaries

Standardized patterns address this by providing clear structure and separation of concerns.

---

## Layered Architecture

### Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Presentation Layer                    │
│            (API Routes, React Components)                │
├─────────────────────────────────────────────────────────┤
│                    Application Layer                     │
│              (Services, Use Cases, DTOs)                 │
├─────────────────────────────────────────────────────────┤
│                      Domain Layer                        │
│            (Models, Business Rules, Entities)            │
├─────────────────────────────────────────────────────────┤
│                   Infrastructure Layer                   │
│         (Database, External APIs, File Storage)          │
└─────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Responsibility | Examples |
|-------|---------------|----------|
| **Presentation** | Handle HTTP requests, render UI | FastAPI routers, React components |
| **Application** | Orchestrate use cases, coordinate services | Service classes, business workflows |
| **Domain** | Business logic, entities, rules | SQLAlchemy models, domain validators |
| **Infrastructure** | External system integration | Database connections, API clients |

### Dependency Rule

**Dependencies flow downward only.**

```
Presentation → Application → Domain → Infrastructure
     ↓              ↓           ↓            ↓
   Allowed      Allowed     Allowed      Allowed

Infrastructure → Domain (❌ NOT ALLOWED)
Domain → Application (❌ NOT ALLOWED)
```

---

## Backend Patterns

### Repository Pattern

Abstracts data access from business logic.

```python
# backend/app/repositories/base.py
from typing import Generic, TypeVar, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

T = TypeVar("T")

class BaseRepository(Generic[T]):
    """Base repository with common CRUD operations."""

    def __init__(self, db: AsyncSession, model: type[T]):
        self.db = db
        self.model = model

    async def get_by_id(self, id: int) -> Optional[T]:
        result = await self.db.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        result = await self.db.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, obj: T) -> T:
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def delete(self, obj: T) -> None:
        await self.db.delete(obj)
        await self.db.flush()
```

```python
# backend/app/repositories/podcast_repository.py
from app.models.podcast import Podcast
from app.repositories.base import BaseRepository

class PodcastRepository(BaseRepository[Podcast]):
    """Repository for Podcast operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(db, Podcast)

    async def get_by_user(self, user_id: int) -> List[Podcast]:
        result = await self.db.execute(
            select(Podcast).where(Podcast.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_public(self) -> List[Podcast]:
        result = await self.db.execute(
            select(Podcast).where(Podcast.is_public == True)
        )
        return list(result.scalars().all())
```

### Service Pattern

Encapsulates business logic and orchestrates operations.

```python
# backend/app/services/podcast_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.podcast_repository import PodcastRepository
from app.schemas.podcast import PodcastCreate, PodcastResponse
from app.core.exceptions import NotFoundError, ForbiddenError

class PodcastService:
    """Service for podcast business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = PodcastRepository(db)

    async def create_podcast(
        self, user_id: int, data: PodcastCreate
    ) -> PodcastResponse:
        """Create a new podcast for a user."""
        podcast = Podcast(
            user_id=user_id,
            name=data.name,
            description=data.description
        )
        created = await self.repository.create(podcast)
        await self.db.commit()
        return PodcastResponse.model_validate(created)

    async def get_user_podcast(
        self, user_id: int, podcast_id: int
    ) -> PodcastResponse:
        """Get a podcast, verifying ownership."""
        podcast = await self.repository.get_by_id(podcast_id)
        if not podcast:
            raise NotFoundError(f"Podcast {podcast_id} not found")
        if podcast.user_id != user_id:
            raise ForbiddenError("Access denied")
        return PodcastResponse.model_validate(podcast)
```

### Dependency Injection

Use FastAPI's dependency injection for clean service instantiation.

```python
# backend/app/api/deps.py
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.podcast_service import PodcastService

async def get_podcast_service(
    db: AsyncSession = Depends(get_db)
) -> PodcastService:
    return PodcastService(db)
```

```python
# backend/app/api/v1/podcasts.py
from fastapi import APIRouter, Depends
from app.api.deps import get_podcast_service, get_current_user
from app.services.podcast_service import PodcastService

router = APIRouter()

@router.post("", response_model=PodcastResponse)
async def create_podcast(
    data: PodcastCreate,
    current_user: User = Depends(get_current_user),
    service: PodcastService = Depends(get_podcast_service)
):
    return await service.create_podcast(current_user.id, data)
```

### Exception Handling

Centralized exception handling with custom exceptions.

```python
# backend/app/core/exceptions.py
class AppException(Exception):
    """Base application exception."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(message)

class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)

class ForbiddenError(AppException):
    def __init__(self, message: str = "Access forbidden"):
        super().__init__(message, status_code=403)

class ValidationError(AppException):
    def __init__(self, message: str = "Validation failed"):
        super().__init__(message, status_code=400)

class ConflictError(AppException):
    def __init__(self, message: str = "Resource conflict"):
        super().__init__(message, status_code=409)
```

```python
# backend/app/core/exception_handlers.py
from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.exceptions import AppException

async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message}
    )

# In main.py
app.add_exception_handler(AppException, app_exception_handler)
```

---

## Frontend Patterns

### Component Architecture

```
components/
├── ui/                    # Primitive UI components (shadcn/ui)
│   ├── button.tsx
│   ├── input.tsx
│   └── dialog.tsx
├── features/              # Feature-specific components
│   ├── podcasts/
│   │   ├── PodcastCard.tsx
│   │   ├── PodcastList.tsx
│   │   └── CreatePodcastDialog.tsx
│   └── episodes/
│       ├── EpisodeCard.tsx
│       └── EpisodePlayer.tsx
└── layout/                # Layout components
    ├── Header.tsx
    ├── Sidebar.tsx
    └── Footer.tsx
```

### Container/Presenter Pattern

Separate data fetching from presentation.

```typescript
// Container: Handles data and state
// components/features/podcasts/PodcastListContainer.tsx
'use client';

import { usePodcasts } from '@/lib/hooks/usePodcasts';
import { PodcastList } from './PodcastList';
import { PodcastListSkeleton } from './PodcastListSkeleton';
import { ErrorMessage } from '@/components/ui/error-message';

export function PodcastListContainer() {
  const { data, isLoading, error } = usePodcasts();

  if (isLoading) return <PodcastListSkeleton />;
  if (error) return <ErrorMessage message={error.message} />;
  if (!data?.items.length) return <EmptyState />;

  return <PodcastList podcasts={data.items} />;
}
```

```typescript
// Presenter: Pure presentation, no data fetching
// components/features/podcasts/PodcastList.tsx
import { Podcast } from '@/types/api.generated';
import { PodcastCard } from './PodcastCard';

interface PodcastListProps {
  podcasts: Podcast[];
}

export function PodcastList({ podcasts }: PodcastListProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {podcasts.map((podcast) => (
        <PodcastCard key={podcast.id} podcast={podcast} />
      ))}
    </div>
  );
}
```

### Custom Hooks Pattern

Encapsulate data fetching and state logic.

```typescript
// lib/hooks/usePodcasts.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listPodcasts, createPodcast, deletePodcast } from '@/lib/api/podcasts';
import { PodcastCreate } from '@/types/api.generated';

export function usePodcasts(page = 1, limit = 20) {
  return useQuery({
    queryKey: ['podcasts', page, limit],
    queryFn: () => listPodcasts(page, limit),
  });
}

export function useCreatePodcast() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: PodcastCreate) => createPodcast(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
    },
  });
}

export function useDeletePodcast() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => deletePodcast(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['podcasts'] });
    },
  });
}
```

### API Client Pattern

Centralized API communication with type safety.

```typescript
// lib/api/client.ts
import axios from 'axios';
import { getSession } from 'next-auth/react';

export const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
apiClient.interceptors.request.use(async (config) => {
  const session = await getSession();
  if (session?.accessToken) {
    config.headers.Authorization = `Bearer ${session.accessToken}`;
  }
  return config;
});

// Handle errors globally
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized
      window.location.href = '/auth/signin';
    }
    return Promise.reject(error);
  }
);
```

```typescript
// lib/api/podcasts.ts
import { apiClient } from './client';
import { Podcast, PodcastCreate, PodcastList } from '@/types/api.generated';

export async function listPodcasts(
  page = 1,
  limit = 20
): Promise<PodcastList> {
  const response = await apiClient.get<PodcastList>('/podcasts', {
    params: { page, limit },
  });
  return response.data;
}

export async function createPodcast(data: PodcastCreate): Promise<Podcast> {
  const response = await apiClient.post<Podcast>('/podcasts', data);
  return response.data;
}

export async function deletePodcast(id: number): Promise<void> {
  await apiClient.delete(`/podcasts/${id}`);
}
```

---

## Database Patterns

### Model Definition

```python
# backend/app/models/base.py
from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, func
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    """Base model with common columns."""
    pass

class TimestampMixin:
    """Mixin for created_at and updated_at columns."""
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
```

```python
# backend/app/models/podcast.py
from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base, TimestampMixin

class Podcast(Base, TimestampMixin):
    __tablename__ = "podcasts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_public = Column(Boolean, nullable=False, default=False)

    # Relationships
    user = relationship("User", back_populates="podcasts")
    episodes = relationship("Episode", back_populates="podcast", cascade="all, delete-orphan")

    # Indexes defined in migration
```

### Soft Delete Pattern

```python
# backend/app/models/mixins.py
from datetime import datetime
from sqlalchemy import Column, DateTime

class SoftDeleteMixin:
    """Mixin for soft delete functionality."""
    deleted_at = Column(DateTime, nullable=True)

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        self.deleted_at = datetime.utcnow()

    def restore(self) -> None:
        self.deleted_at = None
```

```python
# Usage in repository
async def get_active(self) -> List[T]:
    """Get all non-deleted records."""
    result = await self.db.execute(
        select(self.model).where(self.model.deleted_at.is_(None))
    )
    return list(result.scalars().all())
```

### Pagination Pattern

```python
# backend/app/schemas/pagination.py
from typing import Generic, TypeVar, List
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    limit: int
    pages: int

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        limit: int
    ) -> "PaginatedResponse[T]":
        return cls(
            items=items,
            total=total,
            page=page,
            limit=limit,
            pages=(total + limit - 1) // limit
        )
```

---

## Error Handling Patterns

### Backend Error Flow

```
API Request
    ↓
Router (catches exceptions)
    ↓
Service (raises domain exceptions)
    ↓
Repository (raises database exceptions)
    ↓
Exception Handler (converts to HTTP response)
```

### Frontend Error Flow

```typescript
// lib/hooks/useErrorHandler.ts
import { useToast } from '@/components/ui/use-toast';
import { AxiosError } from 'axios';

export function useErrorHandler() {
  const { toast } = useToast();

  const handleError = (error: unknown) => {
    if (error instanceof AxiosError) {
      const message = error.response?.data?.detail || 'An error occurred';
      toast({
        variant: 'destructive',
        title: 'Error',
        description: message,
      });
    } else {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'An unexpected error occurred',
      });
    }
  };

  return { handleError };
}
```

---

## Security Patterns

### Input Validation

All input validated at API boundary with Pydantic.

```python
from pydantic import BaseModel, Field, field_validator
import re

class PodcastCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=5000)

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        # Remove potential XSS
        if re.search(r'<script', v, re.IGNORECASE):
            raise ValueError('Invalid characters in name')
        return v.strip()
```

### Authorization Pattern

```python
# backend/app/core/auth.py
from functools import wraps
from fastapi import HTTPException, status

def require_ownership(resource_user_id_attr: str = "user_id"):
    """Decorator to verify resource ownership."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user, **kwargs):
            resource = kwargs.get('resource')
            if resource and getattr(resource, resource_user_id_attr) != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator
```

---

## Testing Patterns

### Unit Test Pattern (AAA)

```python
class TestPodcastService:
    """Unit tests following Arrange-Act-Assert pattern."""

    async def test_create_podcast_success(self, mock_db):
        # Arrange
        service = PodcastService(mock_db)
        data = PodcastCreate(name="Test Podcast")
        user_id = 1

        # Act
        result = await service.create_podcast(user_id, data)

        # Assert
        assert result.name == "Test Podcast"
        assert result.user_id == user_id
```

### Integration Test Pattern

```python
class TestPodcastAPI:
    """Integration tests with real database."""

    async def test_create_podcast_integration(
        self, client: AsyncClient, auth_headers: dict, db_session
    ):
        # Arrange
        payload = {"name": "Integration Test Podcast"}

        # Act
        response = await client.post(
            "/api/v1/podcasts",
            json=payload,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == 201

        # Verify in database
        podcast = await db_session.get(Podcast, response.json()["id"])
        assert podcast is not None
        assert podcast.name == "Integration Test Podcast"
```

---

## Anti-Patterns to Avoid

### 1. Fat Controllers

**Bad**: Business logic in API routes
```python
@router.post("")
async def create_podcast(data: PodcastCreate, db: AsyncSession = Depends(get_db)):
    # Business logic directly in route - BAD
    existing = await db.execute(select(Podcast).where(Podcast.name == data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Exists")
    podcast = Podcast(**data.dict())
    db.add(podcast)
    await db.commit()
    return podcast
```

**Good**: Delegate to service
```python
@router.post("")
async def create_podcast(
    data: PodcastCreate,
    service: PodcastService = Depends(get_podcast_service)
):
    return await service.create_podcast(data)
```

### 2. Anemic Domain Models

**Bad**: Models with no behavior
```python
class Podcast(Base):
    # Only data, no methods
    pass
```

**Good**: Models with domain behavior
```python
class Podcast(Base):
    def can_be_published(self) -> bool:
        return len(self.episodes) > 0

    def publish(self) -> None:
        if not self.can_be_published():
            raise DomainError("Cannot publish podcast without episodes")
        self.is_public = True
```

### 3. God Services

**Bad**: One service doing everything
```python
class PodcastService:
    def create_podcast(self): ...
    def send_notification(self): ...
    def generate_audio(self): ...
    def update_analytics(self): ...
```

**Good**: Single responsibility services
```python
class PodcastService:
    def create_podcast(self): ...

class NotificationService:
    def send_notification(self): ...

class AudioService:
    def generate_audio(self): ...
```

---

## References

- [Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [Repository Pattern](https://martinfowler.com/eaaCatalog/repository.html)
- [Dependency Injection](https://fastapi.tiangolo.com/tutorial/dependencies/)

---

**Document End**
