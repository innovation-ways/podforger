"""
Unit tests for CoverImageService (DD-F004 Phase 2).

Tests image validation, base64 encoding/decoding, and size limits.
"""
import pytest
from io import BytesIO
from PIL import Image, ImageDraw

from app.services.cover_image_service import (
    CoverImageService,
    InvalidImageError,
    ImageTooLargeError,
    validate_cover_image,
    encode_image_to_base64,
    decode_base64_image,
    generate_placeholder_image,
)


class TestCoverImageService:
    """Test suite for CoverImageService"""

    @pytest.fixture
    def service(self):
        """Create service instance"""
        return CoverImageService()

    @pytest.fixture
    def valid_jpeg_bytes(self):
        """Create valid JPEG image bytes"""
        img = Image.new('RGB', (1000, 1000), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        return buffer.getvalue()

    @pytest.fixture
    def valid_png_bytes(self):
        """Create valid PNG image bytes"""
        img = Image.new('RGB', (1000, 1000), color='blue')
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()

    @pytest.fixture
    def oversized_image_bytes(self):
        """Create image exceeding size limit"""
        # Create 5MB+ image with pattern data (doesn't compress well)
        # Using gradient pattern to prevent efficient compression, guaranteeing >4MB size
        img = Image.new('RGB', (5000, 5000))
        draw = ImageDraw.Draw(img)

        # Create a pattern that prevents compression
        for i in range(0, 5000, 10):
            for j in range(0, 5000, 10):
                color = (i % 256, j % 256, (i + j) % 256)
                draw.point((i, j), fill=color)

        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=95)
        return buffer.getvalue()

    @pytest.mark.asyncio
    async def test_validate_cover_image_valid_jpeg(self, service, valid_jpeg_bytes):
        """Should validate valid JPEG image"""
        # Should not raise
        await service.validate_cover_image(valid_jpeg_bytes, "image/jpeg")

    @pytest.mark.asyncio
    async def test_validate_cover_image_valid_png(self, service, valid_png_bytes):
        """Should validate valid PNG image"""
        # Should not raise
        await service.validate_cover_image(valid_png_bytes, "image/png")

    @pytest.mark.asyncio
    async def test_validate_cover_image_invalid_content_type(self, service, valid_jpeg_bytes):
        """Should reject invalid content type"""
        with pytest.raises(InvalidImageError, match="Unsupported image type"):
            await service.validate_cover_image(valid_jpeg_bytes, "image/gif")

    @pytest.mark.asyncio
    async def test_validate_cover_image_corrupted(self, service):
        """Should reject corrupted image data"""
        corrupted_bytes = b"not_a_real_image_just_random_bytes"

        with pytest.raises(InvalidImageError, match="corrupted"):
            await service.validate_cover_image(corrupted_bytes, "image/jpeg")

    @pytest.mark.asyncio
    async def test_validate_cover_image_exceeds_size_limit(self, service, oversized_image_bytes):
        """Should reject image exceeding size limit"""
        with pytest.raises(ImageTooLargeError, match="exceeds maximum"):
            await service.validate_cover_image(oversized_image_bytes, "image/jpeg")

    @pytest.mark.asyncio
    async def test_validate_cover_image_minimum_dimensions(self, service):
        """Should reject image with dimensions too small"""
        # Create 100x100 image (below minimum 400x400)
        img = Image.new('RGB', (100, 100), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        small_image_bytes = buffer.getvalue()

        with pytest.raises(InvalidImageError, match="minimum dimensions"):
            await service.validate_cover_image(small_image_bytes, "image/jpeg")

    def test_encode_image_to_base64(self, valid_jpeg_bytes):
        """Should encode image to base64 data URL"""
        data_url = encode_image_to_base64(valid_jpeg_bytes, "image/jpeg")

        assert data_url.startswith("data:image/jpeg;base64,")
        assert len(data_url) > 100

    def test_decode_base64_image(self, valid_jpeg_bytes):
        """Should decode base64 data URL back to bytes"""
        # Encode first
        data_url = encode_image_to_base64(valid_jpeg_bytes, "image/jpeg")

        # Decode
        decoded_bytes, content_type = decode_base64_image(data_url)

        assert decoded_bytes == valid_jpeg_bytes
        assert content_type == "image/jpeg"

    def test_decode_base64_image_invalid_format(self):
        """Should reject invalid data URL format"""
        with pytest.raises(ValueError, match="Invalid data URL"):
            decode_base64_image("not_a_data_url")

    def test_generate_placeholder_image(self):
        """Should generate placeholder image"""
        image_bytes, content_type = generate_placeholder_image()

        assert content_type == "image/png"
        assert len(image_bytes) > 0

        # Verify it's a valid image
        img = Image.open(BytesIO(image_bytes))
        assert img.format == "PNG"
        assert img.size == (1200, 1200)


class TestValidateCoverImage:
    """Test standalone validate_cover_image function"""

    @pytest.mark.asyncio
    async def test_validate_cover_image_function(self):
        """Should validate using standalone function"""
        img = Image.new('RGB', (1000, 1000), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        image_bytes = buffer.getvalue()

        # Should not raise
        await validate_cover_image(None, image_bytes, "image/jpeg")


class TestF058CoverImageOperations:
    """Test F058 cover image upload and crop operations"""

    @pytest.fixture
    def large_test_image_bytes(self):
        """Create 2000x2000 test image for cropping"""
        img = Image.new('RGB', (2000, 2000), color='purple')
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        return buffer.getvalue()

    def test_crop_and_resize_square_crop(self, large_test_image_bytes):
        """Should crop image to square with specified parameters"""
        from app.services.cover_image_service import crop_and_resize

        # Crop 500x500 square from center (750, 750)
        cropped_bytes = crop_and_resize(
            large_test_image_bytes,
            crop_x=750,
            crop_y=750,
            crop_width=500,
            crop_height=500,
            target_size=(1200, 1200)
        )

        # Verify dimensions
        img = Image.open(BytesIO(cropped_bytes))
        assert img.size == (1200, 1200)

    def test_crop_and_resize_no_crop_params(self, large_test_image_bytes):
        """Should resize without cropping when no crop params provided"""
        from app.services.cover_image_service import crop_and_resize

        # No crop params - should just resize
        resized_bytes = crop_and_resize(
            large_test_image_bytes,
            target_size=(1200, 1200)
        )

        # Verify dimensions
        img = Image.open(BytesIO(resized_bytes))
        assert img.size == (1200, 1200)

    def test_crop_and_resize_invalid_crop_bounds(self, large_test_image_bytes):
        """Should raise error for invalid crop bounds"""
        from app.services.cover_image_service import crop_and_resize, InvalidImageError

        # Crop bounds exceed image dimensions
        with pytest.raises(InvalidImageError, match="Crop bounds exceed"):
            crop_and_resize(
                large_test_image_bytes,
                crop_x=1900,
                crop_y=1900,
                crop_width=500,
                crop_height=500,
                target_size=(1200, 1200)
            )


class TestImageProcessing:
    """Test image processing utilities"""

    def test_resize_image_if_needed(self):
        """Should resize large images while maintaining aspect ratio"""
        from app.services.cover_image_service import resize_image_if_needed

        # Create 5000x5000 image
        img = Image.new('RGB', (5000, 5000), color='blue')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        large_image_bytes = buffer.getvalue()

        # Resize to max 2000x2000
        resized_bytes = resize_image_if_needed(large_image_bytes, max_width=2000, max_height=2000)

        # Verify resized
        resized_img = Image.open(BytesIO(resized_bytes))
        assert resized_img.width <= 2000
        assert resized_img.height <= 2000

    def test_optimize_image_size(self):
        """Should optimize JPEG quality to reduce file size"""
        from app.services.cover_image_service import optimize_image_size

        # Create large JPEG
        img = Image.new('RGB', (2000, 2000), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=95)
        large_bytes = buffer.getvalue()

        # Optimize
        optimized_bytes = optimize_image_size(large_bytes, "image/jpeg", target_size_mb=1)

        # Verify size reduced
        assert len(optimized_bytes) < len(large_bytes)
        assert len(optimized_bytes) < 1 * 1024 * 1024  # < 1MB
