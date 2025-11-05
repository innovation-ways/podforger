# DD-09 Implementation Prompt: RSS Source & Caster Management APIs

## Context

You are an AI developer implementing the **RSS Source & Caster Management APIs** for PodForger. This system provides admin utility endpoints for managing RSS feed sources and podcast casters (hosts/guests) with voice file uploads.

## Required Reading (READ THESE FIRST)

1. **Project Instructions**: `CLAUDE.md`
2. **Database Schema**: `docs/db_datamodel.md` (rss_sources, casters tables)
3. **Design Document**: `docs/design/DD-09-RSS-Caster-Management-APIs.md` (1743 lines)
4. **Related**: DD-02 (Authentication), DD-01 (Database)

## Your Task

Implement RSS source and caster management with:

1. **RSS Source CRUD** (6 endpoints with URL validation)
2. **Caster CRUD** (5 endpoints with voice file upload)
3. **Voice File Service** (WAV upload, validation, S3 storage)
4. **Security** (SSRF prevention, file upload validation, RBAC)
5. **Pagination & Filtering** (active status, role, language)

## Implementation Order

### Phase 1: Dependencies & Setup (1 hour)

**Install required packages**:

```bash
poetry add validators boto3 python-multipart
# validators: URL validation to prevent SSRF
# boto3: S3 storage for voice files
# python-multipart: File upload support in FastAPI
```

**Configure environment variables** (`.env`):

```bash
# S3 Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=podforger-voices
S3_VOICE_PREFIX=voices/

# Upload Limits
MAX_VOICE_FILE_SIZE_MB=10
```

**Validation**: Verify dependencies installed

### Phase 2: TDD - Write Tests FIRST (3 hours)

Write comprehensive tests:
- RSS source tests (12 tests) - CRUD, validation, URL security
- Caster tests (14 tests) - CRUD, voice upload, validation

**All must FAIL initially**

### Phase 3: Voice File Service (2 hours)

**File**: `backend/services/voice_file_service.py`

```python
import os
import time
from typing import BinaryIO
from fastapi import UploadFile
import boto3
from botocore.exceptions import ClientError
import structlog

logger = structlog.get_logger()

class VoiceFileService:
    """
    Service for voice file upload and validation

    Features:
    - WAV file format validation
    - File size limit (10MB default)
    - Secure filename generation
    - S3 upload with error handling
    """

    def __init__(
        self,
        s3_bucket: str,
        s3_prefix: str = "voices/",
        max_file_size_mb: float = 10.0
    ):
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix
        self.max_file_size_mb = max_file_size_mb

        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )

    async def upload_voice_file(
        self,
        file: UploadFile,
        caster_name: str
    ) -> str:
        """
        Upload voice file to S3 with validation

        Args:
            file: Uploaded WAV file
            caster_name: Caster name for filename generation

        Returns:
            S3 filename (voices/caster_timestamp.wav)

        Raises:
            ValueError: Invalid file format or size
        """
        # Validate file format
        if not file.content_type == "audio/wav":
            logger.warning(
                "invalid_voice_file_format",
                content_type=file.content_type,
                caster_name=caster_name
            )
            raise ValueError("Voice file must be WAV format")

        # Read and validate file size
        content = await file.read()
        file_size_mb = len(content) / (1024 * 1024)

        if file_size_mb > self.max_file_size_mb:
            logger.warning(
                "voice_file_too_large",
                file_size_mb=file_size_mb,
                limit_mb=self.max_file_size_mb,
                caster_name=caster_name
            )
            raise ValueError(
                f"Voice file exceeds {self.max_file_size_mb}MB limit "
                f"(got {file_size_mb:.2f}MB)"
            )

        # Generate secure filename
        sanitized_name = caster_name.replace(" ", "_").lower()
        # Remove special characters
        sanitized_name = "".join(c for c in sanitized_name if c.isalnum() or c == "_")
        timestamp = int(time.time())
        filename = f"{self.s3_prefix}{sanitized_name}_{timestamp}.wav"

        # Upload to S3
        try:
            self.s3_client.put_object(
                Bucket=self.s3_bucket,
                Key=filename,
                Body=content,
                ContentType="audio/wav"
            )

            logger.info(
                "voice_file_uploaded",
                filename=filename,
                file_size_mb=file_size_mb,
                caster_name=caster_name
            )

            return filename

        except ClientError as e:
            logger.error(
                "s3_upload_failed",
                error=str(e),
                filename=filename,
                caster_name=caster_name
            )
            raise ValueError(f"Failed to upload voice file: {e}")

    async def delete_voice_file(self, filename: str) -> None:
        """Delete voice file from S3"""
        try:
            self.s3_client.delete_object(
                Bucket=self.s3_bucket,
                Key=filename
            )
            logger.info("voice_file_deleted", filename=filename)
        except ClientError as e:
            logger.error(
                "s3_delete_failed",
                error=str(e),
                filename=filename
            )
            raise ValueError(f"Failed to delete voice file: {e}")
```

