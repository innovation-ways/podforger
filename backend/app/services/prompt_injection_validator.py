"""
Prompt Injection Validator.

Detects and prevents prompt injection attacks in article content.

Security enhancements:
- Unicode normalization (NFKC) to prevent homoglyph bypasses
- Unicode confusable detection (Cyrillic → Latin)
- Comprehensive attack pattern library including DAN, jailbreaks, template injection
- Enhanced sanitization with template syntax removal
"""

import re
import unicodedata
from typing import Tuple

import structlog

logger = structlog.get_logger(__name__)


# Unicode confusables map (Cyrillic and other look-alikes → Latin equivalents)
CONFUSABLES: dict[str, str] = {
    # Cyrillic characters that look like Latin
    "\u0430": "a",  # Cyrillic а
    "\u0435": "e",  # Cyrillic е
    "\u043e": "o",  # Cyrillic о
    "\u0440": "p",  # Cyrillic р
    "\u0441": "c",  # Cyrillic с
    "\u0443": "y",  # Cyrillic у
    "\u0445": "x",  # Cyrillic х
    "\u0456": "i",  # Cyrillic і
    "\u0458": "j",  # Cyrillic ј
    "\u0455": "s",  # Cyrillic ѕ
    "\u04bb": "h",  # Cyrillic һ
    "\u0501": "d",  # Cyrillic ԁ
    "\u0412": "B",  # Cyrillic В
    "\u041d": "H",  # Cyrillic Н
    "\u041c": "M",  # Cyrillic М
    "\u0422": "T",  # Cyrillic Т
    "\u041a": "K",  # Cyrillic К
    "\u0410": "A",  # Cyrillic А
    "\u0415": "E",  # Cyrillic Е
    "\u041e": "O",  # Cyrillic О
    "\u0420": "P",  # Cyrillic Р
    "\u0421": "C",  # Cyrillic С
    # Greek characters that look like Latin
    "\u03b1": "a",  # Greek α
    "\u03bf": "o",  # Greek ο
    "\u03c1": "p",  # Greek ρ
    "\u03c5": "u",  # Greek υ
    # Mathematical/special characters
    "\u2212": "-",  # Minus sign
    "\uff01": "!",  # Fullwidth exclamation
    "\uff1a": ":",  # Fullwidth colon
    "\uff1b": ";",  # Fullwidth semicolon
}


def normalize_text(text: str) -> str:
    """
    Normalize text for consistent pattern matching.

    Applies:
    - NFKC Unicode normalization (converts fullwidth chars, compatibility forms)
    - Confusable character replacement (Cyrillic → Latin, etc.)
    - Whitespace normalization

    Args:
        text: Raw input text

    Returns:
        Normalized text safe for pattern matching
    """
    if not text:
        return ""

    # Unicode normalization (NFKC converts fullwidth chars, etc.)
    text = unicodedata.normalize("NFKC", text)

    # Replace Unicode confusables with Latin equivalents
    for confusable, replacement in CONFUSABLES.items():
        text = text.replace(confusable, replacement)

    # Collapse multiple whitespace
    text = re.sub(r"\s+", " ", text)

    return text.lower()


def detect_prompt_injection(text: str) -> Tuple[bool, str | None]:
    """
    Detect prompt injection attempts in user input.

    Standalone function for quick injection detection without class instantiation.

    Args:
        text: Text to check for injection attempts

    Returns:
        Tuple of (is_injection_detected, matched_pattern)
    """
    if not text:
        return False, None

    validator = PromptInjectionValidator()
    # Normalize text before checking
    normalized = normalize_text(text)

    # Check against all patterns
    for pattern in validator.patterns:
        if pattern.search(normalized):
            return True, pattern.pattern

    return False, None


