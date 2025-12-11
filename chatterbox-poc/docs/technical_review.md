# Technical Review: Chatterbox TTS

Architecture analysis, performance optimizations, and lessons learned from the POC development.

## Architecture Overview

### High-Level Pipeline

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────┐
│  Input Text │ →  │  T3 Model    │ →  │  S3Gen      │ →  │  Waveform    │
│             │    │  (Llama 0.5B)│    │  (CFM+HiFT) │    │  (24kHz)     │
└─────────────┘    └──────────────┘    └─────────────┘    └──────────────┘
                          ↑                   ↑
                   ┌──────┴───────┐    ┌──────┴───────┐
                   │ Voice Encoder│    │ Speaker Emb  │
                   │ (LSTM)       │    │ (CAMPPlus)   │
                   └──────────────┘    └──────────────┘
                          ↑                   ↑
                   ┌──────┴───────────────────┴───────┐
                   │       Reference Audio (.wav)      │
                   └──────────────────────────────────┘
```

### Component Details

#### 1. T3 Model (Text-to-Tokens)
- **Architecture**: Llama 0.5B backbone with custom heads
- **Input**: Text tokens + voice conditioning
- **Output**: S3 speech tokens (~25 tokens/second of audio)
- **Key Features**:
  - KV-cache for autoregressive generation
  - CFG (Classifier-Free Guidance) for style control
  - Emotion exaggeration control

#### 2. S3Gen (Tokens-to-Waveform)
- **Architecture**: Two-stage pipeline
  - **CFM (Conditional Flow Matching)**: Speech tokens → Mel spectrogram
  - **HiFT-GAN Vocoder**: Mel spectrogram → Waveform
- **Input**: S3 speech tokens + speaker embedding
- **Output**: 24kHz waveform

#### 3. Voice Encoder
- **Architecture**: 3-layer LSTM with projection
- **Input**: 16kHz reference audio
- **Output**: 256-dim speaker embedding (L2-normalized)
- **Processing**: Overlapping partial embeddings averaged

#### 4. Speaker Encoder (CAMPPlus)
- **Architecture**: CNN-based x-vector extractor
- **Input**: 16kHz reference audio
- **Output**: Speaker embedding for S3Gen conditioning

### Data Flow Timing

```
Reference Audio (5-15s @ various SR)
        │
        ├─→ Resample to 24kHz ─→ Mel extraction ─→ S3Gen conditioning
        │
        ├─→ Resample to 16kHz ─→ S3Tokenizer ─→ T3 speech prompt tokens
        │
        ├─→ Resample to 16kHz ─→ Voice Encoder ─→ Speaker embedding (T3)
        │
        └─→ Resample to 16kHz ─→ CAMPPlus ─→ X-vector (S3Gen)
```

## Performance Analysis

### Initial Benchmarks (Pre-Optimization)

| Phase | Time | Notes |
|-------|------|-------|
| `librosa.load()` | **9.128s** | Audio loading bottleneck |
| Voice Encoder | **10.249s** | `trim_top_db` processing |
| T3 Inference | 4.2s | Text → tokens |
| S3Gen (CFM) | 2.1s | Tokens → mel |
| S3Gen (HiFT) | 0.8s | Mel → waveform |
| Watermarking | 0.3s | Perth watermark |
| **Total** | **~27s** | For ~14s audio (RTF: 1.85x) |

### Bottleneck Analysis

#### Bottleneck 1: Audio Loading (9.1s)
**Root Cause**: `librosa.load()` performs:
1. File I/O with decoding
2. Automatic resampling (slow scipy-based)
3. Returns numpy array

**Solution**: Replace with `soundfile.read()`:
```python
# Before (9.128s)
wav, sr = librosa.load(path, sr=24000)

# After (0.004s)
wav_data, orig_sr = sf.read(wav_fpath, dtype='float32')
if orig_sr != target_sr:
    resampler = Resample(orig_sr, target_sr)
    wav_tensor = resampler(torch.from_numpy(wav_data))
```

**Result**: 9.128s → 0.004s (2,282x speedup)

#### Bottleneck 2: Voice Encoder (10.2s)
**Root Cause**: `librosa.effects.trim(top_db=20)` called on reference audio

**Solution**: Skip trimming for pre-processed reference audio:
```python
# Before (10.249s)
ve_embed = self.ve.embeds_from_wavs([ref_wav], sample_rate=S3_SR)

# After (0.3s)
ve_embed = self.ve.embeds_from_wavs([ref_wav], sample_rate=S3_SR, trim_top_db=None)
```

**Result**: 10.249s → 0.3s (34x speedup)

#### Optimization 3: Resampler Caching
**Issue**: Creating new `Resample` objects per call

**Solution**: Global resampler cache:
```python
_resampler_cache = {}