**Validation**: Voice file upload tests should pass

### Phase 4: RSS Source Service (2 hours)

**File**: `backend/services/rss_source_service.py`

```python
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from validators import url as url_validator
import structlog

from backend.models import RSSSource

logger = structlog.get_logger()

class RSSSourceService:
    """
    Service for RSS source management

    Features:
    - CRUD operations with validation
    - URL validation (prevent SSRF)
    - Fetch interval constraints (15-1440 minutes)
    - Soft delete (is_active flag)
    - Manual fetch triggering
    - Pagination and filtering
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_rss_source(
        self,
        rss_name: str,
        feed_url: str,
        rss_areas: Optional[List[str]] = None,
        fetch_interval_minutes: int = 60
    ) -> RSSSource:
        """
        Create RSS source with validation

        Args:
            rss_name: Name of the RSS source
            feed_url: URL of the RSS feed
            rss_areas: Content areas/categories
            fetch_interval_minutes: Fetch interval (15-1440)

        Returns:
            Created RSSSource

        Raises:
            ValueError: Invalid URL or fetch interval
        """
        # Validate URL to prevent SSRF
        if not url_validator(feed_url):
            logger.warning(
                "invalid_rss_url",
                feed_url=feed_url,
                rss_name=rss_name
            )
            raise ValueError(f"Invalid URL: {feed_url}")

        # Additional security: whitelist schemes
        if not feed_url.startswith(("http://", "https://")):
            logger.warning(
                "invalid_url_scheme",
                feed_url=feed_url,
                rss_name=rss_name
            )
            raise ValueError("Only http:// and https:// URLs are allowed")

        # Validate fetch interval
        if not (15 <= fetch_interval_minutes <= 1440):
            logger.warning(
                "invalid_fetch_interval",
                fetch_interval_minutes=fetch_interval_minutes,
                rss_name=rss_name
            )
            raise ValueError(
                "Fetch interval must be between 15 and 1440 minutes"
            )

        # Create RSS source
        rss_source = RSSSource(
            rss_name=rss_name,
            feed_url=feed_url,
            rss_areas=rss_areas or [],
            fetch_interval_minutes=fetch_interval_minutes,
            is_active=True
        )

        self.session.add(rss_source)
        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info(
            "rss_source_created",
            rss_id=rss_source.rss_id,
            rss_name=rss_name,
            feed_url=feed_url
        )

        return rss_source

    async def get_rss_source(self, rss_id: int) -> Optional[RSSSource]:
        """Get RSS source by ID"""
        result = await self.session.execute(
            select(RSSSource).where(RSSSource.rss_id == rss_id)
        )
        return result.scalar_one_or_none()

    async def update_rss_source(
        self,
        rss_id: int,
        rss_name: Optional[str] = None,
        feed_url: Optional[str] = None,
        rss_areas: Optional[List[str]] = None,
        fetch_interval_minutes: Optional[int] = None
    ) -> RSSSource:
        """
        Update RSS source with validation

        Raises:
            ValueError: RSS source not found or invalid data
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        # Update fields with validation
        if rss_name is not None:
            rss_source.rss_name = rss_name

        if feed_url is not None:
            if not url_validator(feed_url):
                raise ValueError(f"Invalid URL: {feed_url}")
            if not feed_url.startswith(("http://", "https://")):
                raise ValueError("Only http:// and https:// URLs are allowed")
            rss_source.feed_url = feed_url

        if rss_areas is not None:
            rss_source.rss_areas = rss_areas

        if fetch_interval_minutes is not None:
            if not (15 <= fetch_interval_minutes <= 1440):
                raise ValueError(
                    "Fetch interval must be between 15 and 1440 minutes"
                )
            rss_source.fetch_interval_minutes = fetch_interval_minutes

        await self.session.commit()
        await self.session.refresh(rss_source)

        logger.info("rss_source_updated", rss_id=rss_id)
        return rss_source

    async def delete_rss_source(self, rss_id: int) -> None:
        """
        Soft delete RSS source (set is_active=false)

        Raises:
            ValueError: RSS source not found
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        rss_source.is_active = False
        await self.session.commit()

        logger.info("rss_source_deleted", rss_id=rss_id)

    async def list_rss_sources(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """
        List RSS sources with pagination

        Returns:
            {
                "items": [RSSSource],
                "total_count": int,
                "page": int,
                "page_size": int
            }
        """
        # Build query
        query = select(RSSSource)

        # Filter by active status
        if is_active is not None:
            query = query.where(RSSSource.is_active == is_active)

        # Get total count
        count_query = select(func.count()).select_from(RSSSource)
        if is_active is not None:
            count_query = count_query.where(RSSSource.is_active == is_active)

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "rss_sources_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            is_active=is_active
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size
        }

    async def trigger_manual_fetch(self, rss_id: int) -> Dict[str, Any]:
        """
        Trigger manual RSS fetch (creates task)

        Returns:
            {"task_id": int, "message": str}
        """
        rss_source = await self.get_rss_source(rss_id)
        if not rss_source:
            raise ValueError(f"RSS source {rss_id} not found")

        if not rss_source.is_active:
            raise ValueError(f"RSS source {rss_id} is not active")

        # Import here to avoid circular dependency
        from backend.tasks.rss_tasks import create_rss_fetch_task

        # Create task
        task = await create_rss_fetch_task(
            self.session,
            rss_id=rss_id,
            priority=5  # High priority for manual fetch
        )

        logger.info(
            "manual_rss_fetch_triggered",
            rss_id=rss_id,
            task_id=task.task_id
        )

        return {
            "task_id": task.task_id,
            "message": f"Manual fetch scheduled for '{rss_source.rss_name}'"
        }
```

