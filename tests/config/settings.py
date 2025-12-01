"""
Test Configuration

Central configuration for test infrastructure.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional


class TestSettings(BaseSettings):
    """Settings for test infrastructure"""

    # Paths
    PROJECT_ROOT: Path = Path(__file__).parent.parent.parent
    TESTS_ROOT: Path = PROJECT_ROOT / "tests"
    # Backend root: Use environment variable if set (for Docker), otherwise default to PROJECT_ROOT/backend
    BACKEND_ROOT: Path = Path(os.getenv("BACKEND_ROOT", str(PROJECT_ROOT / "backend")))
    OUTPUT_DIR: Path = TESTS_ROOT / "output"

    # Database
    TEST_DATABASE_URL: str = (
        "postgresql+asyncpg://podforger:test@localhost:5433/podforger_test"
    )
    MIN_EXPECTED_TABLES: int = 18  # From docs/db_datamodel.md

    # Validation
    REQUIRE_DB_VALIDATION: bool = True  # Fail fast if DB not ready
    DB_CONNECTION_TIMEOUT: int = 10  # seconds
    MIGRATION_TIMEOUT: int = 120  # seconds

    # Test Execution
    PARALLEL_WORKERS: int = 4  # For pytest-xdist
    TEST_TIMEOUT: int = 300  # 5 minutes max per test file
    VERBOSE_OUTPUT: bool = False

    # Transaction Isolation
    ROLLBACK_TRANSACTIONS: bool = True  # Rollback after each test
    TRUNCATE_TABLES_AFTER_SESSION: bool = False  # Usually not needed with rollback

    # Reporting
    KEEP_LOGS_DAYS: int = 30  # Keep logs for 30 days
    KEEP_REPORTS_DAYS: int = 90  # Keep reports for 90 days

    # Coverage
    COVERAGE_THRESHOLD: int = 80  # Minimum coverage percentage
    COVERAGE_FAIL_UNDER: bool = True  # Fail if coverage below threshold

    model_config = ConfigDict(
        env_file=".env.test",
        env_prefix="TEST_",
        case_sensitive=True,
        extra="ignore"  # Ignore extra fields (e.g., application settings in .env.test)
    )


# Global settings instance
settings = TestSettings()


def get_database_url() -> str:
    """
    Get test database URL.

    SAFETY: This function ONLY reads TEST_DATABASE_URL.
    It NEVER reads DATABASE_URL from environment to prevent
    accidental operations on the main/production database.

    Priority:
    1. TEST_DATABASE_URL environment variable
    2. Default from settings (localhost:5433/podforger_test)
    """
    # CRITICAL: NEVER read DATABASE_URL - only TEST_DATABASE_URL
    # This prevents accidental destruction of main database
    return os.getenv("TEST_DATABASE_URL", settings.TEST_DATABASE_URL)


def get_backend_path() -> Path:
    """Get path to backend directory"""
    return settings.BACKEND_ROOT


def get_output_dir() -> Path:
    """Get path to test output directory"""
    return settings.OUTPUT_DIR
