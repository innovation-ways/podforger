#!/usr/bin/env python3
"""
Mock TTS Server for Development/Testing

This is a simple HTTP server that mimics the VibeVoice TTS API
for local development when the actual TTS service is not available.

It generates silent WAV audio files instead of actual speech.

Usage:
    python mock_tts_server.py

The server will start on http://localhost:5055
"""

import io
import wave
import struct
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Mock TTS Server")


class TTSRequest(BaseModel):
    """TTS generation request"""
    text: str
    voice_file: str
    language: str = "en"


def generate_silent_wav(duration_seconds: float = 1.0) -> bytes:
    """
    Generate a silent WAV file

    Args:
        duration_seconds: Length of audio in seconds

    Returns:
        WAV file as bytes
    """
    sample_rate = 44100
    num_channels = 1
    sample_width = 2  # 16-bit
    num_frames = int(sample_rate * duration_seconds)

    # Create WAV in memory
    wav_buffer = io.BytesIO()

    with wave.open(wav_buffer, 'wb') as wav_file:
        wav_file.setnchannels(num_channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)

        # Write silent audio (all zeros)
        silent_data = struct.pack(f'<{num_frames}h', *[0] * num_frames)
        wav_file.writeframes(silent_data)

    wav_buffer.seek(0)
    return wav_buffer.read()


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "mock-tts"}


@app.post("/generate")
async def generate_tts(request: TTSRequest):
    """
    Mock TTS generation endpoint

    Generates silent audio proportional to text length.
    Approximation: ~150 words per minute = ~2.5 words per second
    """
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    # Calculate approximate duration based on word count
    word_count = len(request.text.split())
    words_per_second = 2.5  # Approximate speaking rate
    duration_seconds = max(1.0, word_count / words_per_second)

    # Generate silent WAV
    wav_data = generate_silent_wav(duration_seconds)

    print(f"Generated mock TTS: {word_count} words, {duration_seconds:.1f}s")
    print(f"  Text preview: {request.text[:80]}...")
    print(f"  Voice file: {request.voice_file}")

    return {
        "audio": wav_data.hex(),  # Return as hex string for JSON
        "duration_seconds": duration_seconds,
        "word_count": word_count
    }


if __name__ == "__main__":
    print("=" * 60)
    print("🎤 Mock TTS Server Starting")
    print("=" * 60)
    print("This is a development server that generates silent audio")
    print("for testing the podcast generation pipeline without a real")
    print("TTS engine.")
    print()
    print("Server: http://localhost:5055")
    print("Health: http://localhost:5055/health")
    print("=" * 60)
    print()

    uvicorn.run(app, host="0.0.0.0", port=5055, log_level="info")
