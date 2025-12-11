"""
Script Parser Service

Parses multi-speaker scripts into ordered segments for TTS generation.
"""
import re
from typing import List, Dict
from dataclasses import dataclass


@dataclass
class ParsedSegment:
    """A single segment from a parsed script."""
    speaker_id: int
    voice_file: str
    text: str
    order: int


class ScriptParserError(Exception):
    """Raised when script parsing fails."""
    pass


def parse_script(script: str, voice_mapping: Dict[str, str]) -> List[ParsedSegment]:
    """
    Parse a multi-speaker script into ordered segments.

    Args:
        script: Multi-speaker script with format "Speaker N: text"
        voice_mapping: Dict mapping speaker ID (as string) to voice filename
                      e.g., {"0": "speaker_0.wav", "1": "speaker_1.wav"}

    Returns:
        List of ParsedSegment objects in order of appearance

    Raises:
        ScriptParserError: If script format is invalid or speakers are unmapped

    Example:
        >>> script = '''
        ... Speaker 0: Hello and welcome.
        ... Speaker 1: Thanks for having me.
        ... '''
        >>> mapping = {"0": "host.wav", "1": "guest.wav"}
        >>> segments = parse_script(script, mapping)
    """
    if not script or not script.strip():
        raise ScriptParserError("Script is empty")

    if not voice_mapping:
        raise ScriptParserError("Voice mapping is empty")

    # Pattern to match "Speaker N: text" format
    # Supports multi-line text until next speaker or end
    pattern = r"Speaker\s+(\d+)\s*:\s*(.+?)(?=Speaker\s+\d+\s*:|$)"

    matches = re.findall(pattern, script, re.DOTALL | re.IGNORECASE)

    if not matches:
        raise ScriptParserError(
            "No valid speaker segments found. "
            "Expected format: 'Speaker 0: text'"
        )

    segments: List[ParsedSegment] = []
    speakers_found = set()

    for order, (speaker_id_str, text) in enumerate(matches):
        speaker_id = int(speaker_id_str)
        speakers_found.add(speaker_id_str)

        # Clean up text
        text = text.strip()
        text = " ".join(text.split())  # Normalize whitespace

        if not text:
            raise ScriptParserError(
                f"Empty text for Speaker {speaker_id} at segment {order + 1}"
            )

        # Check voice mapping
        if speaker_id_str not in voice_mapping:
            raise ScriptParserError(
                f"Speaker {speaker_id} not found in voice mapping. "
                f"Available mappings: {list(voice_mapping.keys())}"
            )

        voice_file = voice_mapping[speaker_id_str]

        segments.append(ParsedSegment(
            speaker_id=speaker_id,
            voice_file=voice_file,
            text=text,
            order=order
        ))

    # Validate all mapped speakers are used (warning only)
    unused_speakers = set(voice_mapping.keys()) - speakers_found
    if unused_speakers:
        # This is just informational, not an error
        pass

    return segments


def validate_script(script: str, voice_mapping: Dict[str, str]) -> Dict:
    """
    Validate a script without fully parsing it.

    Returns:
        Dict with validation results:
        - valid: bool
        - segments_count: int
        - speakers_found: List[int]
        - errors: List[str]
        - warnings: List[str]
    """
    result = {
        "valid": True,
        "segments_count": 0,
        "speakers_found": [],
        "errors": [],
        "warnings": []
    }

    if not script or not script.strip():
        result["valid"] = False
        result["errors"].append("Script is empty")
        return result

    if not voice_mapping:
        result["valid"] = False
        result["errors"].append("Voice mapping is empty")
        return result

    # Find all speaker references
    pattern = r"Speaker\s+(\d+)\s*:"
    matches = re.findall(pattern, script, re.IGNORECASE)

    if not matches:
        result["valid"] = False
        result["errors"].append("No valid speaker segments found")
        return result

    speakers_found = sorted(set(int(m) for m in matches))
    result["speakers_found"] = speakers_found
    result["segments_count"] = len(matches)

    # Check all speakers have voice mappings
    for speaker_id in speakers_found:
        if str(speaker_id) not in voice_mapping:
            result["valid"] = False
            result["errors"].append(f"Speaker {speaker_id} has no voice mapping")

    # Check for unused voice mappings
    mapped_speakers = set(int(k) for k in voice_mapping.keys())
    unused = mapped_speakers - set(speakers_found)
    if unused:
        result["warnings"].append(
            f"Voice mappings for speakers {sorted(unused)} are not used in script"
        )

    # Check segment lengths
    full_pattern = r"Speaker\s+(\d+)\s*:\s*(.+?)(?=Speaker\s+\d+\s*:|$)"
    full_matches = re.findall(full_pattern, script, re.DOTALL | re.IGNORECASE)

    for i, (speaker_id, text) in enumerate(full_matches):
        text = text.strip()
        if len(text) > 300:
            result["warnings"].append(
                f"Segment {i + 1} (Speaker {speaker_id}) has {len(text)} chars "
                f"(recommended max: 300)"
            )
        if len(text) < 5:
            result["warnings"].append(
                f"Segment {i + 1} (Speaker {speaker_id}) is very short "
                f"({len(text)} chars)"
            )

    return result


def estimate_duration(segments: List[ParsedSegment]) -> float:
    """
    Estimate total audio duration based on text length.

    Rough estimate: ~150 words per minute, ~5 chars per word
    = ~750 chars per minute = ~12.5 chars per second

    Returns:
        Estimated duration in seconds
    """
    total_chars = sum(len(s.text) for s in segments)
    chars_per_second = 12.5
    return total_chars / chars_per_second
