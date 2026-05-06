#!/usr/bin/env python3
"""
Test script for TTS service - generates a sample MP3 file.
"""

import requests
import json
import time
import sys

TTS_API_URL = "http://localhost:5000"

def wait_for_service(max_wait=120):
    """Wait for TTS service to be ready"""
    print("Waiting for TTS service to start...")
    start_time = time.time()

    while time.time() - start_time < max_wait:
        try:
            response = requests.get(f"{TTS_API_URL}/health", timeout=5)
            if response.status_code == 200:
                health_data = response.json()
                print(f"✅ TTS service is ready!")
                print(f"   Available voices: {health_data['available_voices']}")
                print(f"   Device: {health_data['device']}")
                return True
        except requests.exceptions.RequestException:
            pass

        time.sleep(5)
        elapsed = int(time.time() - start_time)
        print(f"   Still waiting... ({elapsed}s)")

    print("❌ Service did not start within timeout")
    return False

def test_tts_generation():
    """Test TTS generation with a simple text"""
    print("\n🎙️  Testing TTS generation...")

    # Test text (must include "Speaker 0:" prefix)
    test_text = "Speaker 0: Hello! This is a test of the PodForger TTS service using VibeVoice. The system is now operational and ready to generate high-quality speech."

    # Request payload (using single speaker)
    payload = {
        "text": test_text,
        "voice_file": "en-Alice_woman",  # Using one of the available voices
        "language": "en"
    }

    print(f"   Text: \"{test_text}\"")
    print(f"   Voice: {payload['voice_file']}")
    print(f"   Sending request...")

    try:
        response = requests.post(
            f"{TTS_API_URL}/generate",
            json=payload,
            timeout=60  # TTS generation can take time
        )

        if response.status_code == 200:
            print("✅ TTS generation successful!")

            # Parse response
            result = response.json()
            audio_hex = result["audio"]

            # Convert hex to binary
            audio_data = bytes.fromhex(audio_hex)

            # Save to file
            output_file = "test_output.wav"
            with open(output_file, "wb") as f:
                f.write(audio_data)

            print(f"   Output saved to: {output_file}")
            print(f"   File size: {len(audio_data):,} bytes")

            return True
        else:
            print(f"❌ Request failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False

    except requests.exceptions.Timeout:
        print("❌ Request timed out (TTS generation may take longer)")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Main test function"""
    print("="*60)
    print("PodForger TTS Service Test")
    print("="*60)

    # Wait for service
    if not wait_for_service():
        sys.exit(1)

    # Test generation
    if test_tts_generation():
        print("\n✅ All tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Tests failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
