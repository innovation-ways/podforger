#!/usr/bin/env python3
"""
Generate TTS voice reference samples for all 55 PodForger casters using Edge TTS.

Usage:
    pip install edge-tts pydub
    sudo apt install ffmpeg  # Required for WAV conversion
    python generate_voice_samples.py

Options:
    --list-voices    List all available Edge TTS voices
    --force          Regenerate all files even if they exist
    --debug          Run in debug mode with verbose output

Output:
    Creates files in ./voice_samples/ directory:
    - {name}.mp3  - Original audio from Edge TTS
    - {name}.wav  - Converted to 24kHz mono 16-bit WAV (for TTS models)
    - {name}.txt  - Transcript text file
"""

import asyncio
import re
from pathlib import Path

try:
    import edge_tts
except ImportError:
    print("Error: edge-tts not installed. Run: pip install edge-tts")
    exit(1)

import shutil

# Check for pydub and ffmpeg
PYDUB_AVAILABLE = False
FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None

try:
    from pydub import AudioSegment
    if FFMPEG_AVAILABLE:
        PYDUB_AVAILABLE = True
    else:
        print("Warning: ffmpeg not found. WAV conversion disabled.")
        print("Install with: sudo apt install ffmpeg")
        print()
except ImportError:
    print("Warning: pydub not installed. WAV conversion disabled.")
    print("Install with: pip install pydub")
    if not FFMPEG_AVAILABLE:
        print("Also requires ffmpeg: sudo apt install ffmpeg")
    print()

OUTPUT_DIR = Path("./voice_samples")

# Configuration
MAX_RETRIES = 3
BASE_DELAY = 1.0  # Base delay between requests

# Use only the most reliable voices - one per gender
# These are the default voices and most stable
PRIMARY_FEMALE_VOICE = "en-US-JennyNeural"
PRIMARY_MALE_VOICE = "en-US-GuyNeural"

# Backup voices if primary fails
BACKUP_FEMALE_VOICES = ["en-US-AriaNeural", "en-GB-SoniaNeural", "en-AU-NatashaNeural"]
BACKUP_MALE_VOICES = ["en-US-DavisNeural", "en-GB-RyanNeural", "en-AU-WilliamNeural"]

# All 55 Casters
CASTERS = [
    # Society & Culture (3F, 2M)
    ("society-culture", "Dr. Nadia Hollister", "F", "expert"),
    ("society-culture", "Dante Okafor", "M", "enthusiast"),
    ("society-culture", "Evelyn Brightwell", "F", "storyteller"),
    ("society-culture", "Simon Kravitz", "M", "skeptic"),
    ("society-culture", "Aaliyah Winters", "F", "relatable"),
    # Health & Wellness (2F, 3M)
    ("health-wellness", "Dr. Leah Thornwood", "F", "expert"),
    ("health-wellness", "Marcus Delgado", "M", "enthusiast"),
    ("health-wellness", "Julian Vance", "M", "storyteller"),
    ("health-wellness", "Dr. Kwame Asante", "M", "skeptic"),
    ("health-wellness", "Yuki Tanaka", "F", "relatable"),
    # Science & Discovery (3F, 2M)
    ("science-discovery", "Dr. Samira Hadid", "F", "expert"),
    ("science-discovery", "Dr. Claire Fontaine", "F", "enthusiast"),
    ("science-discovery", "Prof. Graham Whitfield", "M", "storyteller"),
    ("science-discovery", "Dr. Priya Venkatesh", "F", "skeptic"),
    ("science-discovery", "Benji Nakamura", "M", "relatable"),
    # History & Ideas (2F, 3M)
    ("history-ideas", "Prof. Edmund Carlisle", "M", "expert"),
    ("history-ideas", "Valentina Rosetti", "F", "enthusiast"),
    ("history-ideas", "Dr. Rupert Ashford", "M", "storyteller"),
    ("history-ideas", "Dr. Helena Vargas", "F", "skeptic"),
    ("history-ideas", "Theo Callahan", "M", "relatable"),
    # Business & Career (3F, 2M)
    ("business-career", "Victoria Langford", "F", "expert"),
    ("business-career", "Derek Sutherland", "M", "enthusiast"),
    ("business-career", "Jennifer Marlowe", "F", "storyteller"),
    ("business-career", "Richard Takahashi", "M", "skeptic"),
    ("business-career", "Samira Greene", "F", "relatable"),
    # Finance & Investing (2F, 3M)
    ("finance-investing", "Christopher Blackwood", "M", "expert"),
    ("finance-investing", "Monique Torres", "F", "enthusiast"),
    ("finance-investing", "Robert Kimura", "M", "storyteller"),
    ("finance-investing", "Patricia Ng", "F", "skeptic"),
    ("finance-investing", "Andrew Calloway", "M", "relatable"),
    # Technology & AI (3F, 2M)
    ("technology-ai", "Dr. Sophia Lindqvist", "F", "expert"),
    ("technology-ai", "Kevin Okonkwo", "M", "enthusiast"),
    ("technology-ai", "Amanda Chu", "F", "storyteller"),
    ("technology-ai", "Dr. Nathan Reeves", "M", "skeptic"),
    ("technology-ai", "Maria Solano", "F", "relatable"),
    # Lifestyle & Hobbies (2F, 3M)
    ("lifestyle-hobbies", "James Aldridge", "M", "expert"),
    ("lifestyle-hobbies", "Olivia Dumont", "F", "enthusiast"),
    ("lifestyle-hobbies", "Robert Pemberton", "M", "storyteller"),
    ("lifestyle-hobbies", "Chef Matteo Bianchi", "M", "skeptic"),
    ("lifestyle-hobbies", "Emily Hartwell", "F", "relatable"),
    # Parenting & Family (3F, 2M)
    ("parenting-family", "Dr. Rachel Okonkwo", "F", "expert"),
    ("parenting-family", "Carlos Fuentes", "M", "enthusiast"),
    ("parenting-family", "Michelle Brennan", "F", "storyteller"),
    ("parenting-family", "Dr. David Thornwood", "M", "skeptic"),
    ("parenting-family", "Amanda Fairchild", "F", "relatable"),
    # Arts & Creativity (2F, 3M)
    ("arts-creativity", "Prof. Isabella Marchetti", "F", "expert"),
    ("arts-creativity", "Marcus Kingsley", "M", "enthusiast"),
    ("arts-creativity", "Jonathan Mercer", "M", "storyteller"),
    ("arts-creativity", "Dr. Serena Liang", "F", "skeptic"),
    ("arts-creativity", "Christopher Webb", "M", "relatable"),
    # News & Current Events (3F, 2M)
    ("news-current-events", "Margaret Ashford", "F", "expert"),
    ("news-current-events", "James Morales", "M", "enthusiast"),
    ("news-current-events", "Dr. Amira Khalil", "F", "storyteller"),
    ("news-current-events", "Michael Stern", "M", "skeptic"),
    ("news-current-events", "Sophie Castillo", "F", "relatable"),
]