def get_resampler(src_sr, dst_sr):
    key = (src_sr, dst_sr)
    if key not in _resampler_cache:
        _resampler_cache[key] = Resample(src_sr, dst_sr)
    return _resampler_cache[key]
```

**Result**: Minor but consistent improvement

#### Optimization 4: SDPA Attention
**Issue**: Default attention prevents SDPA (Scaled Dot Product Attention)

**Solution**: Disable attention output collection:
```python
# In T3 inference
output = self.patched_model(
    inputs_embeds=inputs_embeds,
    output_attentions=False,  # Enable SDPA
    output_hidden_states=True,  # Required
    # ...
)
```

**Result**: ~15% speedup in T3 inference

### Final Benchmarks (Post-Optimization)

| Phase | Time | Improvement |
|-------|------|-------------|
| Audio Loading | 0.004s | 2,282x faster |
| Voice Conditioning | 0.5s | 20x faster |
| T3 Inference | ~4s | 15% faster |
| S3Gen Total | ~3s | No change |
| Watermarking | 0.3s | No change |
| **Total (new voice)** | ~8s | 3.4x faster |
| **Total (cached voice)** | ~7.5s | 3.6x faster |

**Final RTF**: 0.91x (faster than real-time) vs initial 1.85x

### Voice Conditioning Caching

For multi-turn generation with same voice, caching eliminates conditioning overhead:

```python
# Cache structure
voice_cache: Dict[str, Conditionals] = {}

# On startup: pre-load all voices
for wav_file in voices_dir.glob("*.wav"):
    model.prepare_conditionals(str(wav_file))
    voice_cache[wav_file.name] = model.conds

# During generation: swap cached conditionals
model.conds = voice_cache[speaker_voice]
wav = model.generate(text)  # No prepare_conditionals call
```

**Result**: Eliminates ~0.5s per generation after first use

## Memory Analysis

### GPU Memory Usage

| State | VRAM |
|-------|------|
| Idle (models loaded) | ~4GB |
| During T3 inference | ~5.5GB |
| During S3Gen inference | ~6GB |
| Peak | ~6.2GB |

### Recommendations
- Minimum: RTX 3060 (12GB) or RTX 3080 (10GB)
- Recommended: RTX 3090/4090 for batch processing
- CPU-only: Supported but ~10x slower

## Known Limitations

### Model Constraints
1. **Text Length**: ~300 characters max per segment
2. **Reference Audio**: Best with 5-15 seconds of clean speech
3. **Cold Start**: ~30 seconds for initial model loading
4. **Watermarking**: Perth watermark embedded in all outputs

### Quality Considerations
1. **Exaggeration > 1.0**: May cause instability
2. **Very short text**: May produce unnatural prosody
3. **Numbers/Acronyms**: May require special formatting
4. **Multi-language mixing**: Not recommended per segment

## Future Optimization Opportunities

### 1. Batched Generation
Process multiple segments simultaneously:
```python
# Current: Sequential
for segment in segments:
    wav = model.generate(segment.text)

# Potential: Batched (requires model modification)
wavs = model.generate_batch([s.text for s in segments])
```

### 2. Streaming Output
Return audio chunks as generated:
```python
# T3 can stream tokens, S3Gen processes in chunks
async def generate_streaming(text):
    async for token_chunk in t3.stream_inference(text):
        wav_chunk = s3gen.process_chunk(token_chunk)
        yield wav_chunk
```

### 3. Model Quantization
Reduce memory and potentially speed up inference:
- INT8 quantization for T3 (Llama supports this)
- TensorRT optimization for S3Gen components

### 4. Precomputed Reference Features
Store preprocessed reference data:
```python
# Precompute once
reference_data = {
    'mel': mel_spectrogram,
    'tokens': speech_tokens,
    've_embed': voice_embedding,
    'xvector': speaker_xvector,
}
torch.save(reference_data, 'speaker_0.pt')

# Load instantly during generation
ref_dict = torch.load('speaker_0.pt')
```

## Lessons Learned

1. **Profile First**: The biggest bottlenecks (librosa, trim) weren't obvious
2. **Library Choices Matter**: soundfile vs librosa = 2000x difference
3. **Skip What's Optional**: trim_top_db useful for noisy data, wasteful for clean
4. **Cache Aggressively**: Resamplers, voice conditionals, reference embeddings
5. **Check Default Flags**: output_attentions=True was silently hurting performance

## File Reference

Key files modified during optimization:

| File | Changes |
|------|---------|
| `src/chatterbox/tts.py` | soundfile loading, resampler cache, timing logs |
| `src/chatterbox/models/t3/t3.py` | output_attentions=False, timing logs |
| `src/chatterbox/models/s3gen/s3gen.py` | Timing instrumentation |
| `src/chatterbox/models/voice_encoder/voice_encoder.py` | trim_top_db=None option |
| `gradio_tts_app.py` | Voice conditioning caching |
