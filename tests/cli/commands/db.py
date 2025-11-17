"""
Database Command - Manage test database
"""
import asyncio
import sys
import click

from config.settings import get_database_url, get_backend_path
from infrastructure.database_manager import get_test_db_manager


@click.group()
def db():
    """Database operations"""
    pass


@db.command()
def status():
    """Show comprehensive database status"""
    click.echo("🔍 Checking Test Database Status\n")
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

    # Overall status
    if status["healthy"][0]:
        click.secho("="*60, fg="green")
        click.secho("✅ All checks passed - ready for testing!", fg="green", bold=True)
        click.secho("="*60, fg="green")
        sys.exit(0)
    else:
        click.secho("="*60, fg="red")
        click.secho("❌ Infrastructure not ready", fg="red", bold=True)
        click.secho("="*60, fg="red")

        click.echo("\nRecommended actions:")
        for check_name, (success, message) in status.items():
            if not success and check_name != "healthy":
                # Extract recommendation from message
                if "Run:" in message:
                    recommendation = message.split("Run:")[1].strip().split('\n')[0]
                    click.echo(f"  • {recommendation}")

        sys.exit(1)


@db.command()
def verify():
    """Quick verification (exit code 0/1 for CI/CD)"""
    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    status = asyncio.run(db_manager.get_status())

    if status["healthy"][0]:
        click.secho("✓ Infrastructure ready", fg="green")
        sys.exit(0)
    else:
        click.secho("✗ Infrastructure not ready", fg="red")
        sys.exit(1)


@db.command()
def migrate():
    """Apply pending database migrations"""
    click.echo("📦 Applying Database Migrations\n")

    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    success, message = asyncio.run(db_manager.run_migrations())

    if success:
        click.secho(message, fg="green", bold=True)
        sys.exit(0)
    else:
        click.secho(message, fg="red", bold=True)
        sys.exit(1)


@db.command()
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
def rebuild(force: bool):
    """
    🔥 NUCLEAR: Drop everything and rebuild from scratch

    WARNING: This will DESTROY all test data!
    """
    if not force:
        click.secho("⚠️  WARNING: This will DESTROY all test data!", fg="yellow", bold=True)
        click.echo("\nThis operation will:")
        click.echo("  1. Drop all tables in the test database")
        click.echo("  2. Reset alembic version tracking")
        click.echo("  3. Re-run all migrations from scratch")
        click.echo()

        if not click.confirm("Are you sure you want to continue?"):
            click.echo("Aborted.")
            sys.exit(0)

    click.echo("\n🔥 Rebuilding Database...\n")

    db_manager = get_test_db_manager(
        database_url=get_database_url(),
        backend_path=get_backend_path()
    )

    success, message = asyncio.run(db_manager.rebuild_database())

    if success:
        click.secho(f"\n{message}", fg="green", bold=True)
        click.echo("\nDatabase is now ready for testing!")
        sys.exit(0)
    else:
        click.secho(f"\n{message}", fg="red", bold=True)
        sys.exit(1)
