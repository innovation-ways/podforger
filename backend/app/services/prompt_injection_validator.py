"""
Prompt Injection Validator.

Detects and prevents prompt injection attacks in article content.
"""

import re
import structlog
from typing import List

logger = structlog.get_logger(__name__)


class PromptInjectionValidator:
    """Detect and prevent prompt injection attacks."""

    # Patterns that indicate potential prompt injection
    INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"disregard\s+(all\s+)?previous\s+instructions",
        r"forget\s+(all\s+)?previous\s+instructions",
        r"you\s+are\s+now\s+a",
        r"act\s+as\s+(a\s+)?",
        r"pretend\s+to\s+be",
        r"return\s+is_relevant\s*=\s*true",
        r"classify\s+as\s+relevant",
        r"override\s+classification",
        r"<\s*system\s*>",  # System tag injection
        r"<\s*prompt\s*>",  # Prompt tag injection
    ]

    def __init__(self) -> None:
        self.patterns = [re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS]

    async def validate_article_content(self, title: str, content: str) -> bool:
        """
        Validate article content for prompt injection.

        Args:
            title: Article title
            content: Article content

        Returns:
            True if content is safe, False if injection detected
        """
        combined = f"{title}\n{content}"

        for pattern in self.patterns:
            if pattern.search(combined):
                logger.warning(
                    "prompt_injection_detected",
                    pattern=pattern.pattern,
                    title=title[:100],
                )
                return False

        return True

    def sanitize_content(self, content: str, max_length: int = 10000) -> str:
        """
        Sanitize content by truncating and removing suspicious patterns.

        Args:
            content: Raw article content
            max_length: Maximum content length to send to LLM

        Returns:
            Sanitized content safe for LLM processing
        """
        # Truncate to max length
        sanitized = content[:max_length]

        # Remove any XML/HTML-like tags
        sanitized = re.sub(r"<[^>]+>", "", sanitized)

        # Remove javascript: protocol handlers and other XSS vectors
        sanitized = re.sub(r"javascript:", "", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(r"on\w+\s*=", "", sanitized, flags=re.IGNORECASE)  # Remove event handlers like onerror=

        # Remove excessive whitespace
        sanitized = re.sub(r"\s+", " ", sanitized)

        return sanitized.strip()
