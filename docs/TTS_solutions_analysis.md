# TTS Solutions Analysis for PodForger

**Date:** 2025-01-06
**Purpose:** Evaluate alternative TTS models from HuggingFace for potential integration into PodForger
**Current Baseline:** Chatterbox (RTF ~0.5), Chatterbox Turbo (RTF ~0.08)

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [PodForger Requirements](#podforger-requirements)
3. [Understanding RTF (Real-Time Factor)](#understanding-rtf-real-time-factor)
4. [Top Recommendations](#top-recommendations)
5. [Detailed Model Analysis](#detailed-model-analysis)
6. [Comparison Matrix](#comparison-matrix)
7. [Models NOT Recommended](#models-not-recommended)
8. [Implementation Considerations](#implementation-considerations)
9. [Conclusions](#conclusions)
10. [Sources](#sources)

---

## Executive Summary

This document analyzes open-source TTS models available on HuggingFace to identify alternatives to Chatterbox that could provide better performance for PodForger's podcast generation needs.

### Key Findings

| Recommendation | Model | RTF | Speed vs Chatterbox | Voice Cloning |
|----------------|-------|-----|---------------------|---------------|
| **Primary** | F5-TTS | 0.15 | 3x faster | ✅ 10s sample |
| **Secondary** | Fish Speech 1.5 | 0.07-0.14 | 4-7x faster | ✅ 10-30s sample |
| **For Dialogue** | Dia 1.6B | 0.4-0.5 | Similar | ✅ Native multi-speaker |

### Quick Decision Guide

- **Need speed + quality balance?** → F5-TTS
- **Need maximum quality?** → Fish Speech 1.5
- **Need native multi-speaker dialogue?** → Dia 1.6B
- **Need fastest possible?** → StyleTTS2 (less expressive)
- **Already using Chatterbox?** → Chatterbox Turbo (6x faster, already implemented)

---

## PodForger Requirements

PodForger generates AI podcasts with multiple casters (speakers), requiring:

| Requirement | Priority | Notes |
|-------------|----------|-------|
| **Voice Cloning** | Critical | Casters use custom voice files (5-30s samples) |
| **Speed** | High | Faster than Chatterbox (~0.5 RTF) preferred |
| **Multi-Speaker** | High | Podcasts have 2-4 casters |
| **Audio Quality** | High | Natural prosody, minimal artifacts |
| **Docker Compatible** | Required | Must run in containerized environment |
| **GPU Support** | Required | RTX 5090 available on home server |
| **Long-Form Audio** | Required | Segments typically 1-5 minutes |
| **English Support** | Required | Primary language |
| **Multilingual** | Nice-to-have | Future expansion potential |

### Current Architecture

PodForger uses a provider-based TTS architecture:

```
podcasts.tts_provider → "vibevoice" | "chatterbox" | "chatterbox_turbo" | ...
                              ↓
                        tts_jobs table
                              ↓
                    Standalone Docker worker
                              ↓
                        Generated audio
```

Adding a new TTS provider requires:
1. New Docker service (e.g., `tts_f5/`)
2. Backend provider stub (`backend/app/services/tts_providers/`)
3. Factory registration
4. Docker Compose service definition

---

## Understanding RTF (Real-Time Factor)

**RTF = Processing Time / Audio Duration**

| RTF Value | Meaning | Example |
|-----------|---------|---------|
| 1.0 | Real-time | 10s audio takes 10s to generate |
| 0.5 | 2x faster | 10s audio takes 5s to generate |
| 0.15 | ~7x faster | 10s audio takes 1.5s to generate |
| 0.08 | ~12x faster | 10s audio takes 0.8s to generate |

**For PodForger context:**
- A 5-minute podcast segment at RTF 0.5 takes ~2.5 minutes to generate
- At RTF 0.15, the same segment takes ~45 seconds
- At RTF 0.08 (Chatterbox Turbo), it takes ~24 seconds

---

## Top Recommendations

### 🥇 Primary: F5-TTS

**Best balance of speed, quality, and ease of integration**

| Attribute | Value |
|-----------|-------|
| **RTF** | **0.15** (3.3x faster than Chatterbox) |
| **Voice Cloning** | ✅ Zero-shot from 10-second sample |
| **Parameters** | ~300M (Diffusion Transformer) |
| **Max Length** | 30s per generation (chunking for longer) |
| **Languages** | Multilingual (trained on 100K hours) |
| **License** | MIT |
| **Architecture** | Flow Matching + DiT + ConvNeXt V2 |

**Why F5-TTS fits PodForger:**

1. **3x Speed Improvement**: RTF 0.15 vs Chatterbox's 0.5 means podcast generation is significantly faster
2. **Excellent Voice Cloning**: Zero-shot cloning from just 10 seconds of reference audio
3. **Natural Prosody**: Flow matching produces natural-sounding speech with good intonation
4. **Code-Switching**: Handles mixed-language content (useful for technical terms, names)
5. **Active Development**: v1 released March 2025 with ongoing improvements
6. **Simple Architecture**: No separate duration model, text encoder, or phoneme alignment needed
7. **Sway Sampling**: Inference-time flow step sampling greatly improves performance

**Technical Notes:**
- Text input is padded with filler tokens to match speech length
- Denoising performed for speech generation
- Supports speed control for pacing adjustments

---

### 🥈 Secondary: Fish Speech 1.5

**Highest quality, excellent speed, production-ready**

| Attribute | Value |
|-----------|-------|
| **RTF** | **0.07-0.14** on RTX 4090 (4-7x faster than Chatterbox) |
| **Voice Cloning** | ✅ Zero-shot from 10-30 second sample |
| **Parameters** | ~500M (Dual Autoregressive) |
| **Max Length** | Long-form supported |
| **Languages** | 13 languages |
| **License** | Apache 2.0 |
| **Architecture** | Dual-AR (serial fast-slow) |

**Why Fish Speech fits PodForger:**

1. **#1 on TTS Arena**: Ranked highest among open-source models by community voting
2. **4-7x Faster**: Exceptional speed on GPU hardware
3. **150ms Cloning Latency**: Voice synthesis from samples is nearly instant
4. **No G2P Needed**: LLM-based linguistic feature extraction (fewer preprocessing issues)
5. **Low Error Rates**: 0.4% CER, 0.8% WER (excellent accuracy)
6. **Dual-AR Architecture**: Balances speed and quality through serial fast-slow processing
7. **Active Community**: Fish Audio backing with ongoing development

**Technical Notes:**
- With torch.compile: ~1:7 RTF on RTX 4090
- Without acceleration: ~1:5 RTF on RTX 4060 Mobile
- Supports streaming for real-time applications

---

### 🥉 Alternative for Dialogue: Dia 1.6B

**Best native multi-speaker support with dialogue tags**

| Attribute | Value |
|-----------|-------|
| **RTF** | ~0.4-0.5 (similar to Chatterbox) |
| **Voice Cloning** | ✅ Zero-shot from 5-10 second sample |
| **Parameters** | 1.6B |
| **Max Length** | ~2 minutes per output |
| **Languages** | English only |
| **License** | Apache 2.0 |
| **Architecture** | SoundStorm/Parakeet inspired |

**Why Dia fits PodForger:**

1. **Native Multi-Speaker**: Uses `[S1]` and `[S2]` tags for different voices in single generation
2. **Non-Verbal Expressions**: Supports `(laughs)`, `(sighs)`, `(coughs)`, `(clears throat)`, etc.
3. **Single-Pass Dialogue**: Generate entire conversation without per-segment processing
4. **Consistent Speaker Identity**: Maintains voice consistency across dialogue turns
5. **Natural Turn-Taking**: Captures conversational flow between speakers

**Supported Non-Verbal Tags:**
```
(laughs), (clears throat), (sighs), (gasps), (coughs), (singing),
(sings), (mumbles), (beep), (groans), (sniffs), (claps), (screams),
(inhales), (exhales), (applause), (burps), (humming), (sneezes),
(chuckle), (whistles)
```

**Technical Notes:**
- ~40 tokens/second on NVIDIA A4000
- ~10GB VRAM required
- 1 second ≈ 86 tokens
- Quantization and CPU support in development

---

## Detailed Model Analysis

### CosyVoice 3 (Alibaba)

**Ultra-low latency with excellent quality**

| Attribute | Value |
|-----------|-------|
| **RTF** | 0.15-0.25 (4x with TensorRT) |
| **Voice Cloning** | ✅ 3-10 second sample |
| **Parameters** | **0.5B** (smallest high-quality) |
| **Languages** | 9 languages + 18 Chinese dialects |
| **License** | Apache 2.0 |

**Key Features:**
- 150ms ultra-low latency with Bi-Streaming technology
- Simultaneous text input and audio output streams
- 0.81% CER (outperforms larger models)
- 71.8% English similarity score
- TensorRT-LLM acceleration: 4x speedup vs HuggingFace Transformers
- Codec efficiency: 25 tokens/second (vs 50-83 t/s for competitors)

**Best For:** Low-latency applications, streaming scenarios

---

### StyleTTS2

**Fastest voice cloning option**

| Attribute | Value |
|-----------|-------|
| **RTF** | **<0.1** (fastest with cloning) |
| **Voice Cloning** | ✅ Good quality |
| **Parameters** | ~150M |
| **Languages** | English (primarily) |
| **License** | MIT (inference has GPL dependency) |

**Key Features:**
- Consistently processes text in under 0.3 seconds
- Based on VITS architecture
- MOS = 4.1 achievable with proper style audio
- 0.59% CER with optimized settings

**Trade-offs:**
- Often described as "emotionless" compared to other models
- Less expressive prosody
- GPL dependency for inference (phonemizer)

**Best For:** Maximum speed when expressiveness is less critical

---

### XTTS-v2 (Coqui)

**Most popular, widest language support**

| Attribute | Value |
|-----------|-------|
| **RTF** | ~0.5-1.0 (slower) |
| **Voice Cloning** | ✅ 6-second sample |
| **Parameters** | 467M |
| **Languages** | **17 languages** |
| **License** | CPML (restrictive) |

**Key Features:**
- Most downloaded TTS on HuggingFace
- Clones voice, emotion, and speaking style
- Cross-language voice cloning
- Multiple speaker references with interpolation
- Emotion and style transfer

**Supported Languages:**
English, Spanish, French, German, Italian, Portuguese, Polish, Turkish,
Russian, Dutch, Czech, Arabic, Chinese, Japanese, Hungarian, Korean, Hindi

**Trade-offs:**
- Company (Coqui) shut down in early 2024
- Community-maintained now
- Slower than newer models
- Restrictive license for commercial use

**Best For:** Multilingual applications, legacy compatibility

---

### OuteTTS 1.0

**LLM-based with on-device support**

| Attribute | Value |
|-----------|-------|
| **RTF** | Variable (depends on backend) |
| **Voice Cloning** | ✅ Enhanced with new encoder |
| **Parameters** | 350M - 1B variants |
| **Languages** | 12 high-quality languages |
| **License** | Apache 2.0 |

**Key Features:**
- Built on Llama 3.2-1B base
- GGUF/llama.cpp support for on-device inference
- DAC codec for better reconstruction quality
- HuggingFace Transformers and llama.cpp backends
- Windowed repetition penalty improves output quality

**Best For:** On-device deployment, edge computing scenarios

---

### Kokoro-82M

**Smallest and fastest (no voice cloning)**

| Attribute | Value |
|-----------|-------|
| **RTF** | **0.01-0.03** (35-100x realtime!) |
| **Voice Cloning** | ❌ Fixed voicepacks only |
| **Parameters** | **82M** (smallest) |
| **Languages** | Multi-language |
| **License** | Apache 2.0 |

**Key Features:**
- #1 on TTS Spaces Arena benchmark
- 35-100x realtime on GPU
- 10 preset voicepacks
- Sub-0.3s processing for any text length
- Rust implementation available (Kokoros)
- 1-2s time-to-first-audio with streaming

**Why NOT for PodForger:**
- No voice cloning capability
- Only fixed preset voices
- Cannot use custom caster voices

**Best For:** Speed-critical applications with fixed voices

---

### MeloTTS

**CPU real-time inference (no voice cloning)**

| Attribute | Value |
|-----------|-------|
| **RTF** | Real-time on CPU |
| **Voice Cloning** | ❌ Fixed voices only |
| **Parameters** | Small |
| **Languages** | EN, ES, FR, ZH, JA, KO |
| **License** | MIT |

**Key Features:**
- Fast enough for CPU real-time inference
- Based on VITS/Bert-VITS2
- Mixed Chinese-English support
- Multiple English accents (US, UK, IN, AU)

**Why NOT for PodForger:**
- No voice cloning capability
- Only preset voices

---

### VibeVoice (Microsoft)

**Best for long-form content**

| Attribute | Value |
|-----------|-------|
| **RTF** | Not specified |
| **Voice Cloning** | ✅ |
| **Parameters** | 1.5B |
| **Max Length** | **90 minutes** (64K context) |
| **Speakers** | Up to 4 distinct speakers |
| **License** | Research |

**Key Features:**
- Designed specifically for podcast generation
- Stable voice identities over long content
- Natural turn-taking between speakers
- Smooth prosody across very long spans

**Trade-offs:**
- Large model (1.5B parameters)
- Microsoft research license may restrict commercial use
- Less community adoption

---

## Comparison Matrix

### Speed Comparison

| Model | RTF | Speed vs Chatterbox | Notes |
|-------|-----|---------------------|-------|
| Kokoro-82M | 0.01-0.03 | 17-50x faster | No voice cloning |
| Chatterbox Turbo | ~0.08 | 6x faster | Already implemented |
| Fish Speech 1.5 | 0.07-0.14 | 4-7x faster | Best quality |
| StyleTTS2 | <0.1 | 5x+ faster | Less expressive |
| F5-TTS | 0.15 | 3.3x faster | Best balance |
| CosyVoice 3 | 0.15-0.25 | 2-3x faster | Ultra-low latency |
| Dia 1.6B | 0.4-0.5 | Similar | Native multi-speaker |
| Chatterbox | 0.5 | Baseline | Current main provider |
| XTTS-v2 | 0.5-1.0 | Similar/Slower | 17 languages |

### Feature Comparison

| Model | Voice Clone | Multi-Speaker | Languages | License |
|-------|-------------|---------------|-----------|---------|
| F5-TTS | ✅ 10s | Chunking | Multi | MIT |
| Fish Speech 1.5 | ✅ 10-30s | Chunking | 13 | Apache 2.0 |
| CosyVoice 3 | ✅ 3-10s | Chunking | 9 | Apache 2.0 |
| Dia 1.6B | ✅ 5-10s | ✅ Native | EN | Apache 2.0 |
| StyleTTS2 | ✅ | Chunking | EN | MIT* |
| XTTS-v2 | ✅ 6s | Chunking | 17 | CPML |
| OuteTTS 1.0 | ✅ | Chunking | 12 | Apache 2.0 |
| Chatterbox | ✅ | Chunking | EN | Apache 2.0 |
| Chatterbox Turbo | ✅ | Chunking | EN | Apache 2.0 |
| Kokoro-82M | ❌ | Chunking | Multi | Apache 2.0 |
| MeloTTS | ❌ | Chunking | 6 | MIT |

*StyleTTS2 has GPL dependency for inference

### Quality Indicators

| Model | TTS Arena Rank | CER | WER | MOS |
|-------|----------------|-----|-----|-----|
| Fish Speech 1.5 | #1 Open Source | 0.4% | 0.8% | - |
| Kokoro-82M | #1 Spaces Arena | - | - | - |
| CosyVoice 3 | Top tier | 0.81% | - | - |
| StyleTTS2 | - | 0.59% | - | 4.1 |
| XTTS-v2 | #2 (historically) | - | - | - |

---

## Models NOT Recommended

### NVIDIA Magpie

| Reason | Details |
|--------|---------|
| ❌ No Voice Cloning | Only 5 fixed voices |
| ❌ Short Max Duration | 20 seconds per inference |
| ❌ Heavy Dependencies | Requires NeMo Framework |
| ❌ Complex Setup | NVIDIA-specific tooling |

### Bark

| Reason | Details |
|--------|---------|
| ❌ Slow | High latency |
| ❌ Inconsistent | Variable output quality |
| ❌ No streaming | Cannot chunk efficiently |

### Tortoise TTS

| Reason | Details |
|--------|---------|
| ❌ Very Slow | Highest latency of popular models |
| ❌ Resource Intensive | High GPU memory requirements |

---

## Implementation Considerations

### Docker Service Structure

New TTS providers should follow the existing pattern:

```
tts_<provider>/
├── Dockerfile
├── pyproject.toml
├── README.md
├── src/
│   └── <provider>_service/
│       ├── __init__.py
│       ├── config/
│       │   └── settings.py
│       ├── core/
│       │   ├── <provider>_client.py    # Model loading/inference
│       │   ├── audio_processor.py      # Post-processing
│       │   └── script_parser.py        # Text preprocessing
│       ├── worker/
│       │   ├── job_processor.py        # PROVIDER_NAME = "<provider>"
│       │   └── job_worker.py           # Job polling loop
│       ├── api/
│       │   └── health.py               # Health endpoints
│       └── main.py                     # FastAPI entry point
├── tests/
└── voices/                             # Voice sample files
```

### Backend Integration

```python
# backend/app/services/tts_providers/<provider>_provider.py
class <Provider>Provider(TTSProvider):
    SUPPORTED_LANGUAGES = ["en"]  # or more

    @property
    def provider_name(self) -> str:
        return "<provider>"

# backend/app/services/tts_providers/factory.py
_PROVIDERS = {
    "vibevoice": VibeVoiceProvider,
    "chatterbox": ChatterboxProvider,
    "chatterbox_turbo": ChatterboxTurboProvider,
    "<provider>": <Provider>Provider,  # New entry
}
```

### Resource Requirements

| Model | VRAM | GPU Recommendation |
|-------|------|-------------------|
| F5-TTS | ~6-8GB | RTX 3080+ |
| Fish Speech 1.5 | ~8-10GB | RTX 3090+ |
| CosyVoice 3 | ~4-6GB | RTX 3070+ |
| Dia 1.6B | ~10GB | RTX 3090+ |
| StyleTTS2 | ~4GB | RTX 3060+ |
| Chatterbox | ~8-16GB | RTX 3090+ |
| Chatterbox Turbo | ~6-8GB | RTX 3080+ |

RTX 5090 (PodForger's GPU) can handle all models comfortably.

---

## Conclusions

### Primary Recommendation: F5-TTS

**Reasoning:**
1. **3x faster than Chatterbox** while maintaining quality
2. **Zero-shot voice cloning** from 10-second samples aligns with PodForger's caster system
3. **MIT license** allows unrestricted commercial use
4. **Active development** with v1 released March 2025
5. **Simple architecture** reduces integration complexity
6. **Multilingual support** enables future expansion
7. **Flow matching** produces natural prosody suitable for podcasts

**Trade-off:** 30-second max per generation requires chunking (same as current approach)

### Secondary Recommendation: Fish Speech 1.5

**Reasoning:**
1. **#1 on TTS Arena** indicates best community-rated quality
2. **4-7x faster than Chatterbox** on RTX 4090 (expect similar on RTX 5090)
3. **Apache 2.0 license** for commercial use
4. **13 language support** for international expansion
5. **Low error rates** (0.4% CER, 0.8% WER) ensure accuracy

**Trade-off:** Slightly more complex Dual-AR architecture

### For Dialogue-Heavy Content: Dia 1.6B

**Reasoning:**
1. **Native multi-speaker tags** (`[S1]`, `[S2]`) simplify podcast generation
2. **Non-verbal expressions** add realism to conversations
3. **Single-pass generation** for entire dialogues
4. **Apache 2.0 license**

**Trade-off:** Similar speed to Chatterbox, English only

### Implementation Priority

1. **Chatterbox Turbo** - Already implemented, 6x faster (immediate use)
2. **F5-TTS** - Best next addition for speed + quality
3. **Fish Speech 1.5** - Add for maximum quality option
4. **Dia 1.6B** - Consider for dialogue-specific workflows

---

## Sources

### Model Repositories

- [F5-TTS GitHub](https://github.com/SWivid/F5-TTS)
- [F5-TTS HuggingFace](https://huggingface.co/SWivid/F5-TTS)
- [F5-TTS Paper](https://arxiv.org/abs/2410.06885)
- [Fish Speech GitHub](https://github.com/fishaudio/fish-speech)
- [Fish Speech 1.5 HuggingFace](https://huggingface.co/fishaudio/fish-speech-1.5)
- [Fish Audio Platform](https://fish.audio/)
- [CosyVoice GitHub](https://github.com/FunAudioLLM/CosyVoice)
- [CosyVoice 3 HuggingFace](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512)
- [Dia GitHub](https://github.com/nari-labs/dia)
- [Dia 1.6B HuggingFace](https://huggingface.co/nari-labs/Dia-1.6B)
- [StyleTTS2 GitHub](https://github.com/yl4579/StyleTTS2)
- [XTTS-v2 HuggingFace](https://huggingface.co/coqui/XTTS-v2)
- [Coqui TTS GitHub](https://github.com/coqui-ai/TTS)
- [OuteTTS HuggingFace](https://huggingface.co/OuteAI/Llama-OuteTTS-1.0-1B)
- [Kokoro-82M HuggingFace](https://huggingface.co/hexgrad/Kokoro-82M)
- [Kokoro-FastAPI GitHub](https://github.com/remsky/Kokoro-FastAPI)
- [MeloTTS GitHub](https://github.com/myshell-ai/MeloTTS)
- [VibeVoice HuggingFace](https://huggingface.co/microsoft/VibeVoice-1.5B)
- [Chatterbox GitHub](https://github.com/resemble-ai/chatterbox)
- [Chatterbox Turbo HuggingFace](https://huggingface.co/ResembleAI/chatterbox-turbo)

### Benchmarks and Comparisons

- [TTS Arena V2 Leaderboard](https://huggingface.co/spaces/TTS-AGI/TTS-Arena)
- [TTS Arena Blog Post](https://huggingface.co/blog/arena-tts)
- [Best Open-Source TTS Models 2026 (BentoML)](https://www.bentoml.com/blog/exploring-the-world-of-open-source-text-to-speech-models)
- [12 Best Open-Source TTS Models Compared (Inferless)](https://www.inferless.com/learn/comparing-different-text-to-speech---tts--models-part-2)
- [Open-Source TTS Comparison (Modal)](https://modal.com/blog/open-source-tts)
- [TTS Model Comparison (Artificial Analysis)](https://artificialanalysis.ai/text-to-speech/models)

### Technical References

- [Zero-Shot Voice Cloning Collection](https://huggingface.co/collections/mrfakename/zero-shot-voice-cloning-670afcf9454b8854bcfbe3dc)
- [LLaSA TTS Blog](https://huggingface.co/blog/srinivasbilla/llasa-tts)
- [Fish Speech Paper](https://arxiv.org/html/2411.01156v1)
- [CosyVoice Paper](https://arxiv.org/html/2407.05407v1)
- [FireRedTTS-2 Paper](https://arxiv.org/abs/2509.02020)

### Community Resources

- [HuggingFace TTS Models](https://huggingface.co/models?pipeline_tag=text-to-speech)
- [HuggingFace Voice Cloning Spaces](https://huggingface.co/spaces?category=voice-cloning)
- [F5-TTS HuggingFace Space](https://huggingface.co/spaces/mrfakename/E2-F5-TTS)
- [Nari Labs (Dia)](https://narilabs.org/)

---

**Document Version:** 1.0
**Last Updated:** 2025-01-06
**Author:** Claude Code Analysis