**Validation**: RSS source service tests should pass

### Phase 5: Caster Service (2 hours)

**File**: `backend/services/caster_service.py`

```python
from typing import List, Optional, Dict, Any
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile
import structlog

from backend.models import Caster
from backend.services.voice_file_service import VoiceFileService

logger = structlog.get_logger()

class CasterService:
    """
    Service for caster management

    Features:
    - CRUD operations with voice file upload
    - Personality traits management (JSON)
    - Role validation (host/guest)
    - Language code validation
    - Soft delete (is_active flag)
    - Pagination and filtering
    """

    def __init__(
        self,
        session: AsyncSession,
        voice_service: VoiceFileService
    ):
        self.session = session
        self.voice_service = voice_service

    async def create_caster(
        self,
        caster_name: str,
        caster_bio: str,
        role: str,
        voice_file: UploadFile,
        language_code: str = "en",
        personality_traits: Optional[dict] = None,
        expertise_areas: Optional[List[str]] = None
    ) -> Caster:
        """
        Create caster with voice file upload

        Args:
            caster_name: Name of the caster
            caster_bio: Biography
            role: 'host' or 'guest'
            voice_file: WAV voice file
            language_code: ISO 639-1 code (e.g., 'en', 'es')
            personality_traits: JSON personality traits
            expertise_areas: List of expertise areas

        Returns:
            Created Caster

        Raises:
            ValueError: Invalid role, language code, or voice file
        """
        # Validate role
        if role not in ("host", "guest"):
            logger.warning(
                "invalid_caster_role",
                role=role,
                caster_name=caster_name
            )
            raise ValueError(
                f"Invalid role: {role}. Must be 'host' or 'guest'"
            )

        # Validate language code (2-letter ISO 639-1)
        if not (isinstance(language_code, str) and len(language_code) == 2):
            logger.warning(
                "invalid_language_code",
                language_code=language_code,
                caster_name=caster_name
            )
            raise ValueError(
                f"Invalid language code: {language_code}. "
                "Must be 2-letter ISO 639-1 code (e.g., 'en', 'es')"
            )

        # Upload voice file
        voice_filename = await self.voice_service.upload_voice_file(
            voice_file,
            caster_name
        )

        # Create caster
        caster = Caster(
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_filename,
            language_code=language_code,
            personality_traits=personality_traits or {},
            expertise_areas=expertise_areas or [],
            is_active=True
        )

        self.session.add(caster)
        await self.session.commit()
        await self.session.refresh(caster)

        logger.info(
            "caster_created",
            caster_id=caster.caster_id,
            caster_name=caster_name,
            role=role,
            voice_file=voice_filename
        )

        return caster

    async def get_caster(self, caster_id: int) -> Optional[Caster]:
        """Get caster by ID"""
        result = await self.session.execute(
            select(Caster).where(Caster.caster_id == caster_id)
        )
        return result.scalar_one_or_none()

    async def update_caster(
        self,
        caster_id: int,
        caster_name: Optional[str] = None,
        caster_bio: Optional[str] = None,
        role: Optional[str] = None,
        voice_file: Optional[UploadFile] = None,
        language_code: Optional[str] = None,
        personality_traits: Optional[dict] = None,
        expertise_areas: Optional[List[str]] = None
    ) -> Caster:
        """
        Update caster with optional voice file replacement

        Raises:
            ValueError: Caster not found or invalid data
        """
        caster = await self.get_caster(caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        # Update fields with validation
        if caster_name is not None:
            caster.caster_name = caster_name

        if caster_bio is not None:
            caster.caster_bio = caster_bio

        if role is not None:
            if role not in ("host", "guest"):
                raise ValueError(
                    f"Invalid role: {role}. Must be 'host' or 'guest'"
                )
            caster.role = role

        if language_code is not None:
            if not (isinstance(language_code, str) and len(language_code) == 2):
                raise ValueError(
                    f"Invalid language code: {language_code}. "
                    "Must be 2-letter ISO 639-1 code"
                )
            caster.language_code = language_code

        if personality_traits is not None:
            caster.personality_traits = personality_traits

        if expertise_areas is not None:
            caster.expertise_areas = expertise_areas

        # Replace voice file if provided
        if voice_file is not None:
            # Delete old voice file
            if caster.voice_file:
                try:
                    await self.voice_service.delete_voice_file(caster.voice_file)
                except Exception as e:
                    logger.warning(
                        "old_voice_file_delete_failed",
                        caster_id=caster_id,
                        voice_file=caster.voice_file,
                        error=str(e)
                    )

            # Upload new voice file
            new_voice_filename = await self.voice_service.upload_voice_file(
                voice_file,
                caster.caster_name
            )
            caster.voice_file = new_voice_filename

        await self.session.commit()
        await self.session.refresh(caster)

        logger.info("caster_updated", caster_id=caster_id)
        return caster

    async def delete_caster(self, caster_id: int) -> None:
        """
        Soft delete caster (set is_active=false)

        Note: Voice file is NOT deleted to preserve historical data

        Raises:
            ValueError: Caster not found
        """
        caster = await self.get_caster(caster_id)
        if not caster:
            raise ValueError(f"Caster {caster_id} not found")

        caster.is_active = False
        await self.session.commit()

        logger.info("caster_deleted", caster_id=caster_id)

    async def list_casters(
        self,
        page: int = 1,
        page_size: int = 20,
        is_active: Optional[bool] = None,
        role: Optional[str] = None,
        language_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        List casters with pagination and filtering

        Returns:
            {
                "items": [Caster],
                "total_count": int,
                "page": int,
                "page_size": int
            }
        """
        # Build query
        query = select(Caster)
        filters = []

        # Filter by active status
        if is_active is not None:
            filters.append(Caster.is_active == is_active)

        # Filter by role
        if role is not None:
            if role not in ("host", "guest"):
                raise ValueError(
                    f"Invalid role filter: {role}. Must be 'host' or 'guest'"
                )
            filters.append(Caster.role == role)

        # Filter by language
        if language_code is not None:
            filters.append(Caster.language_code == language_code)

        if filters:
            query = query.where(and_(*filters))

        # Get total count
        count_query = select(func.count()).select_from(Caster)
        if filters:
            count_query = count_query.where(and_(*filters))

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        logger.info(
            "casters_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            is_active=is_active,
            role=role,
            language_code=language_code
        )

        return {
            "items": items,
            "total_count": total_count,
            "page": page,
            "page_size": page_size
        }
```

