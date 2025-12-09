"""
Integration tests for Admin LLM Configs API endpoints.

Tests LLM configuration CRUD operations with admin authentication.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from fastapi import status

from app.main import app
from app.models.llm import LLMConfiguration

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


class TestAdminLLMConfigsAPI:
    """Tests for Admin LLM Configs API endpoints."""

    @pytest.fixture
    def admin_headers(self, admin_jwt_token) -> dict:
        """Create admin authentication headers."""
        return {"Authorization": f"Bearer {admin_jwt_token}"}

    @pytest.fixture
    def user_headers(self, jwt_token) -> dict:
        """Create regular user authentication headers."""
        return {"Authorization": f"Bearer {jwt_token}"}

    @pytest.fixture
    async def sample_llm_config(self, session) -> LLMConfiguration:
        """Create a sample LLM configuration for testing."""
        config = LLMConfiguration(
            provider="openai",
            model_name="gpt-4",
            usage_context="script_generation",
            priority=1,
            enabled=True,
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
                provider="openai",
                model_name="gpt-4",
                usage_context="script_generation",
                priority=1,
                enabled=True,
                cost_per_1k_input_tokens=0.03,
                cost_per_1k_output_tokens=0.06,
            ),
            LLMConfiguration(
                provider="anthropic",
                model_name="claude-3-opus",
                usage_context="topic_generation",
                priority=2,
                enabled=True,
                cost_per_1k_input_tokens=0.015,
                cost_per_1k_output_tokens=0.075,
            ),
            LLMConfiguration(
                provider="ollama",
                model_name="llama3",
                usage_context="classification",
                priority=3,
                enabled=False,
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
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test listing LLM configurations as admin."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test pagination of LLM configurations."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test filtering LLM configs by provider."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/llm-configs",
                params={"provider": "openai"},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["provider"] == "openai"

    async def test_list_llm_configs_filter_by_enabled(
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test filtering LLM configs by enabled status."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/llm-configs",
                params={"enabled": True},
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 2
        for item in data["items"]:
            assert item["enabled"] is True

    async def test_list_llm_configs_sorting(
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test sorting LLM configurations."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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

    async def test_list_llm_configs_unauthorized(self, session):
        """Test listing configs requires authentication."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/api/v1/admin/llm-configs")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_list_llm_configs_non_admin(
        self, session, user_headers: dict
    ):
        """Test listing configs requires admin role."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/llm-configs",
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # GET /api/v1/admin/llm-configs/{config_id} Tests
    # =========================================================================

    async def test_get_llm_config_success(
        self, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test getting single LLM configuration."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["llmConfigId"] == sample_llm_config.llm_config_id
        assert data["provider"] == "openai"
        assert data["modelName"] == "gpt-4"

    async def test_get_llm_config_not_found(
        self, session, admin_headers: dict
    ):
        """Test getting non-existent LLM configuration."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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
        self, session, admin_headers: dict
    ):
        """Test creating new LLM configuration."""
        config_data = {
            "provider": "anthropic",
            "model_name": "claude-3-sonnet",
            "usage_context": "summarization",
            "priority": 5,
            "enabled": True,
            "cost_per_1k_input_tokens": 0.003,
            "cost_per_1k_output_tokens": 0.015,
            "max_tokens": 4096,
            "temperature": 0.5,
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["provider"] == "anthropic"
        assert data["modelName"] == "claude-3-sonnet"
        assert "llmConfigId" in data

    async def test_create_llm_config_minimal(
        self, session, admin_headers: dict
    ):
        """Test creating config with minimal required fields."""
        config_data = {
            "provider": "ollama",
            "model_name": "mistral",
            "usage_context": "classification",
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED

    async def test_create_llm_config_missing_required_field(
        self, session, admin_headers: dict
    ):
        """Test creating config with missing required field."""
        config_data = {
            "provider": "openai",
            # Missing model_name
            "usage_context": "script_generation",
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_create_llm_config_non_admin(
        self, session, user_headers: dict
    ):
        """Test creating config requires admin role."""
        config_data = {
            "provider": "openai",
            "model_name": "gpt-4",
            "usage_context": "test",
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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
        self, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test updating LLM configuration."""
        update_data = {
            "priority": 10,
            "enabled": False,
            "temperature": 0.9,
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.put(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["priority"] == 10
        assert data["enabled"] is False
        assert data["temperature"] == 0.9
        # Unchanged fields should remain
        assert data["provider"] == "openai"
        assert data["modelName"] == "gpt-4"

    async def test_update_llm_config_partial(
        self, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test partial update of LLM configuration."""
        update_data = {"enabled": False}

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.put(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["enabled"] is False

    async def test_update_llm_config_not_found(
        self, session, admin_headers: dict
    ):
        """Test updating non-existent configuration."""
        update_data = {"enabled": False}

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.put(
                "/api/v1/admin/llm-configs/999999",
                json=update_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_update_llm_config_non_admin(
        self, session, user_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test updating config requires admin role."""
        update_data = {"enabled": False}

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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
        self, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test deleting LLM configuration."""
        config_id = sample_llm_config.llm_config_id

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.delete(
                f"/api/v1/admin/llm-configs/{config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_204_NO_CONTENT

        # Verify deletion
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/llm-configs/{config_id}",
                headers=admin_headers,
            )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_delete_llm_config_not_found(
        self, session, admin_headers: dict
    ):
        """Test deleting non-existent configuration."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.delete(
                "/api/v1/admin/llm-configs/999999",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    async def test_delete_llm_config_non_admin(
        self, session, user_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test deleting config requires admin role."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.delete(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=user_headers,
            )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    # =========================================================================
    # Edge Cases
    # =========================================================================

    async def test_list_llm_configs_empty(
        self, session, admin_headers: dict
    ):
        """Test listing when no configurations exist."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/admin/llm-configs",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    async def test_llm_config_response_schema(
        self, session, admin_headers: dict, sample_llm_config: LLMConfiguration
    ):
        """Test that response matches expected schema."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                f"/api/v1/admin/llm-configs/{sample_llm_config.llm_config_id}",
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Verify all expected fields (camelCase)
        assert "llmConfigId" in data
        assert "provider" in data
        assert "modelName" in data
        assert "usageContext" in data
        assert "priority" in data
        assert "enabled" in data
        assert "costPer1kInputTokens" in data
        assert "costPer1kOutputTokens" in data

    async def test_create_llm_config_all_fields(
        self, session, admin_headers: dict
    ):
        """Test creating config with all optional fields."""
        config_data = {
            "provider": "openai",
            "model_name": "gpt-4-turbo",
            "usage_context": "script_generation",
            "priority": 1,
            "enabled": True,
            "cost_per_1k_input_tokens": 0.01,
            "cost_per_1k_output_tokens": 0.03,
            "max_tokens": 8192,
            "temperature": 0.7,
            "top_p": 0.9,
            "api_base_url": "https://api.openai.com/v1",
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/admin/llm-configs",
                json=config_data,
                headers=admin_headers,
            )

        assert response.status_code == status.HTTP_201_CREATED

    async def test_trailing_slash_equivalence(
        self, session, admin_headers: dict, multiple_llm_configs: list[LLMConfiguration]
    ):
        """Test that endpoints work with and without trailing slash."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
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

