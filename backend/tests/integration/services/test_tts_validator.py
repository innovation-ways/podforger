"""
Integration tests for TTSValidator.

Tests TTS script validation, sanitization, and duration estimation.
"""

import pytest

from app.services.tts_validator import TTSValidator

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestTTSValidator:
    """Tests for TTSValidator."""

    @pytest.fixture
    def validator(self) -> TTSValidator:
        """Create TTSValidator instance."""
        return TTSValidator()

    @pytest.fixture
    def valid_script(self) -> str:
        """Create a valid TTS script."""
        return """CASTER_1: Welcome to today's podcast about technology trends.
CASTER_2: Thanks for having me. Let's discuss the latest developments in artificial intelligence.
CASTER_1: That's a great topic. AI has been transforming industries across the board.
CASTER_2: Indeed! From healthcare to finance, we're seeing remarkable applications."""

    @pytest.fixture
    def script_with_issues(self) -> str:
        """Create a script with TTS compatibility issues."""
        return """CASTER_1: [clears throat] Welcome to the show!
CASTER_2: {excited} Thank you for tuning in!!!!!!!!!!!!
CASTER_1: Today we'll discuss <important topic> with (many) (parenthetical) (comments) (here)!"""

    # =========================================================================
    # validate_script Tests
    # =========================================================================

    async def test_validate_script_valid(self, validator: TTSValidator, valid_script: str):
        """Test validation passes for valid script."""
        is_valid, issues = validator.validate_script(valid_script)

        assert is_valid is True
        assert len(issues) == 0

    async def test_validate_script_forbidden_brackets(self, validator: TTSValidator):
        """Test validation catches forbidden bracket characters."""
        script = "CASTER_1: This has [stage direction] which is not allowed."

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("forbidden character" in issue.lower() for issue in issues)
        assert any("'['" in issue for issue in issues)

    async def test_validate_script_forbidden_braces(self, validator: TTSValidator):
        """Test validation catches forbidden brace characters."""
        script = "CASTER_1: This has {emotion} markers which break TTS."

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("forbidden character" in issue.lower() for issue in issues)

    async def test_validate_script_forbidden_angle_brackets(self, validator: TTSValidator):
        """Test validation catches forbidden angle brackets."""
        script = "CASTER_1: Using <html> tags in script is not allowed."

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("forbidden character" in issue.lower() for issue in issues)

    async def test_validate_script_excessive_parentheses(self, validator: TTSValidator):
        """Test validation catches excessive parentheses."""
        script = """CASTER_1: Too many (first) asides (second) and (third) parenthetical (fourth) comments here."""

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("parentheses" in issue.lower() for issue in issues)

    async def test_validate_script_excessive_exclamations(self, validator: TTSValidator):
        """Test validation catches excessive exclamation marks."""
        script = "CASTER_1: Wow! Amazing! Incredible! Fantastic! Great! Super! " + "Awesome! " * 10

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("exclamation" in issue.lower() for issue in issues)

    async def test_validate_script_missing_speaker_attribution(self, validator: TTSValidator):
        """Test validation catches missing speaker attribution."""
        script = "This script has no CASTER attribution and is just plain text."

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("speaker attribution" in issue.lower() for issue in issues)

    async def test_validate_script_invalid_dialogue_format(self, validator: TTSValidator):
        """Test validation catches dialogue without colon."""
        script = "CASTER_1 This line is missing the colon separator."

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any(
            "invalid dialogue format" in issue.lower() or "missing colon" in issue.lower()
            for issue in issues
        )

    async def test_validate_script_empty(self, validator: TTSValidator):
        """Test validation catches empty script."""
        is_valid, issues = validator.validate_script("")

        assert is_valid is False
        assert any("empty" in issue.lower() for issue in issues)

    async def test_validate_script_too_short(self, validator: TTSValidator):
        """Test validation catches script that's too short."""
        script = "CASTER_1: Hi"

        is_valid, issues = validator.validate_script(script)

        assert is_valid is False
        assert any("too short" in issue.lower() for issue in issues)

    async def test_validate_script_multiple_issues(
        self, validator: TTSValidator, script_with_issues: str
    ):
        """Test validation reports multiple issues."""
        is_valid, issues = validator.validate_script(script_with_issues)

        assert is_valid is False
        # Should have multiple distinct issues
        assert len(issues) >= 2

    # =========================================================================
    # sanitize_script Tests
    # =========================================================================

    async def test_sanitize_script_removes_brackets(self, validator: TTSValidator):
        """Test sanitization removes bracket characters."""
        script = "CASTER_1: Hello [waves] everyone!"

        sanitized = validator.sanitize_script(script)

        assert "[" not in sanitized
        assert "]" not in sanitized
        assert "waves" in sanitized  # Content preserved, just brackets removed

    async def test_sanitize_script_removes_braces(self, validator: TTSValidator):
        """Test sanitization removes brace characters."""
        script = "CASTER_1: I'm {excited} to be here!"

        sanitized = validator.sanitize_script(script)

        assert "{" not in sanitized
        assert "}" not in sanitized

    async def test_sanitize_script_removes_angle_brackets(self, validator: TTSValidator):
        """Test sanitization removes angle brackets."""
        script = "CASTER_1: Check out our <website> for more info."

        sanitized = validator.sanitize_script(script)

        assert "<" not in sanitized
        assert ">" not in sanitized

    async def test_sanitize_script_removes_excessive_parentheses(self, validator: TTSValidator):
        """Test sanitization removes excessive parenthetical sections."""
        script = "CASTER_1: Point one (a) and (b) and (c) plus (d) extra."

        sanitized = validator.sanitize_script(script)

        # Should keep first 3, remove the rest
        paren_count = sanitized.count("(")
        assert paren_count <= validator.MAX_PARENTHESES

    async def test_sanitize_script_normalizes_whitespace(self, validator: TTSValidator):
        """Test sanitization normalizes whitespace."""
        script = "CASTER_1:  Multiple   spaces   and\n\n\nnewlines."

        sanitized = validator.sanitize_script(script)

        assert "  " not in sanitized  # No double spaces
        assert "\n\n" not in sanitized  # No multiple newlines

    async def test_sanitize_script_preserves_valid_content(
        self, validator: TTSValidator, valid_script: str
    ):
        """Test sanitization preserves already-valid content."""
        sanitized = validator.sanitize_script(valid_script)

        # Valid script should be mostly unchanged (just whitespace normalization)
        assert "CASTER_1:" in sanitized
        assert "CASTER_2:" in sanitized
        assert "technology" in sanitized

    async def test_sanitize_script_strips_whitespace(self, validator: TTSValidator):
        """Test sanitization strips leading/trailing whitespace."""
        script = "   \n  CASTER_1: Content here.   \n  "

        sanitized = validator.sanitize_script(script)

        assert not sanitized.startswith(" ")
        assert not sanitized.startswith("\n")
        assert not sanitized.endswith(" ")
        assert not sanitized.endswith("\n")

    # =========================================================================
    # estimate_duration_seconds Tests
    # =========================================================================

    async def test_estimate_duration_basic(self, validator: TTSValidator):
        """Test basic duration estimation."""
        # 150 words at 150 WPM = 1 minute = 60 seconds
        words = " ".join(["word"] * 150)
        script = f"CASTER_1: {words}"

        duration = validator.estimate_duration_seconds(script)

        # Should be approximately 60 seconds
        assert 55 <= duration <= 65

    async def test_estimate_duration_removes_speaker_attribution(self, validator: TTSValidator):
        """Test duration estimation excludes speaker attribution."""
        # Each line has CASTER_N: prefix which shouldn't count
        script = """CASTER_1: First line content.
CASTER_2: Second line content.
CASTER_1: Third line content."""

        duration = validator.estimate_duration_seconds(script)

        # Should only count actual words, not CASTER_1:, CASTER_2: prefixes
        # 9 words at 150 WPM ≈ 3.6 seconds
        assert duration < 10

    async def test_estimate_duration_custom_wpm(self, validator: TTSValidator):
        """Test duration estimation with custom WPM."""
        words = " ".join(["word"] * 100)
        script = f"CASTER_1: {words}"

        # 100 words at 100 WPM = 1 minute = 60 seconds
        duration = validator.estimate_duration_seconds(script, words_per_minute=100)

        assert 55 <= duration <= 65

    async def test_estimate_duration_empty_script(self, validator: TTSValidator):
        """Test duration estimation for empty script."""
        duration = validator.estimate_duration_seconds("")

        assert duration == 0

    async def test_estimate_duration_typical_podcast_segment(self, validator: TTSValidator):
        """Test duration estimation for typical podcast segment."""
        # Simulate a 5-minute segment (~750 words at 150 WPM)
        content = " ".join(["content"] * 125)  # 125 words per line
        script = "\n".join([f"CASTER_{(i % 2) + 1}: {content}" for i in range(6)])

        duration = validator.estimate_duration_seconds(script)

        # 750 words at 150 WPM = 5 minutes = 300 seconds
        assert 280 <= duration <= 320

    # =========================================================================
    # Integration Scenarios
    # =========================================================================

    async def test_validate_then_sanitize_workflow(
        self, validator: TTSValidator, script_with_issues: str
    ):
        """Test workflow: validate → sanitize → validate again."""
        # First validation should fail
        is_valid, _ = validator.validate_script(script_with_issues)
        assert is_valid is False

        # Sanitize
        sanitized = validator.sanitize_script(script_with_issues)

        # Some issues should be resolved (forbidden characters)
        # Note: Not all issues may be fixable by sanitization
        assert "[" not in sanitized
        assert "{" not in sanitized
        assert "<" not in sanitized

    async def test_realistic_podcast_script(self, validator: TTSValidator):
        """Test validation and estimation with realistic podcast script."""
        script = """CASTER_1: Welcome back to Tech Talk, your weekly podcast about technology.
CASTER_2: Thanks for joining us. Today we're discussing the future of computing.
CASTER_1: Cloud computing has revolutionized how businesses operate.
CASTER_2: Absolutely. And with edge computing, we're seeing even more innovation.
CASTER_1: The combination of cloud and edge creates powerful hybrid architectures.
CASTER_2: Security remains a top concern for many organizations though.
CASTER_1: That's true. Zero trust security models are becoming the standard.
CASTER_2: Let's dive deeper into how companies are implementing these approaches."""

        # Should be valid
        is_valid, issues = validator.validate_script(script)
        assert is_valid is True
        assert len(issues) == 0

        # Estimate duration
        duration = validator.estimate_duration_seconds(script)

        # Should be reasonable for a short segment (under 2 minutes)
        assert 0 < duration < 120

    async def test_script_with_allowed_punctuation(self, validator: TTSValidator):
        """Test that common punctuation doesn't cause issues."""
        script = """CASTER_1: Is this a question? Yes, it is!
CASTER_2: Great point. Let me explain: we have three options.
CASTER_1: Option one; option two; and option three - all valid choices."""

        is_valid, issues = validator.validate_script(script)

        # Common punctuation should be allowed
        assert is_valid is True