**Validation**: Caster service tests should pass

### Phase 6: API Endpoints (4 hours)

**File**: `backend/api/v1/rss_sources.py`

```python
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_async_session
from backend.api.dependencies import get_current_user, require_role
from backend.models import User
from backend.services.rss_source_service import RSSSourceService

router = APIRouter(prefix="/api/v1/rss-sources", tags=["rss-sources"])

# Request/Response Models
class RSSSourceCreate(BaseModel):
    rss_name: str = Field(..., min_length=1, max_length=255)
    feed_url: str = Field(..., min_length=1)
    rss_areas: Optional[List[str]] = None
    fetch_interval_minutes: int = Field(default=60, ge=15, le=1440)

class RSSSourceUpdate(BaseModel):
    rss_name: Optional[str] = Field(None, min_length=1, max_length=255)
    feed_url: Optional[str] = Field(None, min_length=1)
    rss_areas: Optional[List[str]] = None
    fetch_interval_minutes: Optional[int] = Field(None, ge=15, le=1440)

class RSSSourceResponse(BaseModel):
    rss_id: int
    rss_name: str
    feed_url: str
    rss_areas: List[str]
    fetch_interval_minutes: int
    is_active: bool
    created_date: str
    last_fetched_date: Optional[str]

    class Config:
        from_attributes = True

class RSSSourceList(BaseModel):
    items: List[RSSSourceResponse]
    total_count: int
    page: int
    page_size: int

# Endpoints
@router.post(
    "",
    response_model=RSSSourceResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def create_rss_source(
    data: RSSSourceCreate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Create RSS source (system_admin or podcast_owner only)"""
    service = RSSSourceService(session)

    try:
        rss_source = await service.create_rss_source(
            rss_name=data.rss_name,
            feed_url=data.feed_url,
            rss_areas=data.rss_areas,
            fetch_interval_minutes=data.fetch_interval_minutes
        )
        return rss_source
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

@router.get("/{rss_id}", response_model=RSSSourceResponse)
async def get_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get RSS source by ID"""
    service = RSSSourceService(session)
    rss_source = await service.get_rss_source(rss_id)

    if not rss_source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"RSS source {rss_id} not found"
        )

    return rss_source

@router.put(
    "/{rss_id}",
    response_model=RSSSourceResponse,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def update_rss_source(
    rss_id: int,
    data: RSSSourceUpdate,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Update RSS source (system_admin or podcast_owner only)"""
    service = RSSSourceService(session)

    try:
        rss_source = await service.update_rss_source(
            rss_id=rss_id,
            rss_name=data.rss_name,
            feed_url=data.feed_url,
            rss_areas=data.rss_areas,
            fetch_interval_minutes=data.fetch_interval_minutes
        )
        return rss_source
    except ValueError as e:
        if "not found" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

@router.delete(
    "/{rss_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def delete_rss_source(
    rss_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Delete RSS source (soft delete, system_admin or podcast_owner only)"""
    service = RSSSourceService(session)

    try:
        await service.delete_rss_source(rss_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

@router.get("", response_model=RSSSourceList)
async def list_rss_sources(
    page: int = 1,
    page_size: int = 20,
    is_active: Optional[bool] = None,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """List RSS sources with pagination"""
    service = RSSSourceService(session)
    result = await service.list_rss_sources(
        page=page,
        page_size=page_size,
        is_active=is_active
    )
    return result

@router.post("/{rss_id}/fetch")
async def trigger_manual_fetch(
    rss_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(require_role(["system_admin", "podcast_owner"]))
):
    """Trigger manual RSS fetch (system_admin or podcast_owner only)"""
    service = RSSSourceService(session)

    try:
        result = await service.trigger_manual_fetch(rss_id)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
```

