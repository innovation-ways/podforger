"""
Unit tests for Cover Image Service (DD-F004 Phase 2).

Tests cover image validation, encoding/decoding, and placeholder generation.
"""

import base64
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from PIL import Image

from app.services.cover_image_service import (
    CoverImageService,
    ImageTooLargeError,
    InvalidImageError,
    crop_and_resize,
    decode_base64_image,
    encode_image_to_base64,
    generate_placeholder_image,
    get_default_podcast_logo,
    optimize_image_size,
    resize_image_if_needed,
    validate_cover_image,
)


class TestCoverImageService:
    """Tests for CoverImageService class."""

    @pytest.fixture
    def service(self):
        """Create CoverImageService instance."""
        return CoverImageService()

    @pytest.fixture
    def valid_jpeg_image(self) -> bytes:
        """Create a valid JPEG image for testing."""
        img = Image.new("RGB", (500, 500), color="red")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    @pytest.fixture
    def valid_png_image(self) -> bytes:
        """Create a valid PNG image for testing."""
        img = Image.new("RGB", (500, 500), color="blue")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return buffer.getvalue()

    @pytest.fixture
    def small_image(self) -> bytes:
        """Create an image below minimum dimensions."""
        img = Image.new("RGB", (100, 100), color="green")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    @pytest.mark.asyncio
    async def test_validate_cover_image_valid_jpeg(self, service, valid_jpeg_image):
        """Test validation passes for valid JPEG image."""
        # Should not raise
        await service.validate_cover_image(
            image_bytes=valid_jpeg_image,
            content_type="image/jpeg",
            max_size_mb=4
        )

    @pytest.mark.asyncio
    async def test_validate_cover_image_valid_png(self, service, valid_png_image):
        """Test validation passes for valid PNG image."""
        # Should not raise
        await service.validate_cover_image(
            image_bytes=valid_png_image,
            content_type="image/png",
            max_size_mb=4
        )

    @pytest.mark.asyncio
    async def test_validate_cover_image_invalid_content_type(self, service, valid_jpeg_image):
        """Test validation fails for unsupported content type."""
        with pytest.raises(InvalidImageError) as exc_info:
            await service.validate_cover_image(
                image_bytes=valid_jpeg_image,
                content_type="image/gif",
                max_size_mb=4
            )
        assert "Unsupported image type" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_cover_image_too_large(self, service, valid_jpeg_image):
        """Test validation fails for oversized image."""
        # Create a large image
        large_img = Image.new("RGB", (4000, 4000), color="red")
        buffer = io.BytesIO()
        large_img.save(buffer, format="JPEG", quality=100)
        large_bytes = buffer.getvalue()

        # Use very small max size to trigger error
        with pytest.raises(ImageTooLargeError) as exc_info:
            await service.validate_cover_image(
                image_bytes=large_bytes,
                content_type="image/jpeg",
                max_size_mb=0.001  # Very small limit
            )
        assert "exceeds maximum" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_cover_image_corrupted(self, service):
        """Test validation fails for corrupted image data."""
        corrupted_bytes = b"not an image"

        with pytest.raises(InvalidImageError) as exc_info:
            await service.validate_cover_image(
                image_bytes=corrupted_bytes,
                content_type="image/jpeg",
                max_size_mb=4
            )
        assert "corrupted or invalid" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_cover_image_below_minimum_dimensions(self, service, small_image):
        """Test validation fails for image below minimum dimensions."""
        with pytest.raises(InvalidImageError) as exc_info:
            await service.validate_cover_image(
                image_bytes=small_image,
                content_type="image/jpeg",
                max_size_mb=4
            )
        assert "below minimum dimensions" in str(exc_info.value)


