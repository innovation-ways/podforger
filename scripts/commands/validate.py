"""Validation command for PodForger CLI."""

import asyncio
import subprocess
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from rich.panel import Panel

from scripts.common.config import config
from scripts.common.utils import (
    console,
    print_header,
    print_success,
    print_error,
    print_warning,
    check_database_connectivity,
    check_ollama_connectivity,
    create_status_table,
)


async def check_container_status(container_name: str) -> tuple[bool, str]:
    """Check if Docker container is running.

    Args:
        container_name: Name of container to check

    Returns:
        Tuple of (is_running: bool, status: str)
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", f"name={container_name}", "--format", "{{.Status}}"],
            capture_output=True,
            text=True,
            check=True
        )
        status = result.stdout.strip()
        is_running = bool(status and "Up" in status)
        return is_running, status if is_running else "Not running"
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False, "Docker not available"


async def check_database_schema() -> tuple[bool, dict]:
    """Check if required database tables exist.

    Returns:
        Tuple of (schema_exists: bool, table_counts: dict)
    """
    required_tables = [
        "podcasts",
        "casters",
        "episodes",
        "episode_segments",
        "rss_sources",
        "rss_articles",
        "llm_configurations",
        "classification_jobs",
        "topics",
    ]

    try:
        engine = create_async_engine(config.database_url, echo=False)
        async with engine.begin() as conn:
            # Check if tables exist
            result = await conn.execute(
                text("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name = ANY(:tables)
                """),
                {"tables": required_tables}
            )
            existing_tables = {row[0] for row in result.fetchall()}

            if len(existing_tables) != len(required_tables):
                missing = set(required_tables) - existing_tables
                await engine.dispose()
                return False, {"missing_tables": list(missing)}

            # Get row counts for key tables
            counts = {}
            for table in ["podcasts", "casters", "rss_sources", "rss_articles", "llm_configurations"]:
                result = await conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                counts[table] = result.scalar()

        await engine.dispose()
        return True, counts
    except Exception as e:
        return False, {"error": str(e)}


async def check_minimum_data() -> tuple[bool, dict]:
    """Check if minimum required data exists for operation.

    Returns:
        Tuple of (has_minimum: bool, details: dict)
    """
    try:
        engine = create_async_engine(config.database_url, echo=False)
        async with engine.begin() as conn:
            # Check for at least 1 active podcast
            result = await conn.execute(
                text("SELECT COUNT(*) FROM podcasts WHERE is_active = true")
            )
            active_podcasts = result.scalar()

            # Check for at least 1 caster
            result = await conn.execute(text("SELECT COUNT(*) FROM casters"))
            casters = result.scalar()

            # Check for at least 1 RSS source
            result = await conn.execute(
                text("SELECT COUNT(*) FROM rss_sources WHERE is_active = true")
            )
            rss_sources = result.scalar()

            # Check for at least 1 LLM configuration
            result = await conn.execute(text("SELECT COUNT(*) FROM llm_configurations"))
            llm_configs = result.scalar()

        await engine.dispose()

        details = {
            "active_podcasts": active_podcasts,
            "casters": casters,
            "rss_sources": rss_sources,
            "llm_configs": llm_configs,
        }

        has_minimum = (
            active_podcasts >= 1
            and casters >= 1
            and rss_sources >= 1
            and llm_configs >= 1
        )

        return has_minimum, details
    except Exception as e:
        return False, {"error": str(e)}


