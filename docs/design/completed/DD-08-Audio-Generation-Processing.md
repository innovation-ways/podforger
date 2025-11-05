# Design Document: Audio Generation & Processing

**Document ID**: `DD-08-Audio-Generation-Processing`
**Task/Issue ID**: `1.7.1, 1.7.2, 1.7.3, 1.7.4`
**Author**: AI Agent
**Created**: 2025-10-25
**Last Updated**: 2025-10-25
**Status**: `DRAFT`

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 0.1 | 2025-10-25 | AI Agent | Initial stub created |
| 1.0 | 2025-10-25 | AI Agent | Complete design specification |

---

## Table of Contents

1. [Overview and Context](#1-overview-and-context)
2. [Goals and Success Criteria](#2-goals-and-success-criteria)
3. [Database Schema Validation](#3-database-schema-validation)
4. [Test-First Design (TDD)](#4-test-first-design-tdd)
5. [Detailed Implementation Design](#5-detailed-implementation-design)
6. [API Design](#6-api-design)
7. [Observability & Monitoring](#7-observability--monitoring)
8. [AI-First Development Practices](#8-ai-first-development-practices)
9. [Dependencies](#9-dependencies)
10. [Risks and Mitigation](#10-risks-and-mitigation)
11. [Testing Strategy](#11-testing-strategy)
12. [Migration and Rollout](#12-migration-and-rollout)
13. [Future Enhancements](#13-future-enhancements)
14. [Success Metrics](#14-success-metrics)
15. [Security Considerations](#15-security-considerations)
16. [Documentation](#16-documentation)

---

## 1. Overview and Context

### 1.1 Purpose

This design document specifies the **Audio Generation & Processing System** for PodForger, which transforms episode scripts into high-quality podcast audio using VibeVoice TTS running on a home server with RTX 5090 GPU.

### 1.2 Background

After DD-07 generates complete multi-speaker scripts for all episode segments (intro, news, topics, transitions, outro), DD-08 handles:

1. **TTS Audio Generation**: Convert scripts to speech using VibeVoice with caster-specific voices
2. **Audio Processing**: Normalize volume, reduce noise, apply compression
3. **Audio Concatenation**: Combine segments into final episode with smooth transitions
4. **Progress Tracking**: Monitor generation status, handle errors, track costs

### 1.3 Scope

**In Scope**:
- VibeVoice TTS API client for home server integration
- Segment-by-segment audio generation with caster voice cloning
- Audio normalization (volume leveling, noise reduction, compression)
- Audio concatenation with crossfades between segments
- Generation job tracking and error recovery
- Audio file storage with S3-compatible backend
- Duration and quality metrics tracking

**Out of Scope** (Future Enhancements):
- Advanced audio effects (reverb, equalization beyond basic normalization)
- Music background tracks and sound effects
- Multi-language audio generation
- Real-time audio generation streaming
- Voice emotion control beyond VibeVoice defaults

### 1.4 System Architecture Context

```
┌─────────────────────────────────────────────────────────┐
│                    DD-08: Audio Generation              │
│                                                          │
│  ┌────────────────┐      ┌─────────────────────┐       │
│  │ TTS API Client │─────▶│ VibeVoice Home      │       │
│  │                │      │ Server (RTX 5090)   │       │
│  └────────────────┘      └─────────────────────┘       │
│         │                                               │
│         ▼                                               │
│  ┌────────────────────────────────────────┐            │
│  │   Audio Generation Service             │            │
│  │  - Segment-by-segment generation       │            │
│  │  - Caster voice selection              │            │
│  │  - Progress tracking                   │            │
│  └────────────────────────────────────────┘            │
│         │                                               │
│         ▼                                               │
│  ┌────────────────────────────────────────┐            │
│  │   Audio Processing Service             │            │
│  │  - Volume normalization (loudnorm)     │            │
│  │  - Noise reduction                     │            │
│  │  - Dynamic range compression           │            │
│  └────────────────────────────────────────┘            │
│         │                                               │
│         ▼                                               │
│  ┌────────────────────────────────────────┐            │
│  │   Audio Concatenation Service          │            │
│  │  - Segment ordering validation         │            │
│  │  - Crossfade transitions               │            │
│  │  - Final episode assembly              │            │
│  └────────────────────────────────────────┘            │
│         │                                               │
│         ▼                                               │
│  ┌────────────────────────────────────────┐            │
│  │   Audio Storage Service                │            │
│  │  - S3-compatible file storage          │            │
│  │  - Metadata management                 │            │
│  │  - URL generation for playback         │            │
│  └────────────────────────────────────────┘            │
└─────────────────────────────────────────────────────────┘
         │
         ▼
  ┌─────────────────┐
  │  DD-12: Episode │
  │  Management API │
  └─────────────────┘
```

### 1.5 Key Decisions

| Decision | Rationale |
|----------|-----------|
| Use VibeVoice TTS on home server | GPU-accelerated generation, voice cloning capability, no per-usage costs |
| Process segments individually | Parallel generation, easier error recovery, better progress tracking |
| Normalize all audio before concatenation | Consistent volume across segments, professional quality output |
| Apply crossfades between segments | Smooth transitions, eliminates jarring cuts |
| Use FFmpeg for audio processing | Industry-standard, comprehensive audio manipulation capabilities |
| Store audio in S3-compatible storage | Scalable, cost-effective, CDN-ready for distribution |
| Track generation duration and cost | Resource usage monitoring, capacity planning |

---

## 2. Goals and Success Criteria

### 2.1 Functional Goals

1. **Reliable TTS Generation**
   - ✅ Generate audio for all 6 segment types (intro, news, main_transition, topic, quick_transition, outro)
   - ✅ Support multiple caster voices via voice cloning
   - ✅ Handle long scripts (up to 10 minutes per segment)
   - ✅ Retry failed generations with exponential backoff

2. **High-Quality Audio Output**
   - ✅ Normalize volume across all segments (-16 LUFS target)
   - ✅ Reduce background noise and artifacts
   - ✅ Apply dynamic range compression for consistent levels
   - ✅ Smooth crossfades (500ms) between segments

3. **Efficient Processing Pipeline**
   - ✅ Generate segments in parallel where possible
   - ✅ Process audio (normalization, compression) in batch
   - ✅ Concatenate segments with validated ordering
   - ✅ Complete full episode generation in <15 minutes

4. **Robust Error Handling**
   - ✅ Detect TTS API failures and retry
   - ✅ Validate audio file integrity before processing
   - ✅ Handle disk space and network issues gracefully
   - ✅ Provide clear error messages for manual intervention

### 2.2 Non-Functional Goals

1. **Performance**
   - Episode audio generation <15 minutes for 30-minute episode
   - TTS generation <2x real-time (5-minute script = <10 minutes generation)
   - Audio processing <5 minutes per episode
   - Concurrent generation of multiple episodes

2. **Quality**
   - Audio normalization variance <2 LUFS across segments
   - No audio clipping or distortion
   - Voice quality score >4.0/5.0 (naturalness)
   - Smooth transitions with no audible artifacts

3. **Reliability**
   - TTS generation success rate >98%
   - Audio processing success rate >99.5%
   - Automatic recovery from transient failures
   - Zero data loss for generated audio

4. **Observability**
   - Track generation progress in real-time
   - Log all TTS API calls with duration and cost
   - Monitor audio quality metrics
   - Alert on generation failures

### 2.3 Success Criteria

**Must Have**:
- [ ] VibeVoice TTS API client fully functional
- [ ] All 6 segment types generate audio successfully
- [ ] Audio normalization to -16 LUFS across all segments
- [ ] Concatenation with 500ms crossfades
- [ ] S3-compatible storage for audio files
- [ ] Generation progress tracking (0-100%)
- [ ] Error recovery with retry logic

**Should Have**:
- [ ] Parallel segment generation (3+ concurrent)
- [ ] Noise reduction in audio processing
- [ ] Dynamic range compression
- [ ] Audio quality metrics (LUFS, peak levels)
- [ ] Generation cost tracking (GPU time)

**Could Have**:
- [ ] Voice emotion parameter control
- [ ] Custom crossfade duration per segment type
- [ ] Audio preview generation (first 30 seconds)
- [ ] Background music integration

**Won't Have (This Phase)**:
- [ ] Real-time audio generation streaming
- [ ] Multi-language support
- [ ] Advanced audio effects (reverb, EQ)
- [ ] Voice synthesis parameter tuning UI

---

## 3. Database Schema Validation

### 3.1 Required Tables

All required tables exist in DD-01 database schema. No new tables needed.

#### 3.1.1 `episode_segments` Table

**Fields Used for Audio Generation**:

| Field | Type | Purpose |
|-------|------|---------|
| segment_id | INTEGER (PK) | Unique segment identifier |
| episode_id | INTEGER (FK) | Parent episode reference |
| segment_type | VARCHAR(50) | Segment type (intro, news, topic, etc.) |
| segment_order | INTEGER | Order within episode (1, 2, 3, ...) |
| script_text | TEXT | Script to convert to audio |
| audio_file_path | VARCHAR(500) | S3 path to generated audio file |
| audio_duration_seconds | INTEGER | Actual audio duration |
| participating_casters | INTEGER[] | Caster IDs for this segment |
| status | VARCHAR(20) | Generation status |

**Status Values Extended** (for audio generation):
- `pending`: Script generated, audio generation not started
- `generating_audio`: TTS in progress
- `processing_audio`: Normalization/compression in progress
- `completed`: Audio ready
- `failed`: Audio generation failed

#### 3.1.2 `casters` Table

**Fields Used for Voice Selection**:

| Field | Type | Purpose |
|-------|------|---------|
| caster_id | INTEGER (PK) | Unique caster identifier |
| caster_name | VARCHAR(100) | Caster name (used in TTS logs) |
| voice_file | VARCHAR(255) | Voice sample file for cloning |
| language_code | VARCHAR(10) | Language for TTS |
| is_active | BOOLEAN | Only use active casters |

#### 3.1.3 `episodes` Table

**Fields Used for Episode Audio**:

| Field | Type | Purpose |
|-------|------|---------|
| episode_id | INTEGER (PK) | Episode identifier |
| status | VARCHAR(50) | Episode state (generating_audio, processing_audio, concatenating_audio, completed) |
| audio_file_path | VARCHAR(500) | S3 path to final episode audio |
| total_duration_seconds | INTEGER | Total episode duration |
| final_audio_url | TEXT | Public URL for audio playback |

### 3.2 Schema Compliance

✅ **All required fields exist** - No schema changes needed
✅ **Status values support audio workflow** - `status` field accepts audio generation states
✅ **Audio paths use S3 URLs** - `audio_file_path` supports S3-compatible paths
✅ **Duration tracking present** - `audio_duration_seconds` and `total_duration_seconds` exist

**No database migrations required for DD-08**.

---

## 4. Test-First Design (TDD)

### 4.1 TDD Principles

Before implementing any audio generation or processing logic:

1. **Write tests FIRST** - Define expected behavior through tests
2. **Run tests** - They should FAIL (red phase)
3. **Implement minimum code** - Make tests pass (green phase)
4. **Refactor** - Clean up code while keeping tests green
5. **Repeat** - Next test case

### 4.2 Test Categories

#### 4.2.1 TTS API Client Tests (10 tests)

```python
# tests/unit/test_vibevoice_client.py

@pytest.mark.asyncio
async def test_generate_audio_success():
    """Test successful audio generation from text"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    audio_data = await client.generate_audio(
        text="Hello, this is a test.",
        voice_file="host_voice.wav",
        language="en"
    )

    assert audio_data is not None
    assert len(audio_data) > 0
    assert is_valid_wav(audio_data)

@pytest.mark.asyncio
async def test_generate_audio_long_script():
    """Test audio generation for long script (>5 minutes)"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    long_script = "This is a test. " * 1000  # ~10 minutes

    audio_data = await client.generate_audio(
        text=long_script,
        voice_file="host_voice.wav"
    )

    assert audio_data is not None
    duration = get_audio_duration(audio_data)
    assert duration > 300  # At least 5 minutes

@pytest.mark.asyncio
async def test_generate_audio_with_retry():
    """Test retry logic on transient API failures"""
    client = VibeVoiceClient(api_url="http://localhost:5000", max_retries=3)

    with mock.patch("httpx.AsyncClient.post") as mock_post:
        # Fail first 2 attempts, succeed on 3rd
        mock_post.side_effect = [
            httpx.TimeoutException("timeout"),
            httpx.TimeoutException("timeout"),
            mock.Mock(status_code=200, content=b"audio_data")
        ]

        audio_data = await client.generate_audio(
            text="Test retry",
            voice_file="voice.wav"
        )

        assert audio_data == b"audio_data"
        assert mock_post.call_count == 3

@pytest.mark.asyncio
async def test_generate_audio_invalid_voice_file():
    """Test error handling for invalid voice file"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with pytest.raises(ValueError, match="Voice file not found"):
        await client.generate_audio(
            text="Test",
            voice_file="nonexistent.wav"
        )

@pytest.mark.asyncio
async def test_generate_audio_empty_text():
    """Test error handling for empty text"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with pytest.raises(ValueError, match="Text cannot be empty"):
        await client.generate_audio(
            text="",
            voice_file="voice.wav"
        )

@pytest.mark.asyncio
async def test_generate_audio_with_language_code():
    """Test language code is passed to TTS API"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with mock.patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = mock.Mock(status_code=200, content=b"audio")

        await client.generate_audio(
            text="Bonjour",
            voice_file="voice.wav",
            language="fr"
        )

        call_data = mock_post.call_args[1]["json"]
        assert call_data["language"] == "fr"

@pytest.mark.asyncio
async def test_generate_audio_progress_callback():
    """Test progress callback during generation"""
    client = VibeVoiceClient(api_url="http://localhost:5000")
    progress_values = []

    def progress_callback(progress: int):
        progress_values.append(progress)

    await client.generate_audio(
        text="Test progress",
        voice_file="voice.wav",
        progress_callback=progress_callback
    )

    assert progress_values[0] == 0
    assert progress_values[-1] == 100
    assert len(progress_values) > 2  # Multiple progress updates

@pytest.mark.asyncio
async def test_generate_audio_timeout_handling():
    """Test timeout handling for very long generation"""
    client = VibeVoiceClient(api_url="http://localhost:5000", timeout=5)

    long_script = "Test. " * 10000  # Very long script

    with pytest.raises(httpx.TimeoutException):
        await client.generate_audio(
            text=long_script,
            voice_file="voice.wav"
        )

@pytest.mark.asyncio
async def test_generate_audio_api_error_handling():
    """Test API error response handling"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    with mock.patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = mock.Mock(
            status_code=500,
            json=lambda: {"error": "Internal server error"}
        )

        with pytest.raises(APIError, match="Internal server error"):
            await client.generate_audio(
                text="Test",
                voice_file="voice.wav"
            )

@pytest.mark.asyncio
async def test_generate_audio_concurrent_requests():
    """Test concurrent audio generation requests"""
    client = VibeVoiceClient(api_url="http://localhost:5000")

    tasks = [
        client.generate_audio(f"Text {i}", "voice.wav")
        for i in range(5)
    ]

    results = await asyncio.gather(*tasks)

    assert len(results) == 5
    assert all(audio is not None for audio in results)
```

#### 4.2.2 Audio Generation Service Tests (8 tests)

```python
# tests/unit/test_audio_generation_service.py

@pytest.mark.asyncio
async def test_generate_segment_audio(db_session, sample_segment):
    """Test audio generation for a single segment"""
    service = AudioGenerationService(db_session)

    await service.generate_segment_audio(segment_id=sample_segment.segment_id)

    await db_session.refresh(sample_segment)
    assert sample_segment.audio_file_path is not None
    assert sample_segment.audio_duration_seconds > 0
    assert sample_segment.status == "completed"

@pytest.mark.asyncio
async def test_generate_segment_audio_multi_caster(db_session):
    """Test audio generation for segment with multiple casters"""
    segment = create_segment(
        script_text="CASTER_1: Hello\\nCASTER_2: Hi there",
        participating_casters=[1, 2]
    )

    service = AudioGenerationService(db_session)
    await service.generate_segment_audio(segment_id=segment.segment_id)

    await db_session.refresh(segment)
    assert segment.audio_file_path is not None
    # Should have generated and merged audio from both casters
    assert get_audio_duration(segment.audio_file_path) > 0

@pytest.mark.asyncio
async def test_generate_all_segments_for_episode(db_session, sample_episode):
    """Test generating audio for all episode segments"""
    # Create 6 segments for episode
    segments = create_complete_episode_segments(sample_episode.episode_id)

    service = AudioGenerationService(db_session)
    await service.generate_all_segments(episode_id=sample_episode.episode_id)

    # All segments should have audio
    for segment in segments:
        await db_session.refresh(segment)
        assert segment.status == "completed"
        assert segment.audio_file_path is not None

@pytest.mark.asyncio
async def test_generate_segment_audio_with_retry(db_session, sample_segment):
    """Test retry logic on TTS failure"""
    service = AudioGenerationService(db_session)

    with mock.patch("VibeVoiceClient.generate_audio") as mock_gen:
        # Fail first 2 attempts, succeed on 3rd
        mock_gen.side_effect = [
            Exception("TTS server busy"),
            Exception("TTS server busy"),
            b"audio_data"
        ]

        await service.generate_segment_audio(
            segment_id=sample_segment.segment_id,
            max_retries=3
        )

        await db_session.refresh(sample_segment)
        assert sample_segment.status == "completed"
        assert mock_gen.call_count == 3

@pytest.mark.asyncio
async def test_generate_segment_audio_failure(db_session, sample_segment):
    """Test handling of permanent TTS failure"""
    service = AudioGenerationService(db_session)

    with mock.patch("VibeVoiceClient.generate_audio") as mock_gen:
        mock_gen.side_effect = Exception("TTS server error")

        with pytest.raises(AudioGenerationError):
            await service.generate_segment_audio(
                segment_id=sample_segment.segment_id,
                max_retries=3
            )

        await db_session.refresh(sample_segment)
        assert sample_segment.status == "failed"
        assert "TTS server error" in sample_segment.error_message

@pytest.mark.asyncio
async def test_parallel_segment_generation(db_session, sample_episode):
    """Test concurrent generation of multiple segments"""
    segments = create_complete_episode_segments(sample_episode.episode_id)

    service = AudioGenerationService(db_session, max_concurrent=3)

    start_time = time.time()
    await service.generate_all_segments(episode_id=sample_episode.episode_id)
    duration = time.time() - start_time

    # Parallel generation should be faster than sequential
    # 6 segments * 10 seconds each = 60 seconds sequential
    # With 3 concurrent: ~20 seconds expected
    assert duration < 30  # Allow some overhead

@pytest.mark.asyncio
async def test_generate_segment_with_progress_tracking(db_session, sample_segment):
    """Test progress tracking during audio generation"""
    service = AudioGenerationService(db_session)

    progress_updates = []

    async def progress_callback(segment_id: int, progress: int):
        progress_updates.append((segment_id, progress))

    await service.generate_segment_audio(
        segment_id=sample_segment.segment_id,
        progress_callback=progress_callback
    )

    assert len(progress_updates) > 0
    assert progress_updates[0][1] == 0  # Started
    assert progress_updates[-1][1] == 100  # Completed

@pytest.mark.asyncio
async def test_segment_audio_file_storage(db_session, sample_segment):
    """Test audio file is stored correctly in S3"""
    service = AudioGenerationService(db_session)

    await service.generate_segment_audio(segment_id=sample_segment.segment_id)

    await db_session.refresh(sample_segment)

    # Verify S3 path format
    assert sample_segment.audio_file_path.startswith("s3://")
    assert f"episode_{sample_segment.episode_id}" in sample_segment.audio_file_path
    assert f"segment_{sample_segment.segment_id}" in sample_segment.audio_file_path

    # Verify file exists in S3
    assert s3_client.file_exists(sample_segment.audio_file_path)
```

#### 4.2.3 Audio Processing Service Tests (7 tests)

```python
# tests/unit/test_audio_processing_service.py

@pytest.mark.asyncio
async def test_normalize_audio():
    """Test audio normalization to -16 LUFS"""
    processor = AudioProcessingService()

    input_audio = create_test_audio(duration=10, volume=-20)  # Quiet

    normalized = await processor.normalize_audio(
        input_audio,
        target_lufs=-16
    )

    # Check LUFS is within tolerance
    lufs = measure_lufs(normalized)
    assert -17 <= lufs <= -15  # ±1 LUFS tolerance

@pytest.mark.asyncio
async def test_normalize_audio_already_normalized():
    """Test normalization of already-normalized audio"""
    processor = AudioProcessingService()

    input_audio = create_test_audio(duration=10, volume=-16)  # Already at target

    normalized = await processor.normalize_audio(
        input_audio,
        target_lufs=-16
    )

    # Should not clip or distort
    assert not has_clipping(normalized)
    lufs = measure_lufs(normalized)
    assert -17 <= lufs <= -15

@pytest.mark.asyncio
async def test_noise_reduction():
    """Test noise reduction processing"""
    processor = AudioProcessingService()

    # Create audio with background noise
    input_audio = create_test_audio_with_noise(
        duration=10,
        signal_db=-20,
        noise_db=-40
    )

    cleaned = await processor.reduce_noise(input_audio)

    # Noise floor should be reduced
    input_noise = measure_noise_floor(input_audio)
    output_noise = measure_noise_floor(cleaned)
    assert output_noise < input_noise - 6  # At least 6dB reduction

@pytest.mark.asyncio
async def test_dynamic_range_compression():
    """Test dynamic range compression"""
    processor = AudioProcessingService()

    # Create audio with wide dynamic range
    input_audio = create_test_audio_with_dynamics(
        duration=10,
        peak_db=-3,
        rms_db=-20
    )

    compressed = await processor.compress_audio(
        input_audio,
        threshold=-20,
        ratio=3.0
    )

    # Dynamic range should be reduced
    input_range = measure_dynamic_range(input_audio)
    output_range = measure_dynamic_range(compressed)
    assert output_range < input_range

@pytest.mark.asyncio
async def test_process_all_segments(db_session, sample_episode):
    """Test processing all segments for an episode"""
    segments = create_complete_episode_segments_with_audio(sample_episode.episode_id)

    processor = AudioProcessingService()

    await processor.process_all_segments(episode_id=sample_episode.episode_id)

    # All segments should be processed
    for segment in segments:
        processed_path = segment.audio_file_path.replace(".wav", "_processed.wav")
        assert s3_client.file_exists(processed_path)

        # Check normalized
        audio = s3_client.read_file(processed_path)
        lufs = measure_lufs(audio)
        assert -17 <= lufs <= -15

@pytest.mark.asyncio
async def test_processing_preserves_quality():
    """Test audio processing doesn't degrade quality"""
    processor = AudioProcessingService()

    input_audio = create_high_quality_audio(duration=10)

    processed = await processor.process_audio(
        input_audio,
        normalize=True,
        reduce_noise=True,
        compress=True
    )

    # Should not introduce clipping
    assert not has_clipping(processed)

    # Should not degrade signal-to-noise ratio excessively
    input_snr = measure_snr(input_audio)
    output_snr = measure_snr(processed)
    assert output_snr >= input_snr - 3  # Max 3dB SNR loss

@pytest.mark.asyncio
async def test_batch_processing_efficiency(db_session):
    """Test batch processing is faster than individual processing"""
    segments = [create_segment_with_audio() for _ in range(10)]

    processor = AudioProcessingService()

    # Batch processing
    start = time.time()
    await processor.process_segments_batch([s.segment_id for s in segments])
    batch_duration = time.time() - start

    # Individual processing
    start = time.time()
    for segment in segments:
        await processor.process_audio(segment.audio_file_path)
    individual_duration = time.time() - start

    # Batch should be faster
    assert batch_duration < individual_duration * 0.8
```

#### 4.2.4 Audio Concatenation Service Tests (6 tests)

```python
# tests/unit/test_audio_concatenation_service.py

@pytest.mark.asyncio
async def test_concatenate_segments_in_order(db_session, sample_episode):
    """Test segments are concatenated in correct order"""
    segments = create_complete_episode_segments_with_processed_audio(
        sample_episode.episode_id
    )

    concatenator = AudioConcatenationService(db_session)

    final_audio_path = await concatenator.concatenate_episode(
        episode_id=sample_episode.episode_id
    )

    # Verify segment order in final audio
    segment_markers = extract_segment_markers(final_audio_path)
    assert segment_markers[0] == "intro"
    assert segment_markers[1] == "news"
    assert segment_markers[2] == "main_transition"
    assert segment_markers[-1] == "outro"

@pytest.mark.asyncio
async def test_concatenate_with_crossfades(db_session, sample_episode):
    """Test crossfade transitions between segments"""
    segments = create_complete_episode_segments_with_processed_audio(
        sample_episode.episode_id
    )

    concatenator = AudioConcatenationService(db_session, crossfade_ms=500)

    final_audio_path = await concatenator.concatenate_episode(
        episode_id=sample_episode.episode_id
    )

    # Verify crossfades exist
    final_audio = s3_client.read_file(final_audio_path)

    # Check for smooth transitions (no sharp discontinuities)
    transition_points = detect_segment_boundaries(final_audio)
    for point in transition_points:
        # Extract audio around transition
        transition_audio = extract_audio_window(final_audio, point, window_ms=1000)

        # Should not have abrupt amplitude changes
        assert not has_sharp_discontinuity(transition_audio)

@pytest.mark.asyncio
async def test_concatenate_calculates_duration(db_session, sample_episode):
    """Test total duration is calculated correctly"""
    segments = [
        create_segment_with_audio(duration=30),  # intro
        create_segment_with_audio(duration=180), # news
        create_segment_with_audio(duration=15),  # main_transition
        create_segment_with_audio(duration=300), # topic 1
        create_segment_with_audio(duration=10),  # quick_transition
        create_segment_with_audio(duration=300), # topic 2
        create_segment_with_audio(duration=30),  # outro
    ]

    concatenator = AudioConcatenationService(db_session, crossfade_ms=500)

    final_audio_path = await concatenator.concatenate_episode(
        episode_id=sample_episode.episode_id
    )

    # Expected: 865 seconds - (6 transitions * 0.5 seconds overlap) = 862 seconds
    actual_duration = get_audio_duration(final_audio_path)
    expected_duration = 862

    assert abs(actual_duration - expected_duration) < 2  # ±2 seconds tolerance

@pytest.mark.asyncio
async def test_concatenate_missing_segment_error(db_session, sample_episode):
    """Test error when segment audio is missing"""
    segments = create_complete_episode_segments(sample_episode.episode_id)
    # Don't generate audio for one segment
    segments[2].audio_file_path = None

    concatenator = AudioConcatenationService(db_session)

    with pytest.raises(ConcatenationError, match="Missing audio for segment"):
        await concatenator.concatenate_episode(episode_id=sample_episode.episode_id)

@pytest.mark.asyncio
async def test_concatenate_updates_episode_metadata(db_session, sample_episode):
    """Test episode metadata is updated after concatenation"""
    segments = create_complete_episode_segments_with_processed_audio(
        sample_episode.episode_id
    )

    concatenator = AudioConcatenationService(db_session)

    final_audio_path = await concatenator.concatenate_episode(
        episode_id=sample_episode.episode_id
    )

    await db_session.refresh(sample_episode)

    assert sample_episode.audio_file_path == final_audio_path
    assert sample_episode.total_duration_seconds > 0
    assert sample_episode.status == "completed"

@pytest.mark.asyncio
async def test_concatenate_generates_public_url(db_session, sample_episode):
    """Test public URL is generated for final audio"""
    segments = create_complete_episode_segments_with_processed_audio(
        sample_episode.episode_id
    )

    concatenator = AudioConcatenationService(db_session)

    await concatenator.concatenate_episode(episode_id=sample_episode.episode_id)

    await db_session.refresh(sample_episode)

    assert sample_episode.final_audio_url is not None
    assert sample_episode.final_audio_url.startswith("https://")
    assert "podcast" in sample_episode.final_audio_url
    assert f"{sample_episode.episode_id}" in sample_episode.final_audio_url
```

#### 4.2.5 Audio Storage Service Tests (5 tests)

```python
# tests/unit/test_audio_storage_service.py

@pytest.mark.asyncio
async def test_upload_audio_file():
    """Test uploading audio file to S3"""
    storage = AudioStorageService(bucket="podcast-audio")

    audio_data = create_test_audio(duration=10)

    s3_path = await storage.upload_audio(
        audio_data=audio_data,
        object_key="test/audio.wav"
    )

    assert s3_path.startswith("s3://podcast-audio/")
    assert s3_path.endswith("test/audio.wav")

    # Verify file exists
    assert storage.file_exists(s3_path)

@pytest.mark.asyncio
async def test_download_audio_file():
    """Test downloading audio file from S3"""
    storage = AudioStorageService(bucket="podcast-audio")

    # Upload first
    audio_data = create_test_audio(duration=10)
    s3_path = await storage.upload_audio(audio_data, "test/audio.wav")

    # Download
    downloaded = await storage.download_audio(s3_path)

    assert downloaded == audio_data

@pytest.mark.asyncio
async def test_generate_public_url():
    """Test generating public URL for audio file"""
    storage = AudioStorageService(
        bucket="podcast-audio",
        cdn_domain="cdn.podforger.com"
    )

    s3_path = "s3://podcast-audio/episodes/123/final.wav"

    public_url = storage.generate_public_url(s3_path)

    assert public_url.startswith("https://cdn.podforger.com/")
    assert "episodes/123/final.wav" in public_url

@pytest.mark.asyncio
async def test_delete_audio_file():
    """Test deleting audio file from S3"""
    storage = AudioStorageService(bucket="podcast-audio")

    audio_data = create_test_audio(duration=10)
    s3_path = await storage.upload_audio(audio_data, "test/audio.wav")

    await storage.delete_audio(s3_path)

    assert not storage.file_exists(s3_path)

@pytest.mark.asyncio
async def test_get_audio_metadata():
    """Test retrieving audio file metadata"""
    storage = AudioStorageService(bucket="podcast-audio")

    audio_data = create_test_audio(duration=10, sample_rate=48000)
    s3_path = await storage.upload_audio(audio_data, "test/audio.wav")

    metadata = await storage.get_audio_metadata(s3_path)

    assert metadata["size_bytes"] == len(audio_data)
    assert metadata["content_type"] == "audio/wav"
    assert metadata["duration_seconds"] == 10
    assert metadata["sample_rate"] == 48000
```

### 4.3 Test Coverage Requirements

- **Unit Tests**: 80%+ coverage for all services
- **Integration Tests**: API client, storage, full pipeline
- **Performance Tests**: Generation time, concurrent operations
- **Quality Tests**: Audio normalization, crossfades, no clipping

---

## 5. Detailed Implementation Design

### 5.1 VibeVoice TTS API Client

**File**: `backend/services/vibevoice_client.py`

```python
import httpx
import asyncio
from typing import Optional, Callable
import structlog

logger = structlog.get_logger()

class VibeVoiceClient:
    """
    Client for VibeVoice TTS API running on home server

    Features:
    - Voice cloning from caster voice samples
    - Long-form text generation (up to 10 minutes)
    - Retry logic with exponential backoff
    - Progress tracking via callback
    """

    def __init__(
        self,
        api_url: str,
        timeout: int = 300,  # 5 minutes
        max_retries: int = 3
    ):
        self.api_url = api_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.client = httpx.AsyncClient(timeout=timeout)

    async def generate_audio(
        self,
        text: str,
        voice_file: str,
        language: str = "en",
        progress_callback: Optional[Callable[[int], None]] = None
    ) -> bytes:
        """
        Generate audio from text using specified voice

        Args:
            text: Script text to convert to speech
            voice_file: Path to voice sample file for cloning
            language: Language code (en, fr, es, etc.)
            progress_callback: Optional callback(progress: int) for tracking

        Returns:
            WAV audio data as bytes

        Raises:
            ValueError: Invalid input parameters
            APIError: TTS API error
            httpx.TimeoutException: Generation timeout
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        if not self._voice_file_exists(voice_file):
            raise ValueError(f"Voice file not found: {voice_file}")

        logger.info(
            "tts_generation_started",
            text_length=len(text),
            voice_file=voice_file,
            language=language
        )

        for attempt in range(self.max_retries):
            try:
                if progress_callback:
                    progress_callback(0)

                response = await self.client.post(
                    f"{self.api_url}/generate",
                    json={
                        "text": text,
                        "voice_file": voice_file,
                        "language": language
                    }
                )

                if response.status_code == 200:
                    audio_data = response.content

                    if progress_callback:
                        progress_callback(100)

                    logger.info(
                        "tts_generation_completed",
                        audio_size_bytes=len(audio_data),
                        attempt=attempt + 1
                    )

                    return audio_data
                else:
                    error_msg = response.json().get("error", "Unknown error")
                    logger.error(
                        "tts_api_error",
                        status_code=response.status_code,
                        error=error_msg,
                        attempt=attempt + 1
                    )

                    if attempt == self.max_retries - 1:
                        raise APIError(f"TTS API error: {error_msg}")

            except (httpx.TimeoutException, httpx.NetworkError) as e:
                logger.warning(
                    "tts_request_failed",
                    error=str(e),
                    attempt=attempt + 1
                )

                if attempt == self.max_retries - 1:
                    raise

                # Exponential backoff
                await asyncio.sleep(2 ** attempt)

        raise APIError("Max retries exceeded")

    def _voice_file_exists(self, voice_file: str) -> bool:
        """Check if voice sample file exists"""
        # Implementation: check file system or S3
        pass

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


class APIError(Exception):
    """TTS API error"""
    pass
```

**Key Features**:
- Async HTTP client with configurable timeout
- Retry logic with exponential backoff (2^attempt seconds)
- Progress tracking via callback function
- Structured logging for observability
- Voice file validation before API call

### 5.2 Audio Generation Service

**File**: `backend/services/audio_generation_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional, Callable
import asyncio
import structlog

from backend.models import EpisodeSegment, Caster
from backend.services.vibevoice_client import VibeVoiceClient, APIError
from backend.services.audio_storage_service import AudioStorageService

logger = structlog.get_logger()

class AudioGenerationService:
    """
    Service for generating TTS audio for episode segments

    Features:
    - Segment-by-segment generation with caster voices
    - Multi-speaker segment handling (split by caster, then merge)
    - Parallel generation with concurrency control
    - Progress tracking and error recovery
    """

    def __init__(
        self,
        session: AsyncSession,
        tts_client: Optional[VibeVoiceClient] = None,
        storage: Optional[AudioStorageService] = None,
        max_concurrent: int = 3
    ):
        self.session = session
        self.tts_client = tts_client or VibeVoiceClient(
            api_url="http://home-server:5000"
        )
        self.storage = storage or AudioStorageService(bucket="podcast-audio")
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def generate_segment_audio(
        self,
        segment_id: int,
        max_retries: int = 3,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> str:
        """
        Generate audio for a single segment

        Args:
            segment_id: Segment to generate audio for
            max_retries: Max retry attempts
            progress_callback: Optional callback(segment_id, progress)

        Returns:
            S3 path to generated audio file

        Raises:
            AudioGenerationError: Generation failed after retries
        """
        segment = await self.session.get(EpisodeSegment, segment_id)
        if not segment:
            raise ValueError(f"Segment {segment_id} not found")

        # Update status
        segment.status = "generating_audio"
        await self.session.commit()

        try:
            logger.info(
                "segment_audio_generation_started",
                segment_id=segment_id,
                segment_type=segment.segment_type,
                script_length=len(segment.script_text)
            )

            # Parse script for multi-speaker segments
            caster_scripts = self._parse_multi_speaker_script(
                segment.script_text,
                segment.participating_casters
            )

            # Generate audio for each caster
            caster_audio_files = []
            for caster_id, caster_text in caster_scripts.items():
                # Get caster voice configuration
                caster = await self.session.get(Caster, caster_id)
                if not caster or not caster.is_active:
                    raise AudioGenerationError(f"Caster {caster_id} not found or inactive")

                # Generate audio for this caster's lines
                audio_data = await self.tts_client.generate_audio(
                    text=caster_text,
                    voice_file=caster.voice_file,
                    language=caster.language_code,
                    progress_callback=lambda p: progress_callback(segment_id, p) if progress_callback else None
                )

                # Upload to S3
                object_key = f"episodes/{segment.episode_id}/segment_{segment_id}_caster_{caster_id}.wav"
                s3_path = await self.storage.upload_audio(audio_data, object_key)
                caster_audio_files.append(s3_path)

                logger.info(
                    "caster_audio_generated",
                    segment_id=segment_id,
                    caster_id=caster_id,
                    audio_path=s3_path
                )

            # Merge caster audio files (for multi-speaker segments)
            if len(caster_audio_files) > 1:
                final_audio_path = await self._merge_caster_audio(
                    caster_audio_files,
                    segment_id
                )
            else:
                final_audio_path = caster_audio_files[0]

            # Get audio duration
            audio_duration = await self.storage.get_audio_duration(final_audio_path)

            # Update segment
            segment.audio_file_path = final_audio_path
            segment.audio_duration_seconds = audio_duration
            segment.status = "completed"
            await self.session.commit()

            logger.info(
                "segment_audio_generation_completed",
                segment_id=segment_id,
                audio_path=final_audio_path,
                duration_seconds=audio_duration
            )

            return final_audio_path

        except Exception as e:
            logger.error(
                "segment_audio_generation_failed",
                segment_id=segment_id,
                error=str(e)
            )

            segment.status = "failed"
            segment.error_message = str(e)
            await self.session.commit()

            raise AudioGenerationError(f"Failed to generate audio for segment {segment_id}: {e}")

    async def generate_all_segments(
        self,
        episode_id: int,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[str]:
        """
        Generate audio for all segments in episode (parallel)

        Args:
            episode_id: Episode to generate audio for
            progress_callback: Optional callback(segment_id, progress)

        Returns:
            List of S3 paths to generated audio files
        """
        # Get all pending segments
        result = await self.session.execute(
            select(EpisodeSegment)
            .where(
                EpisodeSegment.episode_id == episode_id,
                EpisodeSegment.status.in_(["pending", "failed"])
            )
            .order_by(EpisodeSegment.segment_order)
        )
        segments = list(result.scalars().all())

        logger.info(
            "episode_audio_generation_started",
            episode_id=episode_id,
            segment_count=len(segments)
        )

        # Generate audio for all segments in parallel (with concurrency limit)
        async def generate_with_semaphore(segment):
            async with self.semaphore:
                return await self.generate_segment_audio(
                    segment.segment_id,
                    progress_callback=progress_callback
                )

        audio_paths = await asyncio.gather(
            *[generate_with_semaphore(seg) for seg in segments],
            return_exceptions=True
        )

        # Check for errors
        errors = [path for path in audio_paths if isinstance(path, Exception)]
        if errors:
            logger.error(
                "episode_audio_generation_partial_failure",
                episode_id=episode_id,
                error_count=len(errors)
            )
            raise AudioGenerationError(f"Failed to generate {len(errors)} segments")

        logger.info(
            "episode_audio_generation_completed",
            episode_id=episode_id,
            audio_files=len(audio_paths)
        )

        return audio_paths

    def _parse_multi_speaker_script(
        self,
        script_text: str,
        participating_casters: List[int]
    ) -> dict[int, str]:
        """
        Parse script into caster-specific text

        Script format:
            CASTER_1: Hello there!
            CASTER_2: Hi, how are you?
            CASTER_1: Great, thanks.

        Returns:
            {caster_id: "text for this caster"}
        """
        caster_scripts = {}

        lines = script_text.split("\n")
        current_caster = None

        for line in lines:
            if not line.strip():
                continue

            # Check for caster attribution
            if ":" in line:
                parts = line.split(":", 1)
                caster_marker = parts[0].strip()

                # Extract caster number from "CASTER_X"
                if caster_marker.startswith("CASTER_"):
                    try:
                        caster_index = int(caster_marker.split("_")[1]) - 1
                        if caster_index < len(participating_casters):
                            current_caster = participating_casters[caster_index]
                            text = parts[1].strip()

                            if current_caster not in caster_scripts:
                                caster_scripts[current_caster] = []
                            caster_scripts[current_caster].append(text)
                    except (IndexError, ValueError):
                        pass

        # Combine lines for each caster
        return {
            caster_id: " ".join(lines)
            for caster_id, lines in caster_scripts.items()
        }

    async def _merge_caster_audio(
        self,
        audio_files: List[str],
        segment_id: int
    ) -> str:
        """
        Merge multiple caster audio files into single segment

        Uses FFmpeg to concatenate in order they appear in script
        """
        # Download all audio files
        audio_data_list = []
        for audio_file in audio_files:
            data = await self.storage.download_audio(audio_file)
            audio_data_list.append(data)

        # Merge using FFmpeg
        # Implementation: Use ffmpeg-python or subprocess
        merged_audio = await self._ffmpeg_concat(audio_data_list)

        # Upload merged audio
        object_key = f"episodes/{segment_id}/segment_{segment_id}_merged.wav"
        merged_path = await self.storage.upload_audio(merged_audio, object_key)

        return merged_path

    async def _ffmpeg_concat(self, audio_data_list: List[bytes]) -> bytes:
        """
        Concatenate audio files using FFmpeg

        Implementation details omitted for brevity
        """
        pass


class AudioGenerationError(Exception):
    """Audio generation error"""
    pass
```

**Key Features**:
- Multi-speaker segment handling (parse script by caster)
- Parallel generation with semaphore-based concurrency control
- Per-caster audio generation with voice cloning
- Audio merging for multi-speaker segments
- Progress tracking and error recovery
- S3 storage integration

### 5.3 Audio Processing Service

**File**: `backend/services/audio_processing_service.py`

```python
import subprocess
import tempfile
import os
from typing import Optional
import structlog

from backend.services.audio_storage_service import AudioStorageService

logger = structlog.get_logger()

class AudioProcessingService:
    """
    Service for audio post-processing

    Features:
    - Volume normalization to -16 LUFS (loudnorm filter)
    - Noise reduction (afftdn filter)
    - Dynamic range compression (acompressor filter)
    - Batch processing for efficiency
    """

    def __init__(
        self,
        storage: Optional[AudioStorageService] = None,
        target_lufs: float = -16.0
    ):
        self.storage = storage or AudioStorageService(bucket="podcast-audio")
        self.target_lufs = target_lufs

    async def process_audio(
        self,
        input_path: str,
        normalize: bool = True,
        reduce_noise: bool = True,
        compress: bool = True
    ) -> str:
        """
        Process audio file with normalization, noise reduction, compression

        Args:
            input_path: S3 path to input audio
            normalize: Apply loudness normalization
            reduce_noise: Apply noise reduction
            compress: Apply dynamic range compression

        Returns:
            S3 path to processed audio
        """
        logger.info(
            "audio_processing_started",
            input_path=input_path,
            normalize=normalize,
            reduce_noise=reduce_noise,
            compress=compress
        )

        # Download audio from S3
        audio_data = await self.storage.download_audio(input_path)

        # Write to temporary file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_input:
            temp_input.write(audio_data)
            temp_input_path = temp_input.name

        temp_output_path = temp_input_path.replace(".wav", "_processed.wav")

        try:
            # Build FFmpeg filter chain
            filters = []

            if reduce_noise:
                filters.append("afftdn=nf=-25")  # Noise floor -25dB

            if normalize:
                # Two-pass loudness normalization
                filters.append(
                    f"loudnorm=I={self.target_lufs}:TP=-1.5:LRA=11:print_format=summary"
                )

            if compress:
                # Dynamic range compression
                filters.append(
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=50"
                )

            filter_complex = ",".join(filters) if filters else None

            # Execute FFmpeg
            cmd = [
                "ffmpeg",
                "-i", temp_input_path,
                "-af", filter_complex,
                "-ar", "48000",  # 48kHz sample rate
                "-ac", "2",      # Stereo
                "-c:a", "pcm_s16le",  # 16-bit PCM
                temp_output_path
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            logger.info(
                "ffmpeg_processing_completed",
                input_path=input_path,
                filters=filter_complex
            )

            # Read processed audio
            with open(temp_output_path, "rb") as f:
                processed_audio = f.read()

            # Upload to S3
            output_key = input_path.replace(".wav", "_processed.wav")
            output_path = await self.storage.upload_audio(processed_audio, output_key)

            logger.info(
                "audio_processing_completed",
                input_path=input_path,
                output_path=output_path
            )

            return output_path

        finally:
            # Cleanup temp files
            if os.path.exists(temp_input_path):
                os.unlink(temp_input_path)
            if os.path.exists(temp_output_path):
                os.unlink(temp_output_path)

    async def process_all_segments(
        self,
        episode_id: int
    ) -> List[str]:
        """
        Process all segment audio files for episode

        Args:
            episode_id: Episode ID

        Returns:
            List of S3 paths to processed audio
        """
        # Get all segment audio paths
        result = await self.session.execute(
            select(EpisodeSegment.audio_file_path)
            .where(
                EpisodeSegment.episode_id == episode_id,
                EpisodeSegment.audio_file_path.isnot(None)
            )
        )
        audio_paths = [row[0] for row in result.all()]

        logger.info(
            "batch_audio_processing_started",
            episode_id=episode_id,
            file_count=len(audio_paths)
        )

        # Process all in parallel
        processed_paths = await asyncio.gather(
            *[self.process_audio(path) for path in audio_paths]
        )

        logger.info(
            "batch_audio_processing_completed",
            episode_id=episode_id,
            processed_count=len(processed_paths)
        )

        return processed_paths

    async def normalize_audio(
        self,
        audio_data: bytes,
        target_lufs: float = -16.0
    ) -> bytes:
        """
        Normalize audio to target LUFS

        Uses FFmpeg loudnorm filter (two-pass)
        """
        # Implementation similar to process_audio but operates on bytes
        pass

    async def reduce_noise(
        self,
        audio_data: bytes
    ) -> bytes:
        """
        Apply noise reduction to audio

        Uses FFmpeg afftdn filter
        """
        pass

    async def compress_audio(
        self,
        audio_data: bytes,
        threshold: float = -20.0,
        ratio: float = 3.0
    ) -> bytes:
        """
        Apply dynamic range compression

        Uses FFmpeg acompressor filter
        """
        pass
```

**Key Features**:
- FFmpeg-based audio processing pipeline
- Loudness normalization to -16 LUFS (podcast standard)
- Noise reduction using FFT denoiser
- Dynamic range compression for consistent levels
- Batch processing for efficiency
- Temporary file handling with cleanup

### 5.4 Audio Concatenation Service

**File**: `backend/services/audio_concatenation_service.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import subprocess
import tempfile
import os
import structlog

from backend.models import Episode, EpisodeSegment
from backend.services.audio_storage_service import AudioStorageService

logger = structlog.get_logger()

class AudioConcatenationService:
    """
    Service for concatenating episode segments into final audio

    Features:
    - Segment ordering validation
    - Crossfade transitions between segments
    - Final episode metadata update
    - Public URL generation
    """

    def __init__(
        self,
        session: AsyncSession,
        storage: Optional[AudioStorageService] = None,
        crossfade_ms: int = 500
    ):
        self.session = session
        self.storage = storage or AudioStorageService(bucket="podcast-audio")
        self.crossfade_ms = crossfade_ms

    async def concatenate_episode(
        self,
        episode_id: int
    ) -> str:
        """
        Concatenate all segment audio into final episode

        Args:
            episode_id: Episode ID

        Returns:
            S3 path to final episode audio

        Raises:
            ConcatenationError: Missing segments or ordering issues
        """
        logger.info(
            "episode_concatenation_started",
            episode_id=episode_id
        )

        # Get all segments in order
        result = await self.session.execute(
            select(EpisodeSegment)
            .where(EpisodeSegment.episode_id == episode_id)
            .order_by(EpisodeSegment.segment_order)
        )
        segments = list(result.scalars().all())

        # Validate all segments have audio
        missing_audio = [
            seg.segment_id
            for seg in segments
            if not seg.audio_file_path
        ]
        if missing_audio:
            raise ConcatenationError(
                f"Missing audio for segments: {missing_audio}"
            )

        # Download all processed audio files
        temp_files = []
        for segment in segments:
            # Use processed audio if available
            audio_path = segment.audio_file_path.replace(".wav", "_processed.wav")
            if not await self.storage.file_exists(audio_path):
                audio_path = segment.audio_file_path

            audio_data = await self.storage.download_audio(audio_path)

            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_file.write(audio_data)
            temp_file.close()
            temp_files.append(temp_file.name)

        try:
            # Build FFmpeg concat filter with crossfades
            final_output = await self._concatenate_with_crossfades(
                temp_files,
                crossfade_ms=self.crossfade_ms
            )

            # Upload to S3
            object_key = f"episodes/{episode_id}/final.wav"
            final_audio_path = await self.storage.upload_audio(final_output, object_key)

            # Get duration
            duration_seconds = await self.storage.get_audio_duration(final_audio_path)

            # Generate public URL
            public_url = self.storage.generate_public_url(final_audio_path)

            # Update episode
            episode = await self.session.get(Episode, episode_id)
            episode.audio_file_path = final_audio_path
            episode.total_duration_seconds = duration_seconds
            episode.final_audio_url = public_url
            episode.status = "completed"
            await self.session.commit()

            logger.info(
                "episode_concatenation_completed",
                episode_id=episode_id,
                audio_path=final_audio_path,
                duration_seconds=duration_seconds,
                public_url=public_url
            )

            return final_audio_path

        finally:
            # Cleanup temp files
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)

    async def _concatenate_with_crossfades(
        self,
        audio_files: List[str],
        crossfade_ms: int = 500
    ) -> bytes:
        """
        Concatenate audio files with crossfade transitions

        Uses FFmpeg acrossfade filter

        Args:
            audio_files: List of audio file paths (in order)
            crossfade_ms: Crossfade duration in milliseconds

        Returns:
            Concatenated audio as bytes
        """
        if len(audio_files) == 1:
            with open(audio_files[0], "rb") as f:
                return f.read()

        # Build FFmpeg filter chain for crossfades
        # Example for 3 files:
        # [0][1]acrossfade=d=0.5[a01];[a01][2]acrossfade=d=0.5[out]

        crossfade_duration = crossfade_ms / 1000.0

        filter_parts = []
        last_label = "0"

        for i in range(1, len(audio_files)):
            current_label = f"a{i-1}{i}"
            filter_parts.append(
                f"[{last_label}][{i}]acrossfade=d={crossfade_duration}[{current_label}]"
            )
            last_label = current_label

        # Last label is the output
        filter_complex = ";".join(filter_parts)

        # Build FFmpeg command
        inputs = []
        for audio_file in audio_files:
            inputs.extend(["-i", audio_file])

        temp_output = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_output.close()

        cmd = [
            "ffmpeg",
            *inputs,
            "-filter_complex", filter_complex,
            "-map", f"[{last_label}]",
            temp_output.name
        ]

        subprocess.run(cmd, capture_output=True, check=True)

        with open(temp_output.name, "rb") as f:
            output_audio = f.read()

        os.unlink(temp_output.name)

        return output_audio


class ConcatenationError(Exception):
    """Audio concatenation error"""
    pass
```

**Key Features**:
- Segment ordering validation
- Crossfade transitions using FFmpeg acrossfade filter
- Processed audio prioritization (uses `_processed.wav` if exists)
- Episode metadata update (duration, URLs)
- Temporary file cleanup

### 5.5 Audio Storage Service

**File**: `backend/services/audio_storage_service.py`

```python
import boto3
from botocore.exceptions import ClientError
from typing import Optional
import structlog

logger = structlog.get_logger()

class AudioStorageService:
    """
    S3-compatible storage for audio files

    Features:
    - Upload/download audio files
    - Public URL generation for CDN delivery
    - Audio metadata extraction
    - File existence checking
    """

    def __init__(
        self,
        bucket: str,
        endpoint_url: Optional[str] = None,
        cdn_domain: Optional[str] = None
    ):
        self.bucket = bucket
        self.cdn_domain = cdn_domain

        # S3 client
        self.s3 = boto3.client(
            "s3",
            endpoint_url=endpoint_url  # For S3-compatible storage
        )

    async def upload_audio(
        self,
        audio_data: bytes,
        object_key: str
    ) -> str:
        """
        Upload audio to S3

        Args:
            audio_data: Audio file bytes
            object_key: S3 object key (path)

        Returns:
            S3 URI (s3://bucket/key)
        """
        try:
            self.s3.put_object(
                Bucket=self.bucket,
                Key=object_key,
                Body=audio_data,
                ContentType="audio/wav"
            )

            s3_uri = f"s3://{self.bucket}/{object_key}"

            logger.info(
                "audio_uploaded",
                s3_uri=s3_uri,
                size_bytes=len(audio_data)
            )

            return s3_uri

        except ClientError as e:
            logger.error(
                "audio_upload_failed",
                object_key=object_key,
                error=str(e)
            )
            raise

    async def download_audio(
        self,
        s3_uri: str
    ) -> bytes:
        """
        Download audio from S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Audio file bytes
        """
        # Parse S3 URI
        parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = parts[0]
        key = parts[1]

        try:
            response = self.s3.get_object(
                Bucket=bucket,
                Key=key
            )

            audio_data = response["Body"].read()

            logger.info(
                "audio_downloaded",
                s3_uri=s3_uri,
                size_bytes=len(audio_data)
            )

            return audio_data

        except ClientError as e:
            logger.error(
                "audio_download_failed",
                s3_uri=s3_uri,
                error=str(e)
            )
            raise

    def generate_public_url(
        self,
        s3_uri: str
    ) -> str:
        """
        Generate public CDN URL for audio file

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            Public HTTPS URL
        """
        # Parse S3 URI
        parts = s3_uri.replace("s3://", "").split("/", 1)
        key = parts[1]

        if self.cdn_domain:
            # Use CDN domain
            public_url = f"https://{self.cdn_domain}/{key}"
        else:
            # Use S3 direct URL
            public_url = f"https://{self.bucket}.s3.amazonaws.com/{key}"

        return public_url

    async def file_exists(
        self,
        s3_uri: str
    ) -> bool:
        """
        Check if file exists in S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)

        Returns:
            True if exists, False otherwise
        """
        parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = parts[0]
        key = parts[1]

        try:
            self.s3.head_object(Bucket=bucket, Key=key)
            return True
        except ClientError:
            return False

    async def get_audio_metadata(
        self,
        s3_uri: str
    ) -> dict:
        """
        Get audio file metadata

        Returns:
            {
                "size_bytes": int,
                "content_type": str,
                "duration_seconds": int,
                "sample_rate": int
            }
        """
        # Download audio and extract metadata
        audio_data = await self.download_audio(s3_uri)

        # Use FFprobe to extract metadata
        # Implementation omitted for brevity
        pass

    async def delete_audio(
        self,
        s3_uri: str
    ):
        """
        Delete audio file from S3

        Args:
            s3_uri: S3 URI (s3://bucket/key)
        """
        parts = s3_uri.replace("s3://", "").split("/", 1)
        bucket = parts[0]
        key = parts[1]

        try:
            self.s3.delete_object(Bucket=bucket, Key=key)

            logger.info(
                "audio_deleted",
                s3_uri=s3_uri
            )
        except ClientError as e:
            logger.error(
                "audio_delete_failed",
                s3_uri=s3_uri,
                error=str(e)
            )
            raise

    async def get_audio_duration(
        self,
        s3_uri: str
    ) -> int:
        """
        Get audio duration in seconds

        Uses FFprobe to extract duration from audio file
        """
        # Implementation: Download, use FFprobe, return duration
        pass
```

**Key Features**:
- S3-compatible storage (supports AWS S3, MinIO, etc.)
- Public URL generation with CDN support
- Audio metadata extraction
- File existence checking
- Upload/download operations

---

## 6. API Design

### 6.1 Audio Generation Endpoints

#### 6.1.1 Generate Segment Audio

```http
POST /api/v1/segments/{segment_id}/generate-audio
```

**Description**: Generate TTS audio for a single segment

**Request**:
```json
{
  "max_retries": 3
}
```

**Response** (202 Accepted):
```json
{
  "segment_id": 123,
  "status": "generating_audio",
  "job_id": "gen_abc123"
}
```

**Background Task**: `execute_segment_audio_generation`

#### 6.1.2 Generate Episode Audio

```http
POST /api/v1/episodes/{episode_id}/generate-audio
```

**Description**: Generate audio for all episode segments (parallel)

**Response** (202 Accepted):
```json
{
  "episode_id": 456,
  "status": "generating_audio",
  "segment_count": 6,
  "job_id": "gen_episode_abc123"
}
```

**Background Task**: `execute_episode_audio_generation`

### 6.2 Audio Processing Endpoints

#### 6.2.1 Process Segment Audio

```http
POST /api/v1/segments/{segment_id}/process-audio
```

**Description**: Apply normalization, noise reduction, compression

**Request**:
```json
{
  "normalize": true,
  "reduce_noise": true,
  "compress": true
}
```

**Response** (202 Accepted):
```json
{
  "segment_id": 123,
  "status": "processing_audio",
  "job_id": "proc_abc123"
}
```

#### 6.2.2 Process Episode Audio

```http
POST /api/v1/episodes/{episode_id}/process-audio
```

**Description**: Process all episode segment audio

**Response** (202 Accepted):
```json
{
  "episode_id": 456,
  "status": "processing_audio",
  "segment_count": 6,
  "job_id": "proc_episode_abc123"
}
```

### 6.3 Audio Concatenation Endpoints

#### 6.3.1 Concatenate Episode

```http
POST /api/v1/episodes/{episode_id}/concatenate
```

**Description**: Concatenate all segments into final episode audio

**Request**:
```json
{
  "crossfade_ms": 500
}
```

**Response** (202 Accepted):
```json
{
  "episode_id": 456,
  "status": "concatenating_audio",
  "job_id": "concat_abc123"
}
```

**Background Task**: `execute_episode_concatenation`

### 6.4 Audio Status Endpoints

#### 6.4.1 Get Segment Audio Status

```http
GET /api/v1/segments/{segment_id}/audio-status
```

**Response**:
```json
{
  "segment_id": 123,
  "status": "completed",
  "audio_file_path": "s3://podcast-audio/episodes/456/segment_123.wav",
  "audio_duration_seconds": 180,
  "public_url": "https://cdn.podforger.com/episodes/456/segment_123.wav"
}
```

#### 6.4.2 Get Episode Audio Status

```http
GET /api/v1/episodes/{episode_id}/audio-status
```

**Response**:
```json
{
  "episode_id": 456,
  "status": "completed",
  "audio_file_path": "s3://podcast-audio/episodes/456/final.wav",
  "total_duration_seconds": 1800,
  "final_audio_url": "https://cdn.podforger.com/episodes/456/final.wav",
  "segments": [
    {
      "segment_id": 123,
      "segment_type": "intro",
      "status": "completed",
      "duration_seconds": 30
    },
    ...
  ]
}
```

---

## 7. Observability & Monitoring

### 7.1 Structured Logging

```python
# TTS Generation
logger.info(
    "tts_generation_started",
    segment_id=123,
    text_length=1500,
    voice_file="host_voice.wav"
)

logger.info(
    "tts_generation_completed",
    segment_id=123,
    audio_size_bytes=5242880,
    generation_duration_seconds=45
)

# Audio Processing
logger.info(
    "audio_processing_started",
    segment_id=123,
    input_size_bytes=5242880,
    filters=["loudnorm", "afftdn", "acompressor"]
)

logger.info(
    "audio_processing_completed",
    segment_id=123,
    output_size_bytes=5150000,
    processing_duration_seconds=12
)

# Concatenation
logger.info(
    "episode_concatenation_started",
    episode_id=456,
    segment_count=6
)

logger.info(
    "episode_concatenation_completed",
    episode_id=456,
    final_duration_seconds=1800,
    final_size_bytes=31457280
)
```

### 7.2 Prometheus Metrics

```python
from prometheus_client import Counter, Histogram, Gauge

# TTS Generation Metrics
tts_generation_total = Counter(
    "tts_generation_total",
    "Total TTS generations",
    ["segment_type", "status"]
)

tts_generation_duration_seconds = Histogram(
    "tts_generation_duration_seconds",
    "TTS generation duration",
    ["segment_type"]
)

tts_api_errors_total = Counter(
    "tts_api_errors_total",
    "Total TTS API errors",
    ["error_type"]
)

# Audio Processing Metrics
audio_processing_total = Counter(
    "audio_processing_total",
    "Total audio processing operations",
    ["operation", "status"]
)

audio_processing_duration_seconds = Histogram(
    "audio_processing_duration_seconds",
    "Audio processing duration",
    ["operation"]
)

audio_normalization_lufs = Histogram(
    "audio_normalization_lufs",
    "Audio LUFS after normalization"
)

# Concatenation Metrics
concatenation_total = Counter(
    "concatenation_total",
    "Total episode concatenations",
    ["status"]
)

concatenation_duration_seconds = Histogram(
    "concatenation_duration_seconds",
    "Concatenation duration"
)

# Storage Metrics
s3_upload_total = Counter(
    "s3_upload_total",
    "Total S3 uploads",
    ["status"]
)

s3_upload_bytes = Histogram(
    "s3_upload_bytes",
    "S3 upload sizes"
)

# Episode Metrics
episode_audio_duration_seconds = Histogram(
    "episode_audio_duration_seconds",
    "Final episode audio duration"
)

active_audio_generations = Gauge(
    "active_audio_generations",
    "Number of active audio generation tasks"
)
```

### 7.3 Alerts

```yaml
alerts:
  - name: "TTS Generation Failure Rate High"
    condition: "rate(tts_generation_total{status='failed'}[5m]) > 0.1"
    severity: "warning"
    message: "TTS generation failure rate >10% in last 5 minutes"

  - name: "TTS Generation Slow"
    condition: "histogram_quantile(0.95, tts_generation_duration_seconds) > 300"
    severity: "warning"
    message: "95th percentile TTS generation >5 minutes"

  - name: "Audio Normalization Out of Range"
    condition: "abs(histogram_quantile(0.5, audio_normalization_lufs) + 16) > 2"
    severity: "warning"
    message: "Median LUFS deviates >2dB from target (-16 LUFS)"

  - name: "S3 Upload Failures"
    condition: "rate(s3_upload_total{status='failed'}[5m]) > 0.05"
    severity: "critical"
    message: "S3 upload failure rate >5% in last 5 minutes"
```

---

## 8. AI-First Development Practices

### 8.1 TDD Workflow

1. **Write Test First**: Define expected behavior
2. **Run Test (RED)**: Test should fail
3. **Implement**: Write minimum code to pass
4. **Run Test (GREEN)**: Test should pass
5. **Refactor**: Improve code quality
6. **Commit**: Save working state

### 8.2 Quality Gates

**Stage 1-2 (Automated)**:
- Linting: ruff, black
- Type checking: mypy
- Tests: pytest with 80%+ coverage
- Security: bandit

**Stage 3 (AI Code Review)**:
- Audio quality validation
- FFmpeg filter correctness
- S3 integration security
- Error handling completeness

**Stage 4 (Human Approval - Medium Risk)**:
- TTS integration review
- Audio processing parameters
- Storage configuration

### 8.3 Contract Testing

Before integration:
- TTS API client: Mock VibeVoice responses
- S3 storage: Mock boto3 operations
- FFmpeg: Mock subprocess calls

### 8.4 Feature Flags

```python
AUDIO_FEATURES = {
    "enable_noise_reduction": True,
    "enable_dynamic_compression": True,
    "enable_crossfades": True,
    "max_concurrent_generations": 3,
    "target_lufs": -16.0,
    "crossfade_duration_ms": 500
}
```

---

## 9. Dependencies

### 9.1 External Dependencies

**Required**:
- **DD-07**: Script generation (provides script_text for segments)
- **DD-03**: Task queue (async background processing)
- **DD-01**: Database foundation (episode_segments, casters tables)

**VibeVoice TTS Server**:
- Home server with RTX 5090 GPU
- VibeVoice TTS API running on port 5000
- Voice sample files accessible

**S3-Compatible Storage**:
- AWS S3 or MinIO
- CDN for public audio delivery (optional)

### 9.2 Python Dependencies

```toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "^0.104.0"
sqlalchemy = "^2.0.0"
alembic = "^1.12.0"
httpx = "^0.25.0"          # TTS API client
boto3 = "^1.29.0"          # S3 storage
ffmpeg-python = "^0.2.0"   # Audio processing (alternative to subprocess)
structlog = "^23.2.0"
prometheus-client = "^0.19.0"
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-cov = "^4.1.0"
```

**System Dependencies**:
- FFmpeg 5.0+ (with loudnorm, afftdn, acompressor, acrossfade filters)
- FFprobe (for audio metadata extraction)

### 9.3 Blocks

**DD-12 (Episode Management API)**:
- Requires `final_audio_url` from DD-08 for episode delivery

---

## 10. Risks and Mitigation

### 10.1 Technical Risks

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| TTS API downtime | High | Medium | Retry logic, queue buffering, alert on failures |
| Long TTS generation times | Medium | High | Parallel processing, timeout configuration, progress tracking |
| Audio quality issues | High | Low | Normalization validation, quality metrics, human QA sampling |
| S3 storage failures | High | Low | Retry logic, local temporary backup, alert on upload failures |
| FFmpeg processing errors | Medium | Medium | Input validation, error handling, fallback to original audio |

### 10.2 Mitigation Strategies

**TTS Reliability**:
- 3 retry attempts with exponential backoff
- Queue failed generations for manual review
- Monitor TTS API health endpoint
- Alert on failure rate >10%

**Audio Quality**:
- Validate LUFS within ±2dB of target
- Check for clipping and distortion
- Sample-based human QA (1% of episodes)
- Automated quality metrics

**Storage Reliability**:
- Verify upload success via S3 HEAD request
- Keep local copies until upload confirmed
- Monitor S3 upload failure rate
- Alert on failures >5%

**Processing Performance**:
- Set FFmpeg timeout limits
- Monitor processing duration
- Alert on >5 minute processing time
- Parallel processing for batch operations

---

## 11. Testing Strategy

### 11.1 Unit Tests (80%+ Coverage)

**Services to Test**:
- VibeVoiceClient: API calls, retries, progress tracking
- AudioGenerationService: Segment generation, multi-speaker, parallel processing
- AudioProcessingService: Normalization, noise reduction, compression
- AudioConcatenationService: Crossfades, ordering, metadata updates
- AudioStorageService: S3 operations, URL generation

**Test Categories**:
- Happy path tests (normal operations)
- Error handling tests (API failures, missing files, invalid input)
- Boundary tests (very long scripts, many segments, large files)
- Concurrency tests (parallel generation, race conditions)

### 11.2 Integration Tests

**TTS Integration**:
- Real VibeVoice API calls (in test environment)
- Voice cloning with caster voices
- Long-form generation (>5 minutes)

**S3 Integration**:
- Real S3 uploads/downloads
- Public URL generation
- File existence checking

**FFmpeg Integration**:
- Audio processing pipeline
- Crossfade concatenation
- Metadata extraction

### 11.3 Quality Tests

**Audio Quality Validation**:
- LUFS measurement (should be -16 ±1dB)
- Clipping detection (should be 0%)
- Noise floor measurement
- Transition smoothness (no discontinuities)

**Duration Accuracy**:
- Segment duration matches expected
- Episode duration = sum(segments) - crossfade_overlaps
- Metadata duration = actual audio duration

### 11.4 Performance Tests

**Generation Speed**:
- Single segment: <2x real-time
- Full episode (30 min): <15 minutes total
- Parallel segments: 3 concurrent

**Processing Speed**:
- Audio processing: <5 minutes per episode
- Concatenation: <2 minutes

**Storage Performance**:
- S3 upload: <30 seconds for 30MB file
- S3 download: <20 seconds for 30MB file

---

## 12. Migration and Rollout

### 12.1 Deployment Phases

**Phase 1: TTS Integration (Week 1)**
- Deploy VibeVoiceClient
- Test with sample segments
- Validate voice cloning
- Monitor generation times

**Phase 2: Audio Processing (Week 2)**
- Deploy AudioProcessingService
- Test normalization on sample audio
- Validate LUFS targets
- Monitor processing times

**Phase 3: Concatenation (Week 3)**
- Deploy AudioConcatenationService
- Test crossfades on sample episodes
- Validate final audio quality
- Monitor concatenation times

**Phase 4: Full Pipeline (Week 4)**
- Deploy AudioGenerationService
- Test full episode generation
- Validate end-to-end workflow
- Enable for production podcasts

### 12.2 Rollout Strategy

**Feature Flag Based**:
```python
AUDIO_ROLLOUT = {
    "enable_audio_generation": True,
    "enable_processing": True,
    "enable_concatenation": True,
    "podcasts_whitelist": [1, 2, 3]  # Test podcasts only
}
```

**Gradual Rollout**:
1. Internal test podcast (week 1)
2. 10% of podcasts (week 2)
3. 50% of podcasts (week 3)
4. 100% of podcasts (week 4)

**Rollback Plan**:
- Disable feature flags if failure rate >10%
- Revert to manual audio generation
- Fix issues, redeploy
- Resume rollout

### 12.3 Success Criteria for Rollout

- TTS generation success rate >98%
- Audio quality validation pass rate >95%
- Processing time <15 minutes per episode
- No data loss (all audio files stored)
- User feedback positive (sample QA)

---

## 13. Future Enhancements

### 13.1 Phase 2 Features (Q2 2026)

**Background Music**:
- Add intro/outro music tracks
- Background music during segments (ducking)
- Music library integration

**Advanced Audio Effects**:
- Reverb for spatial depth
- Equalization for voice clarity
- De-essing for sibilance reduction

**Voice Emotion Control**:
- VibeVoice emotion parameters
- Dynamic emotion based on topic
- Personality-driven emotion mapping

### 13.2 Phase 3 Features (Q3 2026)

**Real-Time Generation**:
- Streaming TTS generation
- Progressive audio delivery
- Live preview during generation

**Multi-Language Support**:
- Multiple language episodes
- Language-specific voice models
- Translation integration

**Advanced Concatenation**:
- Smart crossfade duration (content-aware)
- Silence removal between segments
- Breath sound injection for naturalness

### 13.3 Advanced Quality Control

**Automated QA**:
- AI-based audio quality scoring
- Automated listening tests
- Anomaly detection (clipping, distortion, noise)

**A/B Testing**:
- Different normalization targets
- Crossfade durations
- Processing filter combinations

---

## 14. Success Metrics

### 14.1 Functional Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| TTS generation success rate | >98% | `tts_generation_total{status='completed'} / tts_generation_total` |
| Audio processing success rate | >99% | `audio_processing_total{status='completed'} / audio_processing_total` |
| Concatenation success rate | >99.5% | `concatenation_total{status='completed'} / concatenation_total` |
| S3 upload success rate | >99% | `s3_upload_total{status='completed'} / s3_upload_total` |

### 14.2 Quality Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| Audio LUFS variance | <2dB | `stddev(audio_normalization_lufs)` |
| Clipping rate | 0% | Manual QA sampling |
| Transition smoothness | >95% pass | Automated discontinuity detection |
| Voice quality score | >4.0/5.0 | Human QA sampling |

### 14.3 Performance Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| TTS generation time | <2x real-time | `tts_generation_duration_seconds / audio_duration_seconds` |
| Audio processing time | <5 min/episode | `audio_processing_duration_seconds` |
| Concatenation time | <2 min/episode | `concatenation_duration_seconds` |
| Full episode generation | <15 min | Sum of all phases |

### 14.4 Operational Metrics

| Metric | Target | Measurement |
|--------|--------|-------------|
| API availability | >99.9% | `tts_api_errors_total / tts_generation_total` |
| Storage availability | >99.9% | `s3_upload_total{status='failed'} / s3_upload_total` |
| Retry rate | <5% | Generations requiring retries |
| Manual intervention rate | <1% | Episodes requiring manual fixes |

---

## 15. Security Considerations

### 15.1 TTS API Security

**Access Control**:
- API key authentication for VibeVoice
- IP whitelisting for home server
- Rate limiting to prevent abuse

**Data Privacy**:
- Voice samples encrypted at rest
- Temporary audio files deleted after upload
- No PII in audio file metadata

### 15.2 S3 Security

**Storage Security**:
- Private S3 bucket (no public access)
- IAM role-based access control
- Encryption at rest (AES-256)
- Encryption in transit (HTTPS)

**Public Access**:
- CloudFront CDN for public delivery
- Signed URLs with expiration (optional)
- Content-Type validation
- Virus scanning for uploads (optional)

### 15.3 Processing Security

**FFmpeg Security**:
- Input validation to prevent command injection
- Temporary file cleanup
- Resource limits (memory, CPU)
- Sandboxed execution (optional)

**Secrets Management**:
- S3 credentials in environment variables
- TTS API keys in secrets manager
- No hardcoded credentials

---

## 16. Documentation

### 16.1 Implementation Documentation

**Required Documentation**:
- TTS API client usage guide
- Audio processing parameter tuning
- S3 storage configuration
- FFmpeg filter reference

**Code Documentation**:
- Docstrings for all public methods
- Type hints for all functions
- Inline comments for complex logic
- Service architecture diagrams

### 16.2 Operational Documentation

**Runbooks**:
- TTS generation failure recovery
- Audio quality issues troubleshooting
- S3 storage issues resolution
- Performance degradation debugging

**Monitoring**:
- Metrics dashboard setup
- Alert configuration
- Log aggregation queries

### 16.3 User Documentation

**API Documentation**:
- Endpoint specifications (OpenAPI)
- Request/response examples
- Error code reference
- Rate limits and quotas

**Admin Documentation**:
- Audio quality validation procedures
- Manual intervention workflows
- Configuration tuning guide

---

## Appendix A: FFmpeg Filter Reference

### A.1 Loudness Normalization (loudnorm)

```bash
ffmpeg -i input.wav -af "loudnorm=I=-16:TP=-1.5:LRA=11" output.wav
```

**Parameters**:
- `I=-16`: Target integrated loudness (LUFS)
- `TP=-1.5`: True peak limit (dBFS)
- `LRA=11`: Loudness range target

### A.2 Noise Reduction (afftdn)

```bash
ffmpeg -i input.wav -af "afftdn=nf=-25" output.wav
```

**Parameters**:
- `nf=-25`: Noise floor in dB

### A.3 Dynamic Range Compression (acompressor)

```bash
ffmpeg -i input.wav -af "acompressor=threshold=-20dB:ratio=3:attack=5:release=50" output.wav
```

**Parameters**:
- `threshold=-20dB`: Compression threshold
- `ratio=3`: Compression ratio (3:1)
- `attack=5`: Attack time (ms)
- `release=50`: Release time (ms)

### A.4 Crossfade (acrossfade)

```bash
ffmpeg -i segment1.wav -i segment2.wav -filter_complex "[0][1]acrossfade=d=0.5" output.wav
```

**Parameters**:
- `d=0.5`: Crossfade duration (seconds)

---

**Document Status**: COMPLETE
**Implementation Ready**: YES
**Review Required**: AI Code Review (Stage 3), Human Approval (Stage 4 - Medium Risk)
**Estimated Implementation Time**: 34 hours (see DD-08 Implementation Prompt)
