#!/usr/bin/env python3
"""
Convert WAV to MP3 using pydub library
"""

from pydub import AudioSegment
import sys

def convert_wav_to_mp3(wav_file, mp3_file):
    """Convert WAV to MP3"""
    print(f"Converting {wav_file} to {mp3_file}...")

    try:
        # Load WAV file
        audio = AudioSegment.from_wav(wav_file)

        # Export as MP3
        audio.export(mp3_file, format="mp3", bitrate="192k")

        print(f"✅ Conversion successful!")
        print(f"   Output: {mp3_file}")

        # Get file info
        duration_seconds = len(audio) / 1000.0
        print(f"   Duration: {duration_seconds:.2f} seconds")

        import os
        mp3_size = os.path.getsize(mp3_file)
        print(f"   Size: {mp3_size:,} bytes ({mp3_size / 1024:.1f} KB)")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    convert_wav_to_mp3("test_output.wav", "test_output.mp3")
