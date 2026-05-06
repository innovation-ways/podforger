"""Status dashboard command for PodForger CLI."""

import asyncio
import subprocess
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from rich.table import Table
from rich.panel import Panel

from scripts.common.config import config
from scripts.common.utils import (
    console,
    print_header,
    print_error,
    check_database_connectivity,
    check_ollama_connectivity,
    format_timestamp,
)


async def check_tts_service_status() -> tuple[bool, str]:
    """Check if TTS service container is running.

    Returns:
        Tuple of (is_running: bool, status: str)
    """
    try:
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=podforger-tts", "--format", "{{.Status}}"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )
        status = result.stdout.strip()
        is_running = bool(status and "Up" in status)
        return is_running, status if is_running else "Not running"
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return False, "Docker not available or container not found"


async def get_system_status() -> dict:
    """Fetch comprehensive system status.

    Returns:
        Dictionary with all status information
    """
    status = {
        "database": {},
        "containers": {},
        "llm": {},
        "recent_activity": {}
    }

    # Check database connectivity
    db_connected, db_error = await check_database_connectivity(config.database_url)
    status["database"]["connected"] = db_connected

    if not db_connected:
        status["database"]["error"] = db_error
        return status

    # Check TTS service container
    tts_running, tts_status = await check_tts_service_status()
    status["containers"]["tts_running"] = tts_running
    status["containers"]["tts_status"] = tts_status

    # Fetch database stats
    try:
        engine = create_async_engine(config.database_url, echo=False)
        async with engine.begin() as conn:
            # Podcast counts
            result = await conn.execute(
                text("SELECT COUNT(*) FROM podcasts WHERE is_active = true")
            )
            status["database"]["active_podcasts"] = result.scalar()

            # Caster count
            result = await conn.execute(text("SELECT COUNT(*) FROM casters WHERE is_active = true"))
            status["database"]["active_casters"] = result.scalar()

            # RSS source counts
            result = await conn.execute(
                text("SELECT COUNT(*) FROM rss_sources WHERE is_active = true")
            )
            status["database"]["active_rss_sources"] = result.scalar()

            # Article counts
            result = await conn.execute(text("SELECT COUNT(*) FROM rss_articles"))
            status["database"]["total_articles"] = result.scalar()

            result = await conn.execute(
                text("SELECT COUNT(*) FROM rss_articles WHERE classification_result IS NULL")
            )
            status["database"]["pending_classification"] = result.scalar()

            result = await conn.execute(
                text("SELECT COUNT(*) FROM rss_articles WHERE classification_result = 'relevant'")
            )
            status["database"]["relevant_articles"] = result.scalar()

            # Episode counts
            result = await conn.execute(text("SELECT COUNT(*) FROM episodes"))
            status["database"]["total_episodes"] = result.scalar()

            result = await conn.execute(
                text("SELECT COUNT(*) FROM episodes WHERE status = 'completed'")
            )
            status["database"]["completed_episodes"] = result.scalar()

            result = await conn.execute(
                text("""
                    SELECT COUNT(*) FROM episodes
                    WHERE status NOT IN ('completed', 'failed')
                """)
            )
            status["database"]["in_progress_episodes"] = result.scalar()

            # Recent activity - last RSS fetch
            result = await conn.execute(
                text("""
                    SELECT MAX(fetched_at) FROM rss_articles
                    WHERE fetched_at IS NOT NULL
                """)
            )
            last_fetch = result.scalar()
            status["recent_activity"]["last_rss_fetch"] = last_fetch

            # Recent activity - last classification
            result = await conn.execute(
                text("""
                    SELECT MAX(classified_at) FROM rss_articles
                    WHERE classified_at IS NOT NULL
                """)
            )
            last_classification = result.scalar()
            status["recent_activity"]["last_classification"] = last_classification

            # Recent activity - last episode
            result = await conn.execute(
                text("""
                    SELECT title, created_at
                    FROM episodes
                    WHERE status = 'completed'
                    ORDER BY created_at DESC
                    LIMIT 1
                """)
            )
            last_episode = result.fetchone()
            if last_episode:
                status["recent_activity"]["last_episode_title"] = last_episode[0]
                status["recent_activity"]["last_episode_date"] = last_episode[1]

        await engine.dispose()

    except Exception as e:
        status["database"]["error"] = str(e)

    # Check Ollama connectivity
    ollama_connected, ollama_error = await check_ollama_connectivity(
        config.ollama_url,
        config.ollama_model_default
    )
    status["llm"]["ollama_connected"] = ollama_connected
    if not ollama_connected:
        status["llm"]["ollama_error"] = ollama_error

    # Tavily status
    status["llm"]["tavily_configured"] = bool(config.tavily_api_key)

    return status


