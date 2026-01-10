# Dia TTS Performance Analysis Report

**Date:** 2026-01-10
**Model:** Dia 1.6B (nari-labs)
**Hardware:** NVIDIA GeForce RTX 5080 (16GB VRAM)
**Environment:** PyTorch 2.9.1, CUDA 12.8, cuDNN 9.1.0.2

---

## Executive Summary

The Dia TTS implementation is currently running at **5.15x slower than realtime** (RTF 5.15), significantly underperforming compared to the model's benchmark of **2.2x faster than realtime** with torch.compile enabled. This represents a potential **11x performance improvement opportunity**.

---

## Performance Metrics

### Current State

| Metric | Value |
|--------|-------|
| Average RTF | 5.15 |
| Intro (481 chars) | 21 sec processing → 3.7 sec audio |
| News (13K chars) | 421 sec processing → 83 sec audio |
| Characters per second | ~31 chars/sec |

### Provider Comparison (from production data)

| Provider | Avg RTF | Jobs | Notes |
|----------|---------|------|-------|
| fish_speech | 7.07x | 27 | Slowest |
| **dia** | **5.15x** | 4 | Current |
| f5 | 2.45x | 29 | |
| chatterbox | 2.04x | 508 | |
| vibevoice | 1.60x | 46 | |
| chatterbox_turbo | 0.60x | 15 | **Fastest** (6x faster than Dia) |

### Expected vs Actual (from Dia benchmarks)

| Configuration | RTX 4090 Benchmark | Our RTX 5080 |
|---------------|-------------------|--------------|
| float16 + torch.compile | 2.2x realtime | **Not tested** |
| float16 - torch.compile | 1.3x realtime | 5.15x slower |
| bfloat16 + torch.compile | 2.1x realtime | **Not tested** |

---

## Root Cause Analysis

### Critical Issues

#### 1. torch.compile Disabled (HIGH IMPACT)
```
USE_TORCH_COMPILE=false
```
- **Impact:** 1.7x-2x performance loss
- **Evidence:** Dia benchmarks show 2.2x RTF with compile vs 1.3x without
- **Fix:** Enable `USE_TORCH_COMPILE=true`
- **Caveat:** RTX 50-series requires `torch._inductor.config.triton.cudagraph_trees = False` (already implemented)

#### 2. Sequential Chunk Processing (MEDIUM IMPACT)
- Each 2000-char chunk processed individually
- 13K news segment = 7 sequential chunks
- Dia supports **batch generation** but we're not using it
- Each chunk reinitializes voice conditioning

#### 3. Deprecated API Usage (LOW IMPACT)
- Using `audio_prompt_path` instead of `audio_prompt`
- Generates 106 deprecation warnings per 16 chunks
- May have minor overhead from internal compatibility layer

#### 4. No Voice Conditional Caching (MEDIUM IMPACT)
- Chatterbox Turbo caches voice embeddings at startup (saves ~0.5s/call)
- Dia loads reference audio for every generate() call
- With 7 chunks per news segment = ~3.5s overhead per segment

### Secondary Issues

#### 5. Higher Sample Rate
- Dia: 44.1 kHz (more data to generate)
- Chatterbox: 24 kHz
- ~1.8x more audio samples per second

#### 6. Model Size
- Dia 1.6B parameters (larger model)
- Chatterbox Turbo uses distilled single-step decoder

---

## Optimization Recommendations

### Priority 1: Enable torch.compile (Immediate)

**Expected Improvement:** 1.7x-2x

```yaml
# docker-compose.dev.yml
dia-tts:
  environment:
    USE_TORCH_COMPILE: "true"
```

**Implementation Notes:**
- First inference will be slower (compilation overhead)
- Consider warmup during startup
- Already have cudagraph_trees fix for RTX 50-series

### Priority 2: Switch to bfloat16 (Quick Win)

**Expected Improvement:** 5-10%

```python
# dia_client.py
compute_dtype = "bfloat16" if self.device == "cuda" else "float32"
```

- RTX 5080 supports bfloat16 (confirmed in tests)
- Better numerical stability than float16
- Slightly faster on newer GPUs

