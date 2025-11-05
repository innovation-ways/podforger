"""
Integration tests for LLM Configuration API endpoints (TDD - Tests First).

These tests verify end-to-end API functionality including:
- Request/response handling
- Authentication and authorization
- Database persistence
- Error handling

Expected result: ALL TESTS SHOULD FAIL initially.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestLLMConfigAPIWorkflow:
    """Integration tests for complete CRUD workflow"""

    @pytest.mark.asyncio
    async def test_complete_llm_config_crud_workflow(
        self, client: AsyncClient, admin_token: str, db_session: AsyncSession
    ):
        """Test complete LLM config CRUD workflow"""
        # CREATE
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test Config",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "usage_context": "classification",
                "is_default_for_context": True,
                "temperature": 0.3,
                "max_tokens": 2500,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        config_data = response.json()
        config_id = config_data["llm_config_id"]
        assert config_data["config_name"] == "Test Config"

        # READ
        response = await client.get(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["config_name"] == "Test Config"

        # UPDATE
        response = await client.put(
            f"/api/v1/llm-configs/{config_id}",
            json={"temperature": 0.5, "max_tokens": 3000},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        updated_data = response.json()
        assert updated_data["temperature"] == 0.5
        assert updated_data["max_tokens"] == 3000

        # LIST
        response = await client.get(
            "/api/v1/llm-configs",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        list_data = response.json()
        assert list_data["total_count"] >= 1

        # DELETE
        response = await client.delete(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 204

        # Verify soft delete
        response = await client.get(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["is_active"] is False

    @pytest.mark.asyncio
    async def test_get_configs_by_context(
        self, client: AsyncClient, admin_token: str
    ):
        """Test retrieving configs by usage context"""
        # Create configs for classification
        await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Classification 1",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "usage_context": "classification",
                "priority": 1,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Classification 2",
                "provider_name": "anthropic",
                "model_name": "claude",
                "usage_context": "classification",
                "priority": 2,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Get configs by context
        response = await client.get(
            "/api/v1/llm-configs/by-context/classification",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) >= 2
        assert items[0]["priority"] == 1
        assert items[1]["priority"] == 2

    @pytest.mark.asyncio
    async def test_get_default_for_context(
        self, client: AsyncClient, admin_token: str
    ):
        """Test retrieving default config for context"""
        # Create default config
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Default Topic Gen",
                "provider_name": "ollama",
                "model_name": "llama3:8b",
                "usage_context": "topic_generation",
                "is_default_for_context": True,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201

        # Get default
        response = await client.get(
            "/api/v1/llm-configs/default/topic_generation",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["is_default_for_context"] is True

    @pytest.mark.asyncio
    async def test_list_with_filters(self, client: AsyncClient, admin_token: str):
        """Test listing with multiple filters"""
        # Create test configs
        await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "OpenAI Classification",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "usage_context": "classification",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Filter by provider and context
        response = await client.get(
            "/api/v1/llm-configs?provider_name=openai&usage_context=classification&is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert all(item["provider_name"] == "openai" for item in data["items"])
        assert all(
            item["usage_context"] == "classification" for item in data["items"]
        )

    @pytest.mark.asyncio
    async def test_pagination(self, client: AsyncClient, admin_token: str):
        """Test pagination functionality"""
        # Create 15 configs
        for i in range(15):
            await client.post(
                "/api/v1/llm-configs",
                json={
                    "config_name": f"Pagination Test {i}",
                    "provider_name": "openai",
                    "model_name": "gpt-4",
                },
                headers={"Authorization": f"Bearer {admin_token}"},
            )

        # Page 1
        response = await client.get(
            "/api/v1/llm-configs?page=1&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        page1_data = response.json()
        assert len(page1_data["items"]) == 10
        assert page1_data["page"] == 1

        # Page 2
        response = await client.get(
            "/api/v1/llm-configs?page=2&page_size=10",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        page2_data = response.json()
        assert len(page2_data["items"]) >= 5
        assert page2_data["page"] == 2

    @pytest.mark.asyncio
    async def test_duplicate_default_validation(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that duplicate default for same context is rejected"""
        # Create first default
        await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Default 1",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "usage_context": "classification",
                "is_default_for_context": True,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Try to create second default (should fail)
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Default 2",
                "provider_name": "anthropic",
                "model_name": "claude",
                "usage_context": "classification",
                "is_default_for_context": True,
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 409 or response.status_code == 422
