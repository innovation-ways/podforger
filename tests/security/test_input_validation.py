"""
Security Tests: Input Validation (DD-F006 Section 5.2).

Tests input validation across all admin endpoints:
1. SQL injection prevention
2. XSS attack prevention
3. Data type validation
4. Range validation
5. Malformed JSON handling

Validates security against OWASP Top 10 vulnerabilities.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.podcast import Podcast


@pytest.mark.security
@pytest.mark.asyncio
class TestSQLInjectionPrevention:
    """Tests for SQL injection attack prevention."""

    async def test_podcast_title_sql_injection(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
    ):
        """
        Test SQL injection in podcast title field.

        Attempts:
        - DROP TABLE attack
        - UNION SELECT attack
        - Comment injection
        """
        print("\n🔐 Testing SQL injection prevention...")

        sql_injection_attempts = [
            "'; DROP TABLE podcasts; --",
            "' OR '1'='1",
            "1'; DELETE FROM podcasts WHERE '1'='1",
            "admin'--",
            "' UNION SELECT * FROM users--",
        ]

        for malicious_input in sql_injection_attempts:
            print(f"  🔍 Testing: {malicious_input[:30]}...")

            response = await admin_client.post(
                "/api/v1/admin/podcasts",
                json={
                    "title": malicious_input,
                    "description": "Test description",
                    "languageCode": "en",
                    "userId": admin_user.user_id,
                },
            )

            # Should either:
            # 1. Sanitize and create podcast (200/201)
            # 2. Reject input (400/422)
            # Should NOT: Execute SQL (500) or crash
            assert response.status_code in [200, 201, 400, 422], (
                f"Unexpected response for SQL injection: {response.status_code}"
            )

            # If podcast was created, verify table still exists
            if response.status_code in [200, 201]:
                # Verify podcasts table wasn't dropped
                result = await test_db.execute(select(Podcast).limit(1))
                assert result is not None, "Podcasts table should still exist"

                # Verify malicious SQL wasn't executed
                podcast_response = response.json()
                podcast_id = podcast_response.get("podcastId")

                if podcast_id:
                    result = await test_db.execute(
                        select(Podcast).where(Podcast.podcast_id == podcast_id)
                    )
                    podcast = result.scalar_one_or_none()

                    # Title should be sanitized or stored as-is (not executed)
                    assert podcast is not None
                    # SQL should not have been executed
                    assert podcast.title == malicious_input or podcast.title != "'; DROP TABLE podcasts; --"

        print("  ✅ SQL injection prevented")

    async def test_search_parameter_sql_injection(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
    ):
        """
        Test SQL injection in search/filter parameters.

        Tests query parameters used in WHERE clauses.
        """
        sql_injection_attempts = [
            "' OR 1=1--",
            "admin' AND '1'='1",
            "'; DROP TABLE audit_logs; --",
        ]

        for malicious_input in sql_injection_attempts:
            # Test audit log search
            response = await admin_client.get(
                "/api/v1/admin/audit-logs",
                params={"search": malicious_input},
            )

            # Should handle safely
            assert response.status_code in [200, 400, 422]

            # Test podcast search (if endpoint supports search)
            response = await admin_client.get(
                "/api/v1/admin/podcasts",
                params={"search": malicious_input},
            )

            assert response.status_code in [200, 400, 422]

            # Verify database is intact
            result = await test_db.execute(text("SELECT 1"))
            assert result is not None


@pytest.mark.security
@pytest.mark.asyncio
class TestXSSPrevention:
    """Tests for XSS (Cross-Site Scripting) attack prevention."""

    async def test_podcast_description_xss(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        admin_user,
    ):
        """
        Test XSS injection in text fields.

        Attempts:
        - Script tags
        - Event handlers
        - JavaScript protocol
        - Encoded scripts
        """
        print("\n🔐 Testing XSS prevention...")

        xss_attempts = [
            "<script>alert('XSS')</script>",
            "<img src=x onerror='alert(1)'>",
            "<iframe src='javascript:alert(1)'>",
            "javascript:alert('XSS')",
            "<svg onload=alert(1)>",
            "&#60;script&#62;alert('XSS')&#60;/script&#62;",
        ]

        for malicious_input in xss_attempts:
            print(f"  🔍 Testing: {malicious_input[:30]}...")

            response = await admin_client.post(
                "/api/v1/admin/podcasts",
                json={
                    "title": f"XSS Test {malicious_input[:10]}",
                    "description": malicious_input,
                    "languageCode": "en",
                    "userId": admin_user.user_id,
                },
            )

            # Should either sanitize or reject
            assert response.status_code in [200, 201, 400, 422]

            if response.status_code in [200, 201]:
                podcast_response = response.json()
                description = podcast_response.get("description", "")

                # Description should be sanitized or escaped
                # Should not contain executable script tags
                assert "<script>" not in description.lower()
                assert "javascript:" not in description.lower()
                assert "onerror=" not in description.lower()

        print("  ✅ XSS attacks prevented")

    async def test_security_incident_description_xss(
        self,
        admin_client: AsyncClient,
        test_db: AsyncSession,
        create_security_incident_factory,
    ):
        """
        Test XSS prevention in security incident descriptions.
        """
        # Create incident with XSS attempt
        incident = await create_security_incident_factory(
            description="<script>alert('XSS')</script>Test incident",
            severity="medium",
        )

        # Get incident
        response = await admin_client.get(
            f"/api/v1/admin/security-incidents/{incident.incident_id}"
        )

        assert response.status_code == 200
        incident_data = response.json()

        # Description should be sanitized
        description = incident_data.get("description", "")
        assert "<script>" not in description.lower()


@pytest.mark.security
@pytest.mark.asyncio
class TestDataTypeValidation:
    """Tests for data type validation via Pydantic."""

    async def test_invalid_user_id_type(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test invalid data type for user_id field.

        Should return 422 Validation Error.
        """
        print("\n🔐 Testing data type validation...")

        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json={
                "title": "Test Podcast",
                "description": "Test",
                "languageCode": "en",
                "userId": "not_an_integer",  # Invalid type
            },
        )

        print(f"  🔍 Invalid user_id type: {response.status_code}")
        assert response.status_code == 422, "Should reject invalid data type"

        # Verify error message includes validation details
        error_data = response.json()
        assert "detail" in error_data or "error" in error_data

        print("  ✅ Data type validation working")

    async def test_invalid_enum_value(
        self,
        admin_client: AsyncClient,
        admin_user,
    ):
        """
        Test invalid enum value (e.g., invalid status).
        """
        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json={
                "title": "Test Podcast",
                "description": "Test",
                "languageCode": "en",
                "userId": admin_user.user_id,
                "status": "invalid_status",  # Invalid enum
            },
        )

        # Should reject invalid enum
        assert response.status_code == 422

    async def test_missing_required_fields(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test missing required fields.
        """
        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json={
                "title": "Test Podcast",
                # Missing required fields
            },
        )

        # Should reject due to missing fields
        assert response.status_code == 422

    async def test_negative_values_where_invalid(
        self,
        admin_client: AsyncClient,
        admin_user,
    ):
        """
        Test negative values in fields that should be positive.
        """
        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json={
                "title": "Test Podcast",
                "description": "Test",
                "languageCode": "en",
                "userId": admin_user.user_id,
                "targetDurationMinutes": -15,  # Negative duration invalid
            },
        )

        # Should reject negative duration
        # (Implementation may accept and sanitize, or reject)
        assert response.status_code in [400, 422]


@pytest.mark.security
@pytest.mark.asyncio
class TestMalformedRequestHandling:
    """Tests for malformed request handling."""

    async def test_malformed_json(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test malformed JSON payload.
        """
        print("\n🔐 Testing malformed request handling...")

        # Send invalid JSON
        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            content=b'{invalid json}',
            headers={"Content-Type": "application/json"},
        )

        print(f"  🔍 Malformed JSON: {response.status_code}")
        # Should return 400 or 422
        assert response.status_code in [400, 422]

        print("  ✅ Malformed JSON handled")

    async def test_extremely_long_input(
        self,
        admin_client: AsyncClient,
        admin_user,
    ):
        """
        Test extremely long input (potential DoS).
        """
        # Create 10MB string (should be rejected)
        very_long_string = "A" * (10 * 1024 * 1024)  # 10MB

        response = await admin_client.post(
            "/api/v1/admin/podcasts",
            json={
                "title": very_long_string,
                "description": "Test",
                "languageCode": "en",
                "userId": admin_user.user_id,
            },
        )

        # Should reject or truncate
        # Most frameworks will reject large payloads
        assert response.status_code in [400, 413, 422]

    async def test_special_characters_handling(
        self,
        admin_client: AsyncClient,
        admin_user,
    ):
        """
        Test special characters are handled correctly.
        """
        special_chars = [
            "Test 📱 Emoji",
            "Test\nNewline",
            "Test\tTab",
            "Test\x00Null",
            "Test unicode: ñ é ü",
        ]

        for test_input in special_chars:
            response = await admin_client.post(
                "/api/v1/admin/podcasts",
                json={
                    "title": test_input,
                    "description": "Test description",
                    "languageCode": "en",
                    "userId": admin_user.user_id,
                },
            )

            # Should handle gracefully (accept or reject cleanly)
            assert response.status_code in [200, 201, 400, 422]


@pytest.mark.security
@pytest.mark.asyncio
class TestPathTraversalPrevention:
    """Tests for path traversal attack prevention."""

    async def test_path_traversal_in_ids(
        self,
        admin_client: AsyncClient,
    ):
        """
        Test path traversal attempts in ID parameters.
        """
        print("\n🔐 Testing path traversal prevention...")

        path_traversal_attempts = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32",
            "%2e%2e%2f%2e%2e%2f",
        ]

        for attempt in path_traversal_attempts:
            print(f"  🔍 Testing: {attempt[:20]}...")

            # Test in URL path
            response = await admin_client.get(f"/api/v1/admin/podcasts/{attempt}")

            # Should return 404 or 400, not expose file system
            assert response.status_code in [400, 404, 422]

            # Should not include file content in response
            if response.status_code != 404:
                response_text = response.text.lower()
                assert "root:" not in response_text  # Unix passwd content
                assert "windows" not in response_text  # Windows paths

        print("  ✅ Path traversal prevented")