### Priority 3: Implement Batch Generation (Medium Effort)

**Expected Improvement:** 30-50% for multi-chunk segments

```python
# Current (sequential):
for chunk in chunks:
    result = await self.dia_client.generate(chunk.text, ...)

# Proposed (batch):
texts = [chunk.text for chunk in chunks]
results = await self.dia_client.generate_batch(texts, ...)
```

**Requirements:**
- Modify `dia_client.py` to support batch text input
- Handle different voice IDs per chunk (Dia limitation: same audio_prompt for batch)
- May need to batch by voice_id groups

### Priority 4: Voice Conditional Pre-caching (Medium Effort)

**Expected Improvement:** 0.5s per chunk (~3.5s for 7-chunk segment)

```python
class DiaClient:
    def __init__(self):
        self.voice_cache: dict[str, torch.Tensor] = {}  # Pre-computed DAC codes

    async def _preload_voices(self):
        for voice_file in self.voices_dir.glob("*.wav"):
            # Pre-encode to DAC codes (Dia's internal format)
            self.voice_cache[voice_id] = self._encode_audio_prompt(voice_file)
```

**Requirements:**
- Research Dia's internal audio prompt encoding
- May require API changes if DAC encoding is internal

### Priority 5: Increase Chunk Size (Quick Win)

**Expected Improvement:** 10-20% (fewer chunks = less overhead)

```python
# script_parser.py
MAX_CHUNK_CHARS = 4000  # Up from 2000
```

**Trade-offs:**
- Larger chunks may have quality degradation
- Test with sample episodes first

### Priority 6: Update audio_prompt API (Low Effort)

**Expected Improvement:** Minimal (removes warnings, cleaner code)

```python
# Replace audio_prompt_path with audio_prompt
output = self.model.generate(
    text,
    audio_prompt=ref_audio_path,  # Changed from audio_prompt_path
    ...
)
```

---

## Implementation Roadmap

| Phase | Optimization | Effort | Impact | Timeline |
|-------|-------------|--------|--------|----------|
| 1 | Enable torch.compile | 1 hour | High (1.7x) | Immediate |
| 1 | Switch to bfloat16 | 30 min | Low (5%) | Immediate |
| 2 | Increase chunk size | 30 min | Low-Med | Test first |
| 2 | Update audio_prompt API | 1 hour | Minimal | Next sprint |
| 3 | Voice conditional caching | 4 hours | Medium | Next sprint |
| 3 | Batch generation | 8 hours | High (30-50%) | Next sprint |

---

## Expected Final Performance

With all optimizations implemented:

| Metric | Current | Expected |
|--------|---------|----------|
| RTF | 5.15x | ~0.8-1.2x |
| Intro (481 chars) | 21 sec | ~3-4 sec |
| News (13K chars) | 421 sec | ~60-80 sec |
| Total episode | 7+ min | ~1-2 min |

**Target:** Match or approach chatterbox_turbo's 0.6x RTF

---

## Testing Plan

1. **Baseline:** Current metrics (documented above)
2. **Phase 1:** Enable torch.compile + bfloat16, measure improvement
3. **Quality Check:** Listen to generated audio for quality regression
4. **Phase 2:** Implement caching and batching
5. **Stress Test:** Generate 10 episodes, measure consistency

---

## Appendix: Configuration Reference

### Current Settings (tts_dia/config/settings.py)
```python
compile: bool = False  # <- CHANGE TO True
max_new_tokens: int = 3072
guidance_scale: float = 3.0
temperature: float = 1.8
top_p: float = 0.90
top_k: int = 45
target_sample_rate: int = 44100
```

### Environment Variables
```bash
USE_TORCH_COMPILE=false  # <- CHANGE TO true
DEVICE=cuda
GPU_DEVICE=cuda
```

### GPU Info
```
Device: NVIDIA GeForce RTX 5080
VRAM: 16GB
PyTorch: 2.9.1+cu128
CUDA: 12.8
cuDNN: 9.1.0.2
bfloat16: Supported
```
