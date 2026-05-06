"""
TTS Job Management API Endpoints (DD-16)

Async job pattern for TTS audio generation:
1. POST /jobs - Submit job, return job_id immediately (202 Accepted)
2. GET /jobs/{job_id} - Poll job status
3. POST /jobs/{job_id}/retry - Retry failed job
"""

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from typing import List
import structlog
import json

from tts_service.db.database import Database
from tts_service.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()
router = APIRouter(prefix="/jobs", tags=["TTS Jobs"])

# Global database instance (initialized on startup)
db: Database | None = None


# ============================================================================
# Request/Response Schemas
# ============================================================================


class CreateTTSJobRequest(BaseModel):
    """Request to create a TTS job"""

    segment_id: int = Field(..., description="Episode segment ID", example=123)
    script_text: str = Field(..., description="Script text to synthesize", min_length=1)
    voice_files: List[str] = Field(
        ...,
        description="List of voice file names for multi-speaker generation",
        min_length=1,
        max_length=4,
        example=["voice_alex.wav", "voice_sam.wav"],
    )
    num_speakers: int = Field(
        ..., description="Number of speakers (1-4)", ge=1, le=4, example=2
    )
    language_code: str = Field(
        default="en", description="Language code (ISO 639-1)", example="en"
    )
    tts_provider: str | None = Field(
        default=None,
        description="TTS provider to use (auto-detected from podcast if not specified)",
        example="vibevoice"
    )


class TTSJobResponse(BaseModel):
    """Response containing TTS job status"""

    job_id: int = Field(..., description="Unique job ID", example=456)
    segment_id: int = Field(..., description="Episode segment ID", example=123)
    status: str = Field(
        ...,
        description="Job status (pending, processing, completed, failed)",
        example="processing",
    )
    audio_file_path: str | None = Field(
        None,
        description="Path to generated audio file (only when completed)",
        example="/output/episodes/123/segment_456.wav",
    )
    audio_duration_seconds: float | None = Field(
        None, description="Audio duration in seconds", example=45.3
    )
    audio_file_size_bytes: int | None = Field(
        None, description="Audio file size in bytes", example=2500000
    )
    error_message: str | None = Field(
        None, description="Error message if failed", example="GPU out of memory"
    )
    retry_count: int = Field(
        ..., description="Number of retry attempts", example=0
    )
    max_retries: int = Field(
        ..., description="Maximum retry attempts allowed", example=3
    )
    submitted_at: str = Field(
        ..., description="Job submission timestamp (ISO 8601)", example="2025-10-30T14:30:00Z"
    )
    started_at: str | None = Field(
        None, description="Processing start timestamp", example="2025-10-30T14:30:05Z"
    )
    completed_at: str | None = Field(
        None, description="Completion timestamp", example="2025-10-30T14:31:20Z"
    )
    processing_time_seconds: float | None = Field(
        None, description="Total processing time", example=75.5
    )


class CreateTTSJobResponse(BaseModel):
    """Response after creating a TTS job"""

    job_id: int = Field(..., description="Unique job ID", example=456)
    status: str = Field(
        default="pending", description="Initial job status", example="pending"
    )
    message: str = Field(
        default="Job created successfully",
        description="Status message",
        example="Job created successfully",
    )


class RetryJobResponse(BaseModel):
    """Response after retrying a failed job"""

    job_id: int = Field(..., description="Job ID", example=456)
    status: str = Field(
        ..., description="New job status after retry", example="pending"
    )
    message: str = Field(
        ..., description="Status message", example="Job reset for retry"
    )


class ListTTSJobsResponse(BaseModel):
    """Response containing list of TTS jobs with pagination"""

    jobs: List[TTSJobResponse] = Field(
        ..., description="List of TTS jobs matching filters"
    )
    total: int = Field(..., description="Total number of jobs matching filters", example=42)
    page: int = Field(..., description="Current page number (1-indexed)", example=1)
    page_size: int = Field(..., description="Number of jobs per page", example=20)
    total_pages: int = Field(..., description="Total number of pages", example=3)


# ============================================================================
# Dependency Injection
# ============================================================================