class TestEncodeDecodeImage:
    """Tests for image encoding/decoding functions."""

    @pytest.fixture
    def sample_image_bytes(self) -> bytes:
        """Create sample image bytes."""
        img = Image.new("RGB", (100, 100), color="purple")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return buffer.getvalue()

    def test_encode_image_to_base64(self, sample_image_bytes):
        """Test encoding image to base64 data URL."""
        result = encode_image_to_base64(sample_image_bytes, "image/png")

        assert result.startswith("data:image/png;base64,")
        # Verify it contains valid base64 data
        base64_part = result.split(",")[1]
        decoded = base64.b64decode(base64_part)
        assert decoded == sample_image_bytes

    def test_decode_base64_image_valid(self, sample_image_bytes):
        """Test decoding valid base64 data URL."""
        data_url = f"data:image/png;base64,{base64.b64encode(sample_image_bytes).decode()}"

        image_bytes, content_type = decode_base64_image(data_url)

        assert image_bytes == sample_image_bytes
        assert content_type == "image/png"

    def test_decode_base64_image_invalid_format(self):
        """Test decoding fails for invalid data URL format."""
        with pytest.raises(ValueError) as exc_info:
            decode_base64_image("not a data url")
        assert "Invalid data URL format" in str(exc_info.value)

    def test_decode_base64_image_malformed(self):
        """Test decoding fails for malformed base64 data."""
        with pytest.raises(ValueError) as exc_info:
            decode_base64_image("data:image/png;base64,not-valid-base64!!!")
        assert "Failed to decode" in str(exc_info.value)

    def test_encode_decode_roundtrip(self, sample_image_bytes):
        """Test encoding then decoding returns original bytes."""
        encoded = encode_image_to_base64(sample_image_bytes, "image/jpeg")
        decoded_bytes, content_type = decode_base64_image(encoded)

        assert decoded_bytes == sample_image_bytes
        assert content_type == "image/jpeg"


class TestPlaceholderImage:
    """Tests for placeholder image generation."""

    def test_generate_placeholder_image(self):
        """Test placeholder image generation."""
        image_bytes, content_type = generate_placeholder_image()

        assert content_type == "image/png"
        assert len(image_bytes) > 0

        # Verify it's a valid image
        img = Image.open(io.BytesIO(image_bytes))
        assert img.size == (1200, 1200)
        assert img.mode == "RGB"

    def test_get_default_podcast_logo_fallback(self):
        """Test default logo falls back to placeholder if file doesn't exist."""
        with patch("app.services.cover_image_service.DEFAULT_LOGO_PATH") as mock_path:
            mock_path.exists.return_value = False

            image_bytes, content_type = get_default_podcast_logo()

            assert content_type == "image/png"
            assert len(image_bytes) > 0


class TestResizeImage:
    """Tests for image resizing functions."""

    @pytest.fixture
    def large_image(self) -> bytes:
        """Create a large image for resize testing."""
        img = Image.new("RGB", (3000, 2000), color="yellow")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    @pytest.fixture
    def small_image(self) -> bytes:
        """Create a small image that doesn't need resizing."""
        img = Image.new("RGB", (500, 500), color="cyan")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    def test_resize_image_if_needed_large_image(self, large_image):
        """Test resizing large image."""
        result = resize_image_if_needed(large_image, max_width=1000, max_height=1000)

        # Verify result is smaller
        img = Image.open(io.BytesIO(result))
        assert img.width <= 1000
        assert img.height <= 1000

    def test_resize_image_if_needed_small_image(self, small_image):
        """Test small image is not resized."""
        result = resize_image_if_needed(small_image, max_width=2000, max_height=2000)

        # Should return original bytes
        assert result == small_image


