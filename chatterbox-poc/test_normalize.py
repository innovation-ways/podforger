#!/usr/bin/env python3
"""
Test script to diagnose and fix audio normalization issues.

Usage:
    python test_normalize.py <input_audio_file>

This will:
1. Measure the input loudness
2. Try different normalization approaches
3. Output comparison files so you can hear the difference
"""

import subprocess
import sys
import json
from pathlib import Path


def measure_loudness(input_path: str) -> dict:
    """Measure loudness statistics of an audio file."""
    cmd = [
        "ffmpeg",
        "-i", input_path,
        "-af", "loudnorm=print_format=json",
        "-f", "null",
        "-"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    # Parse JSON from stderr
    stderr = result.stderr
    json_start = stderr.rfind('{')
    json_end = stderr.rfind('}') + 1

    if json_start == -1:
        return {"error": "Could not parse loudness"}

    return json.loads(stderr[json_start:json_end])


def apply_filter(input_path: str, output_path: str, filter_str: str, name: str):
    """Apply an FFmpeg filter and measure result."""
    print(f"\n{'='*60}")
    print(f"Applying: {name}")
    print(f"Filter: {filter_str}")
    print(f"Output: {output_path}")

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-af", filter_str,
        output_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"ERROR: {result.stderr[:500]}")
        return

    # Measure output
    stats = measure_loudness(output_path)
    print(f"Result loudness: {stats.get('input_i', 'N/A')} LUFS")
    print(f"True peak: {stats.get('input_tp', 'N/A')} dBTP")


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_normalize.py <input_audio_file>")
        sys.exit(1)

    input_path = sys.argv[1]
    input_file = Path(input_path)

    if not input_file.exists():
        print(f"File not found: {input_path}")
        sys.exit(1)

    output_dir = input_file.parent / "normalized_tests"
    output_dir.mkdir(exist_ok=True)

    print(f"Input file: {input_path}")
    print(f"Output directory: {output_dir}")

    # Measure original
    print("\n" + "="*60)
    print("ORIGINAL FILE LOUDNESS:")
    stats = measure_loudness(input_path)
    print(f"Integrated loudness: {stats.get('input_i', 'N/A')} LUFS")
    print(f"True peak: {stats.get('input_tp', 'N/A')} dBTP")
    print(f"LRA: {stats.get('input_lra', 'N/A')} LU")
    print(f"Threshold: {stats.get('input_thresh', 'N/A')} LUFS")

    # Test 1: Simple loudnorm
    apply_filter(
        input_path,
        str(output_dir / "01_loudnorm.wav"),
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        "Standard loudnorm (-16 LUFS)"
    )

    # Test 2: dynaudnorm with short frame (for speaker changes)
    apply_filter(
        input_path,
        str(output_dir / "02_dynaudnorm_short.wav"),
        "dynaudnorm=framelen=0.1:gausssize=3:peak=0.95:maxgain=15",
        "Dynamic normalization (100ms frames, aggressive)"
    )

    # Test 3: dynaudnorm with very short frame
    apply_filter(
        input_path,
        str(output_dir / "03_dynaudnorm_veryshort.wav"),
        "dynaudnorm=framelen=0.05:gausssize=3:peak=0.95:maxgain=20",
        "Dynamic normalization (50ms frames, very aggressive)"
    )

    # Test 4: speechnorm only
    apply_filter(
        input_path,
        str(output_dir / "04_speechnorm.wav"),
        "speechnorm=p=0.95:e=0:c=20:t=0.01:r=15:f=10",
        "Speech normalization (very aggressive)"
    )

    # Test 5: Compressor only (broadcast style)
    apply_filter(
        input_path,
        str(output_dir / "05_compressor.wav"),
        "acompressor=threshold=-20dB:ratio=8:attack=5:release=50:makeup=6dB",
        "Heavy compression (8:1 ratio)"
    )

    # Test 6: Combined chain
    apply_filter(
        input_path,
        str(output_dir / "06_combined.wav"),
        "dynaudnorm=framelen=0.1:gausssize=3:peak=0.95:maxgain=15,speechnorm=p=0.95:e=0:c=15:r=12:f=8,loudnorm=I=-16:TP=-1.5",
        "Combined: dynaudnorm + speechnorm + loudnorm"
    )

    # Test 7: Volume leveler approach
    apply_filter(
        input_path,
        str(output_dir / "07_leveler.wav"),
        "agate=threshold=-40dB:ratio=2:attack=5:release=50,dynaudnorm=framelen=0.1:maxgain=20,alimiter=limit=0.95",
        "Gate + dynaudnorm + limiter"
    )

    print("\n" + "="*60)
    print("DONE! Compare the files in:")
    print(f"  {output_dir}")
    print("\nListen to each and see which sounds most balanced.")
    print("The file numbers correspond to different approaches.")


if __name__ == "__main__":
    main()
