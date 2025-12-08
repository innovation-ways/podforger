"""Unit tests for PromptTemplateService.

Tests prompt template loading, caching, and variable substitution.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.prompt_template_service import PromptTemplateService
from app.models.llm_extended import PromptTemplate


class TestPromptTemplateService:
    """Tests for PromptTemplateService."""

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        session = AsyncMock()
        return session

    @pytest.fixture
    def mock_template(self):
        """Create mock PromptTemplate."""
        template = MagicMock(spec=PromptTemplate)
        template.template_id = 1
        template.template_name = "article_classification"
        template.template_type = "classification"
        template.system_prompt = "You are a classification system."
        template.user_prompt_template = (
            "Classify this article:\n"
            "Title: {article_title}\n"
            "Content: {article_content}"
        )
        template.variables = {"article_title": "str", "article_content": "str"}
        template.is_active = 1
        template.version = 1
        return template

    @pytest.fixture
    def service(self, mock_session):
        """Create PromptTemplateService instance."""
        return PromptTemplateService(mock_session)

    @pytest.mark.asyncio
    async def test_get_prompt_loads_from_database(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt loads template from database on first call."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        variables = {
            "article_title": "Test Article",
            "article_content": "Test content here",
        }

        # Act
        prompt = await service.get_prompt("article_classification", variables)

        # Assert
        assert "Test Article" in prompt
        assert "Test content here" in prompt
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_prompt_uses_cache_on_subsequent_calls(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt uses cache on subsequent calls."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        variables = {
            "article_title": "Test Article",
            "article_content": "Test content",
        }

        # Act - call twice
        await service.get_prompt("article_classification", variables)
        await service.get_prompt("article_classification", variables)

        # Assert - database should only be called once
        assert mock_session.execute.call_count == 1
        assert service._cache_hits == 1
        assert service._cache_misses == 1

    @pytest.mark.asyncio
    async def test_get_prompt_includes_system_prompt_when_requested(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt includes system prompt when include_system_prompt=True."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        variables = {
            "article_title": "Test Article",
            "article_content": "Test content",
        }

        # Act
        prompt = await service.get_prompt(
            "article_classification", variables, include_system_prompt=True
        )

        # Assert
        assert "You are a classification system." in prompt

    @pytest.mark.asyncio
    async def test_get_prompt_excludes_system_prompt_by_default(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt excludes system prompt by default."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        variables = {
            "article_title": "Test Article",
            "article_content": "Test content",
        }

        # Act
        prompt = await service.get_prompt("article_classification", variables)

        # Assert
        assert "You are a classification system." not in prompt

    @pytest.mark.asyncio
    async def test_get_prompt_raises_error_for_missing_template(
        self, service, mock_session
    ):
        """Test get_prompt raises ValueError for missing template."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="not found in database"):
            await service.get_prompt("nonexistent_template", {})

    @pytest.mark.asyncio
    async def test_get_prompt_raises_error_for_inactive_template(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt raises ValueError for inactive template."""
        # Arrange
        mock_template.is_active = 0
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="is not active"):
            await service.get_prompt("article_classification", {})

    @pytest.mark.asyncio
    async def test_get_prompt_raises_error_for_missing_variables(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt raises ValueError for missing required variables."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        # Act & Assert - missing article_content
        with pytest.raises(ValueError, match="Missing required variables"):
            await service.get_prompt(
                "article_classification", {"article_title": "Test"}
            )

    @pytest.mark.asyncio
    async def test_get_prompt_handles_template_without_variables(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt handles template with no required variables."""
        # Arrange
        mock_template.variables = None
        mock_template.user_prompt_template = "Static prompt with no variables"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        # Act
        prompt = await service.get_prompt("article_classification", {})

        # Assert
        assert prompt == "Static prompt with no variables"

    def test_clear_cache_resets_cache(self, service, mock_template):
        """Test clear_cache resets cache and statistics."""
        # Arrange - populate cache
        service._cache["template1"] = mock_template
        service._cache_hits = 5
        service._cache_misses = 2

        # Act
        service.clear_cache()

        # Assert
        assert len(service._cache) == 0
        assert service._cache_hits == 0
        assert service._cache_misses == 0

    def test_get_cache_stats_returns_correct_statistics(self, service, mock_template):
        """Test get_cache_stats returns correct statistics."""
        # Arrange
        service._cache["template1"] = mock_template
        service._cache["template2"] = mock_template
        service._cache_hits = 10
        service._cache_misses = 3

        # Act
        stats = service.get_cache_stats()

        # Assert
        assert stats["cache_hits"] == 10
        assert stats["cache_misses"] == 3
        assert stats["cache_size"] == 2

    @pytest.mark.asyncio
    async def test_get_prompt_variable_substitution_error(
        self, service, mock_session, mock_template
    ):
        """Test get_prompt handles variable substitution errors."""
        # Arrange - template expects different variable name
        mock_template.user_prompt_template = "Hello {unknown_var}"
        mock_template.variables = {}  # No required vars in spec
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        # Act & Assert
        with pytest.raises(ValueError, match="Variable substitution failed"):
            await service.get_prompt("article_classification", {"article_title": "Test"})

    @pytest.mark.asyncio
    async def test_load_template_returns_template(
        self, service, mock_session, mock_template
    ):
        """Test _load_template returns CachedTemplate from database."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_template
        mock_session.execute.return_value = mock_result

        # Act
        template = await service._load_template("article_classification")

        # Assert - service converts PromptTemplate to CachedTemplate
        assert template.template_id == mock_template.template_id
        assert template.template_name == "article_classification"
        assert template.system_prompt == mock_template.system_prompt
        assert template.user_prompt_template == mock_template.user_prompt_template
        assert template.version == mock_template.version
