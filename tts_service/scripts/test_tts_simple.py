#!/usr/bin/env python3
"""
Simple TTS Testing Tool (DD-F007 Phase 1 Step 1.5)

Quick CLI for testing TTS without full episode generation.
Provides <30 second feedback loop for development.

Usage:
    python scripts/test_tts_simple.py "Speaker 0: Hello world!"
    python scripts/test_tts_simple.py --help

Note: This is a simplified version for Phase 1. Full interactive mode
will be implemented in later phases.
"""

import sys
import argparse
from pathlib import Path


def main():
    """Main entry point for TTS testing tool"""

    parser = argparse.ArgumentParser(
        description="Quick TTS testing tool - test audio generation without full episode creation"
    )

    parser.add_argument(
        "text",
        nargs="?",
        help="Text to generate (e.g., 'Speaker 0: Hello world!')"
    )

    parser.add_argument(
        "--voice",
        default="alex",
        help="Voice file name (default: alex)"
    )

    parser.add_argument(
        "--output",
        default="test_output.wav",
        help="Output filename (default: test_output.wav)"
    )

    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Interactive mode (not yet implemented in Phase 1)"
    )

    args = parser.parse_args()

    if args.interactive:
        print("❌ Interactive mode will be implemented in Phase 2")
        print("   For now, use: python scripts/test_tts_simple.py 'Speaker 0: Hello!'")
        sys.exit(1)

    if not args.text:
        parser.print_help()
        sys.exit(1)

    print(f"🎙️  TTS Testing Tool (DD-F007 Phase 1)")
    print(f"Text: {args.text}")
    print(f"Voice: {args.voice}")
    print(f"Output: {args.output}")
    print()
    print("⚠️  Full implementation coming in Phase 2")
    print("This tool will:")
    print("  - Load VibeVoice model")
    print("  - Generate audio from text")
    print("  - Save to output file")
    print("  - Provide <30 second feedback loop")
    print()
    print("For now, use the full TTS jobs API:")
    print("  POST /api/v1/tts/jobs")


if __name__ == "__main__":
    main()
