"""
TTS API Routes

Endpoints for text-to-speech generation with multi-speaker support.
"""
import uuid
import time
import logging
import subprocess
from pathlib import Path
from typing import Dict

import numpy as np
import soundfile as sf
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

from ..models.schemas import (
    GenerateRequest,
    GenerateResponse,
    JobStatus,
    JobStatusResponse,
    SegmentResult,
    VoicesResponse,
    VoiceInfo,
    HealthResponse,
)
from ..services.chatterbox_service import get_service
from ..services.script_parser import parse_script, ScriptParserError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["TTS"])

# In-memory job storage (for POC - use Redis/DB in production)
jobs: Dict[str, JobStatusResponse] = {}

# Output directory
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with model status."""
    try:
        service = get_service()
        return HealthResponse(
            status="healthy",
            model_loaded=service.is_loaded,
            voices_cached=len(service.cached_voices),
            device=service.device
        )
    except RuntimeError:
        return HealthResponse(
            status="unhealthy",
            model_loaded=False,
            voices_cached=0,
            device="unknown"
        )


@router.get("/voices", response_model=VoicesResponse)
async def list_voices():
    """List all available cached voices."""
    service = get_service()
    voices = [
        VoiceInfo(
            filename=name,
            display_name=name.replace(".wav", "").replace("_", " ").title(),
            cached=True
        )
        for name in service.cached_voices
    ]
    return VoicesResponse(voices=voices, total=len(voices))


@router.post("/generate", response_model=GenerateResponse)
async def generate_audio(request: GenerateRequest, background_tasks: BackgroundTasks):
    """
    Generate audio from a multi-speaker script.

    The generation runs in the background. Use /jobs/{job_id} to check status.
    """
    # Validate script
    try:
        segments = parse_script(request.script, request.voice_mapping)
    except ScriptParserError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Validate voices exist in cache
    service = get_service()
    for voice_file in request.voice_mapping.values():
        if voice_file not in service.cached_voices:
            raise HTTPException(
                status_code=400,
                detail=f"Voice '{voice_file}' not found. Available: {service.cached_voices}"
            )

    # Create job
    job_id = str(uuid.uuid4())
    job = JobStatusResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        segments_total=len(segments),
        segments_completed=0,
    )
    jobs[job_id] = job

    # Start background generation
    background_tasks.add_task(
        process_generation,
        job_id,
        segments,
        request.parameters.model_dump() if request.parameters else {}
    )

    return GenerateResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        segments_total=len(segments),
        message=f"Generation started for {len(segments)} segments"
    )


async def process_generation(job_id: str, segments: list, parameters: dict):
    """Background task to process audio generation."""
    job = jobs[job_id]
    job.status = JobStatus.PROCESSING

    service = get_service()
    segment_audios = []
    total_start = time.perf_counter()

    try:
        for i, segment in enumerate(segments):
            job.current_segment = i
            logger.info(f"[Job {job_id}] Processing segment {i + 1}/{len(segments)}: Speaker {segment.speaker_id}")

            # Generate audio
            result = service.generate(
                text=segment.text,
                voice_file=segment.voice_file,
                **parameters
            )

            # Store result
            segment_result = SegmentResult(
                segment_index=i,
                speaker_id=segment.speaker_id,
                text=segment.text,
                duration_seconds=result.duration_seconds,
                generation_time_seconds=result.generation_time_seconds,
                rtf=result.rtf
            )
            job.segment_results.append(segment_result)
            job.segments_completed = i + 1

            segment_audios.append(result.audio)

            logger.info(
                f"[Job {job_id}] Segment {i + 1} complete: "
                f"{result.duration_seconds:.2f}s audio in {result.generation_time_seconds:.2f}s "
                f"(RTF: {result.rtf:.2f}x)"
            )

        # Concatenate all segments
        final_audio = concatenate_audio(segment_audios)
        sample_rate = service.model.sr

        # Save output as WAV first
        wav_file = OUTPUT_DIR / f"{job_id}.wav"
        sf.write(str(wav_file), final_audio, sample_rate)

        # Convert to MP3
        mp3_file = OUTPUT_DIR / f"{job_id}.mp3"
        mp3_conversion_start = time.perf_counter()

        if convert_to_mp3(wav_file, mp3_file):
            mp3_conversion_time = time.perf_counter() - mp3_conversion_start
            logger.info(f"[Job {job_id}] MP3 conversion: {mp3_conversion_time:.2f}s")
            output_file = mp3_file
            # Remove WAV file to save space
            wav_file.unlink(missing_ok=True)
        else:
            logger.warning(f"[Job {job_id}] MP3 conversion failed, keeping WAV")
            output_file = wav_file

        # Update job status
        total_time = time.perf_counter() - total_start
        total_duration = len(final_audio) / sample_rate

        job.status = JobStatus.COMPLETED
        job.total_generation_time_seconds = total_time
        job.total_audio_duration_seconds = total_duration
        job.overall_rtf = total_time / total_duration if total_duration > 0 else 0
        job.output_file = str(output_file)

        logger.info(
            f"[Job {job_id}] Complete: {total_duration:.2f}s audio in {total_time:.2f}s "
            f"(RTF: {job.overall_rtf:.2f}x) - Output: {output_file.suffix}"
        )

    except Exception as e:
        logger.error(f"[Job {job_id}] Failed: {e}")
        job.status = JobStatus.FAILED
        job.error = str(e)


def concatenate_audio(segments: list, crossfade_ms: int = 50) -> np.ndarray:
    """
    Concatenate audio segments with optional crossfade.

    Args:
        segments: List of numpy arrays with audio data
        crossfade_ms: Crossfade duration in milliseconds (at 24kHz sample rate)

    Returns:
        Concatenated audio as numpy array
    """
    if not segments:
        return np.array([])

    if len(segments) == 1:
        return segments[0]

    # Simple concatenation for now
    # TODO: Add crossfade for smoother transitions
    return np.concatenate(segments)


def convert_to_mp3(wav_path: Path, mp3_path: Path, bitrate: str = "192k") -> bool:
    """
    Convert WAV file to MP3 using ffmpeg.

    Args:
        wav_path: Path to source WAV file
        mp3_path: Path to output MP3 file
        bitrate: MP3 bitrate (default 192k)

    Returns:
        True if conversion successful, False otherwise
    """
    try:
        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output
            "-i", str(wav_path),
            "-codec:a", "libmp3lame",
            "-b:a", bitrate,
            "-q:a", "2",  # High quality VBR
            str(mp3_path)
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0:
            logger.error(f"ffmpeg error: {result.stderr}")
            return False
        return True
    except subprocess.TimeoutExpired:
        logger.error("ffmpeg conversion timed out")
        return False
    except Exception as e:
        logger.error(f"MP3 conversion failed: {e}")
        return False


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get the status of a generation job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return jobs[job_id]


@router.get("/output/{job_id}")
async def download_output(job_id: str):
    """Download the generated audio file (MP3 or WAV)."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    job = jobs[job_id]
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not complete. Status: {job.status}"
        )

    if not job.output_file:
        raise HTTPException(status_code=404, detail="Output file not found")

    output_path = Path(job.output_file)
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found on disk")

    # Determine media type based on file extension
    if output_path.suffix == ".mp3":
        media_type = "audio/mpeg"
        filename = f"podcast_{job_id}.mp3"
    else:
        media_type = "audio/wav"
        filename = f"podcast_{job_id}.wav"

    return FileResponse(
        path=str(output_path),
        media_type=media_type,
        filename=filename
    )
