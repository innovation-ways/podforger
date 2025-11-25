"""
Audio Generation API Endpoints

FastAPI routes for audio generation, processing, and concatenation operations.
"""

import time
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field
import structlog

from app.core.config import settings
from app.core.database import get_session
from app.models.episode import Episode, EpisodeSegment
from app.services.audio_streaming_service import AudioStreamingService
from app.services.audio_generation_service import AudioGenerationService
from app.services.audio_processing_service import AudioProcessingService
from app.services.audio_concatenation_service import AudioConcatenationService
from app.tasks.audio_tasks import (
    execute_segment_audio_generation,
    execute_episode_audio_generation,
    execute_episode_concatenation,
)

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/audio", tags=["audio"])


# Request/Response Schemas

class GenerateSegmentAudioRequest(BaseModel):
    """Request schema for segment audio generation"""
    pass  # No additional parameters needed, segment_id is in path


class GenerateSegmentAudioResponse(BaseModel):
    """Response schema for segment audio generation"""
    segment_id: int
    status: str
    job_id: str
    message: str = "Audio generation queued"


class GenerateEpisodeAudioRequest(BaseModel):
    """Request schema for episode audio generation"""
    pass  # No additional parameters needed


class GenerateEpisodeAudioResponse(BaseModel):
    """Response schema for episode audio generation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode audio generation queued"


class ConcatenateEpisodeRequest(BaseModel):
    """Request schema for episode concatenation"""
    crossfade_ms: int = Field(default=500, ge=0, le=2000, description="Crossfade duration in milliseconds")


class ConcatenateEpisodeResponse(BaseModel):
    """Response schema for episode concatenation"""
    episode_id: int
    status: str
    job_id: str
    message: str = "Episode concatenation queued"


class SegmentAudioStatus(BaseModel):
    """Segment audio status"""
    segment_id: int
    segment_type: str
    segment_order: int
    status: str
    audio_file_path: Optional[str]
    duration_seconds: Optional[int]
    error_message: Optional[str]


class EpisodeAudioStatusResponse(BaseModel):
    """Response schema for episode audio status"""
    episode_id: int
    status: str
    audio_file_path: Optional[str]
    total_duration_seconds: Optional[int]
    final_audio_url: Optional[str]
    segments: list[SegmentAudioStatus]


# API Endpoints

@router.post(
    "/segments/{segment_id}/generate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=GenerateSegmentAudioResponse,
    summary="Generate audio for single segment",
    description="""
    Generate TTS audio for a single episode segment.

    This endpoint queues a background task for audio generation.
    Use GET /segments/{segment_id}/status to check progress.

    **Process**:
    1. Validates segment exists and has script
    2. Queues TTS generation task
    3. Returns job ID for tracking

    **Expected Time**: 30 seconds to 5 minutes depending on script length
    """,
)
async def generate_segment_audio(
    segment_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Generate TTS audio for a single segment (async)"""
    # Validate segment exists
    segment = await session.get(EpisodeSegment, segment_id)
    if not segment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Segment {segment_id} not found",
        )

    if not segment.script_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Segment {segment_id} has no script text",
        )

    # Queue background task
    job_id = f"gen_seg_{segment_id}_{int(time.time())}"

    background_tasks.add_task(
        execute_segment_audio_generation,
        segment_id=segment_id,
        job_id=job_id,
    )

    logger.info(
        "segment_audio_generation_queued",
        segment_id=segment_id,
        job_id=job_id,
    )

    return GenerateSegmentAudioResponse(
        segment_id=segment_id,
        status="queued",
        job_id=job_id,
    )


