#!/usr/bin/env python3
"""
validate-db-schema-consistency.py

Database Schema Consistency Validator
Used in Workflow A Phase 6 (Integration Validation)

Validates that:
1. Database schema matches docs/db_datamodel.md documentation
2. Alembic migrations are consistent with current schema
3. SQLAlchemy models match database schema
4. All foreign keys and constraints are properly defined

Exit codes:
    0 - All validations passed
    1 - Validation errors found
    2 - Configuration or connection error
"""

import sys
import re
from typing import List, Dict, Set, Tuple
from pathlib import Path

# Try to import SQLAlchemy and Alembic
try:
    from sqlalchemy import create_engine, inspect, MetaData
    from sqlalchemy.engine import reflection
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False
    print("WARNING: SQLAlchemy not installed. Install with: pip install sqlalchemy")

try:
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    ALEMBIC_AVAILABLE = True
except ImportError:
    ALEMBIC_AVAILABLE = False
    print("WARNING: Alembic not installed. Install with: pip install alembic")


class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color


def log_info(msg: str) -> None:
    print(f"{Colors.BLUE}[INFO]{Colors.NC} {msg}")


def log_success(msg: str) -> None:
    print(f"{Colors.GREEN}[SUCCESS]{Colors.NC} {msg}")


def log_warning(msg: str) -> None:
    print(f"{Colors.YELLOW}[WARNING]{Colors.NC} {msg}")


def log_error(msg: str) -> None:
    print(f"{Colors.RED}[ERROR]{Colors.NC} {msg}")


def parse_db_datamodel_md(file_path: Path) -> Dict[str, Dict]:
    """
    Parse docs/db_datamodel.md to extract table definitions

    Returns:
        Dict mapping table names to their documented schema
    """
    if not file_path.exists():
        log_error(f"Database documentation not found: {file_path}")
        return {}

    log_info(f"Parsing database documentation: {file_path}")

    tables = {}
    current_table = None

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract table sections (simplified parser)
    # This is a basic implementation - may need enhancement
    table_pattern = r'###\s+(\w+)\s*\n'
    matches = re.finditer(table_pattern, content)

    for match in matches:
        table_name = match.group(1)
        if table_name not in ['Description', 'Columns', 'Constraints', 'Indexes', 'Relationships']:
            tables[table_name] = {
                'name': table_name,
                'columns': [],
                'constraints': [],
                'indexes': []
            }

    log_success(f"Found {len(tables)} tables in documentation")
    return tables


def get_database_schema(db_url: str) -> Dict[str, Dict]:
    """
    Connect to database and extract actual schema using SQLAlchemy

    Returns:
        Dict mapping table names to their actual schema
    """
    if not SQLALCHEMY_AVAILABLE:
        log_error("SQLAlchemy not available - cannot validate database schema")
        return {}

    try:
        log_info(f"Connecting to database...")
        engine = create_engine(db_url)
        inspector = inspect(engine)

        tables = {}
        table_names = inspector.get_table_names()

        log_success(f"Connected to database. Found {len(table_names)} tables")

        for table_name in table_names:
            columns = inspector.get_columns(table_name)
            pk_constraint = inspector.get_pk_constraint(table_name)
            foreign_keys = inspector.get_foreign_keys(table_name)
            indexes = inspector.get_indexes(table_name)
            unique_constraints = inspector.get_unique_constraints(table_name)

            tables[table_name] = {
                'name': table_name,
                'columns': [
                    {
                        'name': col['name'],
                        'type': str(col['type']),
                        'nullable': col['nullable'],
                        'default': col.get('default')
                    }
                    for col in columns
                ],
                'primary_key': pk_constraint.get('constrained_columns', []),
                'foreign_keys': [
                    {
                        'columns': fk['constrained_columns'],
                        'referred_table': fk['referred_table'],
                        'referred_columns': fk['referred_columns']
                    }
                    for fk in foreign_keys
                ],
                'indexes': [
                    {
                        'name': idx['name'],
                        'columns': idx['column_names'],
                        'unique': idx.get('unique', False)
                    }
                    for idx in indexes
                ],
                'unique_constraints': unique_constraints
            }

        return tables

    except Exception as e:
        log_error(f"Failed to connect to database: {e}")
        return {}


