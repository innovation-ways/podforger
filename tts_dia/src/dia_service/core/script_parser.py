"""
Script parsing utilities for Dia TTS.

Dia uses [S1] and [S2] tags for multi-speaker dialogue. This parser converts
PodForger's "Speaker N:" format to Dia's native dialogue format.

Key differences from other TTS providers:
- Dia supports up to 2 speakers ([S1] and [S2])
- Native dialogue format means we can generate entire conversations in one pass
- Supports non-verbal expressions like (laughs), (sighs), etc.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class TextChunk:
    """A chunk of text for TTS generation."""

    text: str
    voice_id: str
    index: int


@dataclass
class ScriptSegment:
    """
    Parsed segment from multi-speaker script.

    For Dia, we track the speaker tag ([S1] or [S2]) and map it to a voice file.
    """

    speaker_id: int
    speaker_tag: str  # [S1] or [S2]
    text: str
    voice_id: str
    order: int


class ScriptParserError(Exception):
    """Error during script parsing."""

    pass


class ScriptParser:
    """Parse and prepare scripts for Dia TTS generation."""

    # Dia can handle fairly long segments but we chunk for safety
    MAX_CHUNK_CHARS = 2000

    # Dia speaker tags
    SPEAKER_TAGS = ["[S1]", "[S2]"]

    # Non-verbal expressions supported by Dia
    NON_VERBAL_EXPRESSIONS = [
        "(laughs)", "(coughs)", "(sighs)", "(gasps)", "(singing)", "(sings)",
        "(mumbles)", "(beep)", "(groans)", "(sniffs)", "(claps)", "(screams)",
        "(inhales)", "(exhales)", "(applause)", "(burps)", "(humming)",
        "(sneezes)", "(chuckle)", "(whistles)", "(clears throat)",
    ]

    def __init__(self, max_chunk_chars: int = MAX_CHUNK_CHARS):
        """
        Initialize parser.

        Args:
            max_chunk_chars: Maximum characters per chunk
        """
        self.max_chunk_chars = max_chunk_chars

    def clean_text(self, text: str) -> str:
        """
        Clean text for TTS synthesis.

        Args:
            text: Raw input text

        Returns:
            Cleaned text
        """
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)
        text = text.strip()

        # Remove or replace problematic characters
        text = text.replace("—", "-")
        text = text.replace("–", "-")
        text = text.replace(""", '"')
        text = text.replace(""", '"')
        text = text.replace("'", "'")
        text = text.replace("'", "'")

        # Remove multiple punctuation
        text = re.sub(r"([.!?]){2,}", r"\1", text)

        return text

    def speaker_id_to_tag(self, speaker_id: int) -> str:
        """
        Convert speaker ID (1, 2) to Dia tag ([S1], [S2]).

        Args:
            speaker_id: 1-indexed speaker ID

        Returns:
            Dia speaker tag
        """
        # Map speaker 1 -> [S1], speaker 2 -> [S2]
        # For more than 2 speakers, alternate between [S1] and [S2]
        tag_index = (speaker_id - 1) % 2
        return self.SPEAKER_TAGS[tag_index]

    def chunk_text(
        self,
        text: str,
        voice_id: str,
    ) -> list[TextChunk]:
        """
        Split text into chunks suitable for TTS.

        Splits on sentence boundaries when possible.

        Args:
            text: Text to chunk
            voice_id: Voice ID for all chunks

        Returns:
            List of TextChunk objects
        """
        text = self.clean_text(text)

        if len(text) <= self.max_chunk_chars:
            return [TextChunk(text=text, voice_id=voice_id, index=0)]

        # Split into sentences
        sentences = self._split_sentences(text)

        chunks: list[TextChunk] = []
        current_chunk = ""
        chunk_index = 0

        for sentence in sentences:
            # If sentence alone is too long, split it further
            if len(sentence) > self.max_chunk_chars:
                # Save current chunk if any
                if current_chunk:
                    chunks.append(
                        TextChunk(text=current_chunk.strip(), voice_id=voice_id, index=chunk_index)
                    )
                    chunk_index += 1
                    current_chunk = ""

                # Split long sentence by clauses
                sub_chunks = self._split_long_sentence(sentence)
                for sub in sub_chunks:
                    chunks.append(
                        TextChunk(text=sub.strip(), voice_id=voice_id, index=chunk_index)
                    )
                    chunk_index += 1
                continue

            # Check if adding sentence exceeds limit
            if len(current_chunk) + len(sentence) + 1 > self.max_chunk_chars:
                # Save current chunk
                if current_chunk:
                    chunks.append(
                        TextChunk(text=current_chunk.strip(), voice_id=voice_id, index=chunk_index)
                    )
                    chunk_index += 1
                current_chunk = sentence
            else:
                current_chunk = (current_chunk + " " + sentence).strip()

        # Don't forget the last chunk
        if current_chunk:
            chunks.append(
                TextChunk(text=current_chunk.strip(), voice_id=voice_id, index=chunk_index)
            )

        logger.info(
            "text_chunked",
            original_length=len(text),
            chunk_count=len(chunks),
        )

        return chunks

    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences."""
        # Split on sentence-ending punctuation
        pattern = r"(?<=[.!?])\s+"
        sentences = re.split(pattern, text)
        return [s.strip() for s in sentences if s.strip()]

    def _split_long_sentence(self, sentence: str) -> list[str]:
        """Split a long sentence into smaller parts."""
        parts: list[str] = []

        # Try splitting on commas, semicolons, colons
        delimiters = ["; ", ", ", ": ", " - "]

        for delimiter in delimiters:
            if delimiter in sentence:
                sub_parts = sentence.split(delimiter)
                current = ""
                for part in sub_parts:
                    if len(current) + len(part) + len(delimiter) <= self.max_chunk_chars:
                        current = (current + delimiter + part).strip(delimiter + " ")
                    else:
                        if current:
                            parts.append(current)
                        current = part
                if current:
                    parts.append(current)
                if parts:
                    return parts

        # Last resort: split by word count
        words = sentence.split()
        current = ""
        for word in words:
            if len(current) + len(word) + 1 <= self.max_chunk_chars:
                current = (current + " " + word).strip()
            else:
                if current:
                    parts.append(current)
                current = word
        if current:
            parts.append(current)

        return parts if parts else [sentence]

    # Regex pattern for "Speaker N: text" format (matching other TTS providers)
    SPEAKER_PATTERN = re.compile(
        r"Speaker\s+(\d+)\s*:\s*(.+?)(?=Speaker\s+\d+\s*:|$)",
        re.DOTALL | re.IGNORECASE,
    )

    def parse_speaker_script(
        self,
        script: str,
        voice_files: list[str],
    ) -> list[ScriptSegment]:
        """
        Parse "Speaker N:" format script into segments with voice assignments.

        Converts PodForger's speaker format to Dia's [S1]/[S2] tags.

        Expected script format:
            Speaker 1: Hello and welcome to the show.
            Speaker 2: Thanks for having me!
            Speaker 1: Let's talk about AI.

        Each speaker ID maps to a voice file by index in voice_files list:
            Speaker 1 -> voice_files[0] -> [S1]
            Speaker 2 -> voice_files[1] -> [S2]

        Args:
            script: Multi-speaker script with "Speaker N:" markers
            voice_files: List of voice file paths ordered by speaker ID

        Returns:
            List of ScriptSegment with Dia tags and voice assignments

        Raises:
            ScriptParserError: On parsing failures (empty script, missing voice files)
        """
        if not script or not script.strip():
            raise ScriptParserError("Empty script provided")

        if not voice_files:
            raise ScriptParserError("No voice files provided")

        # Normalize voice_files to list if it's a dict
        if isinstance(voice_files, dict):
            sorted_keys = sorted(
                voice_files.keys(),
                key=lambda k: int(k.split("_")[-1])
                if isinstance(k, str) and "_" in k
                else int(k) if str(k).isdigit() else 0,
            )
            voice_files = [voice_files[k] for k in sorted_keys]
            logger.debug("voice_files_normalized", voice_count=len(voice_files))

        segments: list[ScriptSegment] = []

        for order, match in enumerate(self.SPEAKER_PATTERN.finditer(script)):
            speaker_id = int(match.group(1))
            raw_text = match.group(2)

            # Clean the text
            text = self.clean_text(raw_text)

            if not text:
                logger.warning(
                    "empty_segment_skipped",
                    speaker_id=speaker_id,
                    order=order,
                )
                continue

            # Convert to 0-indexed for voice file lookup
            voice_index = speaker_id - 1 if speaker_id > 0 else speaker_id

            # Map speaker to voice file
            if voice_index < 0 or voice_index >= len(voice_files):
                raise ScriptParserError(
                    f"Speaker {speaker_id} has no voice file. "
                    f"Available speakers: 1-{len(voice_files)}"
                )

            voice_file = voice_files[voice_index]

            # Extract voice ID from file path
            if "/" in voice_file or "\\" in voice_file:
                voice_id = Path(voice_file).stem
            else:
                voice_id = voice_file.rsplit(".", 1)[0] if "." in voice_file else voice_file

            # Get Dia speaker tag
            speaker_tag = self.speaker_id_to_tag(speaker_id)

            segments.append(
                ScriptSegment(
                    speaker_id=speaker_id,
                    speaker_tag=speaker_tag,
                    text=text,
                    voice_id=voice_id,
                    order=order,
                )
            )

        if not segments:
            # No "Speaker N:" markers found - treat as single speaker
            logger.warning(
                "no_speaker_markers_found",
                hint="Script doesn't contain 'Speaker N:' markers, treating as single speaker",
            )

            voice_file = voice_files[0]
            if "/" in voice_file or "\\" in voice_file:
                voice_id = Path(voice_file).stem
            else:
                voice_id = voice_file.rsplit(".", 1)[0] if "." in voice_file else voice_file

            cleaned_script = self.clean_text(script)
            if cleaned_script:
                segments.append(
                    ScriptSegment(
                        speaker_id=1,
                        speaker_tag="[S1]",
                        text=cleaned_script,
                        voice_id=voice_id,
                        order=0,
                    )
                )

        logger.info(
            "script_parsed",
            segment_count=len(segments),
            speakers_used=len(set(s.speaker_id for s in segments)),
            total_chars=sum(len(s.text) for s in segments),
        )

        return segments

    def format_for_dia(
        self,
        segments: list[ScriptSegment],
    ) -> str:
        """
        Format parsed segments into Dia's native dialogue format.

        Combines all segments into a single string with [S1]/[S2] tags.
        This allows Dia to generate the entire dialogue in one pass.

        Args:
            segments: List of parsed ScriptSegments

        Returns:
            Formatted string ready for Dia generation
        """
        formatted_parts = []

        for segment in segments:
            # Add speaker tag and text
            formatted_parts.append(f"{segment.speaker_tag} {segment.text}")

        return " ".join(formatted_parts)

    def chunk_segments(
        self,
        segments: list[ScriptSegment],
    ) -> list[TextChunk]:
        """
        Convert ScriptSegments to TextChunks, splitting long segments if needed.

        For Dia, we try to keep multi-speaker dialogue together when possible
        for better consistency.

        Args:
            segments: List of ScriptSegment from parse_speaker_script()

        Returns:
            List of TextChunk objects ready for Dia generation
        """
        chunks: list[TextChunk] = []
        chunk_index = 0

        for segment in segments:
            # For Dia, include the speaker tag in the text
            full_text = f"{segment.speaker_tag} {segment.text}"

            # Chunk this segment's text if needed
            if len(full_text) <= self.max_chunk_chars:
                chunks.append(
                    TextChunk(text=full_text, voice_id=segment.voice_id, index=chunk_index)
                )
                chunk_index += 1
            else:
                # Split long segment
                segment_chunks = self.chunk_text(segment.text, segment.voice_id)

                # Add speaker tag to first chunk
                for i, chunk in enumerate(segment_chunks):
                    if i == 0:
                        chunk_text = f"{segment.speaker_tag} {chunk.text}"
                    else:
                        chunk_text = chunk.text
                    chunks.append(
                        TextChunk(text=chunk_text, voice_id=chunk.voice_id, index=chunk_index)
                    )
                    chunk_index += 1

        logger.info(
            "segments_chunked",
            input_segments=len(segments),
            output_chunks=len(chunks),
        )

        return chunks
