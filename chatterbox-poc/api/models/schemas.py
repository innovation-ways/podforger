from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from enum import Enum


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerationParameters(BaseModel):
    """TTS generation parameters with defaults matching the Gradio POC."""
    exaggeration: float = Field(default=0.5, ge=0.25, le=2.0, description="Voice expressiveness (0.5 = neutral)")
    cfg_weight: float = Field(default=0.3, ge=0.0, le=1.0, description="CFG/Pace control")
    temperature: float = Field(default=0.8, ge=0.05, le=5.0, description="Sampling temperature")
    seed: int = Field(default=0, ge=0, description="Random seed (0 = random)")
    min_p: float = Field(default=0.05, ge=0.0, le=1.0, description="Min-p sampling threshold")
    top_p: float = Field(default=1.0, ge=0.0, le=1.0, description="Top-p (nucleus) sampling")
    repetition_penalty: float = Field(default=1.2, ge=1.0, le=2.0, description="Repetition penalty")


class GenerateRequest(BaseModel):
    """Request body for audio generation."""
    script: str = Field(..., min_length=1, description="Multi-speaker script text")
    voice_mapping: Dict[str, str] = Field(
        ...,
        description="Mapping of speaker ID to voice filename, e.g., {'0': 'speaker_0.wav'}"
    )
    parameters: Optional[GenerationParameters] = Field(
        default_factory=GenerationParameters,
        description="Generation parameters (optional, uses defaults if not provided)"
    )


class ScriptSegment(BaseModel):
    """A single segment from a parsed script."""
    speaker_id: int = Field(..., description="Speaker number (0-3)")
    voice_file: str = Field(..., description="Voice reference filename")
    text: str = Field(..., description="Segment text content")
    order: int = Field(..., description="Sequence position in script")


class SegmentResult(BaseModel):
    """Result for a single generated segment."""
    segment_index: int
    speaker_id: int
    text: str
    duration_seconds: float
    generation_time_seconds: float
    rtf: float  # Real-time factor


class GenerateResponse(BaseModel):
    """Response for generation request."""
    job_id: str
    status: JobStatus
    segments_total: int
    message: str = ""


class JobStatusResponse(BaseModel):
    """Full job status with progress and results."""
    job_id: str
    status: JobStatus
    segments_total: int
    segments_completed: int
    current_segment: Optional[int] = None
    segment_results: List[SegmentResult] = []
    total_generation_time_seconds: Optional[float] = None
    total_audio_duration_seconds: Optional[float] = None
    overall_rtf: Optional[float] = None
    output_file: Optional[str] = None
    error: Optional[str] = None


class VoiceInfo(BaseModel):
    """Information about a cached voice."""
    filename: str
    display_name: str
    cached: bool = True


class VoicesResponse(BaseModel):
    """List of available voices."""
    voices: List[VoiceInfo]
    total: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    model_loaded: bool
    voices_cached: int
    device: str
