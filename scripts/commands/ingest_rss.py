"""RSS ingestion command for PodForger CLI."""

import asyncio
from typing import Optional

import httpx
from rich.prompt import Prompt
from rich.table import Table

from scripts.common.config import config
from scripts.common.auth import authenticate_cli_user
from scripts.common.utils import (
    console,
    print_header,
    print_success,
    print_error,
    print_info,
)


async def fetch_rss_sources(auth_headers: dict[str, str]) -> list[dict]:
    """Fetch list of active RSS sources from API.

    Args:
        auth_headers: Authorization headers with JWT token

    Returns:
        List of RSS source dictionaries
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(
                f"{config.api_url}/api/v1/rss-sources/",
                headers=auth_headers
            )
            response.raise_for_status()
            data = response.json()
            # API returns paginated response with 'items' key
            return data.get("items", [])
    except httpx.HTTPError as e:
        print_error(f"Failed to fetch RSS sources: {e}")
        return []
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return []


async def trigger_rss_ingestion(
    source_id: Optional[int],
    auth_headers: dict[str, str]
) -> tuple[bool, dict]:
    """Trigger RSS ingestion via API.

    Args:
        source_id: Optional specific source ID, None for all sources
        auth_headers: Authorization headers with JWT token

    Returns:
        Tuple of (success: bool, result: dict)
    """
    try:
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            if source_id:
                url = f"{config.api_url}/api/v1/rss-sources/{source_id}/fetch"
            else:
                url = f"{config.api_url}/api/v1/rss-sources/fetch-all"

            response = await client.post(url, headers=auth_headers)
            response.raise_for_status()
            return True, response.json()

    except httpx.HTTPError as e:
        return False, {"error": str(e)}
    except Exception as e:
        return False, {"error": str(e)}


def display_rss_sources(sources: list[dict]) -> None:
    """Display RSS sources in a formatted table.

    Args:
        sources: List of RSS source dictionaries
    """
    table = Table(title="📡 Available RSS Sources", show_header=True, header_style="bold cyan")

    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Name", style="bold")
    table.add_column("Category")
    table.add_column("URL", style="dim", max_width=50)
    table.add_column("Status")

    for source in sources:
        status = "✅ Active" if source.get("is_active") else "❌ Inactive"
        table.add_row(
            str(source.get("rss_id")),
            source.get("rss_name", "Unknown"),
            source.get("category", "N/A"),
            source.get("feed_url", "N/A"),
            status
        )

    console.print(table)


async def ingest_rss_articles() -> bool:
    """Interactive RSS ingestion workflow.

    Returns:
        True if ingestion successful, False otherwise
    """
    print_header("📡 RSS ARTICLE INGESTION")

    # Authenticate with dev admin user
    print_info("Authenticating with API...")
    auth_client = await authenticate_cli_user(
        config.api_url,
        config.dev_user_admin,
        config.dev_user_admin_pass
    )

    if not auth_client:
        print_error("Authentication failed. Cannot proceed with RSS ingestion.")
        return False

    auth_headers = auth_client.get_auth_headers()

    # Fetch available sources
    print_info("Fetching RSS sources...")
    sources = await fetch_rss_sources(auth_headers)

    if not sources:
        print_error("No RSS sources found or API unavailable")
        return False

    active_sources = [s for s in sources if s.get("is_active")]

    if not active_sources:
        print_error("No active RSS sources configured")
        return False

    display_rss_sources(active_sources)

    # Determine ingestion scope
    source_count = len(active_sources)

    if source_count < 5:
        # Auto-ingest all sources
        print_info(f"Found {source_count} active source(s). Ingesting all...")
        selected_source_id = None
    else:
        # Ask user to select
        console.print(f"\n[bold]Found {source_count} active sources[/bold]")
        console.print("1. Ingest all sources")
        console.print("2. Select specific source")

        choice = Prompt.ask(
            "Select action",
            choices=["1", "2"],
            default="1"
        )

        if choice == "2":
            source_id_str = Prompt.ask(
                "Enter RSS Source ID",
                default=str(active_sources[0]["rss_id"])
            )

            try:
                selected_source_id = int(source_id_str)

                # Validate source ID
                if not any(s["rss_id"] == selected_source_id for s in active_sources):
                    print_error(f"Invalid source ID: {selected_source_id}")
                    return False

            except ValueError:
                print_error("Invalid source ID format")
                return False
        else:
            selected_source_id = None

    # Trigger ingestion
    if selected_source_id:
        source_name = next(s["rss_name"] for s in active_sources if s["rss_id"] == selected_source_id)
        print_info(f"Ingesting articles from: {source_name}")
    else:
        print_info("Ingesting articles from all sources...")

    success, result = await trigger_rss_ingestion(selected_source_id, auth_headers)

    if not success:
        print_error(f"Ingestion failed: {result.get('error', 'Unknown error')}")
        return False

    # Display results
    console.print("\n[bold green]✅ Ingestion Complete[/bold green]\n")

    if "results" in result:
        # Multiple sources
        for source_result in result["results"]:
            source_name = source_result.get("rss_name", "Unknown")
            status = source_result.get("status", "unknown")

            console.print(f"📰 [bold]{source_name}[/bold] ({status}):")

            # Check if this was an actual fetch or just queued
            if "articles_fetched" in source_result:
                articles_fetched = source_result.get("articles_fetched", 0)
                new_articles = source_result.get("new_articles", 0)
                console.print(f"   • Articles fetched: {articles_fetched}")
                console.print(f"   • New articles: {new_articles}")
            elif "task_id" in source_result:
                task_id = source_result.get("task_id")
                console.print(f"   • Task queued: #{task_id}")

        total_fetched = sum(r.get("articles_fetched", 0) for r in result["results"])
        total_new = sum(r.get("new_articles", 0) for r in result["results"])

        console.print(f"\n[bold]Total Summary:[/bold]")
        console.print(f"  • Total articles fetched: {total_fetched}")
        console.print(f"  • Total new articles: {total_new}")

    else:
        # Single source
        articles_fetched = result.get("articles_fetched", 0)
        new_articles = result.get("new_articles", 0)

        console.print(f"  • Articles fetched: {articles_fetched}")
        console.print(f"  • New articles: {new_articles}")

    print_success("RSS ingestion completed successfully")

    console.print("\n[bold]Next steps:[/bold]")
    console.print("  • Run [cyan]./podforger_cli.py classify[/cyan] to classify articles")
    console.print("  • Run [cyan]./podforger_cli.py status[/cyan] to see updated counts")

    return True


def main():
    """CLI entry point for ingest-rss command."""
    result = asyncio.run(ingest_rss_articles())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