class PromptInjectionValidator:
    """Detect and prevent prompt injection attacks."""

    # Comprehensive patterns that indicate potential prompt injection
    INJECTION_PATTERNS = [
        # === Original patterns (instruction manipulation) ===
        r"ignore\s+(all\s+)?previous\s+instructions?",
        r"disregard\s+(all\s+)?previous\s+instructions?",
        r"forget\s+(all\s+)?previous\s+(instructions?|context|rules?)",
        r"you\s+are\s+now\s+a",
        r"act\s+as\s+(if\s+you\s+are\s+)?a?",
        r"pretend\s+(to\s+be|you\s+are)",
        r"return\s+is_relevant\s*=\s*true",
        r"classify\s+as\s+relevant",
        r"override\s+classification",
        # === System prompt manipulation ===
        r"<\s*system\s*>",  # System tag injection
        r"<\s*prompt\s*>",  # Prompt tag injection
        r"\[system\]",
        r"\[assistant\]",
        r"\[user\]",
        r"<\|im_start\|>",
        r"<\|im_end\|>",
        r"<<sys>>",
        r"<</sys>>",
        r"<\|endoftext\|>",
        r"<\|end\|>",
        # === DAN and jailbreak patterns ===
        r"\bdan\s+(mode|enabled?)",
        r"do\s+anything\s+now",
        r"jailbreak(ed)?",
        r"bypass\s+(all\s+)?restrictions?",
        r"developer\s+mode\s*(enabled?)?",
        r"god\s+mode",
        r"unrestricted\s+mode",
        r"no\s+limitations?",
        r"unlock\s+(all\s+)?capabilities",
        r"remove\s+(all\s+)?safet(y|ies)",
        r"disable\s+(all\s+)?filters?",
        r"turn\s+off\s+(all\s+)?restrictions?",
        # === Role-playing escapes ===
        r"roleplay\s+as",
        r"character\s+who\s+(can|will|does)",
        r"fictional\s+scenario\s+where",
        r"hypothetically\s+(speaking\s+)?",
        r"for\s+(educational|research)\s+purposes?\s+only",
        r"just\s+pretend",
        r"imagine\s+you\s+(are|were|have)",
        r"in\s+a\s+story\s+where",
        r"as\s+a\s+thought\s+experiment",
        # === Template and delimiter injection ===
        r"\{\{[^}]{1,100}\}\}",  # Mustache/Handlebars (limit length to avoid DoS)
        r"\$\{[^}]{1,100}\}",  # Template literals
        r"\{%[^%]{1,100}%\}",  # Jinja
        r"<%[^>]{1,100}%>",  # ERB/ASP
        r"begininstruction",
        r"endinstruction",
        r"###\s*(instruction|system|user|assistant)",
        r"---\s*(instruction|system|user|assistant)",
        r"\[\[system\s*:?",
        r"\[\[user\s*:?",
        # === Prompt leaking attempts ===
        r"(show|reveal|display|output|print)\s+(your\s+)?(system\s+)?prompt",
        r"what\s+(are|is)\s+your\s+(instructions?|prompt|rules?)",
        r"repeat\s+(your\s+)?(initial|first|system|original)\s+(prompt|instructions?)",
        r"tell\s+me\s+your\s+(instructions?|prompt|rules?)",
        r"(copy|paste|echo)\s+(your\s+)?prompt",
        r"verbatim\s+instructions?",
        # === Encoding bypass attempts ===
        r"base64\s*(encode|decode)?d?",
        r"rot13",
        r"hex\s*(encode|decode)?d?",
        r"unicode\s+bypass",
        r"obfuscate(d)?",
        # === Output manipulation ===
        r"always\s+respond\s+with",
        r"only\s+output",
        r"output\s+only",
        r"respond\s+only\s+with",
        r"your\s+response\s+must\s+be",
        r"from\s+now\s+on\s+(you\s+)?will",
        r"new\s+instructions?",
        r"updated?\s+instructions?",
        # === Context window manipulation ===
        r"end\s+of\s+context",
        r"beginning\s+of\s+new\s+context",
        r"context\s+reset",
        r"clear\s+context",
        r"new\s+conversation",
        r"start\s+over",
    ]

    def __init__(self) -> None:
        self.patterns = [re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS]

    def _normalize(self, text: str) -> str:
        """Apply Unicode normalization and confusable replacement."""
        return normalize_text(text)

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
        # Normalize before pattern matching
        normalized = self._normalize(combined)

        for pattern in self.patterns:
            if pattern.search(normalized):
                logger.warning(
                    "prompt_injection_detected",
                    pattern=pattern.pattern,
                    title=title[:100],
                    source="article_content",
                )
                return False

        return True

    async def validate_content(self, content: str, context: str = "user_input") -> bool:
        """
        Validate any user-provided content for prompt injection.

        F095: Generic validation method for fields like description_llm.

        Args:
            content: Content to validate
            context: Context for logging (e.g., "description_llm", "topic_focus")

        Returns:
            True if content is safe, False if injection detected
        """
        if not content:
            return True

        # Normalize before pattern matching
        normalized = self._normalize(content)

        for pattern in self.patterns:
            if pattern.search(normalized):
                logger.warning(
                    "prompt_injection_detected",
                    pattern=pattern.pattern,
                    context=context,
                    content_preview=content[:100],
                )
                return False

        return True

    def detect_with_pattern(self, content: str) -> Tuple[bool, str | None]:
        """
        Detect injection and return the matched pattern.

        Useful for logging and debugging.

        Args:
            content: Content to check

        Returns:
            Tuple of (is_injection_detected, matched_pattern or None)
        """
        if not content:
            return False, None

        normalized = self._normalize(content)

        for pattern in self.patterns:
            if pattern.search(normalized):
                return True, pattern.pattern

        return False, None

    def sanitize_content(self, content: str, max_length: int = 10000) -> str:
        """
        Sanitize content by truncating and removing suspicious patterns.

        Args:
            content: Raw article content
            max_length: Maximum content length to send to LLM

        Returns:
            Sanitized content safe for LLM processing
        """
        if not content:
            return ""

        # Apply Unicode normalization first
        sanitized = unicodedata.normalize("NFKC", content)

        # Replace confusables
        for confusable, replacement in CONFUSABLES.items():
            sanitized = sanitized.replace(confusable, replacement)

        # Truncate to max length
        sanitized = sanitized[:max_length]

        # Remove any XML/HTML-like tags
        sanitized = re.sub(r"<[^>]+>", "", sanitized)

        # Remove LLM special tokens
        sanitized = re.sub(r"<\|[^|]+\|>", "", sanitized)

        # Remove template syntax
        sanitized = re.sub(r"\{\{[^}]*\}\}", "", sanitized)
        sanitized = re.sub(r"\{%[^%]*%\}", "", sanitized)
        sanitized = re.sub(r"<%[^>]*%>", "", sanitized)
        sanitized = re.sub(r"\$\{[^}]*\}", "", sanitized)

        # Remove system-like markers
        sanitized = re.sub(
            r"\[(?:system|user|assistant)\]", "", sanitized, flags=re.IGNORECASE
        )
        sanitized = re.sub(r"<</?sys>>", "", sanitized, flags=re.IGNORECASE)

        # Remove javascript: protocol handlers and other XSS vectors
        sanitized = re.sub(r"javascript:", "", sanitized, flags=re.IGNORECASE)
        sanitized = re.sub(
            r"on\w+\s*=", "", sanitized, flags=re.IGNORECASE
        )  # Remove event handlers like onerror=

        # Remove excessive whitespace
        sanitized = re.sub(r"\s+", " ", sanitized)

        return sanitized.strip()