async def validate_podforger() -> bool:
    """Run complete validation of PodForger system.

    Returns:
        True if system is ready, False otherwise
    """
    print_header("🎙️  PODFORGER SYSTEM VALIDATION")

    all_checks_passed = True

    # 1. Check Docker containers
    console.print("\n[bold]📦 DOCKER CONTAINERS[/bold]")
    containers_to_check = [
        ("podforger_postgres", "PostgreSQL", True),     # Required
        ("podforger_api", "PodForger API", True),       # Required
        ("podforger_worker", "Task Worker", True),      # Required
        ("podforger-tts", "TTS Service", True),         # Required (new)
        ("podforger_redis", "Redis (Celery)", False),   # Optional
    ]

    container_status = []
    for container_name, display_name, required in containers_to_check:
        is_running, status = await check_container_status(container_name)

        if is_running:
            icon = "✅"
        elif required:
            icon = "❌"
            all_checks_passed = False
        else:
            icon = "⚠️"  # Optional service not running
            status = "Not running (optional)"

        container_status.append((icon, display_name, status))

    table = create_status_table("", container_status)
    console.print(table)

    # 2. Check database connectivity
    console.print("\n[bold]🗄️  DATABASE CONNECTIVITY[/bold]")
    db_connected, db_error = await check_database_connectivity(config.database_url)

    if db_connected:
        print_success(f"PostgreSQL accessible at {config.db_host}:{config.db_port}")
    else:
        print_error(f"Cannot connect to PostgreSQL: {db_error}")
        all_checks_passed = False

    # 3. Check database schema
    if db_connected:
        console.print("\n[bold]📊 DATABASE SCHEMA[/bold]")
        schema_exists, schema_info = await check_database_schema()

        if schema_exists:
            print_success("All required tables exist")

            # Show table counts
            for table, count in schema_info.items():
                console.print(f"  • {table}: {count} rows")
        else:
            if "missing_tables" in schema_info:
                print_error(f"Missing tables: {', '.join(schema_info['missing_tables'])}")
            else:
                print_error(f"Schema check failed: {schema_info.get('error', 'Unknown error')}")
            all_checks_passed = False

        # 4. Check minimum data
        console.print("\n[bold]✅ MINIMUM DATA REQUIREMENTS[/bold]")
        has_minimum, data_details = await check_minimum_data()

        if "error" in data_details:
            print_error(f"Data check failed: {data_details['error']}")
            all_checks_passed = False
        else:
            requirements = [
                ("active_podcasts", "Active Podcasts", 1),
                ("casters", "Casters", 1),
                ("rss_sources", "RSS Sources", 1),
                ("llm_configs", "LLM Configurations", 1),
            ]

            for key, label, minimum in requirements:
                actual = data_details.get(key, 0)
                icon = "✅" if actual >= minimum else "❌"
                status = f"{actual} (minimum: {minimum})"

                if actual >= minimum:
                    console.print(f"  {icon} {label}: {status}", style="green")
                else:
                    console.print(f"  {icon} {label}: {status}", style="red")
                    all_checks_passed = False

    # 5. Check API connectivity
    console.print("\n[bold]🌐 API CONNECTIVITY[/bold]")
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{config.api_url}/health")
            if response.status_code == 200:
                print_success(f"API accessible at {config.api_url}")
            else:
                print_error(f"API returned status {response.status_code}")
                all_checks_passed = False
    except Exception as e:
        print_error(f"Cannot connect to API: {e}")
        all_checks_passed = False

    # 6. Check Ollama connectivity
    console.print("\n[bold]🤖 LLM CONNECTIVITY[/bold]")

    models_to_check = [
        (config.ollama_model_script, "Script Generation"),
        (config.ollama_model_classification, "Classification"),
        (config.ollama_model_default, "Default"),
    ]

    for model_name, purpose in models_to_check:
        ollama_connected, ollama_error = await check_ollama_connectivity(
            config.ollama_url, model_name
        )

        if ollama_connected:
            print_success(f"{purpose}: {model_name} @ {config.ollama_url}")
        else:
            print_error(f"{purpose} ({model_name}): {ollama_error}")
            all_checks_passed = False

    # 7. Check Tavily (optional)
    if config.tavily_api_key:
        print_warning("Tavily API configured (optional, used for topic context)")
    else:
        print_warning("Tavily API not configured (optional feature)")

    # Final verdict
    console.print("\n" + "=" * 60 + "\n")

    if all_checks_passed:
        console.print(
            Panel(
                "[bold green]✅ SYSTEM READY[/bold green]\n\n"
                "All checks passed! PodForger is ready for episode generation.\n\n"
                "Next steps:\n"
                "  • Run [cyan]./podforger_cli.py ingest-rss[/cyan] to fetch articles\n"
                "  • Run [cyan]./podforger_cli.py classify[/cyan] to classify articles\n"
                "  • Run [cyan]./podforger_cli.py generate-episode[/cyan] to create podcast",
                title="Validation Complete",
                border_style="green",
            )
        )
        return True
    else:
        console.print(
            Panel(
                "[bold red]❌ SYSTEM NOT READY[/bold red]\n\n"
                "Some checks failed. Please address the issues above.\n\n"
                "Common fixes:\n"
                "  • Run [cyan]./podforger_cli.py deploy[/cyan] to start containers\n"
                "  • Run [cyan]./podforger_cli.py setup[/cyan] for initial configuration",
                title="Validation Failed",
                border_style="red",
            )
        )
        return False


def main():
    """CLI entry point for validate command."""
    result = asyncio.run(validate_podforger())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
