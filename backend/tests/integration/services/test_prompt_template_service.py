"""
Unit tests for PromptTemplateService.

Tests prompt loading, caching, variable substitution, and error handling.
Following TDD methodology - these tests are written BEFORE implementation.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.prompt_template_service import PromptTemplateService
from app.models.llm_extended import PromptTemplate


class TestPromptTemplateService:
    """Unit tests for PromptTemplateService."""

    @pytest.mark.asyncio
    async def test_get_prompt_returns_template_text(self, db_session: AsyncSession):
        """Test basic prompt loading from database."""
        # Arrange: Create test template
        template = PromptTemplate(
            template_name="test_prompt",
            template_type="test",
            user_prompt_template="Hello {name}!",
            variables={"name": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        # Act: Load prompt
        service = PromptTemplateService(db_session)
        prompt_text = await service.get_prompt("test_prompt", {"name": "World"})

        # Assert
        assert prompt_text == "Hello World!"

    @pytest.mark.asyncio
    async def test_get_prompt_caches_template(self, db_session: AsyncSession):
        """Test in-memory caching behavior."""
        # Arrange
        template = PromptTemplate(
            template_name="cached_prompt",
            template_type="test",
            user_prompt_template="Cached: {value}",
            variables={"value": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: First call (database hit)
        prompt1 = await service.get_prompt("cached_prompt", {"value": "first"})

        # Act: Second call (cache hit)
        prompt2 = await service.get_prompt("cached_prompt", {"value": "second"})

        # Assert: Both use same template (cached)
        assert "Cached:" in prompt1
        assert "Cached:" in prompt2
        assert prompt1 == "Cached: first"
        assert prompt2 == "Cached: second"

        # Assert: Cache hit counter incremented
        stats = service.get_cache_stats()
        assert stats["cache_hits"] >= 1
        assert stats["cache_misses"] == 1  # Only first call missed
        assert stats["cache_size"] == 1

    @pytest.mark.asyncio
    async def test_get_prompt_raises_on_missing_template(self, db_session: AsyncSession):
        """Test error handling for missing templates."""
        service = PromptTemplateService(db_session)

        with pytest.raises(ValueError, match="Template 'nonexistent' not found"):
            await service.get_prompt("nonexistent", {})

    @pytest.mark.asyncio
    async def test_get_prompt_raises_on_missing_variables(self, db_session: AsyncSession):
        """Test validation of required variables."""
        # Arrange
        template = PromptTemplate(
            template_name="var_test",
            template_type="test",
            user_prompt_template="Hello {name}, you are {age} years old!",
            variables={"name": "string", "age": "int"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act & Assert: Missing 'age' variable
        with pytest.raises(ValueError, match="Missing required variables"):
            await service.get_prompt("var_test", {"name": "Alice"})

    @pytest.mark.asyncio
    async def test_get_prompt_skips_inactive_templates(self, db_session: AsyncSession):
        """Test inactive templates are not loaded."""
        # Arrange
        template = PromptTemplate(
            template_name="inactive_prompt",
            template_type="test",
            user_prompt_template="This should not load",
            is_active=0,  # Inactive
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act & Assert
        with pytest.raises(ValueError, match="Template 'inactive_prompt' is not active"):
            await service.get_prompt("inactive_prompt", {})

    @pytest.mark.asyncio
    async def test_get_prompt_with_system_prompt(self, db_session: AsyncSession):
        """Test system prompt inclusion (optional)."""
        # Arrange
        template = PromptTemplate(
            template_name="with_system",
            template_type="test",
            system_prompt="You are a helpful assistant.",
            user_prompt_template="Question: {question}",
            variables={"question": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: Without system prompt
        prompt_without = await service.get_prompt(
            "with_system", {"question": "What is AI?"}, include_system_prompt=False
        )

        # Assert: No system prompt
        assert "You are a helpful assistant" not in prompt_without
        assert "Question: What is AI?" in prompt_without

        # Act: With system prompt
        prompt_with = await service.get_prompt(
            "with_system", {"question": "What is AI?"}, include_system_prompt=True
        )

        # Assert: System prompt included
        assert "You are a helpful assistant" in prompt_with
        assert "Question: What is AI?" in prompt_with

    @pytest.mark.asyncio
    async def test_clear_cache(self, db_session: AsyncSession):
        """Test cache clearing functionality."""
        # Arrange
        template = PromptTemplate(
            template_name="clear_test",
            template_type="test",
            user_prompt_template="Test {value}",
            variables={"value": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: Load prompt (cache it)
        await service.get_prompt("clear_test", {"value": "first"})

        # Assert: Cache has 1 item
        stats_before = service.get_cache_stats()
        assert stats_before["cache_size"] == 1

        # Act: Clear cache
        service.clear_cache()

        # Assert: Cache empty
        stats_after = service.get_cache_stats()
        assert stats_after["cache_size"] == 0

    @pytest.mark.asyncio
    async def test_get_cache_stats(self, db_session: AsyncSession):
        """Test cache statistics tracking."""
        # Arrange
        templates = [
            PromptTemplate(
                template_name=f"stat_test_{i}",
                template_type="test",
                user_prompt_template=f"Test {{value}}",
                variables={"value": "string"},
                is_active=1,
            )
            for i in range(3)
        ]
        db_session.add_all(templates)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: Load 3 different templates (3 misses)
        await service.get_prompt("stat_test_0", {"value": "a"})
        await service.get_prompt("stat_test_1", {"value": "b"})
        await service.get_prompt("stat_test_2", {"value": "c"})

        # Act: Load same templates again (3 hits)
        await service.get_prompt("stat_test_0", {"value": "d"})
        await service.get_prompt("stat_test_1", {"value": "e"})
        await service.get_prompt("stat_test_2", {"value": "f"})

        # Assert
        stats = service.get_cache_stats()
        assert stats["cache_hits"] == 3
        assert stats["cache_misses"] == 3
        assert stats["cache_size"] == 3

    @pytest.mark.asyncio
    async def test_get_prompt_handles_extra_variables(self, db_session: AsyncSession):
        """Test that extra variables (not in template) are allowed."""
        # Arrange
        template = PromptTemplate(
            template_name="extra_vars",
            template_type="test",
            user_prompt_template="Name: {name}",
            variables={"name": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act: Provide extra variable 'age' (not in template)
        prompt = await service.get_prompt(
            "extra_vars", {"name": "Alice", "age": 30, "city": "NYC"}
        )

        # Assert: Should work fine, extra variables ignored
        assert prompt == "Name: Alice"

    @pytest.mark.asyncio
    async def test_get_prompt_with_no_variables_required(self, db_session: AsyncSession):
        """Test templates with no variables."""
        # Arrange
        template = PromptTemplate(
            template_name="no_vars",
            template_type="test",
            user_prompt_template="This is a static prompt.",
            variables=None,  # No variables
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act
        prompt = await service.get_prompt("no_vars", {})

        # Assert
        assert prompt == "This is a static prompt."

    @pytest.mark.asyncio
    async def test_get_prompt_with_multiline_template(self, db_session: AsyncSession):
        """Test multiline template handling."""
        # Arrange
        template = PromptTemplate(
            template_name="multiline",
            template_type="test",
            user_prompt_template="""This is line 1: {line1}
This is line 2: {line2}
This is line 3: {line3}""",
            variables={"line1": "string", "line2": "string", "line3": "string"},
            is_active=1,
        )
        db_session.add(template)
        await db_session.commit()

        service = PromptTemplateService(db_session)

        # Act
        prompt = await service.get_prompt(
            "multiline", {"line1": "A", "line2": "B", "line3": "C"}
        )

        # Assert
        assert "This is line 1: A" in prompt
        assert "This is line 2: B" in prompt
        assert "This is line 3: C" in prompt
