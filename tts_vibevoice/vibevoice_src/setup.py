"""
VibeVoice TTS Package Setup

Minimal setup.py for local installation of VibeVoice package.
Extracted from working POC container.
"""

from setuptools import setup, find_packages

setup(
    name="vibevoice",
    version="1.5.0+local",  # PEP 440 compliant local version identifier
    description="VibeVoice TTS Engine (Local Copy)",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "torch>=2.0.0",
        "torchaudio>=2.0.0",
        "transformers>=4.30.0",
        "accelerate>=0.20.0",
        "diffusers>=0.21.0",
        "librosa>=0.10.0",
        "soundfile>=0.12.0",
        "numpy>=1.24.0",
    ],
    include_package_data=True,
)
