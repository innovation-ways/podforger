# VibeVoice Package Source

This directory contains the VibeVoice TTS package source code extracted from a working POC container.

## Origin
- **Extracted from**: `poc_podforger_audio-api-podforger-tts` Docker image
- **Original location**: `/usr/local/lib/python3.10/dist-packages/vibevoice`
- **Extraction date**: 2025-10-29
- **Version**: 1.5.0-local

## Why Local Copy?
Microsoft removed the official VibeVoice repository from GitHub, making it impossible to install from the original source. This local copy ensures we can continue using VibeVoice for TTS generation.

## Package Structure
```
vibevoice_src/
├── __init__.py              # Package init
├── modular/                 # Core inference models
│   ├── configuration_vibevoice.py
│   ├── modeling_vibevoice.py
│   ├── modeling_vibevoice_inference.py  # Main inference class
│   ├── modular_vibevoice_diffusion_head.py
│   └── modular_vibevoice_text_tokenizer.py
├── processor/               # Audio and text processors
│   └── vibevoice_processor.py
├── schedule/                # Diffusion schedulers
└── scripts/                 # Utility scripts
```

## Installation
The package is automatically installed during Docker image build via:
```dockerfile
COPY vibevoice_src/ /tmp/vibevoice_src/
RUN pip3 install --no-cache-dir /tmp/vibevoice_src/
```

## Dependencies
- torch>=2.0.0
- torchaudio>=2.0.0
- transformers>=4.30.0
- accelerate>=0.20.0
- diffusers>=0.21.0
- librosa>=0.10.0
- soundfile>=0.12.0

## Usage
```python
from vibevoice.modular.modeling_vibevoice_inference import (
    VibeVoiceForConditionalGenerationInference,
)
from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

# Load model
model = VibeVoiceForConditionalGenerationInference.from_pretrained("/models/vibevoice-1.5b")
processor = VibeVoiceProcessor.from_pretrained("/models/vibevoice-1.5b")

# Generate audio
inputs = processor(text=["Hello world"], voice_samples=[voice_data])
outputs = model.generate(**inputs)
```

## License
This package is governed by Microsoft's original VibeVoice license. For internal use only.

## Maintenance
- **DO NOT** modify package code without testing
- **DO** keep this copy in version control for team access
- **DO** document any patches or modifications
- Consider migrating to internal Git server for better versioning
