"""Deployment command for PodForger CLI."""

import asyncio
import subprocess
import time
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

from scripts.common.config import config
from scripts.common.utils import (
    console,
    print_header,
    print_success,
    print_error,
    print_warning,
    print_info,
    execute_sql_file,
)


# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent.parent.absolute()

# Docker Compose directory (where docker-compose.yml is located)
# Check both project root and backend directory
if (PROJECT_ROOT / "docker-compose.yml").exists():
    DOCKER_COMPOSE_DIR = PROJECT_ROOT
elif (PROJECT_ROOT / "backend" / "docker-compose.yml").exists():
    DOCKER_COMPOSE_DIR = PROJECT_ROOT / "backend"
else:
    DOCKER_COMPOSE_DIR = PROJECT_ROOT  # Default, will error later if not found


def run_docker_compose(command: str, service: str = "") -> tuple[bool, str]:
    """Execute docker-compose command.

    Args:
        command: Docker compose command (up, down, restart, etc.)
        service: Optional specific service name

    Returns:
        Tuple of (success: bool, output: str)
    """
    try:
        cmd = ["docker-compose", command]
        if service:
            cmd.append(service)

        if command == "up":
            cmd.extend(["-d"])  # Detached mode

        result = subprocess.run(
            cmd,
            cwd=str(DOCKER_COMPOSE_DIR),
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout + result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stderr
    except FileNotFoundError:
        return False, "docker-compose not found. Please install Docker Compose."


async def wait_for_postgres_ready(max_wait: int = 60) -> bool:
    """Wait for PostgreSQL to be ready to accept connections.

    Args:
        max_wait: Maximum seconds to wait

    Returns:
        True if PostgreSQL is ready, False if timeout
    """
    print_info("Waiting for PostgreSQL to be ready...")

    for i in range(max_wait):
        try:
            engine = create_async_engine(config.database_url, echo=False)
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            await engine.dispose()
            print_success(f"PostgreSQL is ready! (took {i + 1} seconds)")
            return True
        except Exception as e:
            if i < max_wait - 1:
                console.print(f"  Waiting... ({i + 1}/{max_wait}) - {str(e)[:50]}", end="\r")
                await asyncio.sleep(1)
            else:
                print_error(f"PostgreSQL failed to become ready after {max_wait}s")
                print_error(f"Last error: {str(e)}")
                return False

    return False


async def check_schema_exists() -> bool:
    """Check if database schema exists (tables created).

    Returns:
        True if schema exists, False otherwise
    """
    try:
        engine = create_async_engine(config.database_url, echo=False)
        async with engine.begin() as conn:
            result = await conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name = 'podcasts'
                """)
            )
            count = result.scalar()

        await engine.dispose()
        return count > 0
    except Exception:
        return False


def run_alembic_migrations() -> tuple[bool, str]:
    """Run Alembic migrations to create/update schema.

    Returns:
        Tuple of (success: bool, output: str)
    """
    try:
        # Change to backend directory where alembic.ini is located
        backend_dir = PROJECT_ROOT / "backend"
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            cwd=str(backend_dir),
            capture_output=True,
            text=True,
            check=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr
    except FileNotFoundError:
        return False, "Alembic not found. Please install: pip install alembic"


async def deploy_containers() -> bool:
    """Deploy Docker containers with health checks.

    Returns:
        True if deployment successful, False otherwise
    """
    print_header("📦 CONTAINER DEPLOYMENT")

    # Check current status
    print_info("Checking current container status...")
    success, output = run_docker_compose("ps")

    if not success:
        print_error(f"Failed to check containers: {output}")
        return False

    # Ask user what to do
    console.print("\n[bold]Container Management:[/bold]")
    console.print("1. Start all containers")
    console.print("2. Restart all containers")
    console.print("3. Stop all containers")
    console.print("4. Skip (containers already running)")

    choice = Prompt.ask(
        "Select action",
        choices=["1", "2", "3", "4"],
        default="1"
    )

    if choice == "3":
        print_info("Stopping containers...")
        success, output = run_docker_compose("down")
        if success:
            print_success("Containers stopped")
        else:
            print_error(f"Failed to stop containers: {output}")
        return False

    elif choice == "4":
        print_info("Skipping container management")
        return True

    elif choice == "2":
        print_info("Restarting containers...")
        run_docker_compose("down")
        await asyncio.sleep(2)

    # Start containers
    print_info("Starting containers...")
    success, output = run_docker_compose("up")

    if not success:
        print_error(f"Failed to start containers: {output}")
        return False

    print_success("Containers started")

    # Wait for PostgreSQL health check
    postgres_ready = await wait_for_postgres_ready(max_wait=60)
    if not postgres_ready:
        print_error("PostgreSQL did not become ready in time")
        return False

    return True


async def deploy_tts_service() -> bool:
    """Deploy TTS Service container separately.

    Returns:
        True if deployment successful, False otherwise
    """
    print_header("🎤 TTS SERVICE DEPLOYMENT")

    tts_compose_file = PROJECT_ROOT / "tts_service" / "docker-compose.yml"

    if not tts_compose_file.exists():
        print_warning("TTS service docker-compose.yml not found at tts_service/")
        print_warning("TTS service will not be deployed")
        return False

    # Check if .env file exists
    tts_env_file = PROJECT_ROOT / "tts_service" / ".env"
    if not tts_env_file.exists():
        print_warning("TTS service .env file not found")
        if Confirm.ask("Copy .env.example to .env for TTS service?", default=True):
            tts_env_example = PROJECT_ROOT / "tts_service" / ".env.example"
            if tts_env_example.exists():
                import shutil
                shutil.copy(tts_env_example, tts_env_file)
                print_success("Created .env file from .env.example")
                print_warning("Please edit tts_service/.env with correct values before starting")
            else:
                print_error(".env.example not found")
                return False

    if Confirm.ask("Deploy TTS Service container?", default=True):
        try:
            print_info("Starting TTS service container...")
            result = subprocess.run(
                ["docker-compose", "up", "-d"],
                cwd=str(PROJECT_ROOT / "tts_service"),
                capture_output=True,
                text=True,
                check=True
            )
            print_success("TTS service container started")
            console.print(f"\n[dim]{result.stdout}[/dim]")

            # Wait a moment for health check
            print_info("Waiting for TTS service health check...")
            await asyncio.sleep(5)

            # Check container status
            result = subprocess.run(
                ["docker", "ps", "--filter", "name=podforger-tts", "--format", "{{.Status}}"],
                capture_output=True,
                text=True
            )
            status = result.stdout.strip()
            if status and "Up" in status:
                print_success(f"TTS service is running: {status}")
                return True
            else:
                print_warning(f"TTS service status: {status}")
                return False

        except subprocess.CalledProcessError as e:
            print_error(f"Failed to start TTS service: {e.stderr}")
            return False
    else:
        print_info("TTS service deployment skipped")
        return False


async def handle_schema_deployment() -> bool:
    """Check schema and optionally deploy via Alembic.

    Returns:
        True if schema is ready, False otherwise
    """
    print_header("🗄️  DATABASE SCHEMA")

    schema_exists = await check_schema_exists()

    if schema_exists:
        print_success("Database schema already exists")
        return True

    print_warning("Database schema does not exist")

    if Confirm.ask("Do you want to deploy the schema using Alembic migrations?", default=True):
        print_info("Running Alembic migrations...")

        success, output = run_alembic_migrations()

        if success:
            print_success("Schema deployed successfully")
            console.print(f"\n[dim]{output}[/dim]")
            return True
        else:
            print_error(f"Migration failed: {output}")
            return False
    else:
        print_warning("Schema deployment skipped")
        return False


async def handle_seed_data() -> bool:
    """Optionally load seed data into database.

    Returns:
        True if seed data loaded or skipped, False if failed
    """
    print_header("🌱 SEED DATA")

    seed_file = PROJECT_ROOT / "database" / "seed" / "seed_data.sql"

    if not seed_file.exists():
        print_error(f"Seed file not found: {seed_file}")
        return False

    # Check if data already exists
    engine = create_async_engine(config.database_url, echo=False)
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT COUNT(*) FROM podcasts"))
            podcast_count = result.scalar()
    except Exception as e:
        print_error(f"Failed to check existing data: {e}")
        await engine.dispose()
        return False
    finally:
        await engine.dispose()

    if podcast_count > 0:
        print_warning(f"Database already contains {podcast_count} podcast(s)")

        console.print("\n[bold]Seed Data Options:[/bold]")
        console.print("1. Replace all data (⚠️  ALL EXISTING DATA WILL BE LOST)")
        console.print("2. Skip seeding (keep existing data)")

        choice = Prompt.ask(
            "Select action",
            choices=["1", "2"],
            default="2"
        )

        if choice == "2":
            print_info("Seed data skipped - keeping existing data")
            return True

        # Confirm destructive action
        if not Confirm.ask(
            "\n⚠️  [bold red]WARNING:[/bold red] This will DELETE all existing podcasts, episodes, and articles!\n"
            "Are you ABSOLUTELY SURE?",
            default=False
        ):
            print_info("Seed data cancelled")
            return True

    # Load seed data
    print_info("Loading seed data...")

    success, error = await execute_sql_file(config.database_url, str(seed_file))

    if success:
        print_success("Seed data loaded successfully")

        console.print("\n[bold green]✅ Seed Data Summary:[/bold green]")
        console.print("  • 1 Podcast: 'PodForger Tech Cast'")
        console.print("  • 3 Casters: Alex (host), Jordan (co-host), Sam (analyst)")
        console.print("  • 3 RSS Sources: TechCrunch, Ars Technica, The Verge")
        console.print("  • 5 LLM Configurations: Script, Classification, Topics, etc.")

        return True
    else:
        print_error(f"Failed to load seed data: {error}")
        return False


async def deploy_podforger() -> bool:
    """Complete deployment workflow for PodForger.

    Returns:
        True if deployment successful, False otherwise
    """
    console.print(
        Panel(
            "[bold cyan]PodForger Deployment Wizard[/bold cyan]\n\n"
            "This wizard will:\n"
            "  1. Start/restart Docker containers\n"
            "  2. Check and deploy database schema (Alembic)\n"
            "  3. Optionally load seed data\n"
            "  4. Deploy TTS Service container\n\n"
            "Press Ctrl+C at any time to cancel",
            border_style="cyan"
        )
    )

    try:
        # Step 1: Deploy containers
        if not await deploy_containers():
            print_error("Container deployment failed")
            return False

        # Step 2: Handle schema
        if not await handle_schema_deployment():
            print_error("Schema deployment failed")
            return False

        # Step 3: Handle seed data
        if not await handle_seed_data():
            print_error("Seed data loading failed")
            return False

        # Step 4: Deploy TTS service
        tts_deployed = await deploy_tts_service()
        if not tts_deployed:
            print_warning("TTS service deployment skipped or failed")
            print_warning("Episode generation will not work without TTS service")

        # Success!
        console.print("\n" + "=" * 60 + "\n")
        console.print(
            Panel(
                "[bold green]✅ DEPLOYMENT COMPLETE[/bold green]\n\n"
                "PodForger is now ready to use!\n\n"
                "Next steps:\n"
                "  • Run [cyan]./podforger_cli.py validate[/cyan] to verify system\n"
                "  • Run [cyan]./podforger_cli.py status[/cyan] to see dashboard\n"
                "  • Run [cyan]./podforger_cli.py ingest-rss[/cyan] to fetch articles",
                title="Deployment Successful",
                border_style="green"
            )
        )

        return True

    except KeyboardInterrupt:
        print_warning("\nDeployment cancelled by user")
        return False
    except Exception as e:
        print_error(f"Unexpected error during deployment: {e}")
        return False


def main():
    """CLI entry point for deploy command."""
    result = asyncio.run(deploy_podforger())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
