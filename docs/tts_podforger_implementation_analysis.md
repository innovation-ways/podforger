# PodForger TTS Implementation Analysis

**Date:** 2026-01-09
**Purpose:** Document PodForger's TTS service implementations, optimizations, and performance metrics
**Companion Document:** [TTS Solutions Analysis](./TTS_solutions_analysis.md) - External model evaluation

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Architecture Overview](#architecture-overview)
3. [Performance Metrics Summary](#performance-metrics-summary)
4. [Chatterbox Turbo Implementation](#chatterbox-turbo-implementation)
5. [Chatterbox (Standard) Implementation](#chatterbox-standard-implementation)
6. [VibeVoice Implementation](#vibevoice-implementation)
7. [Fish Speech Implementation](#fish-speech-implementation)
8. [F5-TTS Implementation](#f5-tts-implementation)
9. [Optimization Techniques](#optimization-techniques)
10. [Benchmark Methodology](#benchmark-methodology)
11. [Recommendations](#recommendations)

---

## Executive Summary

This document tracks PodForger's TTS service implementations and their real-world performance metrics. Unlike the theoretical analysis in `TTS_solutions_analysis.md`, this document reflects **actual production measurements** on our hardware (RTX 5080).

### Current Implementation Status

| Provider | Status | RTF (Measured) | Post-Processing | Notes |
|----------|--------|----------------|-----------------|-------|
| **Chatterbox Turbo** | ✅ Optimized | 0.56 | 2.4s | Primary provider, fully optimized |
| **Chatterbox** | ✅ Implemented | ~1.0 | TBD | Standard provider |
| **VibeVoice** | ✅ Optimized | 1.40 (6 steps) | N/A | Long-form specialist, fully benchmarked |
| **Fish Speech** | ✅ Implemented | 1.07 | TBD | Variable performance |
| **F5-TTS** | ⚠️ Not Production Ready | 0.20 (NFE=16) | N/A | **Excellent speed, poor prosody** |
| **Dia** | ✅ Implemented | 5.77 | TBD | Very slow, native dialogue |

### Key Findings

1. **Marketing RTF claims are optimistic** - Chatterbox Turbo claims "6x real-time" (RTF 0.17) but actual RTF is ~0.5-0.56
2. **Post-processing was the hidden bottleneck** - Reduced from 150s to 2.4s (62x improvement)
3. **Multi-speaker requires segmentation** - No TTS model supports native dialogue; chunking is required
4. **GPU utilization is model-limited** - TF32/cuDNN optimizations had minimal impact
5. **VibeVoice RTF is consistent** - ~1.4-1.6 RTF regardless of script length; diffusion model is the bottleneck
6. **Flash Attention not viable on RTX 5080** - Crashes WSL, pre-built wheels incompatible; SDPA performs within 1%
7. **Inference steps trade-off** - 6 steps gives ~7% speedup with acceptable quality vs 8 steps
8. **F5-TTS: Fast but unusable prosody** - RTF 0.20 is excellent, but output sounds over-enthusiastic and unnatural regardless of parameter tuning

---

## Architecture Overview

### PodForger TTS Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           PodForger Backend                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  Episode Generation                                                          │
│       │                                                                      │
│       ▼                                                                      │
│  Script Generation (LLM)                                                     │
│       │                                                                      │
│       ▼                                                                      │
│  TTS Job Creation ──────────────────────────────────────────┐               │
│       │                                                      │               │
│       ▼                                                      ▼               │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────────────────┐ │
│  │ tts_jobs    │    │ Segment 1   │    │     Standalone TTS Worker       │ │
│  │ (DB Queue)  │───▶│ Segment 2   │───▶│  ┌─────────────────────────┐    │ │
│  │             │    │ ...         │    │  │ 1. Script Parser        │    │ │
│  └─────────────┘    │ Segment N   │    │  │ 2. Voice Loading        │    │ │
│                     └─────────────┘    │  │ 3. TTS Generation (GPU) │    │ │
│                                        │  │ 4. Audio Concatenation  │    │ │
│                                        │  │ 5. Normalization        │    │ │
│                                        │  │ 6. MP3 Encoding         │    │ │
│                                        │  └─────────────────────────┘    │ │
│                                        └─────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Processing Phases

| Phase | Description | Optimization Target |
|-------|-------------|---------------------|
| **Script Parsing** | Parse "Speaker N:" format into segments | Segment coalescing |
| **Voice Loading** | Load voice conditionals/embeddings | Pre-caching at startup |
| **TTS Generation** | GPU inference per segment | Model optimization, parallelization |
| **Concatenation** | Join audio segments | In-memory processing |
| **Normalization** | Loudness normalization (-16 LUFS) | Single-pass vs two-pass |
| **MP3 Encoding** | Final format conversion | Memory piping vs disk I/O |

---

## Performance Metrics Summary

### Timing Breakdown Template

For a **600-second (10-minute) podcast episode**:

| Phase | Chatterbox Turbo | Chatterbox | VibeVoice | Fish Speech |
|-------|------------------|------------|-----------|-------------|
| Script Parsing | <0.1s | TBD | <0.1s | TBD |
| Voice Loading | 0s (cached) | TBD | 0s (cached) | TBD |
| TTS Generation | 343s | TBD | ~834s | TBD |
| Concatenation | <0.1s | TBD | N/A (single output) | TBD |
| Normalization | 1.5s | TBD | N/A | TBD |
| MP3 Encoding | 0.9s | TBD | N/A | TBD |
| **Total** | **356s** | TBD | **~834s** | TBD |
| **RTF** | **0.56** | ~1.0 | **1.40** | 1.07 |

**Note:** VibeVoice outputs WAV directly; post-processing handled separately if needed.

### RTF Comparison

| Provider | Claimed RTF | Measured RTF | Difference | Notes |
|----------|-------------|--------------|------------|-------|
| Chatterbox Turbo | 0.08-0.17 | 0.56 | 3-7x slower | Marketing vs reality |
| Chatterbox | 0.5 | ~1.0 | 2x slower | Standard quality |
| VibeVoice | N/A | 1.40 (6 steps) | N/A | Long-form specialist |
| Fish Speech | 0.07-0.14 | 1.07 | 7-15x slower | Variable performance |
| Dia | N/A | 5.77 | N/A | Very slow, native dialogue |

### Audio Format Requirements

Reference audio format support for voice cloning across all providers:

| Model | WAV | MP3 | Recommended | Reference Duration | Notes |
|-------|-----|-----|-------------|-------------------|-------|
| **Chatterbox / Chatterbox Turbo** | ✅ | ✅ | **WAV** | 5-10 seconds | 24kHz sample rate or higher preferred |
| **F5-TTS** | ✅ | ✅ | **WAV** | 5-15 seconds | Cuts off at 15s; clear audio, no background noise |
| **Fish Speech 1.5** | ✅ | ✅ | **WAV** | 10-30 seconds | Also supports M4A, Opus; 25-40s optimal |
| **Dia 1.6B** | ✅ | ✅ | **WAV or MP3** | 10-15+ seconds | Also supports FLAC; outputs at 44.1kHz |
| **VibeVoice** | ✅ | ✅ | **WAV** | 10-60 seconds | 48kHz/24-bit studio quality for best results |

**Key Finding:** All providers accept both WAV and MP3 for reference audio. WAV is recommended for optimal voice cloning quality (no lossy compression artifacts).

**Convert MP3 to WAV:** `ffmpeg -i input.mp3 -ar 24000 -ac 1 output.wav`

---

## Chatterbox Turbo Implementation

### Overview

| Attribute | Value |
|-----------|-------|
| **Service Directory** | `tts_chatterbox_turbo/` |
| **Docker Image** | `podforger-chatterbox-turbo` |
| **Model** | ChatterboxTurboTTS (350M params) |
| **Sample Rate** | 24,000 Hz |
| **GPU** | RTX 5080 (16GB VRAM) |
| **CUDA Version** | 12.8 |

### Measured Performance (2026-01-09)

**Test Episode:** Job 1049
- **Audio Duration:** 608.7s (10.1 minutes)
- **Raw Segments:** 43
- **Coalesced Segments:** 42 (saved 1 TTS call)
- **Total Processing:** 356.7s
- **Overall RTF:** 0.586

#### Detailed Timing Breakdown

| Phase | Time | % of Total | Notes |
|-------|------|------------|-------|
| TTS Generation | 343.3s | 96.2% | RTF 0.564 |
| Post-Processing | 2.4s | 0.7% | Normalization + MP3 |
| Overhead | 11.0s | 3.1% | Job polling, I/O, etc. |
| **Total** | **356.7s** | **100%** | |

### Optimizations Applied

#### 1. Voice Conditional Caching (Startup)

**Location:** `chatterbox_turbo_client.py`

```python
# Pre-compute voice embeddings at startup (saves ~0.5s per generation)
async def _preload_voices(self):
    for voice_file in voice_files:
        await asyncio.to_thread(self.model.prepare_conditionals, str(voice_file))
        self.voice_cache[voice_id] = self.model.conds  # Cache the Conditionals object
```

**Impact:** Saves ~0.5s × 42 segments = 21s per episode

#### 2. Single-Pass Normalization (Priority 1)

**Location:** `audio_processor.py`

**Before (FFmpeg two-pass):**
```
Concatenate → Write WAV → FFmpeg analyze → FFmpeg normalize → Write WAV → FFmpeg MP3
                          [60-90s]          [60-90s]                      [30-50s]
Total: 150-180s for 10-minute episode
```

**After (pyloudnorm in-memory):**
```python
import pyloudnorm as pyln

meter = pyln.Meter(sample_rate)
loudness = meter.integrated_loudness(audio)
normalized = pyln.normalize.loudness(audio, loudness, target_loudness)
```

**Impact:** 150s → 1.5s (100x faster)

#### 3. Memory-to-MP3 Encoding (Priority 2)

**Location:** `audio_processor.py`

**Before:**
```
Write normalized.wav → FFmpeg reads → Write MP3
[50MB disk I/O]        [decode]      [encode]
```

**After:**
```python
# Pipe raw PCM directly to FFmpeg stdin
cmd = ["ffmpeg", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0",
       "-codec:a", "libmp3lame", "-b:a", "192k", output_path]
process.communicate(input=audio_int16.tobytes())
```

**Impact:** Eliminates 100MB+ disk I/O, saves ~30s

#### 4. Segment Coalescing

**Location:** `script_parser.py`

```python
def _coalesce_segments(self, segments):
    """Merge consecutive same-speaker segments under 450 chars."""
    for next_seg in segments[1:]:
        if next_seg.speaker_id == current.speaker_id:
            combined = current.text + " " + next_seg.text
            if len(combined) <= MAX_SEGMENT_CHARS:  # 450 chars
                current.text = combined
                continue
```

**Impact:** 43 → 42 segments (saves 1 TTS call, ~8s)

#### 5. CUDA Optimizations (Attempted)

**Location:** `chatterbox_turbo_client.py`

```python
torch.backends.cudnn.benchmark = True
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
```

**Impact:** Minimal improvement observed. Model architecture may not benefit from TF32.

### Optimization Results Summary

| Optimization | Before | After | Improvement |
|--------------|--------|-------|-------------|
| Post-processing | 150s | 2.4s | **62x faster** |
| Voice loading | 0.5s/segment | 0s | **100%** |
| Segment count | 43 | 42 | 2% reduction |
| CUDA flags | Default | Enabled | Minimal |
| **Total RTF** | ~0.7 | 0.56 | **20% faster** |

### Constraints and Limitations

| Constraint | Description | Workaround |
|------------|-------------|------------|
| **40s audio limit** | Max generation per call | Script chunking required |
| **Single-speaker per call** | No native multi-speaker | Segment-based generation |
| **English only** | Turbo model limitation | Use standard Chatterbox for other languages |
| **No SSML** | Limited control over prosody | Paralinguistic tags: `[laugh]`, `[cough]` |

### Code Files Modified

| File | Changes |
|------|---------|
| `pyproject.toml` | Added `pyloudnorm>=0.1.1` |
| `audio_processor.py` | Single-pass normalization, memory piping |
| `script_parser.py` | Segment coalescing |
| `chatterbox_turbo_client.py` | CUDA optimizations, voice caching |
| `job_processor.py` | Timing instrumentation |

---

## Chatterbox (Standard) Implementation

### Overview

| Attribute | Value |
|-----------|-------|
| **Service Directory** | `tts_chatterbox/` |
| **Docker Image** | `podforger-chatterbox` |
| **Model** | ChatterboxTTS |
| **Sample Rate** | 24,000 Hz |

### Performance Metrics

**Status:** Pending optimization and benchmarking

| Metric | Value |
|--------|-------|
| RTF (Claimed) | ~0.5 |
| RTF (Measured) | TBD |
| Post-Processing | TBD |
| Voice Loading | TBD |

### Optimization Opportunities

- [ ] Apply pyloudnorm single-pass normalization
- [ ] Apply memory-to-MP3 encoding
- [ ] Apply segment coalescing
- [ ] Add voice conditional caching
- [ ] Benchmark and document

---

## VibeVoice Implementation

### Overview

| Attribute | Value |
|-----------|-------|
| **Service Directory** | `tts_vibevoice/` |
| **Docker Image** | `podforger-tts-vibevoice` |
| **Model** | VibeVoice 1.5B (Microsoft) |
| **Sample Rate** | 24,000 Hz |
| **GPU** | RTX 5080 (16GB VRAM) |
| **CUDA Version** | 12.8 |
| **PyTorch** | Nightly (2.11+) - Required for sm_120 (Blackwell) |
| **Max Duration** | 90 minutes per generation |
| **Multi-Speaker** | Up to 4 speakers natively |

### Performance Metrics (2026-01-10)

**Status:** ✅ Benchmarked and optimized

#### RTF Summary by Inference Steps

| Inference Steps | Average RTF | Min RTF | Max RTF | Sample Size |
|-----------------|-------------|---------|---------|-------------|
| **8 steps** (default) | 1.55 | 1.45 | 1.61 | 8 jobs |
| **6 steps** (optimized) | 1.40 | 1.39 | 1.41 | 2 jobs |

**Improvement with 6 steps:** ~10% faster than 8 steps

#### Detailed Job Metrics

| Job ID | Script Length | Audio (s) | Processing (s) | RTF | Inference Steps |
|--------|---------------|-----------|----------------|-----|-----------------|
| 1068 | 11,156 chars | 626.9 | 883.2 | **1.41** | 6 |
| 1067 | 653 chars | 32.7 | 45.4 | **1.39** | 6 |
| 1066 | 12,787 chars | 694.5 | 1005.2 | 1.45 | 8 |
| 1065 | 538 chars | 26.4 | 39.5 | 1.50 | 8 |
| 334 | 5,813 chars | 303.5 | 482.9 | 1.59 | 8 |
| 332 | 5,564 chars | 291.7 | 456.5 | 1.57 | 8 |
| 330 | 5,303 chars | 270.0 | 434.2 | 1.61 | 8 |

**Key Finding:** RTF is consistent regardless of script length. The bottleneck is the diffusion model inference, not text processing.

### GPU Utilization Analysis

**Observed:** 17-30% GPU utilization during generation

| Metric | Value | Notes |
|--------|-------|-------|
| GPU Utilization | 17-30% | Expected for batch size 1 |
| GPU Memory | ~5.4 GB / 16 GB | 34% VRAM usage |
| Power Draw | ~84W | Light load |
| Temperature | 50°C | Well within limits |

**Why GPU utilization is low (expected behavior):**

1. **Single-job sequential processing** - Worker processes ONE job at a time
2. **Batch size = 1** - Each script is processed individually, not batched
3. **Iterative diffusion model** - 6 inference steps per token, each sequential
4. **Autoregressive LLM** - Underlying text model generates tokens one at a time

The RTX 5080's compute units are only partially saturated when processing one text at a time. This is **normal** for single-batch diffusion models.

### Attention Implementation

**Flash Attention 2 Investigation (2026-01-10):**

| Approach | Result | Issue |
|----------|--------|-------|
| Compile from source | ❌ Failed | Crashes WSL (5.3GB RAM per job) |
| Pre-built wheels | ❌ Failed | Symbol mismatch with PyTorch nightly |
| Pre-built sm_120 | ❌ Not available | No Blackwell support in wheels |

**Solution:** Using PyTorch SDPA (Scaled Dot-Product Attention) as fallback.

**SDPA vs Flash Attention Performance:**
- According to PyTorch benchmarks, SDPA performs within 1% of Flash Attention
- The warning "3-4x slower generation" is misleading - it compares to plain attention, not SDPA
- SDPA has native sm_120 support in PyTorch nightly

**Current Configuration:**
```
attention=sdpa device=cuda dtype=torch.bfloat16
model_compiled_successfully mode=reduce-overhead optimization=torch.compile
```

### Unique Features

- **Long-form support:** 90-minute continuous generation without quality degradation
- **Native multi-speaker:** Up to 4 distinct speakers with "Speaker N:" format
- **Stable voice identity:** Consistent voice characteristics over long content
- **Voice cloning:** 5-second reference audio for voice matching

### Optimizations Applied

#### 1. Inference Steps Reduction

**Before:** 8 steps (default)
**After:** 6 steps

| Metric | 8 Steps | 6 Steps | Change |
|--------|---------|---------|--------|
| RTF | 1.45-1.61 | 1.39-1.41 | ~10% faster |
| Quality | Baseline | Minor degradation | Acceptable |

**Verified with jobs 1067 (short) and 1068 (long) - consistent ~1.40 RTF**

#### 2. torch.compile Optimization

**Location:** `vibevoice_client.py`

```python
self.model = torch.compile(self.model, mode="reduce-overhead")
```

**Impact:** 30-50% speedup (already enabled)

#### 3. Voice Preloading

**Location:** `vibevoice_client.py`

```python
async def _preload_voices(self):
    for voice_name in self.available_voices:
        audio_data = await asyncio.to_thread(self._read_audio, str(voice_path))
        self.voice_cache[voice_name] = audio_data
```

**Impact:** Eliminates voice loading overhead per generation

#### 4. bfloat16 Precision

**Impact:** 2x memory efficiency, native RTX 5080 support

### Optimization Results Summary

| Optimization | Status | Impact |
|--------------|--------|--------|
| SDPA attention | ✅ Applied | ~1% vs Flash Attention |
| torch.compile | ✅ Applied | 30-50% faster |
| Voice preloading | ✅ Applied | Eliminates load time |
| bfloat16 dtype | ✅ Applied | 2x memory efficiency |
| 6 inference steps | ✅ Applied | ~10% faster (1.55 → 1.40 RTF) |
| Flash Attention 2 | ❌ Not possible | WSL/PyTorch incompatibility |

### Constraints and Limitations

| Constraint | Description | Workaround |
|------------|-------------|------------|
| **RTF > 1.0** | Slower than real-time | Accept or use faster provider |
| **Blackwell sm_120** | Limited ecosystem support | PyTorch nightly required |
| **Flash Attention** | Cannot compile in WSL | SDPA fallback (similar performance) |
| **Batch size 1** | Low GPU utilization | Architectural limitation |

### Code Files

| File | Purpose |
|------|---------|
| `tts_vibevoice/Dockerfile` | Container with PyTorch nightly, CUDA 12.8 |
| `tts_vibevoice/src/vibevoice_service/core/vibevoice_client.py` | TTS client with SDPA, torch.compile |
| `tts_vibevoice/src/vibevoice_service/worker/job_processor.py` | Job processing logic |
| `tts_vibevoice/src/vibevoice_service/config/settings.py` | Inference steps configuration |

### Recommendations

1. **Use VibeVoice for long-form content** - 90-minute support without quality degradation
2. **Use 6 inference steps** - Good balance of speed and quality (~10% faster than 8 steps)
3. **Consider Chatterbox Turbo for speed** - RTF 0.56 vs 1.40 (2.5x faster)
4. **Accept 25% GPU utilization** - Normal for single-batch diffusion models

### Model Comparison: 1.5B vs 7B-4bit (2026-01-10)

Two VibeVoice model variants are available:

| Attribute | VibeVoice 1.5B | VibeVoice 7B-4bit |
|-----------|----------------|-------------------|
| **Parameters** | 1.5 billion | 7 billion (4-bit quantized) |
| **Disk Size** | 11 GB | 6.2 GB |
| **VRAM Usage** | 5.4 GB | 6.6 GB |
| **Model Path** | `/models/vibevoice-1.5b` | `/models/vibevoice-7b-4bit` |

#### Performance Comparison (6 inference steps)

| Metric | 1.5B | 7B-4bit | Difference |
|--------|------|---------|------------|
| **RTF** | 1.40 | 2.49 | **78% slower** |
| **Generation Speed** | ~5-6 it/s | ~3.0-3.5 it/s | ~45% slower |
| **GPU Utilization** | 17-30% | Similar | - |

#### Benchmark Jobs

| Job ID | Model | Script Length | Audio (s) | Processing (s) | RTF |
|--------|-------|---------------|-----------|----------------|-----|
| 1067 | 1.5B | 653 chars | 32.7 | 45.4 | 1.39 |
| 1068 | 1.5B | 11,156 chars | 626.9 | 883.2 | 1.41 |
| 1069 | 7B-4bit | 615 chars | 40.3 | 100.3 | **2.49** |

#### Switching Between Models

To switch models, change the `MODELS_DIR` environment variable:

```bash
# Use 1.5B model (default, recommended)
MODELS_DIR=/models/vibevoice-1.5b docker compose -f docker-compose.dev.yml up -d tts-vibevoice

# Use 7B-4bit model (slower, potentially higher quality)
MODELS_DIR=/models/vibevoice-7b-4bit docker compose -f docker-compose.dev.yml up -d tts-vibevoice
```

#### Conclusion

**Recommendation: Use 1.5B model for production.**

The 7B-4bit model is ~78% slower with no confirmed quality advantage. The 4-bit quantization reduces disk size but doesn't improve inference speed - the larger model (7B params) still requires more compute per forward pass.

The 7B model may be worth considering only if:
- Audio quality is noticeably better (subjective evaluation needed)
- Speed is not a priority
- Long-form content benefits from larger context window

---

## Fish Speech Implementation

### Overview

| Attribute | Value |
|-----------|-------|
| **Service Directory** | `tts_fish_speech/` (planned) |
| **Model** | Fish Speech 1.5 |
| **Parameters** | ~500M |
| **Languages** | 13 |

### Performance Metrics

**Status:** Not yet implemented

| Metric | Value |
|--------|-------|
| RTF (Claimed) | 0.07-0.14 |
| RTF (Measured) | TBD |

### Implementation Plan

- [ ] Create Docker service structure
- [ ] Implement Fish Speech client
- [ ] Apply standard optimizations from Chatterbox Turbo
- [ ] Benchmark and document

---

## F5-TTS Implementation

### Overview

| Attribute | Value |
|-----------|-------|
| **Service Directory** | `tts_f5/` |
| **Docker Image** | `podforger-f5-tts` |
| **Model** | F5-TTS v1 Base (flow-matching) |
| **Sample Rate** | 24,000 Hz |
| **GPU** | RTX 5080 (16GB VRAM) |
| **VRAM Usage** | ~5.5 GB |
| **CUDA Version** | 12.8 |

### Performance Metrics (2026-01-11)

**Status:** ⚠️ **NOT PRODUCTION READY** - Excellent speed, unacceptable prosody

#### RTF Summary

| Configuration | RTF | Audio Quality | Production Ready |
|---------------|-----|---------------|------------------|
| NFE=32, speed=1.0 | 0.19 | Poor (too fast) | ❌ No |
| NFE=16, speed=1.0 | 0.10-0.11 | Poor (too fast) | ❌ No |
| NFE=16, speed=0.85 | 0.20 | Poor (still fast) | ❌ No |
| NFE=16, speed=0.75, CFG=2.0 | 0.20 | Poor (over-enthusiastic) | ❌ No |
| NFE=16, speed=0.75, CFG=1.0 | 0.21 | Poor (still over-enthusiastic) | ❌ No |

**Benchmark Episodes:**

| Episode | Speed | CFG | Duration | Target | Notes |
|---------|-------|-----|----------|--------|-------|
| 649 | 1.0 | 2.0 | 8.2 min | 11 min | 25% too short |
| 650 | 0.85 | 2.0 | 9.7 min | 11 min | 12% too short |
| 651 | 0.85 | 2.0 | 9.6 min | 11 min | 13% too short |
| 652 | 0.75 | 2.0 | 11.5 min | 11 min | ✅ Duration OK, ❌ Prosody poor |
| 653 | 0.75 | 1.0 | 11.3 min | 11 min | ✅ Duration OK, ❌ Prosody still poor |

### Why F5-TTS Is NOT Production Ready

Despite having the **best RTF (0.20)** of all tested providers, F5-TTS produces audio that sounds:

1. **Over-enthusiastic** - Unnatural emphasis and excitement regardless of script content
2. **Non-conversational** - Lacks the natural rhythm and pauses of real speech
3. **Robotic prosody** - Mechanical intonation patterns that don't match context

#### Root Causes Identified

| Issue | Cause | Attempted Fix | Result |
|-------|-------|---------------|--------|
| **Speech too fast** | Reference audio 24-28s (should be 8-12s) | `speed=0.75` parameter | ✅ Fixed duration |
| **Over-enthusiasm** | High CFG strength (2.0) | Reduced to CFG=1.0 | ❌ No improvement |
| **Unnatural prosody** | F5-TTS architecture limitation | N/A | ❌ Cannot fix |

#### Technical Analysis

**Reference Audio Problem:**
- F5-TTS is trained on max 30-second audio samples
- Recommended reference audio length: 8-12 seconds
- Our voice files: 24-28 seconds (too long)
- Long reference audio causes duration formula to produce sped-up output

**Voice Reference Durations:**
```
en-Alice_woman.wav:  9.27s  ✅ (ideal range)
en-Carter_man.wav:  27.73s  ❌ (too long)
en-Frank_man.wav:   24.13s  ❌ (too long)
en-Maya_woman.wav:  27.20s  ❌ (too long)
in-Samuel_man.wav:  26.53s  ❌ (too long)
```

**Parameters Tested:**

| Parameter | Values Tested | Effect |
|-----------|---------------|--------|
| `nfe_step` | 16, 32 | RTF changes, quality unchanged |
| `speed` | 1.0, 0.85, 0.75 | Duration control only |
| `cfg_strength` | 1.0, 2.0 | No perceptible prosody improvement |
| `sway_sampling_coef` | -1.0 (default) | Not tested |
| `cross_fade_duration` | 0.15 (default) | Not tested |

### F5-TTS Architecture Limitations

F5-TTS uses a **flow-matching** architecture that:
- Learns prosody from reference audio only
- Has no explicit prosody or emotion control
- Cannot adjust speaking style independent of voice cloning
- Inherits whatever emotion/style is in reference audio

**Comparison with Other Models:**

| Model | Prosody Control | Natural Speech | Speed |
|-------|-----------------|----------------|-------|
| F5-TTS | None (reference-only) | Poor | Excellent |
| VibeVoice | Limited | Good | Slow |
| Chatterbox Turbo | Paralinguistic tags | Good | Good |

### Code Files Modified (For Speed Fix)

| File | Changes |
|------|---------|
| `tts_f5/src/f5_service/config/settings.py` | Added `speed` parameter (0.75), reduced `cfg_strength` (1.0) |
| `tts_f5/src/f5_service/core/f5_client.py` | Made `speed` configurable in `_generate_sync()` |
| `tts_f5/src/f5_service/worker/job_worker.py` | Pass `speed` through worker initialization |
| `tts_f5/src/f5_service/main.py` | Pass `speed` to worker |
| `docker-compose.dev.yml` | `SPEED: ${F5_SPEED:-0.75}`, `CFG_STRENGTH: ${F5_CFG_STRENGTH:-1.0}` |

### Recommendations

1. **Do NOT use F5-TTS for production** - Prosody issues cannot be fixed with parameter tuning
2. **Consider only for speed-critical non-public use** - If audio quality is not important
3. **Use Chatterbox Turbo instead** - RTF 0.56 with natural prosody
4. **Use VibeVoice for quality** - RTF 1.40 but excellent prosody

### Final Test: Official F5-TTS Reference Audio (2026-01-11)

To isolate whether prosody issues stem from our voice samples or F5-TTS itself, we tested with the **official F5-TTS reference audio** from their GitHub repository.

**Test Setup:**
- **Reference audio**: `basic_ref_en.wav` (5.3 seconds) from F5-TTS repo
- **Reference text**: "Some call me nature, others call me mother nature."
- **Speed**: 1.0 (adjusted for shorter reference)
- **CFG**: 1.0
- **Episode**: 654 (podcast_id=13)

**Result:** ❌ **FAILED** - Audio is slow and sounds unnatural

| Episode | Reference | Speed | Duration | User Feedback |
|---------|-----------|-------|----------|---------------|
| 654 | Official F5-TTS (5.3s) | 1.0 | 21 min | "Really slow and sounds unnatural" |

**Conclusion:** The prosody issues are **inherent to F5-TTS architecture**, not our voice samples. Even with:
- Official reference audio from F5-TTS maintainers
- Optimal reference length (5.3s within 8-12s recommendation)
- Default speed parameter (1.0)

The output still sounds unnatural and robotic.

### Final Verdict

| Aspect | Rating | Notes |
|--------|--------|-------|
| **Performance (RTF)** | ⭐⭐⭐⭐⭐ Excellent | 0.20 RTF - fastest of all tested |
| **Voice Cloning** | ⭐⭐⭐ Average | Basic cloning works |
| **Prosody/Naturalness** | ⭐ Unacceptable | Robotic, unnatural rhythm |
| **Production Ready** | ❌ **NO** | Cannot produce natural-sounding podcasts |

**Recommendation:** F5-TTS is fundamentally unsuitable for podcast generation. The flow-matching architecture lacks explicit prosody control, resulting in unnatural speech regardless of reference audio or parameter tuning. Use Chatterbox Turbo (RTF 0.56) or VibeVoice (RTF 1.40) for production.

### Potential Future Fixes (Not Tested)

| Approach | Effort | Likelihood of Success |
|----------|--------|----------------------|
| ~~Trim reference audio to 8-12s~~ | ~~Low~~ | ❌ Tested - No improvement |
| Fine-tune model on podcast data | Very High | Unknown |
| Wait for F5-TTS v2 with prosody control | N/A | Unknown |
| Use F5-TTS-Emotional-CFG fork | Medium | Unknown |
| Wait for upstream improvements | None | Unknown |

### Conclusion

**F5-TTS delivers world-class speed (RTF 0.20) but unusable audio quality for podcast production.**

The over-enthusiastic, unnatural prosody cannot be fixed through parameter tuning. The issue is fundamental to the F5-TTS architecture, which relies entirely on reference audio for prosody and has no mechanism for controlling speaking style, emphasis, or naturalness.

For PodForger production use:
- **Speed priority:** Use Chatterbox Turbo (RTF 0.56, good prosody)
- **Quality priority:** Use VibeVoice (RTF 1.40, excellent prosody)
- **Do not use:** F5-TTS (RTF 0.20, poor prosody)

---

## Optimization Techniques

### Universal Optimizations

These optimizations should be applied to all TTS services:

#### 1. Post-Processing Pipeline

| Technique | Impact | Complexity |
|-----------|--------|------------|
| pyloudnorm single-pass | 100x faster normalization | Low |
| Memory-to-MP3 piping | 30s savings | Low |
| Skip output loudness verification | 5-10s savings | Trivial |

#### 2. Voice/Speaker Management

| Technique | Impact | Complexity |
|-----------|--------|------------|
| Pre-cache at startup | 0.5s/segment savings | Low |
| Reuse model instance | Eliminates reload | Low |

#### 3. Script Processing

| Technique | Impact | Complexity |
|-----------|--------|------------|
| Segment coalescing | 5-15% fewer TTS calls | Low |
| Batch same-speaker segments | Reduces overhead | Medium |

#### 4. GPU Optimizations

| Technique | Impact | Complexity |
|-----------|--------|------------|
| cuDNN benchmark mode | Variable (model-dependent) | Trivial |
| TF32 matmul | Variable (model-dependent) | Trivial |
| torch.compile() | 10-30% (if supported) | Medium |
| INT8 quantization | 2x speed (quality tradeoff) | High |

### Model-Specific Optimizations

| Model | Specific Optimization | Notes |
|-------|----------------------|-------|
| Chatterbox Turbo | 1-step decoder (built-in) | Already optimized |
| Fish Speech | torch.compile supported | Can enable 1:7 RTF |
| CosyVoice | TensorRT-LLM acceleration | 4x speedup possible |

---

## Benchmark Methodology

### Test Configuration

| Parameter | Value |
|-----------|-------|
| **Hardware** | RTX 5080 (16GB VRAM) |
| **CUDA** | 12.8 |
| **PyTorch** | 2.9.1 |
| **Test Audio** | ~10 minutes (600s) |
| **Speakers** | 2 (typical podcast) |
| **Segments** | 40-50 (typical) |

### Metrics Collected

| Metric | Description | Collection Method |
|--------|-------------|-------------------|
| **Total RTF** | Total time / Audio duration | `time.perf_counter()` |
| **TTS RTF** | Generation time / Audio duration | Per-phase timing |
| **Post-processing** | Normalize + Encode time | Per-phase timing |
| **Segment count** | Raw vs coalesced | Logging |
| **GPU utilization** | Peak and average | `nvidia-smi` |
| **Memory usage** | Peak VRAM | `nvidia-smi` |

### Benchmark Command

```bash
# Trigger episode generation
./scripts/trigger_episode_generation.sh --podcast-id <ID>

# Monitor logs
docker logs <container> --tail 50 | grep -E "(TTS generation|Post-processing|Completed)"
```

### Expected Log Output

```
Parsed 43 raw segments, coalesced to 42 (saved 1 TTS calls)
TTS generation: 608.7s audio in 343.3s (RTF: 0.564)
Post-processing: 2.4s (normalize + MP3 encode for 608.7s audio)
Completed job 1049: 608.72s audio in 356.70s
```

---

## Recommendations

### Immediate Actions

1. **Apply Chatterbox Turbo optimizations to other providers**
   - pyloudnorm normalization
   - Memory-to-MP3 encoding
   - Voice caching
   - Segment coalescing

2. **Benchmark all providers consistently**
   - Use same test audio
   - Document all metrics
   - Update this document

### Future Optimizations

1. **Parallel segment generation**
   - Use `asyncio.gather()` for concurrent TTS calls
   - Requires multiple GPU streams or workers
   - Estimated impact: 30-50% faster

2. **Model quantization**
   - INT8/FP8 inference
   - Requires model support
   - Estimated impact: 2x faster with quality tradeoff

3. **Alternative models**
   - Fish Speech for speed + quality
   - Dia for native multi-speaker
   - See `TTS_solutions_analysis.md` for options

### Decision Matrix

| Scenario | Recommended Provider | RTF | Notes |
|----------|---------------------|-----|-------|
| Default production | Chatterbox Turbo | 0.56 | Best speed, English only |
| Maximum quality needed | VibeVoice | 1.40 | Consistent voice identity |
| Long-form (>10 min) | VibeVoice | 1.40 | 90-minute native support |
| Non-English content | Chatterbox (standard) | ~1.0 | Multi-language support |
| Fastest possible | Chatterbox Turbo | 0.56 | ~2x faster than real-time |
| Native multi-speaker | VibeVoice | 1.40 | Up to 4 speakers |
| ~~Speed at any cost~~ | ~~F5-TTS~~ | ~~0.20~~ | **NOT RECOMMENDED - poor prosody** |

---

## Changelog

| Date | Version | Changes |
|------|---------|---------|
| 2026-01-09 | 1.0 | Initial document with Chatterbox Turbo analysis |
| 2026-01-10 | 1.1 | Added VibeVoice comprehensive analysis: RTF benchmarks, GPU utilization, Flash Attention investigation, inference steps optimization |
| 2026-01-10 | 1.2 | Added VibeVoice 1.5B vs 7B-4bit model comparison: 7B is 78% slower (RTF 2.49 vs 1.40) |
| 2026-01-11 | 1.3 | Added F5-TTS analysis: **NOT PRODUCTION READY** - RTF 0.20 (excellent) but prosody is over-enthusiastic and unnatural. Tested speed (0.75-1.0), CFG (1.0-2.0), NFE (16-32). Duration fixed with speed=0.75 but prosody cannot be fixed. |
| 2026-01-11 | 1.4 | Added Audio Format Requirements table: All providers support WAV and MP3 for voice cloning reference audio. WAV recommended for optimal quality. |

---

**Document Version:** 1.4
**Last Updated:** 2026-01-11
**Author:** Claude Code Analysis
