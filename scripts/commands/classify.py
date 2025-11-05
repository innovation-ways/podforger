"""Article classification command for PodForger CLI."""

import asyncio
from typing import Optional

import httpx
from rich.prompt import Prompt
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from scripts.common.config import config
from scripts.common.auth import authenticate_cli_user
from scripts.common.utils import (
    console,
    print_header,
    print_success,
    print_error,
    print_info,
    print_warning,
)


async def fetch_podcasts(auth_headers: dict[str, str]) -> list[dict]:
    """Fetch list of active podcasts from API.

    Args:
        auth_headers: Authorization headers with JWT token

    Returns:
        List of podcast dictionaries
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(
                f"{config.api_url}/api/v1/podcasts/",
                headers=auth_headers
            )
            response.raise_for_status()
            data = response.json()
            return data.get("items", [])
    except httpx.HTTPError as e:
        print_error(f"Failed to fetch podcasts: {e}")
        return []
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return []


async def get_unclassified_count(
    auth_headers: dict[str, str],
    podcast_id: Optional[int] = None
) -> int:
    """Get count of unclassified articles.

    Args:
        auth_headers: Authorization headers with JWT token
        podcast_id: Optional podcast ID filter

    Returns:
        Count of unclassified articles
    """
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            params = {"podcast_id": podcast_id} if podcast_id else {}
            response = await client.get(
                f"{config.api_url}/api/v1/articles/unclassified/count",
                params=params,
                headers=auth_headers
            )
            response.raise_for_status()
            return response.json().get("count", 0)
    except Exception:
        return 0


async def trigger_classification(
    podcast_id: int,
    auth_headers: dict[str, str]
) -> tuple[bool, dict]:
    """Trigger article classification via API.

    Args:
        podcast_id: Podcast ID to classify articles for
        auth_headers: Authorization headers with JWT token

    Returns:
        Tuple of (success: bool, result: dict)
    """
    try:
        async with httpx.AsyncClient(timeout=300.0, follow_redirects=True) as client:  # 5 minute timeout
            response = await client.post(
                f"{config.api_url}/api/v1/podcasts/{podcast_id}/classify-articles",
                headers=auth_headers
            )
            response.raise_for_status()
            return True, response.json()

    except httpx.HTTPError as e:
        return False, {"error": str(e)}
    except Exception as e:
        return False, {"error": str(e)}


def display_podcasts(podcasts: list[dict]) -> None:
    """Display podcasts in a formatted table.

    Args:
        podcasts: List of podcast dictionaries
    """
    table = Table(title="🎙️  Active Podcasts", show_header=True, header_style="bold cyan")

    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Title", style="bold")
    table.add_column("Topics", max_width=40)
    table.add_column("Status")

    for podcast in podcasts:
        keywords = podcast.get("topic_keywords", [])
        keywords_str = ", ".join(keywords[:3])
        if len(keywords) > 3:
            keywords_str += f" (+{len(keywords) - 3} more)"

        status = "✅ Active" if podcast.get("is_active") else "❌ Inactive"

        table.add_row(
            str(podcast.get("podcast_id")),
            podcast.get("title", "Unknown"),
            keywords_str,
            status
        )

    console.print(table)


async def classify_articles() -> bool:
    """Interactive article classification workflow.

    Returns:
        True if classification successful, False otherwise
    """
    print_header("🤖 ARTICLE CLASSIFICATION")

    # Authenticate with dev admin user
    print_info("Authenticating with API...")
    auth_client = await authenticate_cli_user(
        config.api_url,
        config.dev_user_admin,
        config.dev_user_admin_pass
    )

    if not auth_client:
        print_error("Authentication failed. Cannot proceed with classification.")
        return False

    auth_headers = auth_client.get_auth_headers()

    # Fetch active podcasts
    print_info("Fetching podcasts...")
    podcasts = await fetch_podcasts(auth_headers)

    if not podcasts:
        print_error("No podcasts found or API unavailable")
        return False

    active_podcasts = [p for p in podcasts if p.get("is_active")]

    if not active_podcasts:
        print_error("No active podcasts configured")
        return False

    display_podcasts(active_podcasts)

    # Determine classification scope
    podcast_count = len(active_podcasts)

    if podcast_count < 5:
        # Auto-classify for all podcasts
        print_info(f"Found {podcast_count} active podcast(s). Processing all...")

        all_success = True
        for podcast in active_podcasts:
            podcast_id = podcast["podcast_id"]
            podcast_title = podcast["title"]

            console.print(f"\n[bold]Processing: {podcast_title}[/bold]")

            # Check unclassified count
            unclassified = await get_unclassified_count(auth_headers, podcast_id)
            if unclassified == 0:
                print_warning(f"No unclassified articles for '{podcast_title}'")
                continue

            console.print(f"  Found {unclassified} unclassified articles")

            # Trigger classification
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                console=console
            ) as progress:
                task = progress.add_task(
                    f"Classifying articles for {podcast_title}...",
                    total=None
                )

                success, result = await trigger_classification(podcast_id, auth_headers)

                if success:
                    classified = result.get("classified_count", 0)
                    relevant = result.get("relevant_count", 0)

                    console.print(f"  ✅ Classified: {classified} articles")
                    console.print(f"  📰 Relevant: {relevant} articles")
                else:
                    print_error(f"Classification failed: {result.get('error')}")
                    all_success = False

        return all_success

    else:
        # Ask user to select podcast
        console.print(f"\n[bold]Found {podcast_count} active podcasts[/bold]")

        podcast_id_str = Prompt.ask(
            "Enter Podcast ID to classify",
            default=str(active_podcasts[0]["podcast_id"])
        )

        try:
            selected_podcast_id = int(podcast_id_str)

            # Validate podcast ID
            selected_podcast = next(
                (p for p in active_podcasts if p["podcast_id"] == selected_podcast_id),
                None
            )

            if not selected_podcast:
                print_error(f"Invalid podcast ID: {selected_podcast_id}")
                return False

        except ValueError:
            print_error("Invalid podcast ID format")
            return False

        # Check unclassified count
        unclassified = await get_unclassified_count(auth_headers, selected_podcast_id)

        if unclassified == 0:
            print_warning(f"No unclassified articles for '{selected_podcast['title']}'")
            console.print("\n[bold]Suggestion:[/bold]")
            console.print("  • Run [cyan]./podforger_cli.py ingest-rss[/cyan] to fetch new articles")
            return True

        console.print(f"\nFound {unclassified} unclassified articles")
        print_info(f"Classifying articles for: {selected_podcast['title']}")

        # Trigger classification with progress
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Classifying articles...", total=None)

            success, result = await trigger_classification(selected_podcast_id, auth_headers)

        if not success:
            print_error(f"Classification failed: {result.get('error')}")
            return False

        # Display results
        console.print("\n[bold green]✅ Classification Complete[/bold green]\n")

        classified = result.get("classified_count", 0)
        relevant = result.get("relevant_count", 0)
        not_relevant = classified - relevant

        console.print(f"  • Total classified: {classified}")
        console.print(f"  • Relevant: {relevant} ({relevant/classified*100:.1f}%)" if classified > 0 else "  • Relevant: 0")
        console.print(f"  • Not relevant: {not_relevant}")

        if "llm_usage" in result:
            llm_usage = result["llm_usage"]
            console.print(f"\n[bold]LLM Usage:[/bold]")
            console.print(f"  • Model: {llm_usage.get('model', 'N/A')}")
            console.print(f"  • Tokens: {llm_usage.get('total_tokens', 0):,}")

        print_success("Article classification completed successfully")

        console.print("\n[bold]Next steps:[/bold]")
        console.print("  • Run [cyan]./podforger_cli.py generate-episode[/cyan] to create podcast")
        console.print("  • Run [cyan]./podforger_cli.py status[/cyan] to see updated dashboard")

        return True


def main():
    """CLI entry point for classify command."""
    result = asyncio.run(classify_articles())
    return 0 if result else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