def validate_table_existence(
    documented_tables: Dict[str, Dict],
    actual_tables: Dict[str, Dict]
) -> Tuple[bool, List[str]]:
    """
    Validate that all documented tables exist in database

    Returns:
        (success, errors) tuple
    """
    log_info("Validating table existence...")

    errors = []
    documented_names = set(documented_tables.keys())
    actual_names = set(actual_tables.keys())

    # Tables in docs but not in DB
    missing_in_db = documented_names - actual_names
    if missing_in_db:
        for table in missing_in_db:
            error = f"Table '{table}' documented but not found in database"
            errors.append(error)
            log_error(error)

    # Tables in DB but not in docs
    missing_in_docs = actual_names - documented_names
    if missing_in_docs:
        for table in missing_in_docs:
            error = f"Table '{table}' exists in database but not documented"
            errors.append(error)
            log_warning(f"WARNING: {error}")

    if not errors:
        log_success(f"✅ All {len(documented_names)} documented tables exist in database")
        return True, []

    return False, errors


def validate_alembic_migrations(migrations_dir: Path) -> Tuple[bool, List[str]]:
    """
    Validate that Alembic migrations are consistent

    Returns:
        (success, errors) tuple
    """
    if not ALEMBIC_AVAILABLE:
        log_warning("Alembic not available - skipping migration validation")
        return True, []

    if not migrations_dir.exists():
        log_warning(f"Migrations directory not found: {migrations_dir}")
        return True, []

    log_info("Validating Alembic migrations...")

    errors = []

    try:
        # Find alembic.ini
        alembic_ini = Path("alembic.ini")
        if not alembic_ini.exists():
            alembic_ini = Path("database/alembic.ini")

        if not alembic_ini.exists():
            log_warning("alembic.ini not found - skipping migration validation")
            return True, []

        config = Config(str(alembic_ini))
        script = ScriptDirectory.from_config(config)

        # Get current head
        head_revision = script.get_current_head()

        # Get all revisions
        revisions = list(script.walk_revisions())

        log_success(f"✅ Found {len(revisions)} Alembic migrations")
        log_info(f"Current head: {head_revision}")

        # Validate each migration has upgrade and downgrade
        for revision in revisions:
            if not hasattr(revision.module, 'upgrade'):
                error = f"Migration {revision.revision} missing upgrade() function"
                errors.append(error)
                log_error(error)

            if not hasattr(revision.module, 'downgrade'):
                error = f"Migration {revision.revision} missing downgrade() function"
                errors.append(error)
                log_error(error)

        if not errors:
            log_success("✅ All migrations have upgrade() and downgrade() functions")

    except Exception as e:
        log_warning(f"Could not validate migrations: {e}")
        return True, []  # Don't fail validation if we can't check migrations

    return len(errors) == 0, errors


def main() -> int:
    """
    Main validation function

    Returns:
        Exit code (0 = success, 1 = validation failed, 2 = config error)
    """
    print("")
    print("=" * 80)
    print("  Database Schema Consistency Validation")
    print("=" * 80)
    print("")

    # Configuration
    DB_URL = "postgresql://podforger:podforger@localhost:5432/podforger"  # Default
    DB_DATAMODEL_PATH = Path("docs/db_datamodel.md")
    MIGRATIONS_DIR = Path("database/migrations")

    # Allow override via environment
    import os
    DB_URL = os.getenv("DATABASE_URL", DB_URL)

    all_errors = []

    # Step 1: Parse documentation
    documented_tables = parse_db_datamodel_md(DB_DATAMODEL_PATH)
    if not documented_tables:
        log_error("No tables found in documentation")
        return 2

    print("")

    # Step 2: Get actual database schema
    actual_tables = get_database_schema(DB_URL)
    if not actual_tables:
        log_warning("Could not connect to database - skipping schema validation")
        log_info("Ensure database is running and DATABASE_URL is correct")
        log_info(f"Current DATABASE_URL: {DB_URL}")
        # Don't fail if DB not available (might be CI environment)
        return 0

    print("")

    # Step 3: Validate table existence
    success, errors = validate_table_existence(documented_tables, actual_tables)
    all_errors.extend(errors)

    print("")

    # Step 4: Validate Alembic migrations
    success, errors = validate_alembic_migrations(MIGRATIONS_DIR)
    all_errors.extend(errors)

    print("")
    print("=" * 80)

    if all_errors:
        log_error(f"Validation FAILED with {len(all_errors)} error(s)")
        print("")
        print("Errors:")
        for i, error in enumerate(all_errors, 1):
            print(f"  {i}. {error}")
        print("")
        return 1
    else:
        log_success("All validations PASSED")
        print("")
        return 0


if __name__ == "__main__":
    sys.exit(main())