@router.post(
    "/episodes/{episode_id}/generate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=GenerateEpisodeAudioResponse,
    summary="Generate audio for all episode segments",
    description="""
    Generate audio for all episode segments in parallel.

    This endpoint queues a background task that generates audio for all
    segments concurrently (max 3 at a time due to GPU constraints).

    **Process**:
    1. Validates episode exists
    2. Fetches all segments with status 'pending' or 'failed'
    3. Queues parallel generation tasks
    4. Returns job ID for tracking

    **Expected Time**: 5-15 minutes for 30-minute episode
    """,
)
async def generate_episode_audio(
    episode_id: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Generate audio for all episode segments (async, parallel)"""
    # Validate episode exists
    episode = await session.get(Episode, episode_id)
    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found",
        )

    # Check if episode has segments
    result = await session.execute(
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
    )
    segments = list(result.scalars().all())

    if not segments:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Episode {episode_id} has no segments",
        )

    # Queue background task
    job_id = f"gen_ep_{episode_id}_{int(time.time())}"

    background_tasks.add_task(
        execute_episode_audio_generation,
        episode_id=episode_id,
        job_id=job_id,
    )

    logger.info(
        "episode_audio_generation_queued",
        episode_id=episode_id,
        job_id=job_id,
        segment_count=len(segments),
    )

    return GenerateEpisodeAudioResponse(
        episode_id=episode_id,
        status="queued",
        job_id=job_id,
    )


@router.post(
    "/episodes/{episode_id}/concatenate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=ConcatenateEpisodeResponse,
    summary="Concatenate episode segments into final audio",
    description="""
    Concatenate all processed segment audio files into final episode audio.

    Applies crossfade transitions between segments for smooth playback.

    **Prerequisites**:
    - All segments must have status 'completed'
    - All segments must have audio files generated

    **Process**:
    1. Validates all segments completed
    2. Downloads all segment audio
    3. Applies crossfade transitions via FFmpeg
    4. Uploads final episode audio to S3
    5. Updates episode metadata

    **Expected Time**: 1-3 minutes
    """,
)
async def concatenate_episode(
    episode_id: int,
    request: ConcatenateEpisodeRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Concatenate all segments into final episode audio (async)"""
    # Validate episode exists
    episode = await session.get(Episode, episode_id)
    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found",
        )

    # Validate all segments are completed
    result = await session.execute(
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
    )
    segments = list(result.scalars().all())

    if not segments:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Episode {episode_id} has no segments",
        )

    completed_segments = [s for s in segments if s.status == "completed"]
    if len(completed_segments) != len(segments):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Not all segments completed ({len(completed_segments)}/{len(segments)})",
        )

    # Queue background task
    job_id = f"concat_{episode_id}_{int(time.time())}"

    background_tasks.add_task(
        execute_episode_concatenation,
        episode_id=episode_id,
        crossfade_ms=request.crossfade_ms,
        job_id=job_id,
    )

    logger.info(
        "episode_concatenation_queued",
        episode_id=episode_id,
        job_id=job_id,
        crossfade_ms=request.crossfade_ms,
    )

    return ConcatenateEpisodeResponse(
        episode_id=episode_id,
        status="queued",
        job_id=job_id,
    )


@router.get(
    "/episodes/{episode_id}/status",
    response_model=EpisodeAudioStatusResponse,
    summary="Get episode audio generation status",
    description="""
    Get current status of episode audio generation.

    Returns episode-level status plus detailed segment-level status.

    **Status Values**:
    - Episode: pending, generating_audio, processing_audio, concatenating_audio, completed, failed
    - Segment: pending, generating_audio, processing_audio, completed, failed
    """,
)
async def get_episode_audio_status(
    episode_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get audio generation status for episode"""
    # Fetch episode
    episode = await session.get(Episode, episode_id)
    if not episode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Episode {episode_id} not found",
        )

    # Fetch all segments
    result = await session.execute(
        select(EpisodeSegment)
        .where(EpisodeSegment.episode_id == episode_id)
        .order_by(EpisodeSegment.segment_order)
    )
    segments = list(result.scalars().all())

    # Build response
    segment_statuses = [
        SegmentAudioStatus(
            segment_id=seg.segment_id,
            segment_type=seg.segment_type,
            segment_order=seg.segment_order,
            status=seg.status,
            audio_file_path=seg.audio_file_path,
            duration_seconds=seg.audio_duration_seconds,
            error_message=seg.error_message,
        )
        for seg in segments
    ]

    return EpisodeAudioStatusResponse(
        episode_id=episode_id,
        status=episode.status,
        audio_file_path=episode.audio_file_path,
        total_duration_seconds=episode.total_duration_seconds,
        final_audio_url=episode.final_audio_url,
        segments=segment_statuses,
    )


@router.get(
    "/stream/{file_path:path}",
    summary="Stream audio file with range request support",
    description="""
    Stream audio file from the output directory with HTTP range request support.

    This endpoint supports seeking in audio players by handling HTTP Range headers
    and returning HTTP 206 Partial Content responses.

    **Features**:
    - Supports range requests for seeking (HTTP 206 Partial Content)
    - Returns full file if no Range header (HTTP 200)
    - Prevents path traversal attacks
    - Supports MP3, WAV, OGG, M4A, AAC, FLAC formats

    **Usage**:
    - Full URL: /api/v1/audio/stream/podcast_5/episode_9/Episode_9.mp3
    - With Range header: Range: bytes=0-1000
    """,
    responses={
        200: {"description": "Full audio file"},
        206: {"description": "Partial audio content (range request)"},
        400: {"description": "Invalid file path"},
        404: {"description": "Audio file not found"},
        416: {"description": "Range not satisfiable"},
    },
)
async def stream_audio_file(
    file_path: str,
    request: Request,
):
    """Stream audio file with range request support for seeking."""
    # Security: Build file URI and use AudioStreamingService for validation
    base_path = getattr(settings, 'LOCAL_STORAGE_PATH', '/output')
    file_uri = f"file://{base_path}/{file_path}"

    logger.info(
        "audio_stream_request",
        file_path=file_path,
        range_header=request.headers.get("range"),
    )

    audio_service = AudioStreamingService(base_path=base_path)
    return await audio_service.stream_audio_file(file_uri, request=request)