async def get_database() -> Database:
    """Get database instance as dependency"""
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not initialized",
        )
    return db


# ============================================================================
# API Endpoints
# ============================================================================


@router.post(
    "",
    response_model=CreateTTSJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit TTS job",
    description="""
    Submit a TTS audio generation job (async, non-blocking).

    The job is created with status='pending' and returns immediately with job_id.
    Use GET /jobs/{job_id} to poll for completion status.

    **Job Lifecycle**:
    1. Worker submits job → receives job_id (202 Accepted)
    2. TTS worker picks up pending job → status='processing'
    3. Audio generation completes → status='completed', audio_file_path available
    4. Or generation fails → status='failed', error_message available

    **Estimated Processing Time**: 30-90 seconds per segment
    """,
)
async def create_tts_job(
    request: CreateTTSJobRequest,
    database: Database = Depends(get_database),
) -> CreateTTSJobResponse:
    """Create TTS job and return job_id immediately"""

    logger.info(
        "api_create_tts_job",
        segment_id=request.segment_id,
        num_speakers=request.num_speakers,
        script_length=len(request.script_text),
        voice_files=request.voice_files,
        tts_provider=request.tts_provider,
    )

    try:
        # Determine tts_provider: use request value, or look up from podcast
        tts_provider = request.tts_provider
        if not tts_provider:
            # Look up from segment → episode → podcast
            provider_query = """
                SELECT p.tts_provider
                FROM episode_segments es
                JOIN episodes e ON es.episode_id = e.episode_id
                JOIN podcasts p ON e.podcast_id = p.podcast_id
                WHERE es.segment_id = $1
            """
            provider_result = await database.fetch_one(provider_query, request.segment_id)
            if provider_result:
                tts_provider = provider_result["tts_provider"] or "vibevoice"
            else:
                tts_provider = "vibevoice"  # Default fallback

        logger.info(
            "tts_provider_resolved",
            segment_id=request.segment_id,
            tts_provider=tts_provider,
            from_request=request.tts_provider is not None,
        )

        # Insert TTS job record with tts_provider
        query = """
            INSERT INTO tts_jobs (
                segment_id,
                status,
                script_text,
                voice_files,
                num_speakers,
                language_code,
                tts_provider,
                max_retries,
                submitted_at
            ) VALUES (
                $1, 'pending', $2, $3, $4, $5, $6, $7, NOW()
            )
            RETURNING job_id
        """

        result = await database.fetch_one(
            query,
            request.segment_id,
            request.script_text,
            json.dumps(request.voice_files),  # Convert list to JSON string for JSONB
            request.num_speakers,
            request.language_code,
            tts_provider,
            settings.MAX_RETRIES,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create TTS job",
            )

        job_id = result["job_id"]

        logger.info(
            "tts_job_created",
            job_id=job_id,
            segment_id=request.segment_id,
            status="pending",
        )

        return CreateTTSJobResponse(
            job_id=job_id,
            status="pending",
            message="Job created successfully",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "create_tts_job_failed",
            segment_id=request.segment_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create TTS job: {str(e)}",
        )


