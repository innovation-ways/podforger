"""Unit tests for User Pydantic schemas."""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user import (
    UserPreferencesRead,
    UserRead,
    UserCreate,
    UserUpdate,
    PasswordResetRequest,
    PasswordResetConfirm,
    LoginResponse,
    EmailVerificationRequest,
    AvatarUploadResponse,
    AvatarInfoResponse,
)


class TestUserPreferencesRead:
    """Tests for UserPreferencesRead schema."""

    def test_valid_preferences(self):
        """Test creating preferences with valid data."""
        prefs = UserPreferencesRead(
            theme="dark",
            email_on_episode_complete=True,
            email_on_episode_error=False,
            email_on_podcast_invite=True,
            email_weekly_digest=False,
            email_marketing=False,
        )
        assert prefs.theme == "dark"
        assert prefs.email_on_episode_complete is True
        assert prefs.email_on_episode_error is False

    def test_default_values(self):
        """Test default values are applied."""
        prefs = UserPreferencesRead()
        assert prefs.theme == "system"
        assert prefs.email_on_episode_complete is True
        assert prefs.email_on_episode_error is True
        assert prefs.email_on_podcast_invite is True
        assert prefs.email_weekly_digest is False
        assert prefs.email_marketing is False

    def test_camelcase_alias_input(self):
        """Test camelCase input is accepted."""
        prefs = UserPreferencesRead(
            theme="light",
            emailOnEpisodeComplete=False,
            emailOnEpisodeError=True,
        )
        assert prefs.email_on_episode_complete is False
        assert prefs.email_on_episode_error is True

    def test_serialization_preserves_alias(self):
        """Test serialization uses proper aliases."""
        prefs = UserPreferencesRead(theme="dark")
        data = prefs.model_dump(by_alias=True)
        assert "emailOnEpisodeComplete" in data


class TestUserRead:
    """Tests for UserRead schema."""

    def test_valid_user_read(self):
        """Test creating user read schema with all required fields."""
        now = datetime.now()
        user = UserRead(
            id=1,
            email="test@example.com",
            role="user",
            isActive=True,
            isVerified=True,
            isSuperuser=False,
            createdDate=now,
            updatedDate=now,
        )
        assert user.user_id == 1
        assert user.email == "test@example.com"
        assert user.is_active is True
        assert user.is_verified is True

    def test_user_read_with_optional_fields(self):
        """Test user read with optional fields populated."""
        now = datetime.now()
        user = UserRead(
            id=2,
            email="user@example.com",
            firstName="John",
            lastName="Doe",
            role="admin",
            isActive=True,
            isVerified=True,
            isSuperuser=True,
            timezone="America/New_York",
            country="US",
            preferredLanguage="en-US",
            hasAvatar=True,
            createdDate=now,
            updatedDate=now,
        )
        assert user.first_name == "John"
        assert user.last_name == "Doe"
        assert user.timezone == "America/New_York"
        assert user.country == "US"
        assert user.has_avatar is True

    def test_user_read_defaults(self):
        """Test default values for optional fields."""
        now = datetime.now()
        user = UserRead(
            id=1,
            email="test@example.com",
            role="user",
            isActive=True,
            isVerified=False,
            isSuperuser=False,
            createdDate=now,
            updatedDate=now,
        )
        assert user.timezone == "UTC"
        assert user.preferred_language == "en"
        assert user.has_avatar is False
        assert user.preferences is None

    def test_invalid_email_rejected(self):
        """Test invalid email is rejected."""
        now = datetime.now()
        with pytest.raises(ValidationError) as exc_info:
            UserRead(
                id=1,
                email="invalid-email",
                role="user",
                isActive=True,
                isVerified=False,
                isSuperuser=False,
                createdDate=now,
                updatedDate=now,
            )
        errors = exc_info.value.errors()
        assert any("email" in str(err).lower() for err in errors)

    def test_serialization_by_alias(self):
        """Test serialization with aliases."""
        now = datetime.now()
        user = UserRead(
            id=1,
            email="test@example.com",
            role="user",
            isActive=True,
            isVerified=True,
            isSuperuser=False,
            createdDate=now,
            updatedDate=now,
        )
        data = user.model_dump(by_alias=True)
        assert "id" in data
        assert "isActive" in data
        assert "createdDate" in data


