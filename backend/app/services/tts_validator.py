"""
TTS Validator

Validates scripts for text-to-speech synthesis compatibility.
"""

import re

import structlog

logger = structlog.get_logger(__name__)


class TTSValidator:
    """Validator for TTS-friendly script formatting."""

    # Characters that can break TTS synthesis
    FORBIDDEN_CHARS = ["[", "]", "{", "}", "<", ">", "|", "~", "^"]

    # Maximum allowed special characters
    MAX_PARENTHESES = 3
    MAX_EXCLAMATIONS = 10
    MAX_QUESTIONS = 15

    def __init__(self) -> None:
        self.logger = logger

    def validate_script(self, script: str) -> tuple[bool, list[str]]:
        """
        Validate script for TTS compatibility.

        Args:
            script: Script text to validate

        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []

        # Check for forbidden characters (stage directions, etc.)
        for char in self.FORBIDDEN_CHARS:
            if char in script:
                issues.append(
                    f"Contains forbidden character: '{char}' (stage directions not allowed)"
                )

        # Check for excessive parentheses
        paren_count = script.count("(")
        if paren_count > self.MAX_PARENTHESES:
            issues.append(f"Too many parentheses: {paren_count} (max {self.MAX_PARENTHESES})")

        # Check for excessive exclamations
        exclaim_count = script.count("!")
        if exclaim_count > self.MAX_EXCLAMATIONS:
            issues.append(f"Too many exclamations: {exclaim_count} (max {self.MAX_EXCLAMATIONS})")

        # Check for speaker format
        if "CASTER_" not in script:
            issues.append("Missing speaker attribution (CASTER_N: format required)")

        # Check for proper dialogue format
        lines = script.split("\n")
        dialogue_lines = [line for line in lines if "CASTER_" in line]

        if dialogue_lines:
            for line in dialogue_lines:
                if ":" not in line:
                    issues.append(f"Invalid dialogue format (missing colon): {line[:50]}")

        # Check for empty script
        if not script.strip():
            issues.append("Script is empty")

        # Check for minimum content
        if len(script.strip()) < 50:
            issues.append(f"Script too short: {len(script)} characters (minimum 50)")

        is_valid = len(issues) == 0

        if not is_valid:
            self.logger.warning("Script validation failed", issues=issues)

        return is_valid, issues

    def sanitize_script(self, script: str) -> str:
        """
        Sanitize script for TTS by removing problematic characters.

        Args:
            script: Original script

        Returns:
            Sanitized script
        """
        sanitized = script

        # Remove forbidden characters
        for char in self.FORBIDDEN_CHARS:
            sanitized = sanitized.replace(char, "")

        # Remove excessive parentheses (keep first N)
        paren_sections = re.findall(r"\([^)]*\)", sanitized)
        if len(paren_sections) > self.MAX_PARENTHESES:
            for section in paren_sections[self.MAX_PARENTHESES :]:
                sanitized = sanitized.replace(section, "")

        # Normalize whitespace
        sanitized = re.sub(r"\s+", " ", sanitized)
        sanitized = re.sub(r"\n\s*\n", "\n", sanitized)

        return sanitized.strip()

    def estimate_duration_seconds(self, script: str, words_per_minute: int = 150) -> int:
        """
        Estimate duration in seconds based on word count.

        Args:
            script: Script text
            words_per_minute: Average speaking rate (default 150)

        Returns:
            Estimated duration in seconds
        """
        # Remove speaker attributions for word count
        text_only = re.sub(r"CASTER_\d+:\s*", "", script)

        # Count words
        words = len(text_only.split())

        # Calculate duration
        duration_minutes = words / words_per_minute
        duration_seconds = int(duration_minutes * 60)

        return duration_seconds
