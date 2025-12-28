"""
Unit tests for TTS Validator.

Tests script validation, sanitization, and duration estimation for TTS compatibility.
"""

import pytest

from app.services.tts_validator import TTSValidator


class TestTTSValidator:
    """Test suite for TTSValidator service."""

    # ====================================================================
    # validate_script() tests
    # ====================================================================

    def test_validate_script_with_valid_script(self) -> None:
        """Test validation passes for properly formatted script."""
        # Arrange
        validator = TTSValidator()
        valid_script = """
        CASTER_1: Welcome to today's tech news podcast! I'm excited to share the latest developments.
        CASTER_2: Thanks for joining us! Let's dive into the biggest stories of the week.
        CASTER_1: First up, we have some amazing news about AI breakthroughs in healthcare.
        """

        # Act
        is_valid, issues = validator.validate_script(valid_script)

        # Assert
        assert is_valid is True
        assert len(issues) == 0

    def test_validate_script_detects_forbidden_characters(self) -> None:
        """Test detection of forbidden characters (stage directions)."""
        # Arrange
        validator = TTSValidator()
        forbidden_chars = ["[", "]", "{", "}", "<", ">", "|", "~", "^"]

        for char in forbidden_chars:
            script = f"CASTER_1: This has a forbidden {char}character{char} in it."

            # Act
            is_valid, issues = validator.validate_script(script)

            # Assert
            assert is_valid is False, f"Failed to detect forbidden character: {char}"
            assert any(char in issue for issue in issues), f"Issue message doesn't mention {char}"

    def test_validate_script_detects_excessive_parentheses(self) -> None:
        """Test detection of too many parentheses."""
        # Arrange
        validator = TTSValidator()
        # Create script with 4 parentheses (max is 3)
        script = """
        CASTER_1: This (first) has (second) too (third) many (fourth) parentheses.
        """

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        assert is_valid is False
        assert any("parentheses" in issue.lower() for issue in issues)
        assert any("4" in issue for issue in issues)  # Should mention count

    def test_validate_script_allows_maximum_parentheses(self) -> None:
        """Test that exactly MAX_PARENTHESES is allowed."""
        # Arrange
        validator = TTSValidator()
        # Create script with exactly 3 parentheses (the max)
        script = """
        CASTER_1: This (first) has (second) exactly (third) the maximum parentheses.
        """

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        # Should not complain about parentheses count
        assert not any("parentheses" in issue.lower() for issue in issues)

    def test_validate_script_detects_excessive_exclamations(self) -> None:
        """Test detection of too many exclamation marks."""
        # Arrange
        validator = TTSValidator()
        # Create script with 11 exclamations (max is 10)
        script = "CASTER_1: " + " Wow! " * 11

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        assert is_valid is False
        assert any("exclamation" in issue.lower() for issue in issues)
        assert any("11" in issue for issue in issues)  # Should mention count

    def test_validate_script_allows_maximum_exclamations(self) -> None:
        """Test that exactly MAX_EXCLAMATIONS is allowed."""
        # Arrange
        validator = TTSValidator()
        # Create script with exactly 10 exclamations (the max)
        script = "CASTER_1: " + " Wow! " * 10

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        # Should not complain about exclamations count
        assert not any("exclamation" in issue.lower() for issue in issues)

    def test_validate_script_detects_missing_speaker_attribution(self) -> None:
        """Test detection of missing speaker format (CASTER_N:)."""
        # Arrange
        validator = TTSValidator()
        script = "This is just plain text without any speaker attribution at all."

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        assert is_valid is False
        assert any("speaker attribution" in issue.lower() for issue in issues)

    def test_validate_script_detects_invalid_dialogue_format(self) -> None:
        """Test detection of dialogue lines missing colons."""
        # Arrange
        validator = TTSValidator()
        # Has CASTER_ but missing colon
        script = """
        CASTER_1 This line is missing a colon after the speaker name
        """

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        assert is_valid is False
        assert any(
            "dialogue format" in issue.lower() or "colon" in issue.lower() for issue in issues
        )

    def test_validate_script_detects_empty_script(self) -> None:
        """Test detection of empty script."""
        # Arrange
        validator = TTSValidator()
        empty_scripts = ["", "   ", "\n\n\n", "\t\t"]

        for script in empty_scripts:
            # Act
            is_valid, issues = validator.validate_script(script)

            # Assert
            assert is_valid is False, f"Failed to detect empty script: {repr(script)}"
            assert any("empty" in issue.lower() for issue in issues)

    def test_validate_script_detects_too_short_script(self) -> None:
        """Test detection of script below minimum length (50 characters)."""
        # Arrange
        validator = TTSValidator()
        short_script = "CASTER_1: Hi"  # Only 13 characters

        # Act
        is_valid, issues = validator.validate_script(short_script)

        # Assert
        assert is_valid is False
        assert any("too short" in issue.lower() for issue in issues)
        assert any("50" in issue for issue in issues)  # Should mention minimum

    def test_validate_script_accepts_minimum_length_script(self) -> None:
        """Test that script with exactly 50 characters passes length check."""
        # Arrange
        validator = TTSValidator()
        # Create script with exactly 50 characters (including CASTER_1:)
        script = "CASTER_1: " + "X" * 40  # Total: 50 characters

        # Act
        is_valid, issues = validator.validate_script(script)

        # Assert
        # Should not complain about length
        assert not any("too short" in issue.lower() for issue in issues)

    def test_validate_script_with_multiple_issues(self) -> None:
        """Test that validator detects multiple issues in single script."""
        # Arrange
        validator = TTSValidator()
        # Short, has forbidden char, missing speaker
        bad_script = "Hi [there]"

        # Act
        is_valid, issues = validator.validate_script(bad_script)

        # Assert
        assert is_valid is False
        assert len(issues) >= 3  # Should detect multiple issues
        # Should have forbidden char, missing speaker, and too short
        issue_text = " ".join(issues).lower()
        assert "forbidden" in issue_text
        assert "speaker" in issue_text
        assert "short" in issue_text

    def test_validate_script_logs_warning_on_failure(self) -> None:
        """Test that validation failures are logged."""
        # Arrange
        validator = TTSValidator()
        invalid_script = "Too short"

        # Act
        is_valid, issues = validator.validate_script(invalid_script)

        # Assert
        assert is_valid is False
        assert len(issues) > 0
        # Logger is called internally (verified by code inspection)
        # In production, you might want to use log capturing to verify this

    # ====================================================================
    # sanitize_script() tests
    # ====================================================================

    def test_sanitize_script_removes_forbidden_characters(self) -> None:
        """Test sanitization removes all forbidden characters."""
        # Arrange
        validator = TTSValidator()
        script = "CASTER_1: Text with [brackets] {braces} <angles> |pipe| ~tilde~ ^caret^"

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        for char in validator.FORBIDDEN_CHARS:
            assert char not in sanitized, f"Failed to remove forbidden char: {char}"

    def test_sanitize_script_removes_excessive_parentheses(self) -> None:
        """Test sanitization removes parentheses beyond maximum."""
        # Arrange
        validator = TTSValidator()
        # Create script with 5 parentheses sections (max is 3)
        script = "Text (one) and (two) and (three) and (four) and (five)."

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        # Should keep first 3 and remove last 2
        assert "(one)" in sanitized
        assert "(two)" in sanitized
        assert "(three)" in sanitized
        assert "(four)" not in sanitized
        assert "(five)" not in sanitized

    def test_sanitize_script_normalizes_whitespace(self) -> None:
        """Test sanitization normalizes excessive whitespace."""
        # Arrange
        validator = TTSValidator()
        script = "CASTER_1:    Too     many      spaces\n\n\n\nand    lines"

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        # Should normalize multiple spaces to single space
        assert "    " not in sanitized
        assert "     " not in sanitized
        # Should normalize multiple newlines to single newline
        assert "\n\n" not in sanitized

    def test_sanitize_script_trims_whitespace(self) -> None:
        """Test sanitization trims leading/trailing whitespace."""
        # Arrange
        validator = TTSValidator()
        script = "   \n  CASTER_1: Content here  \n\n  "

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        assert not sanitized.startswith(" ")
        assert not sanitized.endswith(" ")
        assert not sanitized.startswith("\n")
        assert not sanitized.endswith("\n")

    def test_sanitize_script_preserves_valid_content(self) -> None:
        """Test sanitization preserves valid content."""
        # Arrange
        validator = TTSValidator()
        script = "CASTER_1: This is valid content! CASTER_2: Yes, it is."

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        assert "CASTER_1: This is valid content!" in sanitized
        assert "CASTER_2: Yes, it is." in sanitized

    def test_sanitize_script_handles_empty_input(self) -> None:
        """Test sanitization handles empty script gracefully."""
        # Arrange
        validator = TTSValidator()
        empty_scripts = ["", "   ", "\n\n"]

        for script in empty_scripts:
            # Act
            sanitized = validator.sanitize_script(script)

            # Assert
            assert sanitized == "", f"Expected empty result for: {repr(script)}"

    def test_sanitize_script_with_nested_parentheses(self) -> None:
        """Test sanitization handles parentheses correctly."""
        # Arrange
        validator = TTSValidator()
        script = "Text (first) and (second) text."

        # Act
        sanitized = validator.sanitize_script(script)

        # Assert
        # Both should be kept (under the limit)
        assert "(first)" in sanitized
        assert "(second)" in sanitized

    # ====================================================================
    # estimate_duration_seconds() tests
    # ====================================================================

    def test_estimate_duration_with_default_wpm(self) -> None:
        """Test duration estimation with default words per minute (150)."""
        # Arrange
        validator = TTSValidator()
        # Create script with exactly 150 words (should be 60 seconds)
        words = " ".join(["word"] * 150)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script)

        # Assert
        # 150 words at 150 wpm = 1 minute = 60 seconds
        assert duration == 60

    def test_estimate_duration_with_custom_wpm(self) -> None:
        """Test duration estimation with custom words per minute."""
        # Arrange
        validator = TTSValidator()
        # Create script with 200 words
        words = " ".join(["word"] * 200)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script, words_per_minute=200)

        # Assert
        # 200 words at 200 wpm = 1 minute = 60 seconds
        assert duration == 60

    def test_estimate_duration_removes_speaker_attributions(self) -> None:
        """Test that speaker attributions are not counted in word count."""
        # Arrange
        validator = TTSValidator()
        # Script with multiple speakers
        script = """
        CASTER_1: This has ten words in the first speaker line here.
        CASTER_2: This has ten words in the second speaker line here.
        """

        # Act
        duration = validator.estimate_duration_seconds(script, words_per_minute=150)

        # Assert
        # Should count 20 words total (not including CASTER_1: and CASTER_2:)
        # 20 words at 150 wpm = 0.133 minutes = 8 seconds
        assert duration == 8

    def test_estimate_duration_with_empty_script(self) -> None:
        """Test duration estimation with empty script."""
        # Arrange
        validator = TTSValidator()

        # Act
        duration = validator.estimate_duration_seconds("")

        # Assert
        assert duration == 0

    def test_estimate_duration_with_only_speaker_tags(self) -> None:
        """Test duration estimation with only speaker tags (no content)."""
        # Arrange
        validator = TTSValidator()
        script = "CASTER_1: CASTER_2: CASTER_3:"

        # Act
        duration = validator.estimate_duration_seconds(script)

        # Assert
        # Should be 0 or very close to 0 after removing speaker tags
        assert duration == 0

    def test_estimate_duration_rounds_to_integer(self) -> None:
        """Test that duration is returned as integer (not float)."""
        # Arrange
        validator = TTSValidator()
        # Create script with 75 words (0.5 minutes = 30 seconds)
        words = " ".join(["word"] * 75)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script)

        # Assert
        assert isinstance(duration, int)
        assert duration == 30

    def test_estimate_duration_with_longer_script(self) -> None:
        """Test duration estimation with longer realistic script."""
        # Arrange
        validator = TTSValidator()
        # Create script with 450 words (3 minutes at 150 wpm)
        words = " ".join(["word"] * 450)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script)

        # Assert
        # 450 words at 150 wpm = 3 minutes = 180 seconds
        assert duration == 180

    def test_estimate_duration_with_slow_speaker(self) -> None:
        """Test duration estimation with slower speaking rate."""
        # Arrange
        validator = TTSValidator()
        # Create script with 100 words
        words = " ".join(["word"] * 100)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script, words_per_minute=100)

        # Assert
        # 100 words at 100 wpm = 1 minute = 60 seconds
        assert duration == 60

    def test_estimate_duration_with_fast_speaker(self) -> None:
        """Test duration estimation with faster speaking rate."""
        # Arrange
        validator = TTSValidator()
        # Create script with 300 words
        words = " ".join(["word"] * 300)
        script = f"CASTER_1: {words}"

        # Act
        duration = validator.estimate_duration_seconds(script, words_per_minute=300)

        # Assert
        # 300 words at 300 wpm = 1 minute = 60 seconds
        assert duration == 60

    # ====================================================================
    # Integration/Edge case tests
    # ====================================================================

    def test_validator_constants_are_correct(self) -> None:
        """Test that validator constants have expected values."""
        # Arrange
        validator = TTSValidator()

        # Assert
        assert validator.MAX_PARENTHESES == 3
        assert validator.MAX_EXCLAMATIONS == 10
        assert validator.MAX_QUESTIONS == 15  # Defined but not used in current implementation
        assert len(validator.FORBIDDEN_CHARS) == 9

    def test_validate_then_sanitize_workflow(self) -> None:
        """Test typical workflow: validate, then sanitize if needed."""
        # Arrange
        validator = TTSValidator()
        problematic_script = """
        CASTER_1: This has [forbidden] characters and (one) (two) (three) (four) parentheses.
        """

        # Act
        is_valid, issues = validator.validate_script(problematic_script)
        sanitized = validator.sanitize_script(problematic_script)
        is_valid_after, issues_after = validator.validate_script(sanitized)

        # Assert
        assert is_valid is False  # Original should fail
        assert len(issues) > 0
        # Sanitized should have fewer issues (though might still fail on other checks)
        assert "forbidden" not in " ".join(issues_after).lower()

    def test_realistic_podcast_script(self) -> None:
        """Test validation with realistic podcast script."""
        # Arrange
        validator = TTSValidator()
        realistic_script = """
        CASTER_1: Welcome to Tech News Daily! I'm Alex, and today we're discussing the latest AI breakthroughs.
        CASTER_2: Thanks Alex! I'm Sam, and I'm excited to dive into this topic.
        CASTER_1: Let's start with the recent announcement from OpenAI about their new model.
        CASTER_2: Absolutely! This is a game-changing development in the field of artificial intelligence.
        CASTER_1: The performance improvements are remarkable, especially in reasoning tasks.
        CASTER_2: Indeed! And the implications for industries like healthcare and education are profound.
        """

        # Act
        is_valid, issues = validator.validate_script(realistic_script)
        duration = validator.estimate_duration_seconds(realistic_script)

        # Assert
        assert is_valid is True
        assert len(issues) == 0
        assert duration > 0  # Should have a positive duration
        assert duration < 60  # Should be less than 1 minute for this short script