class TestUserCreate:
    """Tests for UserCreate schema."""

    def test_valid_user_create(self):
        """Test creating user with valid password."""
        user = UserCreate(
            email="test@example.com",
            password="SecurePassword123!",
        )
        assert user.email == "test@example.com"
        assert user.password == "SecurePassword123!"

    def test_valid_user_create_with_names(self):
        """Test creating user with optional names."""
        user = UserCreate(
            email="test@example.com",
            password="SecurePassword123!",
            firstName="John",
            lastName="Doe",
        )
        assert user.first_name == "John"
        assert user.last_name == "Doe"

    def test_password_min_length(self):
        """Test password minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="Short1!",
            )
        errors = exc_info.value.errors()
        assert len(errors) > 0

    def test_password_missing_uppercase(self):
        """Test password requires uppercase letter."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="nouppercase123!",
            )
        errors = exc_info.value.errors()
        assert any("uppercase" in str(err).lower() for err in errors)

    def test_password_missing_lowercase(self):
        """Test password requires lowercase letter."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="NOLOWERCASE123!",
            )
        errors = exc_info.value.errors()
        assert any("lowercase" in str(err).lower() for err in errors)

    def test_password_missing_digit(self):
        """Test password requires digit."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="NoDigitsHere!!!",
            )
        errors = exc_info.value.errors()
        assert any("digit" in str(err).lower() for err in errors)

    def test_password_missing_special_char(self):
        """Test password requires special character."""
        with pytest.raises(ValidationError) as exc_info:
            UserCreate(
                email="test@example.com",
                password="NoSpecialChar123",
            )
        errors = exc_info.value.errors()
        assert any("special" in str(err).lower() for err in errors)

    def test_password_max_length(self):
        """Test password maximum length validation."""
        with pytest.raises(ValidationError):
            UserCreate(
                email="test@example.com",
                password="A" * 129 + "a1!",
            )

    def test_create_update_dict(self):
        """Test create_update_dict method for FastAPI-Users compatibility."""
        user = UserCreate(
            email="test@example.com",
            password="SecurePassword123!",
        )
        data = user.create_update_dict()
        assert "email" in data
        assert "password" in data

    def test_create_update_dict_superuser(self):
        """Test create_update_dict_superuser method."""
        user = UserCreate(
            email="test@example.com",
            password="SecurePassword123!",
        )
        data = user.create_update_dict_superuser()
        assert "email" in data

    def test_name_max_length(self):
        """Test name maximum length validation."""
        with pytest.raises(ValidationError):
            UserCreate(
                email="test@example.com",
                password="SecurePassword123!",
                firstName="A" * 101,
            )


class TestUserUpdate:
    """Tests for UserUpdate schema."""

    def test_all_fields_optional(self):
        """Test all fields are optional."""
        update = UserUpdate()
        assert update.password is None
        assert update.email is None
        assert update.first_name is None

    def test_partial_update(self):
        """Test partial update with some fields."""
        update = UserUpdate(
            firstName="Jane",
            timezone="Europe/London",
        )
        assert update.first_name == "Jane"
        assert update.timezone == "Europe/London"

    def test_password_validation_when_provided(self):
        """Test password validation is applied when provided."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(password="weak")
        errors = exc_info.value.errors()
        assert len(errors) > 0

    def test_valid_password_update(self):
        """Test valid password is accepted."""
        update = UserUpdate(password="NewSecurePassword123!")
        assert update.password == "NewSecurePassword123!"

    def test_country_code_validation_valid(self):
        """Test valid country codes are accepted."""
        update = UserUpdate(country="US")
        assert update.country == "US"

        update2 = UserUpdate(country="PT")
        assert update2.country == "PT"

    def test_country_code_validation_lowercase_rejected(self):
        """Test lowercase country code is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(country="us")
        errors = exc_info.value.errors()
        assert any("2-letter uppercase" in str(err) for err in errors)

    def test_country_code_validation_wrong_length(self):
        """Test wrong length country code is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(country="USA")
        errors = exc_info.value.errors()
        assert len(errors) > 0

    def test_language_code_validation_valid(self):
        """Test valid language codes are accepted."""
        update = UserUpdate(preferredLanguage="en")
        assert update.preferred_language == "en"

        update2 = UserUpdate(preferredLanguage="pt-BR")
        assert update2.preferred_language == "pt-BR"

    def test_language_code_validation_invalid(self):
        """Test invalid language code is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UserUpdate(preferredLanguage="EN")  # Must be lowercase
        errors = exc_info.value.errors()
        assert any("ISO 639-1" in str(err) for err in errors)

    def test_country_null_allowed(self):
        """Test null country is allowed."""
        update = UserUpdate(country=None)
        assert update.country is None

    def test_language_null_allowed(self):
        """Test null language is allowed."""
        update = UserUpdate(preferredLanguage=None)
        assert update.preferred_language is None


