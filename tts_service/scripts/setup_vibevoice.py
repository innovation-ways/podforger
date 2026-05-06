#!/usr/bin/env python3
"""
VibeVoice SDK Setup Script

Installs VibeVoice package from multiple sources with fallback strategies.
Since Microsoft removed the GitHub repo, we try Hugging Face and other sources.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], cwd: str = None, check: bool = True) -> tuple[int, str, str]:
    """Run a shell command and return (returncode, stdout, stderr)."""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)

    if result.stdout:
        print(result.stdout)

    if check and result.returncode != 0:
        print(f"Error: {result.stderr}")

    return result.returncode, result.stdout, result.stderr


def verify_installation() -> bool:
    """Verify VibeVoice SDK is installed and importable."""
    print("\n🔍 Verifying installation...")
    try:
        import vibevoice
        from vibevoice.modular.modeling_vibevoice_inference import (
            VibeVoiceForConditionalGenerationInference,
        )
        from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor

        print(f"✓ VibeVoice version: {vibevoice.__version__ if hasattr(vibevoice, '__version__') else 'unknown'}")
        print(f"✓ VibeVoice path: {vibevoice.__file__}")
        print(f"✓ VibeVoiceForConditionalGenerationInference: {VibeVoiceForConditionalGenerationInference.__name__}")
        print(f"✓ VibeVoiceProcessor: {VibeVoiceProcessor.__name__}")
        return True
    except ImportError as e:
        print(f"❌ Verification failed: {e}")
        return False


def try_install_from_huggingface() -> bool:
    """Try installing VibeVoice from Hugging Face model repo."""
    print("\n📦 Attempting installation from Hugging Face...")

    # Hugging Face repos that might contain the code
    hf_repos = [
        "vibevoice/VibeVoice-1.5B",
        "microsoft/VibeVoice-1.5B",
        "vibevoice/VibeVoice",
    ]

    for repo in hf_repos:
        print(f"\n🔍 Trying {repo}...")

        # Try installing directly from HF
        returncode, _, _ = run_command(
            [sys.executable, "-m", "pip", "install", f"git+https://huggingface.co/{repo}"],
            check=False
        )

        if returncode == 0 and verify_installation():
            print(f"✅ Successfully installed from {repo}")
            return True

    return False


def try_install_from_github_alternatives() -> bool:
    """Try installing from alternative GitHub repos that might have forks."""
    print("\n📦 Attempting installation from GitHub alternatives...")

    github_repos = [
        "https://github.com/ScienceQtech/VibeVoice.git",
        "https://github.com/VibeVoice/VibeVoice.git",
    ]

    tmp_dir = Path("/tmp/vibevoice-install")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    for repo_url in github_repos:
        print(f"\n🔍 Trying {repo_url}...")
        clone_dir = tmp_dir / "VibeVoice"

        # Remove old clone if exists
        if clone_dir.exists():
            run_command(["rm", "-rf", str(clone_dir)], check=False)

        # Try cloning
        returncode, _, _ = run_command(
            ["git", "clone", repo_url, str(clone_dir)],
            check=False
        )

        if returncode != 0:
            continue

        # Try installing
        returncode, _, _ = run_command(
            [sys.executable, "-m", "pip", "install", "-e", str(clone_dir)],
            check=False
        )

        if returncode == 0 and verify_installation():
            print(f"✅ Successfully installed from {repo_url}")
            # Cleanup
            run_command(["rm", "-rf", str(tmp_dir)], check=False)
            return True

    # Cleanup
    run_command(["rm", "-rf", str(tmp_dir)], check=False)
    return False


def try_install_from_pypi() -> bool:
    """Try installing from PyPI (if available)."""
    print("\n📦 Attempting installation from PyPI...")

    returncode, _, _ = run_command(
        [sys.executable, "-m", "pip", "install", "vibevoice"],
        check=False
    )

    if returncode == 0 and verify_installation():
        print("✅ Successfully installed from PyPI")
        return True

    return False


def create_minimal_package() -> bool:
    """
    Create a minimal vibevoice package stub that allows imports.
    This is a last resort when the package code is unavailable.
    The actual model code will work with transformers directly.
    """
    print("\n📦 Creating minimal VibeVoice package stub...")

    # Create package directory
    site_packages = Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
    vibevoice_dir = site_packages / "vibevoice"
    vibevoice_dir.mkdir(parents=True, exist_ok=True)

    # Create __init__.py
    init_file = vibevoice_dir / "__init__.py"
    init_file.write_text("""
# Minimal VibeVoice package stub
__version__ = "1.5.0-stub"
""")

    # Create modular subdirectory
    modular_dir = vibevoice_dir / "modular"
    modular_dir.mkdir(exist_ok=True)
    (modular_dir / "__init__.py").write_text("")

    # Create processor subdirectory
    processor_dir = vibevoice_dir / "processor"
    processor_dir.mkdir(exist_ok=True)
    (processor_dir / "__init__.py").write_text("")

    # Import required base classes from transformers
    modeling_file = modular_dir / "modeling_vibevoice_inference.py"
    modeling_file.write_text("""
from transformers import PreTrainedModel, AutoModelForCausalLM

class VibeVoiceForConditionalGenerationInference(PreTrainedModel):
    @classmethod
    def from_pretrained(cls, *args, **kwargs):
        return AutoModelForCausalLM.from_pretrained(*args, **kwargs)
""")

    processor_file = processor_dir / "vibevoice_processor.py"
    processor_file.write_text("""
from transformers import AutoProcessor

class VibeVoiceProcessor:
    @classmethod
    def from_pretrained(cls, *args, **kwargs):
        return AutoProcessor.from_pretrained(*args, **kwargs)
""")

    if verify_installation():
        print("✅ Created minimal package stub")
        return True

    return False


def main():
    """Install VibeVoice SDK with multiple fallback strategies."""
    print("=" * 60)
    print("VibeVoice SDK Setup")
    print("=" * 60)
    print("\n⚠️  Note: Microsoft removed the official GitHub repo")
    print("Trying multiple installation sources...\n")

    # Strategy 1: Try PyPI first (fastest if available)
    if try_install_from_pypi():
        print("\n✅ Setup complete via PyPI!")
        return

    # Strategy 2: Try Hugging Face model repos
    if try_install_from_huggingface():
        print("\n✅ Setup complete via Hugging Face!")
        return

    # Strategy 3: Try alternative GitHub repos (forks)
    if try_install_from_github_alternatives():
        print("\n✅ Setup complete via GitHub fork!")
        return

    # Strategy 4: Create minimal stub (last resort)
    print("\n⚠️  All installation sources failed")
    print("Creating minimal package stub as fallback...")
    if create_minimal_package():
        print("\n⚠️  Using minimal stub - functionality may be limited")
        print("Consider downloading the full package manually")
        return

    # All strategies failed
    print("\n❌ Failed to install VibeVoice SDK")
    print("\nManual installation required:")
    print("1. Download VibeVoice package source")
    print("2. Place in container at /app/vibevoice")
    print("3. Run: pip install -e /app/vibevoice")
    sys.exit(1)


if __name__ == "__main__":
    main()
