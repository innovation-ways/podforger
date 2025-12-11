#!/usr/bin/env python3
"""
Test script for audio normalization using FFmpeg 4.x compatible filters.

Usage:
    python test_normalize_v2.py <input_audio_file>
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
        print(f"ERROR: Filter failed")
        return False

    stats = measure_loudness(output_path)
    print(f"Result loudness: {stats.get('input_i', 'N/A')} LUFS")
    print(f"True peak: {stats.get('input_tp', 'N/A')} dBTP")
    return True


def two_pass_loudnorm(input_path: str, output_path: str, target_lufs: float = -16.0):
    """Apply two-pass loudnorm for accurate normalization."""
    print(f"\n{'='*60}")
    print(f"Applying: Two-pass loudnorm (target: {target_lufs} LUFS)")

    # Pass 1: Measure
    measure_cmd = [
        "ffmpeg",
        "-i", input_path,
        "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:print_format=json",
        "-f", "null",
        "-"
    ]

    result = subprocess.run(measure_cmd, capture_output=True, text=True)

    # Parse measured values
    stderr = result.stderr
    json_start = stderr.rfind('{')
    json_end = stderr.rfind('}') + 1

    if json_start == -1:
        print("ERROR: Could not measure loudness")
        return False

    stats = json.loads(stderr[json_start:json_end])

    measured_i = stats.get("input_i", -16)
    measured_tp = stats.get("input_tp", -1.5)
    measured_lra = stats.get("input_lra", 11)
    measured_thresh = stats.get("input_thresh", -26)
    target_offset = stats.get("target_offset", 0)

    print(f"Measured: I={measured_i}, TP={measured_tp}, LRA={measured_lra}")
    print(f"Target offset: {target_offset}")

    # Pass 2: Apply with measured values
    normalize_cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-af", (
            f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:"
            f"measured_I={measured_i}:"
            f"measured_TP={measured_tp}:"
            f"measured_LRA={measured_lra}:"
            f"measured_thresh={measured_thresh}:"
            f"offset={target_offset}:"
            f"linear=true"
        ),
        output_path
    ]

    result = subprocess.run(normalize_cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"ERROR: {result.stderr[:200]}")
        return False

    # Verify
    final_stats = measure_loudness(output_path)
    print(f"Final loudness: {final_stats.get('input_i', 'N/A')} LUFS")
    print(f"Final true peak: {final_stats.get('input_tp', 'N/A')} dBTP")
    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_normalize_v2.py <input_audio_file>")
        sys.exit(1)

    input_path = sys.argv[1]
    input_file = Path(input_path)

    if not input_file.exists():
        print(f"File not found: {input_path}")
        sys.exit(1)

    output_dir = Path("/tmp/normalized_tests")
    output_dir.mkdir(exist_ok=True)

    print(f"Input file: {input_path}")
    print(f"Output directory: {output_dir}")

    # Measure original
    print("\n" + "="*60)
    print("ORIGINAL FILE LOUDNESS:")
    stats = measure_loudness(input_path)
    original_lufs = float(stats.get('input_i', -20))
    print(f"Integrated loudness: {stats.get('input_i', 'N/A')} LUFS")
    print(f"True peak: {stats.get('input_tp', 'N/A')} dBTP")
    print(f"LRA (loudness range): {stats.get('input_lra', 'N/A')} LU")

    # Test 1: Two-pass loudnorm (most accurate)
    two_pass_loudnorm(
        input_path,
        str(output_dir / "01_twopass_loudnorm.wav"),
        target_lufs=-16.0
    )

    # Test 2: Simple volume gain to reach -16 LUFS
    gain_needed = -16.0 - original_lufs
    apply_filter(
        input_path,
        str(output_dir / "02_volume_gain.wav"),
        f"volume={gain_needed}dB",
        f"Simple volume gain ({gain_needed:.1f}dB to reach -16 LUFS)"
    )

    # Test 3: Heavy compressor (works in FFmpeg 4.x)
    apply_filter(
        input_path,
        str(output_dir / "03_heavy_compressor.wav"),
        "acompressor=threshold=-25dB:ratio=10:attack=3:release=50:makeup=8dB",
        "Heavy compressor (10:1 ratio, -25dB threshold)"
    )

    # Test 4: Compressor + limiter
    apply_filter(
        input_path,
        str(output_dir / "04_compressor_limiter.wav"),
        "acompressor=threshold=-25dB:ratio=10:attack=3:release=50:makeup=10dB,alimiter=limit=0.95:attack=3:release=20",
        "Heavy compressor + hard limiter"
    )

    # Test 5: Volume normalize + compressor
    apply_filter(
        input_path,
        str(output_dir / "05_volnorm_compressor.wav"),
        f"volume={gain_needed}dB,acompressor=threshold=-20dB:ratio=8:attack=5:release=50:makeup=4dB",
        "Volume normalize + compressor"
    )

    # Test 6: Compressor + loudnorm
    apply_filter(
        input_path,
        str(output_dir / "06_compressor_loudnorm.wav"),
        "acompressor=threshold=-25dB:ratio=8:attack=5:release=50:makeup=6dB,loudnorm=I=-16:TP=-1.5:LRA=11",
        "Compressor THEN loudnorm"
    )

    # Test 7: Very aggressive compressor
    apply_filter(
        input_path,
        str(output_dir / "07_extreme_compressor.wav"),
        "acompressor=threshold=-30dB:ratio=20:attack=1:release=30:makeup=12dB,alimiter=limit=0.9",
        "Extreme compressor (20:1 ratio) + limiter"
    )

    # Test 8: Highpass + compressor (remove rumble, then compress)
    apply_filter(
        input_path,
        str(output_dir / "08_highpass_compressor.wav"),
        "highpass=f=80,acompressor=threshold=-25dB:ratio=10:attack=3:release=50:makeup=10dB,alimiter=limit=0.95",
        "Highpass 80Hz + heavy compressor + limiter"
    )

    print("\n" + "="*60)
    print("DONE! Compare the files in:")
    print(f"  {output_dir}")
    print("\nCopy them out with:")
    print("  docker cp chatterbox-poc:/tmp/normalized_tests ./normalized_tests")
    print("\nListen to each and tell me which sounds most balanced!")


if __name__ == "__main__":
    main()
