"""
Integration tests for Admin LLM Configs API endpoints.

Tests LLM configuration CRUD operations with admin authentication.
"""

import pytest
from httpx import AsyncClient

from fastapi import status

from app.models.llm import LLMConfiguration

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAdminLLMConfigsAPI:
    """Tests for Admin LLM Configs API endpoints."""

    # Note: admin_headers and user_headers fixtures are provided by conftest.py
    # No need to redefine them here

    @pytest.fixture
    async def sample_llm_config(self, session) -> LLMConfiguration:
        """Create a sample LLM configuration for testing."""
        config = LLMConfiguration(
            config_name="Test Config",
            provider_name="openai",
            model_name="gpt-4",
            usage_context="script_generation",
            priority=1,
            cost_per_1k_input_tokens=0.03,
            cost_per_1k_output_tokens=0.06,
            max_tokens=4096,
            temperature=0.7,
        )
        session.add(config)
        await session.commit()
        await session.refresh(config)
        return config

    @pytest.fixture
    async def multiple_llm_configs(self, session) -> list[LLMConfiguration]:
        """Create multiple LLM configurations for testing."""
        configs = [
            LLMConfiguration(
                config_name="OpenAI GPT-4",
                provider_name="openai",
                model_name="gpt-4",
                usage_context="script_generation",
                priority=1,
                temperature=0.7,
                max_tokens=4096,
                cost_per_1k_input_tokens=0.03,
                cost_per_1k_output_tokens=0.06,
            ),
            LLMConfiguration(
                config_name="Anthropic Claude",
                provider_name="anthropic",
                model_name="claude-3-opus",
                usage_context="topic_generation",
                priority=2,
                temperature=0.5,
                max_tokens=8192,
                cost_per_1k_input_tokens=0.015,
                cost_per_1k_output_tokens=0.075,
            ),
            LLMConfiguration(
                config_name="Ollama Llama3",
                provider_name="ollama",
                model_name="llama3",
                usage_context="classification",
                priority=3,
                temperature=0.3,
                max_tokens=2048,
                is_active=False,
                cost_per_1k_input_tokens=0.0,
                cost_per_1k_output_tokens=0.0,
            ),
        ]
        for config in configs:
            session.add(config)
        await session.commit()
        for config in configs:
            await session.refresh(config)
        return configs

    # =========================================================================
    # GET /api/v1/admin/llm-configs Tests
    # =========================================================================

    async def test_list_llm_configs_success(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test listing LLM configurations as admin."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["total"] == 3
        assert len(data["items"]) == 3

    async def test_list_llm_configs_pagination(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test pagination of LLM configurations."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                params={"page": 1, "limit": 2},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["items"]) == 2
        assert data["total"] == 3

    async def test_list_llm_configs_filter_by_provider(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test filtering LLM configs by provider."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                params={"provider": "openai"},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["providerName"] == "openai"

    async def test_list_llm_configs_filter_by_enabled(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test filtering LLM configs by enabled status."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                params={"enabled": True},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 2
        for item in data["items"]:
            assert item["isActive"] is True

    async def test_list_llm_configs_sorting(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test sorting LLM configurations."""
        # Sort by priority ascending
        response = await client.get(
            "/api/v1/admin/llm-configs",
            params={"sort_field": "priority", "sort_order": "ASC"},
            headers=admin_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        priorities = [item["priority"] for item in data["items"]]
        assert priorities == sorted(priorities)

    async def test_list_llm_configs_unauthorized(self, client: AsyncClient, session):
        """Test listing configs requires authentication."""
        response = await client.get("/api/v1/admin/llm-configs")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_list_llm_configs_non_admin(
        self, client: AsyncClient, session, user_headers: dict
    ):
        """Test listing configs requires admin role."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # GET /api/v1/admin/llm-configs/{config_id} Tests
    # =========================================================================

    async def test_get_llm_config_success(
        self, client: AsyncClient, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test getting single LLM configuration."""
        response = await client.get(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["llmConfigId"] == sample_llm_config.llm_config_id
        assert data["providerName"] == "openai"
        assert data["modelName"] == "gpt-4"

    async def test_get_llm_config_not_found(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test getting non-existent LLM configuration."""
        response = await client.get(
                "/api/v1/admin/llm-configs/999999",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in response.json()["detail"].lower()

    # =========================================================================
    # POST /api/v1/admin/llm-configs Tests
    # =========================================================================

    async def test_create_llm_config_success(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test creating new LLM configuration."""
        config_data = {
            "config_name": "Anthropic Claude Sonnet",
            "provider_name": "anthropic",
            "model_name": "claude-3-sonnet",
            "usage_context": "topic_generation",
            "priority": 5,
            "cost_per_1k_input_tokens": 0.003,
            "cost_per_1k_output_tokens": 0.015,
            "max_tokens": 4096,
            "temperature": 0.5,
        }

        response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["providerName"] == "anthropic"
        assert data["modelName"] == "claude-3-sonnet"
        assert "llmConfigId" in data

    async def test_create_llm_config_minimal(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test creating config with minimal required fields."""
        config_data = {
            "config_name": "Ollama Mistral",
            "provider_name": "ollama",
            "model_name": "mistral",
            "usage_context": "classification",
        }

        response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED

    async def test_create_llm_config_missing_required_field(
        self, session, client: AsyncClient, admin_headers: dict
    ):
        """Test creating config with missing required field."""
        config_data = {
            "provider_name": "openai",
            # Missing model_name
            "usage_context": "script_generation",
        }

        response = await client.post(
            "/api/v1/admin/llm-configs",
            json=config_data,
            headers=admin_headers,
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_create_llm_config_non_admin(
        self, client: AsyncClient, session, user_headers: dict
    ):
        """Test creating config requires admin role."""
        config_data = {
            "config_name": "OpenAI GPT-4",
            "provider_name": "openai",
            "model_name": "gpt-4",
            "usage_context": "test",
        }

        response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # PUT /api/v1/admin/llm-configs/{config_id} Tests
    # =========================================================================

    async def test_update_llm_config_success(
        self, client: AsyncClient, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test updating LLM configuration."""
        update_data = {
            "priority": 10,
            "is_active": False,
            "temperature": 0.9,
        }

        response = await client.put(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["priority"] == 10
        assert data["isActive"] is False
        assert data["temperature"] == 0.9
        # Unchanged fields should remain
        assert data["providerName"] == "openai"
        assert data["modelName"] == "gpt-4"

    async def test_update_llm_config_partial(
        self, client: AsyncClient, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test partial update of LLM configuration."""
        update_data = {"is_active": False}

        response = await client.put(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["isActive"] is False

    async def test_update_llm_config_not_found(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test updating non-existent configuration."""
        update_data = {"is_active": False}

        response = await client.put(
                "/api/v1/admin/llm-configs/999999",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_update_llm_config_non_admin(
        self, client: AsyncClient, session, user_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test updating config requires admin role."""
        update_data = {"is_active": False}

        response = await client.put(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                json=update_data,
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # DELETE /api/v1/admin/llm-configs/{config_id} Tests
    # =========================================================================

    async def test_delete_llm_config_success(
        self, client: AsyncClient, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test deleting LLM configuration."""
        config_id = sample_llm_config.llm_config_id

        response = await client.delete(
                f"/api/v1/admin/llm-configs/{config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify deletion
        response = await client.get(
                f"/api/v1/admin/llm-configs/{config_id}",
                headers=admin_headers,
            )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_delete_llm_config_not_found(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test deleting non-existent configuration."""
        response = await client.delete(
                "/api/v1/admin/llm-configs/999999",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_delete_llm_config_non_admin(
        self, client: AsyncClient, session, user_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test deleting config requires admin role."""
        response = await client.delete(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_list_llm_configs_empty(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test listing when no configurations exist."""
        response = await client.get(
                "/api/v1/admin/llm-configs",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_llm_config_response_schema(
        self, client: AsyncClient, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test that response matches expected schema."""
        response = await client.get(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify all expected fields (camelCase)
        assert "llmConfigId" in data
        assert "providerName" in data
        assert "modelName" in data
        assert "usageContext" in data
        assert "priority" in data
        assert "isActive" in data
        assert "costPer1kInputTokens" in data
        assert "costPer1kOutputTokens" in data

    async def test_create_llm_config_all_fields(
        self, client: AsyncClient, session, admin_headers: dict
    ):
        """Test creating config with all optional fields."""
        config_data = {
            "config_name": "OpenAI GPT-4 Turbo",
            "provider_name": "openai",
            "model_name": "gpt-4-turbo",
            "usage_context": "script_generation",
            "priority": 1,
            "cost_per_1k_input_tokens": 0.01,
            "cost_per_1k_output_tokens": 0.03,
            "max_tokens": 8192,
            "temperature": 0.7,
            "api_endpoint": "https://api.openai.com/v1",
        }

        response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED

    async def test_trailing_slash_equivalence(
        self, client: AsyncClient, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test that endpoints work with and without trailing slash."""
        # Without trailing slash
        response1 = await client.get(
            "/api/v1/admin/llm-configs",
            headers=admin_headers,
        )
        # With trailing slash
        response2 = await client.get(
            "/api/v1/admin/llm-configs/",
            headers=admin_headers,
        )

        assert response1.status_code == status.HTTP_200_OK
        assert response2.status_code == status.HTTP_200_OK
        assert response1.json()["total"] == response2.json()["total"]