**File**: `backend/api/v1/casters.py`

```python
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_async_session
from backend.api.dependencies import get_current_user, require_role
from backend.models import User
from backend.services.caster_service import CasterService
from backend.services.voice_file_service import VoiceFileService
from backend.config import settings

router = APIRouter(prefix="/api/v1/casters", tags=["casters"])

# Response Models
class CasterResponse(BaseModel):
    caster_id: int
    caster_name: str
    caster_bio: str
    role: str
    voice_file: str
    language_code: str
    personality_traits: dict
    expertise_areas: List[str]
    is_active: bool
    created_date: str

    class Config:
        from_attributes = True

class CasterList(BaseModel):
    items: List[CasterResponse]
    total_count: int
    page: int
    page_size: int

# Dependency: Get voice file service
def get_voice_service() -> VoiceFileService:
    return VoiceFileService(
        s3_bucket=settings.S3_BUCKET_NAME,
        s3_prefix=settings.S3_VOICE_PREFIX,
        max_file_size_mb=settings.MAX_VOICE_FILE_SIZE_MB
    )

# Endpoints
@router.post(
    "",
    response_model=CasterResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def create_caster(
    caster_name: str = Form(...),
    caster_bio: str = Form(...),
    role: str = Form(...),
    voice_file: UploadFile = File(...),
    language_code: str = Form(default="en"),
    session: AsyncSession = Depends(get_async_session),
    voice_service: VoiceFileService = Depends(get_voice_service),
    current_user: User = Depends(get_current_user)
):
    """
    Create caster with voice file upload

    Form fields:
    - caster_name: Name of the caster
    - caster_bio: Biography
    - role: 'host' or 'guest'
    - voice_file: WAV voice file (max 10MB)
    - language_code: ISO 639-1 code (default: 'en')
    """
    service = CasterService(session, voice_service)

    try:
        caster = await service.create_caster(
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_file,
            language_code=language_code
        )
        return caster
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

@router.get("/{caster_id}", response_model=CasterResponse)
async def get_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Get caster by ID"""
    voice_service = get_voice_service()
    service = CasterService(session, voice_service)
    caster = await service.get_caster(caster_id)

    if not caster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Caster {caster_id} not found"
        )

    return caster

@router.put(
    "/{caster_id}",
    response_model=CasterResponse,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def update_caster(
    caster_id: int,
    caster_name: Optional[str] = Form(None),
    caster_bio: Optional[str] = Form(None),
    role: Optional[str] = Form(None),
    voice_file: Optional[UploadFile] = File(None),
    language_code: Optional[str] = Form(None),
    session: AsyncSession = Depends(get_async_session),
    voice_service: VoiceFileService = Depends(get_voice_service),
    current_user: User = Depends(get_current_user)
):
    """Update caster (optional voice file replacement)"""
    service = CasterService(session, voice_service)

    try:
        caster = await service.update_caster(
            caster_id=caster_id,
            caster_name=caster_name,
            caster_bio=caster_bio,
            role=role,
            voice_file=voice_file,
            language_code=language_code
        )
        return caster
    except ValueError as e:
        if "not found" in str(e):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

@router.delete(
    "/{caster_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role(["system_admin", "podcast_owner"]))]
)
async def delete_caster(
    caster_id: int,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """Delete caster (soft delete)"""
    voice_service = get_voice_service()
    service = CasterService(session, voice_service)

    try:
        await service.delete_caster(caster_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

@router.get("", response_model=CasterList)
async def list_casters(
    page: int = 1,
    page_size: int = 20,
    is_active: Optional[bool] = None,
    role: Optional[str] = None,
    language_code: Optional[str] = None,
    session: AsyncSession = Depends(get_async_session),
    current_user: User = Depends(get_current_user)
):
    """List casters with pagination and filtering"""
    voice_service = get_voice_service()
    service = CasterService(session, voice_service)

    try:
        result = await service.list_casters(
            page=page,
            page_size=page_size,
            is_active=is_active,
            role=role,
            language_code=language_code
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
```