# Sample texts - using simpler, shorter texts to avoid any API issues
SAMPLE_TEXTS = {
    "expert": (
        "Welcome to today's deep dive. I'll walk you through the latest research "
        "and help you understand what the evidence shows. Let's separate fact from "
        "fiction and get to the heart of what matters. The data tells an interesting story."
    ),
    "enthusiast": (
        "I'm so excited to share this with you today. This is one of those topics "
        "I can't stop thinking about. There's so much happening right now, and I think "
        "you're going to love what we're about to explore together. Let's jump right in."
    ),
    "storyteller": (
        "Let me tell you a story. It begins with an unexpected discovery. Picture this: "
        "a quiet morning, an ordinary person, and a moment that would change everything. "
        "What happened next reveals something profound about who we are."
    ),
    "skeptic": (
        "Now hold on a moment. Before we accept this at face value, let's ask some "
        "important questions. What's the evidence? Who benefits from this narrative? "
        "I've seen too many claims fall apart under scrutiny. Let's dig deeper."
    ),
    "relatable": (
        "You know, I've been thinking about this a lot lately, and I bet you have too. "
        "It's one of those things that affects all of us. I don't have all the answers, "
        "but I've learned a few things along the way that might help."
    ),
}


def sanitize_filename(name: str) -> str:
    """Convert caster name to filename format."""
    name = name.lower()
    name = re.sub(r'^(dr\.|prof\.|chef)\s*', '', name)
    name = re.sub(r'[^a-z0-9]+', '_', name)
    return name.strip('_')


def get_output_path(area_slug: str, name: str) -> Path:
    """Get the output file path for a caster."""
    name_slug = sanitize_filename(name)
    return OUTPUT_DIR / f"{area_slug}_{name_slug}.mp3"


async def generate_audio(voice: str, text: str, output_path: Path) -> bool:
    """Generate audio using edge-tts and convert to WAV."""
    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))

        # Verify file exists and has content
        if output_path.exists() and output_path.stat().st_size > 1000:
            # Save the transcript text file alongside the audio
            txt_path = output_path.with_suffix('.txt')
            txt_path.write_text(text, encoding='utf-8')

            # Convert to WAV at 24kHz (required by some TTS models)
            if PYDUB_AVAILABLE:
                wav_path = output_path.with_suffix('.wav')
                audio = AudioSegment.from_mp3(str(output_path))
                # Set sample rate to 24kHz, mono, 16-bit
                audio = audio.set_frame_rate(24000).set_channels(1).set_sample_width(2)
                audio.export(str(wav_path), format="wav")

            return True
        return False
    except Exception:
        return False


