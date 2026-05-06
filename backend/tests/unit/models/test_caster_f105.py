"""Unit tests for F105 - Caster Profile Picture Refactor.

Tests model changes for profile_pic field and removal of binary columns.
"""

import pytest

from app.models.caster import Caster
from app.models.caster_ref import CasterRef


class TestCasterModelF105:
    """Tests for Caster model F105 changes."""

    def test_caster_has_profile_pic_attribute(self):
        """Test that Caster model has profile_pic attribute."""
        caster = Caster(
            caster_name="Test Host",
            caster_bio="Test bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
            profile_pic="test_caster.png",
        )
        assert hasattr(caster, "profile_pic")
        assert caster.profile_pic == "test_caster.png"

    def test_caster_profile_pic_nullable(self):
        """Test that Caster profile_pic can be None."""
        caster = Caster(
            caster_name="Test Host",
            caster_bio="Test bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
        )
        assert caster.profile_pic is None

    def test_caster_has_profile_pic_property_true(self):
        """Test has_profile_pic property returns True when set."""
        caster = Caster(
            caster_name="Test Host",
            caster_bio="Test bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
            profile_pic="avatar.png",
        )
        assert caster.has_profile_pic is True

    def test_caster_has_profile_pic_property_false_when_none(self):
        """Test has_profile_pic property returns False when None."""
        caster = Caster(
            caster_name="Test Host",
            caster_bio="Test bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
            profile_pic=None,
        )
        assert caster.has_profile_pic is False

    def test_caster_has_profile_pic_property_false_when_empty(self):
        """Test has_profile_pic property returns False when empty string."""
        caster = Caster(
            caster_name="Test Host",
            caster_bio="Test bio",
            role="host",
            voice_provider="vibevoice",
            voice_filename="test_voice",
            profile_pic="",
        )
        assert caster.has_profile_pic is False

    def test_caster_no_avatar_binary_column(self):
        """Test that Caster model does NOT have avatar binary column after F105."""
        # Check the table columns
        columns = [c.name for c in Caster.__table__.columns]

        # F105: These columns should be removed
        assert "avatar" not in columns

    def test_caster_no_avatar_content_type_column(self):
        """Test that Caster model does NOT have avatar_content_type column."""
        columns = [c.name for c in Caster.__table__.columns]
        assert "avatar_content_type" not in columns

    def test_caster_has_profile_pic_column(self):
        """Test that Caster model has profile_pic column."""
        columns = [c.name for c in Caster.__table__.columns]
        assert "profile_pic" in columns


class TestCasterRefModelF105:
    """Tests for CasterRef model F105 changes."""

    def test_caster_ref_has_profile_pic_attribute(self):
        """Test that CasterRef model has profile_pic attribute."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
            profile_pic="alex_sterling.png",
        )
        assert hasattr(caster_ref, "profile_pic")
        assert caster_ref.profile_pic == "alex_sterling.png"

    def test_caster_ref_profile_pic_nullable(self):
        """Test that CasterRef profile_pic can be None."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
        )
        assert caster_ref.profile_pic is None

    def test_caster_ref_has_avatar_property_true_when_profile_pic_set(self):
        """Test has_avatar property returns True when profile_pic is set."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
            profile_pic="alex_sterling.png",
        )
        # has_avatar should now check profile_pic
        assert caster_ref.has_avatar is True

    def test_caster_ref_has_avatar_property_false_when_no_profile_pic(self):
        """Test has_avatar property returns False when profile_pic is None."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
            profile_pic=None,
        )
        assert caster_ref.has_avatar is False

    def test_caster_ref_has_avatar_property_false_when_empty_string(self):
        """Test has_avatar property returns False when profile_pic is empty."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
            profile_pic="",
        )
        assert caster_ref.has_avatar is False

    def test_caster_ref_has_profile_pic_alias(self):
        """Test has_profile_pic is alias for has_avatar."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
            profile_pic="alex_sterling.png",
        )
        assert caster_ref.has_profile_pic is True
        assert caster_ref.has_profile_pic == caster_ref.has_avatar

    def test_caster_ref_no_avatar_binary_attribute(self):
        """Test that CasterRef model does NOT have avatar binary attribute."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
        )
        # After F105, avatar binary column should be removed
        # Check that the column is not in the model
        columns = [c.name for c in CasterRef.__table__.columns]
        assert "avatar" not in columns

    def test_caster_ref_no_avatar_content_type_attribute(self):
        """Test that CasterRef model does NOT have avatar_content_type attribute."""
        columns = [c.name for c in CasterRef.__table__.columns]
        assert "avatar_content_type" not in columns

    def test_caster_ref_no_voice_sample_binary_attribute(self):
        """Test that CasterRef model does NOT have voice_sample binary attribute."""
        columns = [c.name for c in CasterRef.__table__.columns]
        assert "voice_sample" not in columns

    def test_caster_ref_no_voice_sample_content_type_attribute(self):
        """Test that CasterRef model does NOT have voice_sample_content_type attribute."""
        columns = [c.name for c in CasterRef.__table__.columns]
        assert "voice_sample_content_type" not in columns

    def test_caster_ref_has_voice_sample_checks_file(self):
        """Test has_voice_sample property checks voice_filename + file existence."""
        from unittest.mock import patch

        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename="alex_voice",
        )

        # Mock has_voice_sample_file to return True
        with patch(
            "app.services.caster_reference_service.has_voice_sample_file", return_value=True
        ):
            assert caster_ref.has_voice_sample is True

        # Mock has_voice_sample_file to return False
        with patch(
            "app.services.caster_reference_service.has_voice_sample_file", return_value=False
        ):
            assert caster_ref.has_voice_sample is False

    def test_caster_ref_has_voice_sample_false_when_no_filename(self):
        """Test has_voice_sample returns False when voice_filename is None."""
        caster_ref = CasterRef(
            content_area_slug="tech-news",
            caster_name="Alex Sterling",
            caster_bio="Tech expert",
            voice_filename=None,
        )
        # Should return False without even checking file existence
        assert caster_ref.has_voice_sample is False