**Validation**: API tests should pass

### Phase 7: Testing (3 hours)

Run comprehensive test suite:
- RSS source tests (12 tests)
- Caster tests (14 tests)
- Integration tests (API + services)
- Security tests (SSRF, file upload)

Verify 80%+ coverage

### Phase 8: Observability (1 hour)

Add Prometheus metrics:
- RSS source operation counts (create, update, delete, list, fetch)
- Caster operation counts (create, update, delete, list)
- Voice file upload counts, sizes, failures
- Manual fetch trigger counts

## Success Criteria

- [ ] Voice file service with WAV validation working
- [ ] S3 upload/delete operational
- [ ] RSS source CRUD with URL validation
- [ ] SSRF prevention validated
- [ ] Caster CRUD with voice upload
- [ ] Pagination and filtering working
- [ ] RBAC enforced (403 for viewers)
- [ ] All tests passing (26 tests, 80%+ coverage)
- [ ] No TODO comments, complete implementations

## Time Estimates

**Total**: 16 hours

```bash
# Implementation workflow
cat docs/design/DD-09-RSS-Caster-Management-APIs.md
poetry add validators boto3 python-multipart
# Configure .env with S3 credentials
# Write tests FIRST (Phase 2)
# Implement services (Phases 3-5)
# Create API endpoints (Phase 6)
# Run tests and verify coverage (Phase 7)
```

Remember: **Security is critical** - validate URLs (SSRF), files (format/size), and enforce RBAC!