async def generate_with_fallback(
    gender: str,
    text: str,
    output_path: Path,
    caster_name: str,
    debug: bool = False
) -> bool:
    """Try primary voice, then backups if it fails."""

    primary = PRIMARY_FEMALE_VOICE if gender == "F" else PRIMARY_MALE_VOICE
    backups = BACKUP_FEMALE_VOICES if gender == "F" else BACKUP_MALE_VOICES

    all_voices = [primary] + backups

    for voice in all_voices:
        for attempt in range(MAX_RETRIES):
            if debug:
                print(f"    Trying {voice} (attempt {attempt + 1})...")

            success = await generate_audio(voice, text, output_path)

            if success:
                print(f"  [OK] {caster_name} -> {output_path.name} ({voice})")
                return True

            # Wait before retry
            await asyncio.sleep(BASE_DELAY * (attempt + 1))

        if debug:
            print(f"    {voice} failed after {MAX_RETRIES} attempts, trying next...")

    print(f"  [FAILED] {caster_name} - all voices failed")
    return False


async def generate_all_samples(force: bool = False, debug: bool = False):
    """Generate voice samples for all casters."""

    OUTPUT_DIR.mkdir(exist_ok=True)

    print("=" * 70)
    print("PodForger Voice Sample Generator")
    print("=" * 70)
    print(f"Output directory: {OUTPUT_DIR.absolute()}")
    print(f"Total casters: {len(CASTERS)}")
    print(f"Force regenerate: {force}")
    print(f"Debug mode: {debug}")
    print(f"WAV conversion: {'enabled (24kHz mono 16-bit)' if PYDUB_AVAILABLE else 'DISABLED - install pydub + ffmpeg'}")
    print()

    success_count = 0
    skip_count = 0
    fail_count = 0

    current_area = None

    for area_slug, name, gender, archetype in CASTERS:
        output_path = get_output_path(area_slug, name)

        # Print area header
        if area_slug != current_area:
            current_area = area_slug
            print(f"\n[{area_slug.upper()}]")

        # Skip existing files unless force (check mp3, txt, and wav exist)
        txt_path = output_path.with_suffix('.txt')
        wav_path = output_path.with_suffix('.wav')
        all_files_exist = (
            output_path.exists() and output_path.stat().st_size > 1000
            and txt_path.exists()
            and (wav_path.exists() if PYDUB_AVAILABLE else True)
        )
        if not force and all_files_exist:
            print(f"  [SKIP] {name} (already exists)")
            skip_count += 1
            continue

        text = SAMPLE_TEXTS[archetype]

        # Small delay between requests
        await asyncio.sleep(0.3)

        if await generate_with_fallback(gender, text, output_path, name, debug):
            success_count += 1
        else:
            fail_count += 1

    # Summary
    print("\n" + "=" * 70)
    print("GENERATION COMPLETE")
    print("=" * 70)
    print(f"Success: {success_count}")
    print(f"Skipped: {skip_count}")
    print(f"Failed: {fail_count}")

    mp3_count = len(list(OUTPUT_DIR.glob("*.mp3")))
    wav_count = len(list(OUTPUT_DIR.glob("*.wav")))
    txt_count = len(list(OUTPUT_DIR.glob("*.txt")))
    print(f"\nTotal files: {mp3_count} .mp3, {wav_count} .wav, {txt_count} .txt")

    if mp3_count == 55 and txt_count == 55:
        if PYDUB_AVAILABLE and wav_count == 55:
            print("\n[SUCCESS] All 55 voice samples generated! (mp3 + wav + txt)")
        elif not PYDUB_AVAILABLE:
            print("\n[SUCCESS] All 55 voice samples generated! (mp3 + txt)")
            print("[INFO] Install pydub + ffmpeg to also generate WAV files")
        else:
            print(f"\n[WARNING] WAV files incomplete: {wav_count}/55")


async def list_voices():
    """List available Edge TTS voices."""
    print("Available Edge TTS English voices:\n")
    voices = await edge_tts.list_voices()

    en_voices = [v for v in voices if v["Locale"].startswith("en-")]

    print(f"{'Voice ID':<35} {'Gender':<8} {'Locale':<10}")
    print("-" * 55)
    for v in sorted(en_voices, key=lambda x: (x["Locale"], x["ShortName"])):
        gender = "Female" if v["Gender"] == "Female" else "Male"
        print(f"{v['ShortName']:<35} {gender:<8} {v['Locale']:<10}")

    print(f"\nTotal: {len(en_voices)}")


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]

    if "--list-voices" in args:
        asyncio.run(list_voices())
    else:
        force = "--force" in args
        debug = "--debug" in args
        asyncio.run(generate_all_samples(force=force, debug=debug))
