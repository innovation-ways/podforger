"""
Validate Command - Check test infrastructure
"""
import asyncio
import sys
import click

from config.settings import get_database_url, get_backend_path
from infrastructure.database_manager import get_test_db_manager


@click.command()
@click.option('--fix', is_flag=True, help='Attempt to auto-fix issues')
def validate(fix: bool):
    """
    Validate test infrastructure is ready.

    Checks:
    - Database connection
    - Migrations up to date
    - Required tables exist

    Use --fix to automatically apply migrations if needed.
    """
    click.echo("🔍 Validating Test Infrastructure\n")
    click.echo("="*60)

    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    status = asyncio.run(db_manager.get_status())

    # Print results
    for check_name, (success, message) in status.items():
        if check_name == "healthy":
            continue
        click.echo(message)

    click.echo()

    # Try to fix if requested
    if fix and not status["healthy"][0]:
        click.echo("🔧 Attempting to fix issues...\n")

        # Fix migrations if out of date
        if not status["migrations"][0]:
            click.echo("Applying pending migrations...")
            success, message = asyncio.run(db_manager.run_migrations())
            if success:
                click.secho(message, fg="green")

                # Re-verify
                status = asyncio.run(db_manager.get_status())
            else:
                click.secho(message, fg="red")

    # Final status
    click.echo("="*60)

    if status["healthy"][0]:
        click.secho("✅ Infrastructure Ready", fg="green", bold=True)
        click.secho("="*60, fg="green")
        sys.exit(0)
    else:
        click.secho("❌ Infrastructure Not Ready", fg="red", bold=True)
        click.secho("="*60, fg="red")

        click.echo("\nNext steps:")
        if not status["connection"][0]:
            click.echo("  1. Start PostgreSQL: docker-compose up -d postgres")
        if not status["migrations"][0]:
            click.echo("  2. Apply migrations: podtest db migrate")
        if not status["tables"][0]:
            click.echo("  3. Rebuild database: podtest db rebuild")

        sys.exit(1)
