"""
Unit tests for ScriptParser.

TDD: Write tests FIRST, then implement to make them pass.
"""

import pytest

from chatterbox_service.core.script_parser import (
    ScriptParser,
    ScriptParserError,
    ScriptSegment,
)


class TestScriptParser:
    """Tests for ScriptParser class."""

    def test_parse_two_speakers(self, sample_script, voice_files):
        """Test parsing script with two speakers."""
        parser = ScriptParser()
        segments = parser.parse(sample_script, voice_files)

        assert len(segments) == 4
        assert segments[0].speaker_id == 0
        assert segments[0].text == "Hello and welcome to our podcast."
        assert segments[0].voice_file == "voice0.wav"
        assert segments[0].order == 0

        assert segments[1].speaker_id == 1
        assert segments[1].text == "Thanks for having me, it's great to be here."
        assert segments[1].voice_file == "voice1.wav"
        assert segments[1].order == 1

        assert segments[2].speaker_id == 0
        assert segments[2].order == 2

        assert segments[3].speaker_id == 1
        assert segments[3].order == 3

    def test_parse_single_speaker(self, single_speaker_script, single_voice_file):
        """Test parsing script with single speaker."""
        parser = ScriptParser()
        segments = parser.parse(single_speaker_script, single_voice_file)

        assert len(segments) == 1
        assert segments[0].speaker_id == 0
        assert "single speaker monologue" in segments[0].text
        assert segments[0].voice_file == "voice0.wav"

    def test_parse_empty_script_raises(self, voice_files):
        """Test that empty script raises ScriptParserError."""
        parser = ScriptParser()

        with pytest.raises(ScriptParserError, match="Empty script"):
            parser.parse("", voice_files)

        with pytest.raises(ScriptParserError, match="Empty script"):
            parser.parse("   ", voice_files)

    def test_parse_no_voice_files_raises(self, sample_script):
        """Test that empty voice files raises ScriptParserError."""
        parser = ScriptParser()

        with pytest.raises(ScriptParserError, match="No voice files"):
            parser.parse(sample_script, [])

    def test_parse_missing_speaker_raises(self, voice_files):
        """Test that missing speaker raises ScriptParserError."""
        parser = ScriptParser()
        script = "Speaker 2: This speaker has no voice file."

        with pytest.raises(ScriptParserError, match="Speaker 2 has no voice file"):
            parser.parse(script, voice_files)

    def test_parse_normalizes_whitespace(self, voice_files):
        """Test that whitespace is normalized in parsed text."""
        parser = ScriptParser()
        script = "Speaker 0: Hello    world.  How   are   you?"

        segments = parser.parse(script, voice_files)

        assert segments[0].text == "Hello world. How are you?"

    def test_parse_handles_newlines_in_text(self, voice_files):
        """Test parsing handles newlines within speaker text."""
        parser = ScriptParser()
        script = """Speaker 0: This is a
long text that spans
multiple lines.
Speaker 1: Response here."""

        segments = parser.parse(script, voice_files)

        assert len(segments) == 2
        assert "This is a long text that spans multiple lines." == segments[0].text
        assert segments[1].text == "Response here."

    def test_parse_case_insensitive_speaker(self, voice_files):
        """Test parsing is case-insensitive for speaker markers."""
        parser = ScriptParser()
        script = "SPEAKER 0: Hello. speaker 1: World."

        segments = parser.parse(script, voice_files)

        assert len(segments) == 2
        assert segments[0].speaker_id == 0
        assert segments[1].speaker_id == 1

    def test_parse_no_segments_found_raises(self, voice_files):
        """Test that script without Speaker markers raises error."""
        parser = ScriptParser()
        script = "This is just plain text without any speaker markers."

        with pytest.raises(ScriptParserError, match="No segments found"):
            parser.parse(script, voice_files)

    def test_validate_script_returns_warnings(self, voice_files):
        """Test validation returns warnings for potential issues."""
        parser = ScriptParser()
        script = "Speaker 0: " + "x" * 600  # Long text (>500 chars)

        warnings = parser.validate_script(script, voice_files)

        assert len(warnings) > 0
        assert "600 chars" in warnings[0] or "Consider splitting" in warnings[0]

    def test_validate_script_warns_unused_speakers(self, voice_files):
        """Test validation warns about unused speakers."""
        parser = ScriptParser()
        script = "Speaker 0: Only speaker zero speaks."

        warnings = parser.validate_script(script, voice_files)

        # Should warn about Speaker 1 being unused
        assert any("Unused" in w for w in warnings)

    def test_validate_script_returns_empty_for_valid(self):
        """Test validation returns empty list for valid script."""
        parser = ScriptParser()
        script = "Speaker 0: Hello. Speaker 1: Hi there."
        voice_files = ["voice0.wav", "voice1.wav"]

        warnings = parser.validate_script(script, voice_files)

        # No warnings for valid script
        assert len(warnings) == 0

    def test_script_segment_dataclass(self):
        """Test ScriptSegment dataclass creation."""
        segment = ScriptSegment(
            speaker_id=0,
            text="Hello world",
            voice_file="voice.wav",
            order=5,
        )

        assert segment.speaker_id == 0
        assert segment.text == "Hello world"
        assert segment.voice_file == "voice.wav"
        assert segment.order == 5

    def test_parse_three_speakers(self):
        """Test parsing with three speakers."""
        parser = ScriptParser()
        script = """Speaker 0: First speaker.
Speaker 1: Second speaker.
Speaker 2: Third speaker."""
        voice_files = ["v0.wav", "v1.wav", "v2.wav"]

        segments = parser.parse(script, voice_files)

        assert len(segments) == 3
        assert segments[0].speaker_id == 0
        assert segments[1].speaker_id == 1
        assert segments[2].speaker_id == 2

    def test_parse_alternating_speakers(self):
        """Test parsing with alternating speakers."""
        parser = ScriptParser()
        script = """Speaker 0: A
Speaker 1: B
Speaker 0: C
Speaker 1: D
Speaker 0: E"""
        voice_files = ["v0.wav", "v1.wav"]

        segments = parser.parse(script, voice_files)

        assert len(segments) == 5
        assert [s.speaker_id for s in segments] == [0, 1, 0, 1, 0]
        assert [s.order for s in segments] == [0, 1, 2, 3, 4]