@router.get(
    "/{job_id}",
    response_model=TTSJobResponse,
    summary="Get TTS job status",
    description="""
    Poll TTS job status and retrieve audio file path when completed.

    **Status Values**:
    - `pending`: Job queued, not yet processed
    - `processing`: TTS service generating audio
    - `completed`: Audio generation successful, audio_file_path available
    - `failed`: Generation failed, error_message available

    **Polling Recommendations**:
    - Poll every 5 seconds while status is 'pending' or 'processing'
    - Stop polling when status is 'completed' or 'failed'
    - Implement exponential backoff if desired

    **Audio Retrieval**:
    When status='completed', audio_file_path contains the path to the generated audio file.
    Path format depends on storage backend:
    - Filesystem: `/output/episodes/{episode_id}/segment_{segment_id}.wav`
    - S3: `s3://bucket/episodes/{episode_id}/segment_{segment_id}.wav`
    """,
)
async def get_tts_job_status(
    job_id: int,
    database: Database = Depends(get_database),
) -> TTSJobResponse:
    """Get TTS job status and results"""

    logger.debug("api_get_tts_job_status", job_id=job_id)

    try:
        # Fetch job details
        query = """
            SELECT
                job_id,
                segment_id,
                status,
                audio_file_path,
                audio_duration_seconds,
                audio_file_size_bytes,
                error_message,
                retry_count,
                max_retries,
                submitted_at,
                started_at,
                completed_at,
                processing_time_seconds
            FROM tts_jobs
            WHERE job_id = $1
        """

        result = await database.fetch_one(query, job_id)

        if result is None:
            logger.warning("tts_job_not_found", job_id=job_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"TTS job {job_id} not found",
            )

        # Convert timestamps to ISO 8601 strings
        response = TTSJobResponse(
            job_id=result["job_id"],
            segment_id=result["segment_id"],
            status=result["status"],
            audio_file_path=result["audio_file_path"],
            audio_duration_seconds=result["audio_duration_seconds"],
            audio_file_size_bytes=result["audio_file_size_bytes"],
            error_message=result["error_message"],
            retry_count=result["retry_count"],
            max_retries=result["max_retries"],
            submitted_at=result["submitted_at"].isoformat(),
            started_at=result["started_at"].isoformat() if result["started_at"] else None,
            completed_at=result["completed_at"].isoformat() if result["completed_at"] else None,
            processing_time_seconds=result["processing_time_seconds"],
        )

        logger.debug(
            "tts_job_status_retrieved",
            job_id=job_id,
            status=result["status"],
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_tts_job_status_failed", job_id=job_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve job status: {str(e)}",
        )


