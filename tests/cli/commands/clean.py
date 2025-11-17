"""
Clean Command - Clean test artifacts
"""
import shutil
from pathlib import Path
import click

from config.settings import get_backend_path, get_output_dir


@click.command()
@click.option('--all', '-a', is_flag=True, help='Clean everything including venv')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation')
def clean(all: bool, force: bool):
    """
    Clean test artifacts and cache files.

    By default, cleans:
    - __pycache__ directories
    - .pytest_cache
    - .pyc files
    - Coverage reports

    With --all, also removes:
    - Virtual environment
    - All test outputs (logs, reports, summaries)
    """
    backend_path = get_backend_path()

    items_to_clean = []

    # Standard cleanup
    items_to_clean.extend([
        ("__pycache__ directories", list(backend_path.rglob("__pycache__"))),
        (".pytest_cache", [backend_path / ".pytest_cache"]),
        (".pyc files", list(backend_path.rglob("*.pyc"))),
        ("Coverage reports", [
            backend_path / "htmlcov",
            backend_path / ".coverage",
            backend_path / "coverage.xml",
            backend_path / "coverage.json",
        ]),
    ])

    if all:
        output_dir = get_output_dir()
        items_to_clean.extend([
            ("Virtual environment", [backend_path / ".venv"]),
            ("Test outputs", [
                output_dir / "logs",
                output_dir / "reports",
                output_dir / "summaries",
            ]),
        ])

    # Count items to clean
    total_items = sum(len([p for p in paths if p.exists()]) for _, paths in items_to_clean)

    if total_items == 0:
        click.echo("✓ Nothing to clean")
        return

    # Show what will be cleaned
    click.echo("\nItems to clean:")
    for name, paths in items_to_clean:
        existing = [p for p in paths if p.exists()]
        if existing:
            click.echo(f"  • {name}: {len(existing)} item(s)")

    click.echo(f"\nTotal: {total_items} item(s)")

    # Confirm
    if not force:
        if not click.confirm("\nProceed with cleanup?"):
            click.echo("Aborted.")
            return

    # Clean items
    cleaned = 0
    for name, paths in items_to_clean:
        for path in paths:
            if not path.exists():
                continue

            try:
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    shutil.rmtree(path)
                cleaned += 1
            except Exception as e:
                click.secho(f"  ✗ Failed to remove {path}: {e}", fg="red")

    click.secho(f"\n✓ Cleaned {cleaned} item(s)", fg="green")

    if all:
        click.secho("\n⚠️  Note: Virtual environment removed. Run 'make install' to recreate.", fg="yellow")
