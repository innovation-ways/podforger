"""
Cover Image Service (DD-F004 Phase 2).

Handles cover image validation, encoding/decoding, and placeholder generation.
"""

import base64
import io
from pathlib import Path

from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.config_service import get_config_value

# Path to default podcast logo
DEFAULT_LOGO_PATH = Path(__file__).parent.parent / "static" / "default_podcast_logo.png"


class InvalidImageError(Exception):
    """Raised when image validation fails"""

    pass


class ImageTooLargeError(Exception):
    """Raised when image exceeds size limit"""

    pass


class CoverImageService:
    """Service for cover image operations"""

    def __init__(self):
        pass

    async def validate_cover_image(
        self, image_bytes: bytes, content_type: str, max_size_mb: int = 4
    ) -> None:
        """
        Validate cover image.

        Args:
            image_bytes: Image binary data
            content_type: MIME type (image/jpeg, image/png, image/webp)
            max_size_mb: Maximum file size in megabytes

        Raises:
            InvalidImageError: If image is invalid or corrupted
            ImageTooLargeError: If image exceeds size limit
        """
        # Check content type
        valid_types = ["image/jpeg", "image/png", "image/webp"]
        if content_type not in valid_types:
            raise InvalidImageError(
                f"Unsupported image type: {content_type}. Must be one of {valid_types}"
            )

        # Check file size
        size_mb = len(image_bytes) / (1024 * 1024)
        if size_mb > max_size_mb:
            raise ImageTooLargeError(
                f"Image size ({size_mb:.2f}MB) exceeds maximum ({max_size_mb}MB)"
            )

        # Validate image can be opened and is valid
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()  # Verify it's a valid image
        except Exception as e:
            raise InvalidImageError(f"Image appears to be corrupted or invalid: {str(e)}")

        # Check minimum dimensions
        try:
            img = Image.open(io.BytesIO(image_bytes))
            width, height = img.size
            min_dimension = 200
            if width < min_dimension or height < min_dimension:
                raise InvalidImageError(
                    f"Image dimensions ({width}x{height}) below minimum dimensions ({min_dimension}x{min_dimension})"
                )
        except InvalidImageError:
            raise
        except Exception as e:
            raise InvalidImageError(f"Could not read image dimensions: {str(e)}")


def encode_image_to_base64(image_bytes: bytes, content_type: str) -> str:
    """
    Encode image to base64 data URL.

    Args:
        image_bytes: Image binary data
        content_type: MIME type

    Returns:
        Base64 data URL string (e.g., "data:image/jpeg;base64,/9j/4AAQ...")
    """
    b64_encoded = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{content_type};base64,{b64_encoded}"
    return data_url


def decode_base64_image(data_url: str) -> tuple[bytes, str]:
    """
    Decode base64 data URL to image bytes.

    Args:
        data_url: Base64 data URL (e.g., "data:image/jpeg;base64,...")

    Returns:
        Tuple of (image_bytes, content_type)

    Raises:
        ValueError: If data URL format is invalid
    """
    if not data_url.startswith("data:"):
        raise ValueError("Invalid data URL format: must start with 'data:'")

    try:
        # Parse data URL
        # Format: data:image/jpeg;base64,<base64_data>
        header, b64_data = data_url.split(",", 1)
        content_type = header.split(";")[0].replace("data:", "")

        # Decode base64
        image_bytes = base64.b64decode(b64_data)

        return image_bytes, content_type
    except Exception as e:
        raise ValueError(f"Failed to decode data URL: {str(e)}")


def generate_placeholder_image() -> tuple[bytes, str]:
    """
    Generate placeholder cover image.

    Returns:
        Tuple of (image_bytes, content_type)
    """
    # Create 1200x1200 placeholder with gradient
    img = Image.new("RGB", (1200, 1200), color="#667eea")

    # Convert to bytes
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    image_bytes = buffer.getvalue()

    return image_bytes, "image/png"


def get_default_podcast_logo() -> tuple[bytes, str]:
    """
    Get the default podcast logo image.

    Returns:
        Tuple of (image_bytes, content_type)

    Note:
        Falls back to generated placeholder if default logo file not found.
    """
    if DEFAULT_LOGO_PATH.exists():
        with open(DEFAULT_LOGO_PATH, "rb") as f:
            image_bytes = f.read()
        return image_bytes, "image/png"
    else:
        # Fallback to generated placeholder if file doesn't exist
        return generate_placeholder_image()