@router.get(
    "",
    response_model=ListTTSJobsResponse,
    summary="List TTS jobs with filtering",
    description="""
    List TTS jobs with optional filtering and pagination.

    **Filtering**:
    - `status`: Filter by job status (pending, processing, completed, failed)
    - `segment_id`: Filter by episode segment ID

    **Pagination**:
    - `page`: Page number (1-indexed, default: 1)
    - `page_size`: Number of jobs per page (default: 20, max: 100)

    **Sorting**:
    - Jobs are ordered by `submitted_at` DESC (newest first)

    **Example Use Cases**:
    - Get all pending jobs: `GET /jobs?status=pending`
    - Get jobs for a segment: `GET /jobs?segment_id=123`
    - Get failed jobs: `GET /jobs?status=failed&page=1&page_size=50`
    """,
)
async def list_tts_jobs(
    status_filter: str | None = None,
    segment_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
    database: Database = Depends(get_database),
) -> ListTTSJobsResponse:
    """List TTS jobs with optional filtering and pagination"""

    logger.debug(
        "api_list_tts_jobs",
        status_filter=status_filter,
        segment_id=segment_id,
        page=page,
        page_size=page_size,
    )

    # Validation
    if page < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page number must be >= 1",
        )

    if page_size < 1 or page_size > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Page size must be between 1 and 100",
        )

    if status_filter and status_filter not in ["pending", "processing", "completed", "failed"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status filter. Must be: pending, processing, completed, or failed",
        )

    try:
        # Build WHERE clause
        where_clauses = []
        params = []
        param_count = 1

        if status_filter:
            where_clauses.append(f"status = ${param_count}")
            params.append(status_filter)
            param_count += 1

        if segment_id is not None:
            where_clauses.append(f"segment_id = ${param_count}")
            params.append(segment_id)
            param_count += 1

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # Count total matching jobs
        count_query = f"SELECT COUNT(*) as total FROM tts_jobs {where_sql}"
        count_result = await database.fetch_one(count_query, *params)
        total = count_result["total"] if count_result else 0

        # Calculate pagination
        offset = (page - 1) * page_size
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        # Fetch jobs with pagination
        jobs_query = f"""
            SELECT
                job_id,
                segment_id,
                status,
                audio_file_path,
                audio_duration_seconds,
                audio_file_size_bytes,
                error_message,
                retry_count,
                max_retries,
                submitted_at,
                started_at,
                completed_at,
                processing_time_seconds
            FROM tts_jobs
            {where_sql}
            ORDER BY submitted_at DESC
            LIMIT ${param_count} OFFSET ${param_count + 1}
        """
        params.extend([page_size, offset])

        rows = await database.fetch_all(jobs_query, *params)

        # Convert to response objects
        jobs = [
            TTSJobResponse(
                job_id=row["job_id"],
                segment_id=row["segment_id"],
                status=row["status"],
                audio_file_path=row["audio_file_path"],
                audio_duration_seconds=row["audio_duration_seconds"],
                audio_file_size_bytes=row["audio_file_size_bytes"],
                error_message=row["error_message"],
                retry_count=row["retry_count"],
                max_retries=row["max_retries"],
                submitted_at=row["submitted_at"].isoformat(),
                started_at=row["started_at"].isoformat() if row["started_at"] else None,
                completed_at=row["completed_at"].isoformat() if row["completed_at"] else None,
                processing_time_seconds=row["processing_time_seconds"],
            )
            for row in rows
        ]

        logger.info(
            "api_list_tts_jobs_success",
            total=total,
            page=page,
            page_size=page_size,
            returned_count=len(jobs),
        )

        return ListTTSJobsResponse(
            jobs=jobs,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("list_tts_jobs_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list TTS jobs: {str(e)}",
        )


@router.post(
    "/{job_id}/retry",
    response_model=RetryJobResponse,
    summary="Retry failed TTS job",
    description="""
    Retry a failed TTS job by resetting its status to 'pending'.

    **Requirements**:
    - Job must exist
    - Job status must be 'failed'
    - Job retry_count must be < max_retries

    **Behavior**:
    - Resets status to 'pending'
    - Clears error_message and error_details
    - Preserves retry_count (for monitoring)
    - Job will be picked up by TTS worker again

    **Use Cases**:
    - Transient errors (GPU OOM, network issues)
    - Manual intervention after fixing underlying issues
    - Automatic retry by worker when retry_count < max_retries
    """,
)
async def retry_tts_job(
    job_id: int,
    database: Database = Depends(get_database),
) -> RetryJobResponse:
    """Retry a failed TTS job"""

    logger.info("api_retry_tts_job", job_id=job_id)

    try:
        # Check current job status
        check_query = """
            SELECT status, retry_count, max_retries
            FROM tts_jobs
            WHERE job_id = $1
        """

        job = await database.fetch_one(check_query, job_id)

        if job is None:
            logger.warning("retry_tts_job_not_found", job_id=job_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"TTS job {job_id} not found",
            )

        # Validate job can be retried
        if job["status"] != "failed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot retry job with status '{job['status']}'. Only 'failed' jobs can be retried.",
            )

        if job["retry_count"] >= job["max_retries"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Job has exceeded max retries ({job['max_retries']})",
            )

        # Reset job for retry
        reset_query = """
            UPDATE tts_jobs
            SET
                status = 'pending',
                started_at = NULL,
                completed_at = NULL,
                processing_time_seconds = NULL,
                audio_file_path = NULL,
                audio_duration_seconds = NULL,
                audio_file_size_bytes = NULL
            WHERE job_id = $1
            RETURNING status
        """

        result = await database.fetch_one(reset_query, job_id)

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to reset job for retry",
            )

        logger.info(
            "tts_job_reset_for_retry",
            job_id=job_id,
            retry_count=job["retry_count"],
            max_retries=job["max_retries"],
        )

        return RetryJobResponse(
            job_id=job_id,
            status="pending",
            message="Job reset for retry",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("retry_tts_job_failed", job_id=job_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry job: {str(e)}",
        )


# ============================================================================
# Startup/Shutdown
# ============================================================================


async def initialize_tts_jobs_api():
    """Initialize database connection for TTS jobs API"""
    global db

    logger.info("initializing_tts_jobs_api", database_url=settings.DATABASE_URL[:30] + "...")

    db = Database(settings.DATABASE_URL)
    await db.connect()

    # Verify tts_jobs table exists
    connection_ok = await db.check_connection()
    if not connection_ok:
        raise RuntimeError("Database connection check failed")

    logger.info("tts_jobs_api_ready")


async def shutdown_tts_jobs_api():
    """Shutdown database connection"""
    global db

    if db:
        await db.disconnect()
        logger.info("tts_jobs_api_shutdown")