class TestCropAndResize:
    """Tests for crop and resize function."""

    @pytest.fixture
    def source_image(self) -> bytes:
        """Create source image for cropping."""
        img = Image.new("RGB", (800, 600), color="orange")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    def test_crop_and_resize_with_crop_params(self, source_image):
        """Test cropping and resizing with crop parameters."""
        result = crop_and_resize(
            image_bytes=source_image,
            crop_x=100,
            crop_y=100,
            crop_width=400,
            crop_height=400,
            target_size=(200, 200)
        )

        img = Image.open(io.BytesIO(result))
        assert img.size == (200, 200)

    def test_crop_and_resize_without_crop_params(self, source_image):
        """Test resizing without cropping."""
        result = crop_and_resize(
            image_bytes=source_image,
            target_size=(300, 300)
        )

        img = Image.open(io.BytesIO(result))
        assert img.size == (300, 300)

    def test_crop_and_resize_invalid_negative_coords(self, source_image):
        """Test crop fails with negative coordinates."""
        with pytest.raises(InvalidImageError) as exc_info:
            crop_and_resize(
                image_bytes=source_image,
                crop_x=-10,
                crop_y=0,
                crop_width=100,
                crop_height=100
            )
        assert "cannot be negative" in str(exc_info.value)

    def test_crop_and_resize_crop_exceeds_bounds(self, source_image):
        """Test crop fails when bounds exceed image dimensions."""
        with pytest.raises(InvalidImageError) as exc_info:
            crop_and_resize(
                image_bytes=source_image,
                crop_x=700,
                crop_y=500,
                crop_width=200,
                crop_height=200
            )
        assert "exceed image dimensions" in str(exc_info.value)


class TestOptimizeImageSize:
    """Tests for image optimization function."""

    @pytest.fixture
    def jpeg_image(self) -> bytes:
        """Create JPEG image for optimization testing."""
        img = Image.new("RGB", (1000, 1000), color="magenta")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=100)
        return buffer.getvalue()

    def test_optimize_image_size_jpeg(self, jpeg_image):
        """Test JPEG optimization."""
        result = optimize_image_size(
            image_bytes=jpeg_image,
            content_type="image/jpeg",
            target_size_mb=1.0
        )

        # Result should be valid JPEG
        img = Image.open(io.BytesIO(result))
        assert img.format == "JPEG"

    def test_optimize_image_size_png(self):
        """Test PNG optimization."""
        img = Image.new("RGB", (500, 500), color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        png_bytes = buffer.getvalue()

        result = optimize_image_size(
            image_bytes=png_bytes,
            content_type="image/png",
            target_size_mb=1.0
        )

        # Result should be valid PNG
        img = Image.open(io.BytesIO(result))
        assert img.format == "PNG"

    def test_optimize_image_size_unknown_format(self, jpeg_image):
        """Test optimization returns original for unknown format."""
        result = optimize_image_size(
            image_bytes=jpeg_image,
            content_type="image/bmp",
            target_size_mb=1.0
        )

        # Should return original bytes unchanged
        assert result == jpeg_image


class TestValidateCoverImageStandalone:
    """Tests for standalone validate_cover_image function."""

    @pytest.fixture
    def valid_image(self) -> bytes:
        """Create valid test image."""
        img = Image.new("RGB", (500, 500), color="teal")
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG")
        return buffer.getvalue()

    @pytest.mark.asyncio
    async def test_validate_cover_image_standalone_without_db(self, valid_image):
        """Test standalone validation without database session."""
        # Should not raise
        await validate_cover_image(
            db=None,
            image_bytes=valid_image,
            content_type="image/jpeg"
        )

    @pytest.mark.asyncio
    async def test_validate_cover_image_standalone_with_db(self, valid_image):
        """Test standalone validation with mocked database session."""
        mock_db = AsyncMock()

        with patch("app.services.cover_image_service.get_config_value") as mock_config:
            mock_config.return_value = 4  # 4MB max size

            await validate_cover_image(
                db=mock_db,
                image_bytes=valid_image,
                content_type="image/jpeg"
            )

            mock_config.assert_called_once_with(mock_db, "global", "max_cover_image_size_mb", 4)

    @pytest.mark.asyncio
    async def test_validate_cover_image_standalone_invalid(self):
        """Test standalone validation fails for invalid image."""
        with pytest.raises(InvalidImageError):
            await validate_cover_image(
                db=None,
                image_bytes=b"not an image",
                content_type="image/jpeg"
            )