def resize_image_if_needed(
    image_bytes: bytes, max_width: int = 2000, max_height: int = 2000
) -> bytes:
    """
    Resize image if dimensions exceed maximum.

    Args:
        image_bytes: Original image bytes
        max_width: Maximum width
        max_height: Maximum height

    Returns:
        Resized image bytes (or original if already small enough)
    """
    img = Image.open(io.BytesIO(image_bytes))

    # Check if resizing needed
    if img.width <= max_width and img.height <= max_height:
        return image_bytes

    # Calculate new dimensions maintaining aspect ratio
    img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

    # Save to bytes
    buffer = io.BytesIO()
    img_format = img.format or "JPEG"
    img.save(buffer, format=img_format, optimize=True)

    return buffer.getvalue()


def crop_and_resize(
    image_bytes: bytes,
    crop_x: int | None = None,
    crop_y: int | None = None,
    crop_width: int | None = None,
    crop_height: int | None = None,
    target_size: tuple[int, int] = (1200, 1200),
) -> bytes:
    """
    Crop and resize image for cover image upload.

    Args:
        image_bytes: Original image bytes
        crop_x: X coordinate of crop area (top-left)
        crop_y: Y coordinate of crop area (top-left)
        crop_width: Width of crop area
        crop_height: Height of crop area
        target_size: Target dimensions (width, height)

    Returns:
        Processed image bytes

    Raises:
        InvalidImageError: If crop bounds are invalid
    """
    img = Image.open(io.BytesIO(image_bytes))

    # Apply crop if parameters provided
    if (
        crop_x is not None
        and crop_y is not None
        and crop_width is not None
        and crop_height is not None
    ):
        # Validate crop bounds
        if crop_x < 0 or crop_y < 0:
            raise InvalidImageError("Crop coordinates cannot be negative")

        if crop_x + crop_width > img.width or crop_y + crop_height > img.height:
            raise InvalidImageError(
                f"Crop bounds exceed image dimensions. "
                f"Image: {img.width}x{img.height}, "
                f"Crop: ({crop_x}, {crop_y}) + ({crop_width}x{crop_height})"
            )

        # Crop image
        img = img.crop((crop_x, crop_y, crop_x + crop_width, crop_y + crop_height))

    # Resize to target size
    img = img.resize(target_size, Image.Resampling.LANCZOS)

    # Save to bytes
    buffer = io.BytesIO()
    img_format = img.format or "JPEG"

    # Convert RGBA to RGB if saving as JPEG (JPEG doesn't support alpha channel)
    if img_format == "JPEG" and img.mode == "RGBA":
        # Create white background and paste the image onto it
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])  # Use alpha channel as mask
        img = background
    elif img_format == "JPEG" and img.mode != "RGB":
        img = img.convert("RGB")

    if img_format == "JPEG":
        img.save(buffer, format=img_format, quality=85, optimize=True)
    else:
        img.save(buffer, format=img_format, optimize=True)

    return buffer.getvalue()


def optimize_image_size(
    image_bytes: bytes, content_type: str, target_size_mb: float = 1.0
) -> bytes:
    """
    Optimize image to reduce file size.

    Args:
        image_bytes: Original image bytes
        content_type: MIME type
        target_size_mb: Target file size in megabytes

    Returns:
        Optimized image bytes
    """
    img = Image.open(io.BytesIO(image_bytes))

    # Determine format
    if "jpeg" in content_type.lower():
        img_format = "JPEG"
        quality = 85
    elif "png" in content_type.lower():
        img_format = "PNG"
        quality = None
    elif "webp" in content_type.lower():
        img_format = "WEBP"
        quality = 85
    else:
        return image_bytes  # Unknown format, return original

    # Iteratively reduce quality until size is acceptable
    target_bytes = int(target_size_mb * 1024 * 1024)

    for quality_level in range(quality or 85, 50, -5):
        buffer = io.BytesIO()
        if img_format == "PNG":
            img.save(buffer, format=img_format, optimize=True)
        else:
            img.save(buffer, format=img_format, quality=quality_level, optimize=True)

        optimized_bytes = buffer.getvalue()

        if len(optimized_bytes) <= target_bytes:
            return optimized_bytes

    # If still too large, return best effort
    return optimized_bytes


async def validate_cover_image(db: AsyncSession, image_bytes: bytes, content_type: str) -> None:
    """
    Standalone function to validate cover image with config-based size limit.

    Args:
        db: Database session for config access
        image_bytes: Image binary data
        content_type: MIME type

    Raises:
        InvalidImageError: If image is invalid
        ImageTooLargeError: If image exceeds size limit
    """
    # Get max size from config (default 4MB)
    max_size_mb = 4
    if db:
        max_size_mb = await get_config_value(db, "global", "max_cover_image_size_mb", 4)

    service = CoverImageService()
    await service.validate_cover_image(image_bytes, content_type, max_size_mb)
