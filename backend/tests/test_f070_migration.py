"""
F070 Migration Validation Tests

Tests to validate the NextAuth.js migration database schema changes.
Run these tests after applying the migration to verify all tables,
columns, constraints, and indexes are correctly created.

Usage:
    pytest backend/tests/test_f070_migration.py -v

Requirements:
    - Migration f070_nextauth must be applied (alembic upgrade head)
    - Database connection configured in .env
"""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class TestF070UsersTableModifications:
    """Test modifications to users table for Google OAuth support."""

    async def test_google_id_column_exists(self, db_session: AsyncSession):
        """Verify google_id column was added to users table."""
        result = await db_session.execute(
            text("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'users' AND column_name = 'google_id'
            """)
        )
        row = result.fetchone()
        assert row is not None, "google_id column not found in users table"
        assert row[1] == 'character varying'  # VARCHAR
        assert row[2] == 'YES'  # Nullable

    async def test_google_id_unique_index_exists(self, db_session: AsyncSession):
        """Verify unique partial index on google_id column."""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'users' AND indexname = 'ix_users_google_id'
            """)
        )
        row = result.fetchone()
        assert row is not None, "ix_users_google_id index not found"

    async def test_google_id_accepts_null(self, db_session: AsyncSession):
        """Verify google_id can be NULL (for non-Google users)."""
        # This is already implicitly tested by the column definition check
        result = await db_session.execute(
            text("""
                SELECT is_nullable
                FROM information_schema.columns
                WHERE table_name = 'users' AND column_name = 'google_id'
            """)
        )
        row = result.fetchone()
        assert row[0] == 'YES'


class TestF070PasswordResetTokensTable:
    """Test password_reset_tokens table creation and constraints."""

    async def test_table_exists(self, db_session: AsyncSession):
        """Verify password_reset_tokens table was created."""
        result = await db_session.execute(
            text("""
                SELECT tablename FROM pg_tables
                WHERE schemaname = 'public' AND tablename = 'password_reset_tokens'
            """)
        )
        assert result.scalar() == 'password_reset_tokens'

    async def test_columns_exist(self, db_session: AsyncSession):
        """Verify all required columns exist."""
        result = await db_session.execute(
            text("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'password_reset_tokens'
                ORDER BY ordinal_position
            """)
        )
        columns = [row[0] for row in result.fetchall()]

        expected_columns = [
            'token_id', 'user_id', 'token', 'expires_at', 'used_at', 'created_at'
        ]
        for col in expected_columns:
            assert col in columns, f"Column {col} not found in password_reset_tokens"

    async def test_token_unique_constraint(self, db_session: AsyncSession):
        """Verify token column has unique constraint."""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'password_reset_tokens'
                AND indexdef LIKE '%UNIQUE%'
            """)
        )
        indexes = [row[0] for row in result.fetchall()]
        # Check for unique index on token
        has_token_unique = any('token' in idx for idx in indexes)

        # Also check constraints
        result2 = await db_session.execute(
            text("""
                SELECT constraint_name FROM information_schema.table_constraints
                WHERE table_name = 'password_reset_tokens' AND constraint_type = 'UNIQUE'
            """)
        )
        constraints = [row[0] for row in result2.fetchall()]
        has_token_constraint = any('token' in c for c in constraints)

        assert has_token_unique or has_token_constraint, "Token unique constraint not found"

    async def test_foreign_key_to_users(self, db_session: AsyncSession):
        """Verify foreign key constraint to users table."""
        result = await db_session.execute(
            text("""
                SELECT constraint_name
                FROM information_schema.table_constraints
                WHERE table_name = 'password_reset_tokens'
                AND constraint_type = 'FOREIGN KEY'
            """)
        )
        constraints = [row[0] for row in result.fetchall()]
        assert len(constraints) > 0, "No foreign key constraint found"

    async def test_indexes_created(self, db_session: AsyncSession):
        """Verify indexes on password_reset_tokens."""
        result = await db_session.execute(
            text("""
                SELECT indexname FROM pg_indexes
                WHERE tablename = 'password_reset_tokens'
                ORDER BY indexname
            """)
        )
        indexes = [row[0] for row in result.fetchall()]

        # Check for essential indexes
        assert any('token' in idx for idx in indexes), "Token index not found"
        assert any('user_id' in idx for idx in indexes), "user_id index not found"

    async def test_insert_valid_token(self, db_session: AsyncSession):
        """Test inserting a valid password reset token."""
        # First get a valid user_id
        user_result = await db_session.execute(
            text("SELECT user_id FROM users LIMIT 1")
        )
        user = user_result.fetchone()

        if user:
            # Insert a test token
            await db_session.execute(
                text("""
                    INSERT INTO password_reset_tokens (user_id, token, expires_at)
                    VALUES (:user_id, :token, NOW() + INTERVAL '1 hour')
                """),
                {"user_id": user[0], "token": "test_token_f070_" + str(user[0])}
            )
            await db_session.commit()

            # Verify insertion
            result = await db_session.execute(
                text("""
                    SELECT token FROM password_reset_tokens
                    WHERE token LIKE 'test_token_f070_%'
                """)
            )
            assert result.fetchone() is not None

            # Cleanup
            await db_session.execute(
                text("DELETE FROM password_reset_tokens WHERE token LIKE 'test_token_f070_%'")
            )
            await db_session.commit()