def display_status_dashboard(status: dict) -> None:
    """Display comprehensive status dashboard.

    Args:
        status: Status dictionary from get_system_status()
    """
    print_header("🎙️  PODFORGER STATUS DASHBOARD")

    # Container Status (simplified - showing connection status)
    console.print("\n[bold]📦 SYSTEM HEALTH[/bold]")

    if status["database"].get("connected"):
        console.print("  ✅ Database:          Connected")
    else:
        console.print(f"  ❌ Database:          {status['database'].get('error', 'Disconnected')}")

    if status["containers"].get("tts_running"):
        console.print(f"  ✅ TTS Service:       Running ({status['containers'].get('tts_status', '')})")
    else:
        console.print(f"  ❌ TTS Service:       {status['containers'].get('tts_status', 'Not running')}")

    if status["llm"].get("ollama_connected"):
        console.print(f"  ✅ Ollama LLM:        Connected ({config.ollama_url})")
    else:
        console.print(f"  ❌ Ollama LLM:        {status['llm'].get('ollama_error', 'Disconnected')}")

    if status["llm"].get("tavily_configured"):
        console.print("  ✅ Tavily API:        Configured")
    else:
        console.print("  ⚠️  Tavily API:        Not configured (optional)")

    # Database Statistics
    if status["database"].get("connected"):
        console.print("\n[bold]🗄️  DATABASE STATISTICS[/bold]")

        db_stats = [
            ("Podcasts:", status["database"].get("active_podcasts", 0), "active"),
            ("Casters:", status["database"].get("active_casters", 0), "configured"),
            ("RSS Sources:", status["database"].get("active_rss_sources", 0), "active"),
            ("", "", ""),  # Spacer
            ("Total Articles:", status["database"].get("total_articles", 0), "fetched"),
            ("Pending Classification:", status["database"].get("pending_classification", 0), "articles"),
            ("Relevant Articles:", status["database"].get("relevant_articles", 0), "classified"),
            ("", "", ""),  # Spacer
            ("Total Episodes:", status["database"].get("total_episodes", 0), "created"),
            ("Completed:", status["database"].get("completed_episodes", 0), "episodes"),
            ("In Progress:", status["database"].get("in_progress_episodes", 0), "episodes"),
        ]

        for label, value, unit in db_stats:
            if label:
                if "Pending" in label and value > 0:
                    console.print(f"  ⚠️  {label:25} {value:5} {unit}", style="yellow")
                elif "In Progress" in label and value > 0:
                    console.print(f"  🔄 {label:25} {value:5} {unit}", style="cyan")
                else:
                    console.print(f"  • {label:25} {value:5} {unit}")

        # Recent Activity
        console.print("\n[bold]📊 RECENT ACTIVITY[/bold]")

        last_fetch = status["recent_activity"].get("last_rss_fetch")
        if last_fetch:
            console.print(f"  • Last RSS fetch:       {format_timestamp(last_fetch)}")
        else:
            console.print("  • Last RSS fetch:       Never")

        last_classification = status["recent_activity"].get("last_classification")
        if last_classification:
            console.print(f"  • Last classification:  {format_timestamp(last_classification)}")
        else:
            console.print("  • Last classification:  Never")

        last_episode_title = status["recent_activity"].get("last_episode_title")
        last_episode_date = status["recent_activity"].get("last_episode_date")
        if last_episode_title and last_episode_date:
            console.print(f"  • Last episode:         \"{last_episode_title}\" ({format_timestamp(last_episode_date)})")
        else:
            console.print("  • Last episode:         No episodes yet")

        # System Readiness Assessment
        console.print("\n[bold]✅ SYSTEM READINESS[/bold]")

        podcasts = status["database"].get("active_podcasts", 0)
        casters = status["database"].get("active_casters", 0)
        sources = status["database"].get("active_rss_sources", 0)
        relevant = status["database"].get("relevant_articles", 0)
        ollama = status["llm"].get("ollama_connected", False)

        all_ready = podcasts >= 1 and casters >= 1 and sources >= 1 and ollama

        if all_ready:
            if relevant >= 5:
                console.print(
                    Panel(
                        "[bold green]✅ System is READY for episode generation[/bold green]\n\n"
                        f"You have {relevant} relevant articles classified and ready.\n\n"
                        "Run: [cyan]./podforger_cli.py generate-episode[/cyan]",
                        border_style="green"
                    )
                )
            else:
                console.print(
                    Panel(
                        "[bold yellow]⚠️  System is configured but needs content[/bold yellow]\n\n"
                        f"You have only {relevant} relevant articles. Recommended: 5+\n\n"
                        "Next steps:\n"
                        "  • [cyan]./podforger_cli.py ingest-rss[/cyan] - Fetch articles\n"
                        "  • [cyan]./podforger_cli.py classify[/cyan] - Classify articles",
                        border_style="yellow"
                    )
                )
        else:
            missing = []
            if podcasts < 1:
                missing.append("Podcasts")
            if casters < 1:
                missing.append("Casters")
            if sources < 1:
                missing.append("RSS Sources")
            if not ollama:
                missing.append("Ollama LLM")

            console.print(
                Panel(
                    f"[bold red]❌ System NOT READY[/bold red]\n\n"
                    f"Missing requirements: {', '.join(missing)}\n\n"
                    "Run: [cyan]./podforger_cli.py deploy[/cyan] to configure system",
                    border_style="red"
                )
            )


async def show_status() -> bool:
    """Show status dashboard.

    Returns:
        True if status retrieved successfully, False otherwise
    """
    try:
        status = await get_system_status()
        display_status_dashboard(status)
        return True
    except Exception as e:
        print_error(f"Failed to retrieve status: {e}")
        return False


def main():
    """CLI entry point for status command."""
    result = asyncio.run(show_status())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
