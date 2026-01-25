# Qwen3-TTS Features and Usage Guide

## Overview

Qwen3-TTS is Alibaba's state-of-the-art open-source text-to-speech model family, offering:
- **Multi-language support**: 10 languages (Chinese, English, German, Japanese, Korean, Spanish, French, Italian, Portuguese, Russian)
- **Ultra-low latency**: 97ms first-packet latency (industry-leading)
- **Instruction control**: Natural language control for emotion, tone, and prosody
- **Multiple model variants**: CustomVoice, Base, and VoiceDesign

## Model Variants

### 1.7B-CustomVoice (Recommended for PodForger)

The **CustomVoice** variant provides 9 premium preset speakers with natural language instruction control.

#### Available Speakers

| Speaker | Description | Native Language | Best For |
|---------|-------------|-----------------|----------|
| **Ryan** | Dynamic male, strong rhythmic drive, energetic | English | Podcast hosts, tech content |
| **Aiden** | Sunny American male, clear midrange, warm | English | Professional narration |
| **Serena** | Warm, gentle young female, calm and soothing | Chinese | Wellness, calm content |
| **Vivian** | Bright, slightly edgy young female, energetic | Chinese | Creative, engaging content |
| **Uncle_Fu** | Seasoned male, low mellow timbre, authoritative | Chinese | History, educational content |
| **Dylan** | Youthful Beijing male, clear and natural | Chinese (Beijing) | Young hosts |
| **Eric** | Lively Chengdu male, husky brightness | Chinese (Sichuan) | Dynamic presenters |
| **Ono_Anna** | Playful Japanese female, light and nimble | Japanese | Engaging hosts |
| **Sohee** | Warm Korean female, rich emotion | Korean | Emotional storytelling |

#### Instruction Control

You can control the speaker's delivery using natural language instructions:

```python
# Emotion control
instruct="Speak with enthusiasm and excitement"
instruct="Speak in a calm, reassuring tone"
instruct="Speak with curiosity and wonder"

# Prosody control
instruct="Speak slowly and deliberately, emphasizing key points"
instruct="Speak quickly with high energy"

# Character control
instruct="Speak as a professional news anchor"
instruct="Speak as a friendly podcast host welcoming listeners"
```

#### Usage Example

```python
from qwen_tts import Qwen3TTSModel
import soundfile as sf

model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    device_map="cuda:0",
    torch_dtype=torch.bfloat16,
    attn_implementation="flash_attention_2",
)

# Generate with instruction control
wavs, sr = model.generate_custom_voice(
    text="Welcome to today's episode on artificial intelligence!",
    language="English",
    speaker="Ryan",
    instruct="Speak with enthusiasm as a tech podcast host"
)
sf.write("output.wav", wavs[0], sr)
```

### 1.7B-Base (Voice Cloning)

The **Base** variant enables voice cloning from 3-10 second reference audio samples.

#### Requirements
- Reference audio: 3-10 seconds (5-15 seconds recommended for best quality)
- Clean, noise-free audio
- Optional transcript (can use x_vector_only_mode without transcript)

#### Usage Example

```python
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
    device_map="cuda:0",
    torch_dtype=torch.bfloat16,
)

# Create reusable voice prompt
prompt_items = model.create_voice_clone_prompt(
    ref_audio="path/to/reference.wav",
    ref_text="Transcript of the reference audio",
    x_vector_only_mode=False  # Set True if no transcript
)

# Generate with cloned voice
wavs, sr = model.generate_voice_clone(
    text="Text to synthesize with the cloned voice.",
    language="English",
    voice_clone_prompt=prompt_items
)
```

### 1.7B-VoiceDesign (Create Voices from Text)

The **VoiceDesign** variant creates entirely new voices from text descriptions.

#### Usage Example

```python
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
    device_map="cuda:0",
    torch_dtype=torch.bfloat16,
)

wavs, sr = model.generate_voice_design(
    text="It's in the top drawer... wait, it's empty?",
    language="English",
    instruct="Middle-aged male with a deep British accent, speaking in an incredulous tone with a hint of panic."
)
```

## Language Support

Qwen3-TTS supports 10 languages with varying quality:

| Language | Code | WER (Lower=Better) | Quality |
|----------|------|-------------------|---------|
| Chinese | zh | 0.903 | Excellent |
| English | en | 0.899 | Excellent |
| German | de | 1.057 | Very Good |
| Japanese | ja | 3.0-4.0 | Good |
| Korean | ko | 1.5-1.8 | Very Good |
| Spanish | es | ~1.2 | Very Good |
| French | fr | ~1.3 | Very Good |
| Italian | it | ~1.4 | Good |
| Portuguese | pt | ~1.3 | Very Good |
| Russian | ru | ~1.5 | Good |