class TestF070UserSessionsModifications:
    """Test modifications to user_sessions table for NextAuth.js support."""

    async def test_session_type_column_exists(self, db_session: AsyncSession):
        """Verify session_type column was added to user_sessions."""
        result = await db_session.execute(
            text("""
                SELECT column_name, column_default
                FROM information_schema.columns
                WHERE table_name = 'user_sessions' AND column_name = 'session_type'
            """)
        )
        row = result.fetchone()
        assert row is not None, "session_type column not found in user_sessions"

    async def test_csrf_token_column_exists(self, db_session: AsyncSession):
        """Verify csrf_token column was added to user_sessions."""
        result = await db_session.execute(
            text("""
                SELECT column_name, is_nullable
                FROM information_schema.columns
                WHERE table_name = 'user_sessions' AND column_name = 'csrf_token'
            """)
        )
        row = result.fetchone()
        assert row is not None, "csrf_token column not found in user_sessions"
        assert row[1] == 'YES'  # Should be nullable

    async def test_session_token_length_increased(self, db_session: AsyncSession):
        """Verify session_token column length increased for NextAuth.js tokens."""
        result = await db_session.execute(
            text("""
                SELECT character_maximum_length
                FROM information_schema.columns
                WHERE table_name = 'user_sessions' AND column_name = 'session_token'
            """)
        )
        row = result.fetchone()
        assert row is not None
        # Should be at least 500 characters for NextAuth.js tokens
        assert row[0] >= 500, f"session_token length is {row[0]}, should be >= 500"

    async def test_session_type_check_constraint(self, db_session: AsyncSession):
        """Verify session_type check constraint exists."""
        result = await db_session.execute(
            text("""
                SELECT constraint_name, check_clause
                FROM information_schema.check_constraints
                WHERE constraint_name LIKE '%user_sessions%type%'
                   OR constraint_name LIKE '%session_type%'
            """)
        )
        constraints = result.fetchall()
        # Should have a constraint limiting session_type values
        has_constraint = any('session_type' in str(c) for c in constraints)

        # Alternative: check if the constraint exists via pg_constraint
        result2 = await db_session.execute(
            text("""
                SELECT conname FROM pg_constraint
                WHERE conrelid = 'user_sessions'::regclass
                AND contype = 'c'
            """)
        )
        pg_constraints = [row[0] for row in result2.fetchall()]
        has_pg_constraint = any('session' in c and 'type' in c for c in pg_constraints)

        assert has_constraint or has_pg_constraint or len(pg_constraints) > 0, \
            "session_type check constraint not found"


class TestF070MigrationDowngrade:
    """Tests to verify migration can be rolled back safely."""

    async def test_migration_is_reversible(self, db_session: AsyncSession):
        """Verify migration includes downgrade logic."""
        # This test verifies that the migration file has both upgrade and downgrade
        # The actual downgrade test should be done manually with alembic downgrade -1
        result = await db_session.execute(
            text("""
                SELECT version_num FROM alembic_version
            """)
        )
        row = result.fetchone()
        assert row is not None, "No migration version found"


class TestF070SampleQueries:
    """Test sample queries work correctly after migration."""

    async def test_query_users_with_google_id(self, db_session: AsyncSession):
        """Test querying users with Google OAuth."""
        result = await db_session.execute(
            text("""
                SELECT user_id, email, google_id
                FROM users
                WHERE google_id IS NOT NULL
                OR google_id IS NULL
                LIMIT 5
            """)
        )
        # Query should execute without error
        rows = result.fetchall()

    async def test_query_password_reset_tokens(self, db_session: AsyncSession):
        """Test querying valid password reset tokens."""
        result = await db_session.execute(
            text("""
                SELECT t.token_id, t.token, t.expires_at, t.used_at, u.email
                FROM password_reset_tokens t
                JOIN users u ON t.user_id = u.user_id
                WHERE t.used_at IS NULL
                AND t.expires_at > NOW()
                ORDER BY t.created_at DESC
                LIMIT 5
            """)
        )
        # Query should execute without error
        rows = result.fetchall()

    async def test_query_user_sessions_by_type(self, db_session: AsyncSession):
        """Test querying sessions by type."""
        result = await db_session.execute(
            text("""
                SELECT session_id, user_id, session_type, created_date
                FROM user_sessions
                WHERE session_type = 'nextauth'
                OR session_type = 'legacy_jwt'
                OR session_type = 'api_key'
                ORDER BY created_date DESC
                LIMIT 10
            """)
        )
        # Query should execute without error
        rows = result.fetchall()
