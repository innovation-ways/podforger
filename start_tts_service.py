#!/usr/bin/env python3
"""
VibeVoice TTS Service Launcher

Starts the TTS service on localhost:5055 with models from backend/app/models
"""

import os
import sys
from pathlib import Path

# Set up paths
PROJECT_ROOT = Path(__file__).parent
POC_DIR = PROJECT_ROOT / "output"
BACKEND_MODELS_DIR = PROJECT_ROOT / "backend" / "app" / "models"
VOICES_DIR = POC_DIR / "voices"
OUTPUT_DIR = POC_DIR / "output"

# Add POC app to Python path so we can import it
sys.path.insert(0, str(POC_DIR))

# Set environment variables for the TTS service
os.environ["DEFAULT_MODEL"] = "vibevoice-1.5b"  # Use the smaller model by default
os.environ["ALLOW_MULTI_MODEL"] = "YES"  # Allow switching between models
os.environ["NB_MODELS_IN_PARALLEL"] = "1"  # Only keep 1 model in memory at a time
os.environ["HOST"] = "0.0.0.0"
os.environ["PORT"] = "5055"
os.environ["LOG_LEVEL"] = "INFO"

# Override model/voices/output paths via monkey-patching before importing
import app.services.vibevoice_service as vv_service_module

# Update the module-level paths
vv_service_module.MODELS_DIR = BACKEND_MODELS_DIR
vv_service_module.VOICES_DIR = VOICES_DIR
vv_service_module.OUTPUT_DIR = OUTPUT_DIR

print("=" * 80)
print("🎙️  PodForger VibeVoice TTS Service Launcher")
print("=" * 80)
print(f"📦 Models directory:  {BACKEND_MODELS_DIR}")
print(f"🎭 Voices directory:  {VOICES_DIR}")
print(f"📁 Output directory:  {OUTPUT_DIR}")
print(f"🌐 Listening on:      http://0.0.0.0:5055")
print(f"🖥️  GPU:               CUDA (RTX 5080)")
print(f"📊 Default model:     vibevoice-1.5b")
print(f"🔧 Multi-model:       ENABLED (1 model in memory)")
print("=" * 80)

# Verify paths exist
if not BACKEND_MODELS_DIR.exists():
    print(f"❌ ERROR: Models directory not found: {BACKEND_MODELS_DIR}")
    sys.exit(1)

if not VOICES_DIR.exists():
    print(f"⚠️  WARNING: Voices directory not found: {VOICES_DIR}")
    print("   Voice cloning may not work without voice samples")

# Ensure output directory exists
OUTPUT_DIR.mkdir(exist_ok=True, parents=True)

# Import and run the FastAPI app
import uvicorn

print("\n🚀 Starting TTS service...")
print("   Press Ctrl+C to stop\n")

uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=5055,
    log_level="info",
    reload=False,
    workers=1,
)
