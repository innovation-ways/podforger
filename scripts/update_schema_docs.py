#!/usr/bin/env python3
"""
Auto-generate database schema documentation from SQLAlchemy models.

This script is called by pre-commit hooks to keep documentation in sync.
It uses Paracelsus to generate Mermaid ERD diagrams from SQLAlchemy metadata.

Usage:
    python scripts/update_schema_docs.py

Prerequisites:
    pip install paracelsus
"""

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Set minimal environment variables required for import
# These are dummy values just to allow model imports (no actual DB connection needed)
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://dummy:dummy@localhost:5432/dummy")
os.environ.setdefault("SECRET_KEY", "dummy-secret-key-for-schema-generation")
os.environ.setdefault("NEXTAUTH_SECRET", "dummy-nextauth-secret-for-schema-generation")

# Add backend to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
BACKEND_PATH = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_PATH))

# Schema documentation paths
DOCS_PATH = PROJECT_ROOT / "docs" / "database" / "schema.md"

# Markers for diagram injection
START_TAG = "<!-- SCHEMA_DIAGRAM_START -->"
END_TAG = "<!-- SCHEMA_DIAGRAM_END -->"


def count_tables() -> int:
    """
    Count tables in SQLAlchemy metadata.

    Returns:
        Number of tables registered with Base.
    """
    try:
        from app.models import Base

        return len(Base.metadata.tables)
    except ImportError as e:
        print(f"Warning: Could not import Base to count tables: {e}")
        return 0


def generate_mermaid_diagram() -> str:
    """
    Generate Mermaid ERD diagram using Paracelsus CLI.

    Returns:
        Mermaid diagram as string.

    Raises:
        RuntimeError: If paracelsus CLI fails.
    """
    # Find the paracelsus executable
    venv_path = BACKEND_PATH / ".venv" / "bin" / "paracelsus"
    if not venv_path.exists():
        # Try system paracelsus
        paracelsus_cmd = "paracelsus"
    else:
        paracelsus_cmd = str(venv_path)

    # Build the command
    # Most settings come from pyproject.toml [tool.paracelsus]
    # We only need to specify python-dir which isn't in config
    cmd = [
        paracelsus_cmd,
        "graph",
        "--python-dir",
        str(BACKEND_PATH),
        "--format",
        "mermaid",
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=str(PROJECT_ROOT),
            env={**os.environ, "PYTHONPATH": str(BACKEND_PATH)},
        )

        if result.returncode != 0:
            print(f"Paracelsus error: {result.stderr}")
            raise RuntimeError(f"Paracelsus failed with exit code {result.returncode}")

        return result.stdout.strip()

    except FileNotFoundError:
        print("Error: paracelsus not found")
        print("Install with: pip install paracelsus>=0.2.0")
        raise RuntimeError("Paracelsus not installed")


def update_schema_docs() -> bool:
    """
    Update the schema documentation with current ERD diagram.

    Returns:
        True if documentation was updated, False if already current.

    Raises:
        FileNotFoundError: If schema.md doesn't exist.
        ValueError: If SCHEMA tags not found in file.
    """
    if not DOCS_PATH.exists():
        print(f"Error: {DOCS_PATH} does not exist")
        print("Create the file with SCHEMA_DIAGRAM_START/END tags first.")
        print(f"Expected location: {DOCS_PATH}")
        return False

    # Count tables for diagnostics
    print("Loading SQLAlchemy models...")
    table_count = count_tables()
    print(f"Found {table_count} tables in metadata")

    if table_count == 0:
        print("Warning: No tables found in metadata!")
        print("Make sure all models are imported in app/models/__init__.py")
        return False

    # Generate Mermaid diagram using CLI
    print("Generating Mermaid ERD diagram...")
    diagram = generate_mermaid_diagram()

    # Add timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    diagram_block = f"""```mermaid
{diagram}
```

_Generated: {timestamp} | Tables: {table_count}_"""

    # Read current content
    content = DOCS_PATH.read_text(encoding="utf-8")

    # Verify tags exist
    if START_TAG not in content or END_TAG not in content:
        print(f"Error: SCHEMA tags not found in {DOCS_PATH}")
        print(f"Add these markers to the file:")
        print(f"  {START_TAG}")
        print(f"  {END_TAG}")
        return False

    # Replace content between tags
    pattern = rf"({re.escape(START_TAG)}).*?({re.escape(END_TAG)})"
    new_content = re.sub(
        pattern,
        f"\\1\n{diagram_block}\n\\2",
        content,
        flags=re.DOTALL,
    )

    # Check if content changed
    if content == new_content:
        print("Schema documentation is already up to date")
        return False

    # Write updated content
    DOCS_PATH.write_text(new_content, encoding="utf-8")
    print(f"Updated schema documentation: {DOCS_PATH}")
    print(f"Diagram includes {table_count} tables")
    return True


def main() -> int:
    """Main entry point."""
    print("=" * 60)
    print("PodForger Schema Documentation Generator")
    print("=" * 60)

    try:
        updated = update_schema_docs()
        if updated:
            print("\n✓ Schema documentation updated successfully")
        else:
            print("\n✓ No changes needed")
        return 0
    except Exception as e:
        print(f"\n✗ Error updating schema docs: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
