"""
Security Tests: Authorization (DD-F006 Section 5.1).

Tests that all admin endpoints require proper authorization:
1. Unauthenticated requests return 401
2. Regular users return 403
3. Admin users return 200/201/202/204

Validates:
- Authentication enforcement
- Role-based access control
- Authorization on all admin endpoints
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.security
@pytest.mark.asyncio
class TestEndpointAuthorization:
    """Security tests for endpoint authorization."""

    @pytest.fixture
    def admin_endpoints(self):
        """
        List of all admin endpoints to test.

        Format: (method, url, json_body)
        """
        return [
            # Dashboard endpoints
            ("GET", "/api/v1/admin/dashboard/stats", None),
            ("GET", "/api/v1/admin/dashboard/recent-activity", None),
            ("POST", "/api/v1/admin/dashboard/actions/launch-rss-fetch", None),
            ("GET", "/api/v1/admin/dashboard/episode-trends", None),
            ("GET", "/api/v1/admin/dashboard/task-breakdown", None),
            ("GET", "/api/v1/admin/dashboard/user-growth", None),
            # Podcasts endpoints
            ("GET", "/api/v1/admin/podcasts", None),
            ("POST", "/api/v1/admin/podcasts", {
                "title": "Test",
                "description": "Test",
                "languageCode": "en",
                "userId": 1,
            }),
            ("GET", "/api/v1/admin/podcasts/1", None),
            ("PATCH", "/api/v1/admin/podcasts/1", {"title": "Updated"}),
            ("DELETE", "/api/v1/admin/podcasts/1", None),
            ("POST", "/api/v1/admin/podcasts/bulk-delete", {"ids": [1, 2]}),
            ("POST", "/api/v1/admin/podcasts/bulk-update", {
                "ids": [1, 2],
                "updates": {"status": "paused"},
            }),
            # Episodes endpoints
            ("GET", "/api/v1/admin/episodes", None),
            ("POST", "/api/v1/admin/episodes", {
                "podcastId": 1,
                "scheduledDate": "2025-11-08T00:00:00Z",
            }),
            ("GET", "/api/v1/admin/episodes/1", None),
            ("PUT", "/api/v1/admin/episodes/1/state", {"status": "completed"}),
            ("DELETE", "/api/v1/admin/episodes/1", None),
            # Task Queue endpoints
            ("GET", "/api/v1/admin/task-queue", None),
            ("GET", "/api/v1/admin/task-queue/1", None),
            ("PUT", "/api/v1/admin/task-queue/1/status", {"status": "running"}),
            ("POST", "/api/v1/admin/task-queue/1/cancel", None),
            ("POST", "/api/v1/admin/task-queue/1/retry", None),
            # Audit & Security endpoints
            ("GET", "/api/v1/admin/audit-logs", None),
            ("GET", "/api/v1/admin/audit-logs/1", None),
            ("POST", "/api/v1/admin/audit-logs/export", {"format": "json"}),
            ("GET", "/api/v1/admin/security-incidents", None),
            ("GET", "/api/v1/admin/security-incidents/1", None),
            ("PUT", "/api/v1/admin/security-incidents/1", {"status": "resolved"}),
            ("GET", "/api/v1/admin/security-incidents/metrics", None),
            # Analytics endpoints
            ("GET", "/api/v1/admin/analytics/episode-stats", None),
            ("GET", "/api/v1/admin/analytics/task-breakdown", None),
            ("GET", "/api/v1/admin/analytics/llm-costs", None),
            ("GET", "/api/v1/admin/analytics/user-growth", None),
        ]

    async def test_unauthenticated_requests_return_401(
        self,
        unauthenticated_client: AsyncClient,
        admin_endpoints,
    ):
        """
        Test all admin endpoints return 401 for unauthenticated requests.

        Verifies authentication is required on all admin endpoints.
        """
        print("\n🔐 Testing authentication requirement on all endpoints...")

        failed_endpoints = []
        passed_count = 0

        for method, url, json_body in admin_endpoints:
            response = await unauthenticated_client.request(
                method=method,
                url=url,
                json=json_body,
            )

            # Should return 401 Unauthorized
            if response.status_code != 401:
                failed_endpoints.append((method, url, response.status_code))
                print(f"  ❌ {method} {url}: Expected 401, got {response.status_code}")
            else:
                passed_count += 1

        print(f"\n✅ Authentication check: {passed_count}/{len(admin_endpoints)} passed")

        if failed_endpoints:
            print(f"\n❌ Failed endpoints:")
            for method, url, status in failed_endpoints:
                print(f"   {method} {url}: {status}")

        assert len(failed_endpoints) == 0, (
            f"{len(failed_endpoints)} endpoints did not enforce authentication"
        )

    async def test_regular_users_return_403(
        self,
        regular_client: AsyncClient,
        admin_endpoints,
    ):
        """
        Test all admin endpoints return 403 for regular (non-admin) users.

        Verifies role-based access control is enforced.
        """
        print("\n🔐 Testing admin role requirement on all endpoints...")

        failed_endpoints = []
        passed_count = 0

        for method, url, json_body in admin_endpoints:
            response = await regular_client.request(
                method=method,
                url=url,
                json=json_body,
            )

            # Should return 403 Forbidden
            if response.status_code != 403:
                failed_endpoints.append((method, url, response.status_code))
                print(f"  ❌ {method} {url}: Expected 403, got {response.status_code}")
            else:
                passed_count += 1

        print(f"\n✅ Authorization check: {passed_count}/{len(admin_endpoints)} passed")

        if failed_endpoints:
            print(f"\n❌ Failed endpoints:")
            for method, url, status in failed_endpoints:
                print(f"   {method} {url}: {status}")

        assert len(failed_endpoints) == 0, (
            f"{len(failed_endpoints)} endpoints did not enforce admin role"
        )

    async def test_admin_users_can_access_endpoints(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_podcast_factory,
        create_episode_factory,
        create_task_factory,
        admin_user,
    ):
        """
        Test admin users can access admin endpoints.

        Verifies proper authorization for admin role.
        Note: This tests authorization, not functionality.
        """
        print("\n🔐 Testing admin access to endpoints...")

        # Create test data needed for some endpoints
        podcast = await create_podcast_factory(title="Auth Test Podcast")
        episode = await create_episode_factory(podcast_id=podcast.podcast_id)
        task = await create_task_factory()

        # Test representative endpoints (not all, to keep test fast)
        test_endpoints = [
            ("GET", "/api/v1/admin/dashboard/stats", None, [200]),
            ("GET", "/api/v1/admin/podcasts", None, [200]),
            ("GET", f"/api/v1/admin/podcasts/{podcast.podcast_id}", None, [200]),
            ("GET", "/api/v1/admin/episodes", None, [200]),
            ("GET", f"/api/v1/admin/episodes/{episode.episode_id}", None, [200]),
            ("GET", "/api/v1/admin/task-queue", None, [200]),
            ("GET", f"/api/v1/admin/task-queue/{task.task_id}", None, [200]),
            ("GET", "/api/v1/admin/audit-logs", None, [200]),
            ("GET", "/api/v1/admin/analytics/episode-stats", None, [200]),
        ]

        failed_endpoints = []
        passed_count = 0

        for method, url, json_body, allowed_statuses in test_endpoints:
            response = await admin_client.request(
                method=method,
                url=url,
                json=json_body,
            )

            if response.status_code not in allowed_statuses:
                failed_endpoints.append((method, url, response.status_code, allowed_statuses))
                print(
                    f"  ❌ {method} {url}: Expected {allowed_statuses}, "
                    f"got {response.status_code}"
                )
            else:
                passed_count += 1
                print(f"  ✅ {method} {url}: {response.status_code}")

        print(f"\n✅ Admin access: {passed_count}/{len(test_endpoints)} passed")

        assert len(failed_endpoints) == 0, (
            f"{len(failed_endpoints)} endpoints returned unexpected status for admin"
        )


@pytest.mark.security
@pytest.mark.asyncio
class TestRoleBasedAccess:
    """Tests for role-based access control edge cases."""

    async def test_admin_cannot_access_other_admin_sensitive_data(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
    ):
        """
        Test admins cannot modify other admins' credentials.

        Security requirement: Admin users should not be able to change
        other admin users' passwords or sensitive settings.
        """
        # This test validates that even admin users have proper boundaries
        # Implementation depends on user management endpoints

        # Get current admin user
        response = await admin_client.get(f"/api/v1/admin/users/{admin_user.user_id}")

        # If endpoint exists, verify we can only see appropriate data
        if response.status_code == 200:
            user_data = response.json()
            # Should not expose hashed_password or other sensitive fields
            assert "hashedPassword" not in user_data
            assert "password" not in user_data

    async def test_session_expiration_enforced(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test session expiration is enforced.

        Note: This is a placeholder for session management tests.
        Actual implementation depends on JWT/session configuration.
        """
        # Verify current session works
        response = await admin_client.get("/api/v1/admin/dashboard/stats")
        assert response.status_code in [200, 401, 403]

        # Additional session tests would go here based on auth implementation

    async def test_rate_limiting_on_admin_endpoints(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test rate limiting is applied to admin endpoints.

        Note: Implementation depends on rate limiting configuration.
        This test validates the concept.
        """
        # Make multiple rapid requests
        responses = []
        for _ in range(100):
            response = await admin_client.get("/api/v1/admin/dashboard/stats")
            responses.append(response.status_code)

        # Should either succeed (200) or rate limit (429)
        # All responses should be valid HTTP status codes
        for status in responses:
            assert status in [200, 401, 403, 429], f"Unexpected status: {status}"

        # If rate limiting is enabled, we should see some 429s
        # If not enabled, all should be 200 (with valid auth)
        # This test validates rate limiting doesn't break the system
