"""
Security tests for LLM Configuration API (TDD - Tests First).

These tests verify:
- Authentication requirements
- Role-based access control
- API key sanitization
- Input validation

Expected result: ALL TESTS SHOULD FAIL initially.
"""

import pytest
from httpx import AsyncClient


class TestLLMConfigAuthentication:
    """Tests for authentication requirements"""

    @pytest.mark.asyncio
    async def test_create_requires_authentication(self, client: AsyncClient):
        """Test that creating config requires authentication"""
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_list_requires_authentication(self, client: AsyncClient):
        """Test that listing configs requires authentication"""
        response = await client.get("/api/v1/llm-configs")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_update_requires_authentication(self, client: AsyncClient):
        """Test that updating config requires authentication"""
        response = await client.put(
            "/api/v1/llm-configs/1",
            json={"temperature": 0.5},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_delete_requires_authentication(self, client: AsyncClient):
        """Test that deleting config requires authentication"""
        response = await client.delete("/api/v1/llm-configs/1")
        assert response.status_code == 401


class TestLLMConfigAuthorization:
    """Tests for role-based access control"""

    @pytest.mark.asyncio
    async def test_viewer_cannot_create(
        self, client: AsyncClient, viewer_token: str
    ):
        """Test that viewers get 403 when trying to create configs"""
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_update(
        self, client: AsyncClient, viewer_token: str, admin_token: str
    ):
        """Test that viewers cannot update configs"""
        # Create config as admin
        create_response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        config_id = create_response.json()["llm_config_id"]

        # Try to update as viewer
        response = await client.put(
            f"/api/v1/llm-configs/{config_id}",
            json={"temperature": 0.5},
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_delete(
        self, client: AsyncClient, viewer_token: str, admin_token: str
    ):
        """Test that viewers cannot delete configs"""
        # Create config as admin
        create_response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        config_id = create_response.json()["llm_config_id"]

        # Try to delete as viewer
        response = await client.delete(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_can_read(
        self, client: AsyncClient, viewer_token: str, admin_token: str
    ):
        """Test that viewers CAN read configs"""
        # Create config as admin
        create_response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        config_id = create_response.json()["llm_config_id"]

        # Read as viewer
        response = await client.get(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_admin_can_create_update_delete(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that admins have full access"""
        # Create
        create_response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Admin Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert create_response.status_code == 201
        config_id = create_response.json()["llm_config_id"]

        # Update
        update_response = await client.put(
            f"/api/v1/llm-configs/{config_id}",
            json={"temperature": 0.5},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert update_response.status_code == 200

        # Delete
        delete_response = await client.delete(
            f"/api/v1/llm-configs/{config_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert delete_response.status_code == 204


class TestLLMConfigInputValidation:
    """Tests for input validation and security"""

    @pytest.mark.asyncio
    async def test_sql_injection_prevention(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that SQL injection attempts are handled safely"""
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test'; DROP TABLE llm_configurations; --",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        # Should either succeed safely or fail validation, but not execute SQL
        assert response.status_code in [201, 422]

    @pytest.mark.asyncio
    async def test_xss_prevention_in_response(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that XSS payloads in input don't execute in response"""
        xss_payload = "<script>alert('XSS')</script>"
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": f"Test {xss_payload}",
                "provider_name": "openai",
                "model_name": "gpt-4",
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        if response.status_code == 201:
            # Verify response is JSON and properly escaped
            data = response.json()
            assert "<script>" not in str(data)

    @pytest.mark.asyncio
    async def test_api_key_sanitization(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that API key env var names are validated"""
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "api_key_env_var": "../../etc/passwd",  # Path traversal attempt
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        # Should either sanitize or reject
        if response.status_code == 201:
            data = response.json()
            # Verify no path traversal in stored value
            assert "../" not in data.get("api_key_env_var", "")

    @pytest.mark.asyncio
    async def test_additional_parameters_validation(
        self, client: AsyncClient, admin_token: str
    ):
        """Test that additional_parameters is properly validated as JSON"""
        response = await client.post(
            "/api/v1/llm-configs",
            json={
                "config_name": "Test",
                "provider_name": "openai",
                "model_name": "gpt-4",
                "additional_parameters": {"top_p": 0.9, "frequency_penalty": 0.5},
            },
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert isinstance(data["additional_parameters"], dict)
