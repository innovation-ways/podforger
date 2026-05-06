#!/usr/bin/env python3
"""Debug script to identify what's causing Edge TTS failures."""

import asyncio
import edge_tts
from pathlib import Path

OUTPUT_DIR = Path("./debug_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# The sample texts from the main script
SAMPLE_TEXTS = {
    "expert": """
Welcome to today's deep dive. I'm going to walk you through the latest research
and help you understand what the evidence actually shows. There's a lot of
misinformation out there, so let's separate fact from fiction and get to the
heart of what really matters here. The data tells an interesting story.
""",

    "enthusiast": """
Oh, I am so excited to share this with you today! This is one of those topics
that I just can't stop thinking about. There's so much happening right now,
and I think you're really going to love what we're about to explore together.
Let's jump right in because I can barely contain my enthusiasm!
""",

    "storyteller": """
Let me tell you a story. It begins, as many great stories do, with an unexpected
discovery. Picture this: a quiet morning, an ordinary person, and a moment that
would change everything. What happened next reveals something profound about
who we are and what we're capable of becoming.
""",

    "skeptic": """
Now, hold on a moment. Before we accept this at face value, let's ask some
important questions. What's the evidence? Who benefits from this narrative?
I've seen too many claims fall apart under scrutiny. Let's dig deeper and
examine what's really going on beneath the surface here.
""",

    "relatable": """
You know, I've been thinking about this a lot lately, and I bet you have too.
It's one of those things that affects all of us in some way. I don't have all
the answers, but I've learned a few things along the way that might help.
Let's figure this out together, shall we?
""",
}

SIMPLE_TEXT = "Hello, this is a simple test of the voice synthesis system. One two three."

async def test_voice_with_text(voice: str, text: str, label: str) -> bool:
    """Test a voice with specific text."""
    output_file = OUTPUT_DIR / f"{label}.mp3"
    try:
        comm = edge_tts.Communicate(text.strip(), voice)
        await comm.save(str(output_file))
        size = output_file.stat().st_size
        if size > 1000:
            print(f"  [OK] {label} ({size} bytes)")
            return True
        else:
            print(f"  [FAIL] {label} - file too small ({size} bytes)")
            return False
    except Exception as e:
        print(f"  [FAIL] {label} - {e}")
        return False

async def main():
    print("=" * 60)
    print("Edge TTS Debug Script")
    print("=" * 60)

    # Test 1: Simple text with different voices
    print("\n[TEST 1] Simple text with different voices:")
    voices = ["en-US-JennyNeural", "en-US-GuyNeural", "en-US-AriaNeural", "en-US-DavisNeural"]
    for voice in voices:
        await test_voice_with_text(voice, SIMPLE_TEXT, f"simple_{voice}")
        await asyncio.sleep(0.3)

    # Test 2: Each archetype text with JennyNeural
    print("\n[TEST 2] Each archetype text with en-US-JennyNeural:")
    voice = "en-US-JennyNeural"
    for archetype, text in SAMPLE_TEXTS.items():
        await test_voice_with_text(voice, text, f"archetype_{archetype}")
        await asyncio.sleep(0.3)

    # Test 3: Enthusiast text with different voices
    print("\n[TEST 3] Enthusiast text with different voices:")
    text = SAMPLE_TEXTS["enthusiast"]
    for voice in voices:
        await test_voice_with_text(voice, text, f"enthusiast_{voice}")
        await asyncio.sleep(0.3)

    # Test 4: Relatable text with different voices
    print("\n[TEST 4] Relatable text with different voices:")
    text = SAMPLE_TEXTS["relatable"]
    for voice in voices:
        await test_voice_with_text(voice, text, f"relatable_{voice}")
        await asyncio.sleep(0.3)

    print("\n" + "=" * 60)
    print(f"Debug files saved to: {OUTPUT_DIR.absolute()}")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