class TestPasswordResetRequest:
    """Tests for PasswordResetRequest schema."""

    def test_valid_email(self):
        """Test valid email is accepted."""
        request = PasswordResetRequest(email="test@example.com")
        assert request.email == "test@example.com"

    def test_invalid_email_rejected(self):
        """Test invalid email is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            PasswordResetRequest(email="not-an-email")
        errors = exc_info.value.errors()
        assert any("email" in str(err).lower() for err in errors)


class TestPasswordResetConfirm:
    """Tests for PasswordResetConfirm schema."""

    def test_valid_confirmation(self):
        """Test valid confirmation data."""
        token = "a" * 32  # 32 character token (minimum length)
        confirm = PasswordResetConfirm(
            token=token,
            newPassword="SecureNewPassword123!",
        )
        assert confirm.token == token
        assert confirm.new_password == "SecureNewPassword123!"

    def test_password_min_length(self):
        """Test password minimum length on confirmation."""
        with pytest.raises(ValidationError):
            PasswordResetConfirm(
                token="a" * 32,  # Valid token
                newPassword="Short1!",  # Invalid: too short
            )

    def test_camelcase_input(self):
        """Test camelCase input works."""
        confirm = PasswordResetConfirm(
            token="a" * 32,  # 32 character token (minimum length)
            newPassword="SecureNewPassword123!",
        )
        assert confirm.new_password == "SecureNewPassword123!"


class TestLoginResponse:
    """Tests for LoginResponse schema."""

    def test_valid_response(self):
        """Test valid login response."""
        response = LoginResponse(
            accessToken="jwt.token.here",
        )
        assert response.access_token == "jwt.token.here"
        assert response.token_type == "bearer"

    def test_custom_token_type(self):
        """Test custom token type."""
        response = LoginResponse(
            accessToken="jwt.token.here",
            tokenType="custom",
        )
        assert response.token_type == "custom"

    def test_serialization_by_alias(self):
        """Test serialization uses aliases."""
        response = LoginResponse(accessToken="test.token")
        data = response.model_dump(by_alias=True)
        assert "accessToken" in data
        assert "tokenType" in data


class TestEmailVerificationRequest:
    """Tests for EmailVerificationRequest schema."""

    def test_valid_token(self):
        """Test valid token is accepted."""
        token = "a" * 32  # 32 character token (minimum length)
        request = EmailVerificationRequest(token=token)
        assert request.token == token

    def test_token_required(self):
        """Test token is required."""
        with pytest.raises(ValidationError):
            EmailVerificationRequest()


class TestAvatarUploadResponse:
    """Tests for AvatarUploadResponse schema."""

    def test_valid_response(self):
        """Test valid avatar upload response."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=True,
            message="Avatar uploaded successfully",
            has_avatar=True,
            avatar_updated_date=now,
        )
        assert response.success is True
        assert response.has_avatar is True
        assert response.avatar_updated_date == now

    def test_failure_response(self):
        """Test failure response."""
        now = datetime.now()
        response = AvatarUploadResponse(
            success=False,
            message="Upload failed",
            has_avatar=False,
            avatar_updated_date=now,
        )
        assert response.success is False


class TestAvatarInfoResponse:
    """Tests for AvatarInfoResponse schema."""

    def test_with_avatar(self):
        """Test response when user has avatar."""
        now = datetime.now()
        response = AvatarInfoResponse(
            has_avatar=True,
            avatar_url="https://example.com/avatar.jpg",
            avatar_updated_date=now,
        )
        assert response.has_avatar is True
        assert response.avatar_url == "https://example.com/avatar.jpg"

    def test_without_avatar(self):
        """Test response when user has no avatar."""
        response = AvatarInfoResponse(has_avatar=False)
        assert response.has_avatar is False
        assert response.avatar_url is None
        assert response.avatar_updated_date is None
