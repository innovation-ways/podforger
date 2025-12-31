"""
Field length constants for schema validation.

Provides consistent limits across all Pydantic schemas to prevent:
- Memory exhaustion from extremely long strings
- Database column overflow
- DoS attacks via payload inflation

Reference: Security Audit Report Section 2.2
"""

# ==============================================================================
# Identity & Authentication Fields
# ==============================================================================
MAX_EMAIL_LENGTH = 254  # RFC 5321 compliant
MAX_NAME_LENGTH = 100  # First/last name
MAX_FULL_NAME_LENGTH = 255  # Combined display name
MAX_PASSWORD_LENGTH = 128  # bcrypt practical limit
MIN_PASSWORD_LENGTH = 12  # Security requirement

# ==============================================================================
# Content Fields
# ==============================================================================
MAX_TITLE_LENGTH = 255  # Titles, subjects
MAX_SHORT_TEXT_LENGTH = 500  # Short descriptions, topic focus
MAX_DESCRIPTION_LENGTH = 5000  # Standard descriptions
MAX_LONG_DESCRIPTION_LENGTH = 10000  # Extended content
MAX_SCRIPT_CONTENT_LENGTH = 500000  # Episode scripts (allow 500K chars)
MAX_MESSAGE_LENGTH = 10000  # User messages, feedback
MAX_ADMIN_NOTES_LENGTH = 10000  # Admin internal notes

# ==============================================================================
# Technical Fields
# ==============================================================================
MAX_URL_LENGTH = 2048  # URLs, links
MAX_UUID_LENGTH = 36  # Standard UUID format
MAX_TOKEN_LENGTH = 512  # JWT tokens, API keys
MAX_SHORT_TOKEN_LENGTH = 128  # Reset tokens, verification codes
MAX_CODE_LENGTH = 10  # Short verification codes
MAX_PHONE_LENGTH = 20  # Phone numbers

# ==============================================================================
# Type/Status/Category Fields
# ==============================================================================
MAX_TYPE_LENGTH = 50  # Type identifiers
MAX_STATUS_LENGTH = 50  # Status values
MAX_ROLE_LENGTH = 20  # Role identifiers
MAX_TIER_LENGTH = 50  # Tier names
MAX_CATEGORY_LENGTH = 100  # Categories
MAX_LANGUAGE_CODE_LENGTH = 10  # ISO 639-1/BCP-47

# ==============================================================================
# Voice/Audio Fields
# ==============================================================================
MAX_VOICE_PROVIDER_LENGTH = 50  # Provider names
MAX_VOICE_FILENAME_LENGTH = 200  # Voice file names
MAX_FILE_PATH_LENGTH = 500  # File system paths
MAX_AUDIO_CODEC_LENGTH = 50  # Audio codec names

# ==============================================================================
# Caster/Profile Fields
# ==============================================================================
MAX_CASTER_NAME_LENGTH = 200  # Caster display names
MAX_BIO_LENGTH = 5000  # Biographies
MAX_PERSONALITY_TRAITS_LENGTH = 2000  # Personality descriptions
MAX_EXPERTISE_AREA_LENGTH = 100  # Single expertise area

# ==============================================================================
# Search/Query Fields
# ==============================================================================
MAX_SEARCH_QUERY_LENGTH = 500  # Search queries
MAX_FILTER_VALUE_LENGTH = 255  # Filter parameter values

# ==============================================================================
# Error/Logging Fields
# ==============================================================================
MAX_ERROR_MESSAGE_LENGTH = 2000  # Error messages
MAX_REASON_LENGTH = 1000  # Cancellation/refund reasons
MAX_ACTION_LENGTH = 50  # Action identifiers

# ==============================================================================
# Stripe/Payment Fields
# ==============================================================================
MAX_STRIPE_ID_LENGTH = 255  # Stripe IDs (pm_, cs_, etc.)
MAX_CURRENCY_LENGTH = 3  # ISO 4217 currency codes

# ==============================================================================
# RSS/Feed Fields
# ==============================================================================
MAX_RSS_NAME_LENGTH = 200  # RSS source names
MAX_DOMAIN_LENGTH = 255  # Domain names
MAX_AUTHOR_LENGTH = 255  # Author names