**Best Practice**: Use speakers in their native language for highest quality output.

## Hardware Requirements

### VRAM Requirements

| Model | Minimum VRAM | Recommended | Notes |
|-------|-------------|-------------|-------|
| 0.6B models | ~4GB | 8GB+ | Lighter weight |
| 1.7B models | ~8GB | 16GB+ | Production quality |

### Performance Optimizations

1. **FlashAttention 2**: Reduces GPU memory usage by 20-40%, speeds up inference
   ```python
   attn_implementation="flash_attention_2"
   ```

2. **BF16 Precision**: Use bfloat16 for faster inference on modern GPUs
   ```python
   torch_dtype=torch.bfloat16
   ```

3. **Batch Processing**: Process multiple segments together for efficiency
   ```python
   wavs, sr = model.generate_custom_voice(
       text=["Segment 1", "Segment 2", "Segment 3"],
       language=["English", "English", "English"],
       speaker=["Ryan", "Aiden", "Ryan"],
       instruct=["Energetic", "Calm", "Curious"]
   )
   ```

## PodForger Integration

### Voice File Mapping

PodForger voice files are automatically mapped to Qwen3 preset speakers:

| PodForger Voice Pattern | Qwen3 Speaker |
|------------------------|---------------|
| technology-ai_* (male) | Ryan |
| technology-ai_* (female) | Serena/Vivian |
| news-current-events_* (male) | Aiden |
| business-career_* | Aiden/Ryan |
| health-wellness_* (female) | Serena |
| history-ideas_* | Uncle_Fu |

### Configuration

Set the model variant in environment variables:

```bash
# For 9 premium speakers with instruction control (recommended)
QWEN3_MODEL_VARIANT=1.7B-CustomVoice

# For voice cloning from reference audio
QWEN3_MODEL_VARIANT=1.7B-Base

# For lighter weight (less VRAM)
QWEN3_MODEL_VARIANT=0.6B-CustomVoice
```

### Docker Deployment

```bash
# Build the container
docker build -t qwen3-tts -f tts_qwen3/Dockerfile .

# Run with GPU support
docker run --gpus all \
  -v /path/to/models:/models \
  -v /path/to/voices:/voices \
  -v /path/to/output:/output \
  -e DATABASE_URL=postgresql://... \
  -p 8000:8000 \
  qwen3-tts
```

## Performance Characteristics

### Latency
- **First-packet latency**: 97ms (industry-leading, beats OpenAI TTS ~150ms, ElevenLabs ~200ms)
- **Streaming**: Real-time with minimal buffering
- **Batch processing**: Low RTF maintained under high concurrency

### Quality Metrics

**Content Consistency (Word Error Rate)**:
- Chinese: 0.903 (Excellent)
- English: 0.899 (Excellent)

**Speaker Similarity**:
- English: 0.815 (Excellent)
- Chinese: 0.799 (Excellent)

## Comparison with Other TTS Providers

| Feature | Qwen3 | Chatterbox Turbo | Dia | Fish Speech |
|---------|-------|------------------|-----|-------------|
| Languages | 10 | English only | English | 14 |
| Instruction Control | Yes | No | No | No |
| Voice Cloning | Yes (Base) | Yes | Yes | Yes |
| Preset Voices | 9 | 0 | 0 | 0 |
| Latency | 97ms | ~150ms | ~200ms | ~180ms |
| VRAM (1.7B) | 8-16GB | 2-3GB | 3-4GB | 4-6GB |

## Best Practices

1. **Speaker Selection**: Match speaker characteristics to content type
   - Ryan for energetic tech content
   - Aiden for professional narration
   - Serena for calm, wellness content

2. **Instruction Quality**: Provide clear, specific instructions
   - Good: "Speak with curiosity and wonder, pausing for emphasis"
   - Bad: "Speak nicely"

3. **Language Matching**: Use speakers in their native language when possible

4. **Batch Processing**: Group segments by speaker for efficient batch generation

5. **Memory Management**: For long episodes, generate segments individually to avoid OOM

## Troubleshooting

### Model Loading Fails
- Check HF_TOKEN is set for HuggingFace download
- Or download models to MODELS_DIR for local loading

### Out of Memory (OOM)
- Reduce batch size
- Use 0.6B variant instead of 1.7B
- Enable FlashAttention 2

### Poor Audio Quality
- Ensure speaker matches content language
- Provide clearer instruction text
- Check reference audio quality (for Base variant)

## References

- [Qwen3-TTS-12Hz-1.7B-CustomVoice](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice)
- [Qwen3-TTS-12Hz-1.7B-Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base)
- [Qwen3-TTS-12Hz-1.7B-VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign)
- [Qwen3-TTS Technical Report](https://arxiv.org/abs/2601.15621)
- [GitHub - QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
